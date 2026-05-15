from rest_framework.permissions import BasePermission

from .authentication import SupplierTokenUser
from .models import UserRole


def _role(request):
    if isinstance(request.user, SupplierTokenUser):
        return "supplier"
    return getattr(request.user, "role", None)


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and _role(request) == UserRole.ADMIN


class IsManagerOrAbove(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and _role(request) in (
            UserRole.ADMIN,
            UserRole.MANAGER,
        )


class IsOperativeOrAbove(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and _role(request) in (
            UserRole.ADMIN,
            UserRole.MANAGER,
            UserRole.OPERATIVE,
        )


class IsAnyInternalUser(BasePermission):
    """Allows any user with a proper account (not supplier token)."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and not isinstance(request.user, SupplierTokenUser)


class IsSupplierToken(BasePermission):
    """Only supplier token holders."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and isinstance(request.user, SupplierTokenUser)


class IsInternalOrSupplier(BasePermission):
    """Any authenticated principal — internal user OR supplier token."""

    def has_permission(self, request, view):
        return request.user.is_authenticated
