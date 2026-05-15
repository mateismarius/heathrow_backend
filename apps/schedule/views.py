from datetime import timedelta, date
from io import BytesIO

from django.http import HttpResponse
from django.utils import timezone
from django.contrib.contenttypes.models import ContentType
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from auditlog.models import LogEntry
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from apps.accounts.permissions import IsManagerOrAbove, IsOperativeOrAbove, IsSupplierToken
from .models import ScheduleEntry
from .serializers import (
    ScheduleEntrySerializer,
    ScheduleEntryListSerializer,
    BulkCopySerializer,
    AuditLogSerializer,
)

# ── Column definitions (order matches the original Excel sheet) ────────────
EXCEL_COLUMNS = [
    ("Delivery Partner",        "delivery_partner"),
    ("Quote Doc Ref.",          "quote_doc_ref"),
    ("Week Start Date",         "week_start_date"),
    ("Airport",                 "airport"),
    ("PM Full Name",            "pm_full_name"),
    ("IM Full Name",            "im_full_name"),
    ("WO No.",                  "wo_number"),
    ("Project (CRM) No.",       "project_crm_number"),
    ("Project Name",            "project_name"),
    ("Brief Job Description",   "brief_job_description"),
    ("Main Building",           "main_building"),
    ("Detailed Locations",      "detailed_locations"),
    ("Sat Day",                 "sat_day"),
    ("Sat Night",               "sat_night"),
    ("Sun Day",                 "sun_day"),
    ("Sun Night",               "sun_night"),
    ("Mon Day",                 "mon_day"),
    ("Mon Night",               "mon_night"),
    ("Tue Day",                 "tue_day"),
    ("Tue Night",               "tue_night"),
    ("Wed Day",                 "wed_day"),
    ("Wed Night",               "wed_night"),
    ("Thu Day",                 "thu_day"),
    ("Thu Night",               "thu_night"),
    ("Fri Day",                 "fri_day"),
    ("Fri Night",               "fri_night"),
    ("Supervisor Name",         "supervisor_name"),
    ("Contact No.",             "contact_no"),
    ("RAMS Ref No.",            "rams_ref_no"),
    ("Permit / WAN Numbers",    "permit_wan_numbers"),
    ("Dates",                   "dates"),
    ("Atkins Booking Code",     "atkins_booking_code"),
    ("Remarks / Notes",         "remarks_notes"),
    ("Planned Labour",          "planned_labour"),
    ("Actual Labour",           "actual_labour"),
    ("Report",                  "report"),
    ("Issues",                  "issues"),
    ("NM",                      "nm"),
]

HEADER_FILL   = PatternFill("solid", fgColor="1F3864")   # dark navy
HEADER_FONT   = Font(color="FFFFFF", bold=True, size=10)
DAY_FILL      = PatternFill("solid", fgColor="2E75B6")   # blue for day cols
NIGHT_FILL    = PatternFill("solid", fgColor="1F3864")   # darker for night cols
THIN_BORDER   = Border(
    left=Side(style="thin"),  right=Side(style="thin"),
    top=Side(style="thin"),   bottom=Side(style="thin"),
)


def _permission_filter(qs, request):
    """Restrict supplier tokens to their own delivery_partner rows."""
    token = getattr(request, "supplier_token", None)
    if token:
        qs = qs.filter(delivery_partner=token.delivery_partner)
    return qs


class ScheduleEntryViewSet(viewsets.ModelViewSet):
    queryset = ScheduleEntry.objects.select_related("created_by", "updated_by")
    permission_classes = [permissions.IsAuthenticated | IsSupplierToken]

    def get_serializer_class(self):
        if self.action == "list":
            return ScheduleEntryListSerializer
        return ScheduleEntrySerializer

    def get_queryset(self):
        qs = super().get_queryset()
        qs = _permission_filter(qs, self.request)

        # ?week=2026-05-24
        week = self.request.query_params.get("week")
        if week:
            qs = qs.filter(week_start_date=week)

        # ?partner=Acme (internal users only)
        partner = self.request.query_params.get("partner")
        if partner and not getattr(self.request, "supplier_token", None):
            qs = qs.filter(delivery_partner__icontains=partner)

        # ?airport=LHR
        airport = self.request.query_params.get("airport")
        if airport:
            qs = qs.filter(airport__icontains=airport)

        return qs

    def perform_create(self, serializer):
        token = getattr(self.request, "supplier_token", None)
        kwargs = {"created_by": self.request.user if not token else None,
                  "updated_by": self.request.user if not token else None}
        if token:
            kwargs["delivery_partner"] = token.delivery_partner
        serializer.save(**kwargs)

    def perform_update(self, serializer):
        token = getattr(self.request, "supplier_token", None)
        serializer.save(updated_by=self.request.user if not token else None)

    def get_permissions(self):
        if self.action in ("destroy", "bulk_copy", "import_excel"):
            return [IsManagerOrAbove()]
        return super().get_permissions()

    # ── GET /schedule/{id}/history/ ───────────────────────────────────────
    @action(detail=True, methods=["get"], url_path="history")
    def history(self, request, pk=None):
        obj = self.get_object()
        ct = ContentType.objects.get_for_model(ScheduleEntry)
        logs = (
            LogEntry.objects.filter(content_type=ct, object_id=str(obj.pk))
            .select_related("actor")
            .order_by("-timestamp")
        )
        serializer = AuditLogSerializer(logs, many=True)
        return Response(serializer.data)

    # ── POST /schedule/bulk-copy/ ─────────────────────────────────────────
    @action(detail=False, methods=["post"], url_path="bulk-copy",
            permission_classes=[IsManagerOrAbove])
    def bulk_copy(self, request):
        serializer = BulkCopySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ids = serializer.validated_data["ids"]
        target_week = serializer.validated_data.get("target_week")

        entries = ScheduleEntry.objects.filter(pk__in=ids)
        created = []
        for entry in entries:
            new_week = target_week or (entry.week_start_date + timedelta(weeks=1))
            entry.pk = None
            entry.week_start_date = new_week
            entry.actual_labour = 0
            entry.report = ""
            entry.issues = ""
            entry.created_by = request.user
            entry.updated_by = request.user
            entry.save()
            created.append(entry.pk)

        return Response({"created": created, "count": len(created)},
                        status=status.HTTP_201_CREATED)

    # ── GET /schedule/export/?week=2026-05-24 ─────────────────────────────
    @action(detail=False, methods=["get"], url_path="export")
    def export_excel(self, request):
        week = request.query_params.get("week")
        qs = self.get_queryset()
        if week:
            qs = qs.filter(week_start_date=week)

        wb = openpyxl.Workbook()
        ws = wb.active
        week_label = week or "all"
        ws.title = f"Schedule {week_label}"

        # ── Header row ────────────────────────────────────────────────────
        day_night_fields = {
            "sat_day", "sat_night", "sun_day", "sun_night",
            "mon_day", "mon_night", "tue_day", "tue_night",
            "wed_day", "wed_night", "thu_day", "thu_night",
            "fri_day", "fri_night",
        }
        for col_idx, (header, _) in enumerate(EXCEL_COLUMNS, start=1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            field_name = EXCEL_COLUMNS[col_idx - 1][1]
            if "night" in field_name:
                cell.fill = NIGHT_FILL
            elif field_name in day_night_fields:
                cell.fill = DAY_FILL
            else:
                cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center", wrap_text=True)
            cell.border = THIN_BORDER

        # ── Data rows ─────────────────────────────────────────────────────
        for row_idx, entry in enumerate(qs, start=2):
            for col_idx, (_, field) in enumerate(EXCEL_COLUMNS, start=1):
                value = getattr(entry, field, None)
                if hasattr(value, "isoformat"):     # date → string
                    value = value.isoformat()
                ws.cell(row=row_idx, column=col_idx, value=value).border = THIN_BORDER

        # ── Column widths ─────────────────────────────────────────────────
        ws.column_dimensions["A"].width = 20   # delivery partner
        ws.column_dimensions["J"].width = 40   # job description
        ws.column_dimensions["L"].width = 30   # detailed locations
        for i in range(13, 27):                # day/night columns
            ws.column_dimensions[get_column_letter(i)].width = 8
        ws.row_dimensions[1].height = 32
        ws.freeze_panes = "A2"

        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)

        filename = f"schedule_{week_label}.xlsx"
        response = HttpResponse(
            buf.read(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    # ── POST /schedule/import/ ────────────────────────────────────────────
    @action(detail=False, methods=["post"], url_path="import",
            permission_classes=[IsManagerOrAbove])
    def import_excel(self, request):
        file = request.FILES.get("file")
        if not file:
            return Response({"error": "No file uploaded."}, status=400)

        try:
            wb = openpyxl.load_workbook(file, read_only=True, data_only=True)
            ws = wb.active
        except Exception as e:
            return Response({"error": f"Cannot open file: {e}"}, status=400)

        headers = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]
        field_map = {header: field for header, field in EXCEL_COLUMNS}

        created_count = 0
        errors = []

        for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            row_data = dict(zip(headers, row))
            if not any(row_data.values()):
                continue   # skip blank rows

            entry_kwargs = {}
            for header, value in row_data.items():
                field = field_map.get(header)
                if field and value is not None:
                    entry_kwargs[field] = value

            try:
                entry = ScheduleEntry(**entry_kwargs, created_by=request.user,
                                      updated_by=request.user)
                entry.full_clean()
                entry.save()
                created_count += 1
            except Exception as e:
                errors.append({"row": row_num, "error": str(e)})

        return Response({
            "created": created_count,
            "errors": errors,
            "total_errors": len(errors),
        }, status=201 if created_count else 400)
