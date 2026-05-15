from django.contrib import admin
from auditlog.models import LogEntry
from .models import ScheduleEntry


@admin.register(ScheduleEntry)
class ScheduleEntryAdmin(admin.ModelAdmin):
    list_display = (
        "week_start_date", "delivery_partner", "airport", "main_building",
        "brief_job_description", "planned_labour", "actual_labour", "updated_at",
    )
    list_filter  = ("week_start_date", "airport", "delivery_partner")
    search_fields = (
        "delivery_partner", "wo_number", "project_crm_number",
        "project_name", "brief_job_description", "supervisor_name",
    )
    readonly_fields = ("created_at", "updated_at", "created_by", "updated_by")
    fieldsets = (
        ("Identity", {"fields": (
            "delivery_partner", "quote_doc_ref", "week_start_date", "airport",
            "wo_number", "project_crm_number", "project_name",
            "brief_job_description", "atkins_booking_code",
        )}),
        ("Location", {"fields": ("main_building", "detailed_locations")}),
        ("Personnel", {"fields": ("pm_full_name", "im_full_name", "supervisor_name", "contact_no")}),
        ("Labour — Day & Night Shifts", {"fields": (
            ("sat_day", "sat_night"),
            ("sun_day", "sun_night"),
            ("mon_day", "mon_night"),
            ("tue_day", "tue_night"),
            ("wed_day", "wed_night"),
            ("thu_day", "thu_night"),
            ("fri_day", "fri_night"),
        )}),
        ("Documents", {"fields": ("rams_ref_no", "permit_wan_numbers", "dates")}),
        ("Labour Summary", {"fields": ("planned_labour", "actual_labour")}),
        ("Status", {"fields": ("report", "issues", "nm", "remarks_notes")}),
        ("Meta", {"fields": ("created_at", "updated_at", "created_by", "updated_by"),
                  "classes": ("collapse",)}),
    )
