from django.db import models
from django.conf import settings
from auditlog.registry import auditlog


class ScheduleEntry(models.Model):
    """
    One row on the weekly schedule.
    Week always starts on Saturday.
    Each day has a Day shift count and a Night shift count.
    """

    # ── Supplier / Partner ────────────────────────────────────────────────
    delivery_partner = models.CharField(max_length=200, blank=True, db_index=True)

    # ── Project / Job identification ──────────────────────────────────────
    quote_doc_ref       = models.CharField(max_length=100, blank=True)
    week_start_date     = models.DateField(db_index=True)           # always a Saturday
    airport             = models.CharField(max_length=100, blank=True)
    wo_number           = models.CharField(max_length=100, blank=True)   # WO0xxxxxx
    project_crm_number  = models.CharField(max_length=100, blank=True)   # SN0xxxxxx
    project_name        = models.CharField(max_length=255, blank=True)
    brief_job_description = models.TextField(blank=True)
    atkins_booking_code = models.CharField(max_length=100, blank=True)

    # ── Location ──────────────────────────────────────────────────────────
    main_building      = models.CharField(max_length=100, blank=True)   # T2A, T3, etc.
    detailed_locations = models.TextField(blank=True)

    # ── Personnel ─────────────────────────────────────────────────────────
    pm_full_name    = models.CharField(max_length=100, blank=True)
    im_full_name    = models.CharField(max_length=100, blank=True)
    supervisor_name = models.CharField(max_length=100, blank=True)
    contact_no      = models.CharField(max_length=50,  blank=True)

    # ── Labour per day — Day shift & Night shift (Sat → Fri) ──────────────
    sat_day   = models.PositiveSmallIntegerField(default=0)
    sat_night = models.PositiveSmallIntegerField(default=0)
    sun_day   = models.PositiveSmallIntegerField(default=0)
    sun_night = models.PositiveSmallIntegerField(default=0)
    mon_day   = models.PositiveSmallIntegerField(default=0)
    mon_night = models.PositiveSmallIntegerField(default=0)
    tue_day   = models.PositiveSmallIntegerField(default=0)
    tue_night = models.PositiveSmallIntegerField(default=0)
    wed_day   = models.PositiveSmallIntegerField(default=0)
    wed_night = models.PositiveSmallIntegerField(default=0)
    thu_day   = models.PositiveSmallIntegerField(default=0)
    thu_night = models.PositiveSmallIntegerField(default=0)
    fri_day   = models.PositiveSmallIntegerField(default=0)
    fri_night = models.PositiveSmallIntegerField(default=0)

    # ── Documents / references ────────────────────────────────────────────
    rams_ref_no        = models.CharField(max_length=100, blank=True)
    permit_wan_numbers = models.CharField(max_length=255, blank=True)
    dates              = models.CharField(max_length=255, blank=True)

    # ── Labour summary ────────────────────────────────────────────────────
    planned_labour = models.PositiveSmallIntegerField(default=0)
    actual_labour  = models.PositiveSmallIntegerField(default=0)

    # ── Status / misc ─────────────────────────────────────────────────────
    report        = models.TextField(blank=True)
    issues        = models.TextField(blank=True)
    nm            = models.CharField(max_length=100, blank=True)
    remarks_notes = models.TextField(blank=True)

    # ── Meta ──────────────────────────────────────────────────────────────
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="schedule_created",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="schedule_updated",
    )

    class Meta:
        ordering = ["week_start_date", "delivery_partner", "id"]
        indexes = [
            models.Index(fields=["week_start_date"]),
            models.Index(fields=["delivery_partner", "week_start_date"]),
        ]
        verbose_name = "Schedule Entry"
        verbose_name_plural = "Schedule Entries"

    def __str__(self):
        return f"{self.week_start_date} | {self.delivery_partner} | {self.brief_job_description[:60]}"

    # Convenience: total labour per day across both shifts
    def day_total(self, day: str) -> int:
        return getattr(self, f"{day}_day", 0) + getattr(self, f"{day}_night", 0)


auditlog.register(ScheduleEntry)
