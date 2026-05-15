from rest_framework import serializers
from auditlog.models import LogEntry
from .models import ScheduleEntry


# Fields a supplier token user cannot modify
SUPPLIER_READONLY_FIELDS = {
    "delivery_partner", "week_start_date", "airport",
    "wo_number", "project_crm_number", "project_name",
    "pm_full_name", "im_full_name", "atkins_booking_code",
}


class ScheduleEntrySerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    updated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = ScheduleEntry
        fields = "__all__"
        read_only_fields = ("created_at", "updated_at", "created_by", "updated_by")

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else None

    def get_updated_by_name(self, obj):
        return obj.updated_by.get_full_name() if obj.updated_by else None

    def validate(self, data):
        request = self.context.get("request")
        # Supplier tokens cannot touch identity fields
        if request and getattr(request, "supplier_token", None):
            for field in SUPPLIER_READONLY_FIELDS:
                if field in data:
                    raise serializers.ValidationError(
                        {field: "Suppliers cannot modify this field."}
                    )
        return data


class ScheduleEntryListSerializer(serializers.ModelSerializer):
    """Lighter serializer for the grid — omits audit meta."""
    class Meta:
        model = ScheduleEntry
        exclude = ("created_by", "updated_by")


class BulkCopySerializer(serializers.Serializer):
    """Copy selected rows to the next week (or an arbitrary target week)."""
    ids = serializers.ListField(child=serializers.IntegerField(), min_length=1)
    target_week = serializers.DateField(required=False)   # defaults to week_start_date + 7

    def validate_ids(self, ids):
        found = ScheduleEntry.objects.filter(pk__in=ids).count()
        if found != len(ids):
            raise serializers.ValidationError("One or more IDs not found.")
        return ids


class AuditLogSerializer(serializers.Serializer):
    """Flattened view of django-auditlog LogEntry for a single record."""
    id          = serializers.IntegerField(source="pk")
    timestamp   = serializers.DateTimeField()
    action      = serializers.SerializerMethodField()
    actor       = serializers.SerializerMethodField()
    changes     = serializers.JSONField()

    def get_action(self, obj):
        return {0: "create", 1: "update", 2: "delete"}.get(obj.action, "unknown")

    def get_actor(self, obj):
        if obj.actor:
            return {"id": obj.actor.pk, "name": obj.actor.get_full_name() or obj.actor.username}
        return None
