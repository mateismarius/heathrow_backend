from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import SupplierToken, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ["email", "first_name", "last_name", "role", "delivery_partner", "is_active"]
    list_filter = ["role", "is_active", "is_staff"]
    search_fields = ["email", "first_name", "last_name", "delivery_partner"]
    ordering = ["last_name", "first_name"]

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name", "phone")}),
        ("Role & access", {"fields": ("role", "delivery_partner")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "first_name", "last_name", "role", "password1", "password2"),
        }),
    )


@admin.register(SupplierToken)
class SupplierTokenAdmin(admin.ModelAdmin):
    list_display = ["delivery_partner", "label", "is_active", "is_valid", "created_at", "expires_at", "last_used_at"]
    list_filter = ["is_active", "delivery_partner"]
    search_fields = ["delivery_partner", "label"]
    readonly_fields = ["id", "token", "created_at", "last_used_at", "created_by"]

    def is_valid(self, obj):
        return obj.is_valid
    is_valid.boolean = True
