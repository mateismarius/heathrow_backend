from django.utils import timezone
from rest_framework import authentication, exceptions

from .models import SupplierToken


class SupplierTokenUser:
    """
    Lightweight principal object representing a supplier using a token link.
    Behaves enough like a User for DRF permission checks.
    """

    is_authenticated = True
    is_anonymous = False
    is_staff = False
    is_superuser = False
    role = "supplier"

    def __init__(self, supplier_token: SupplierToken):
        self.supplier_token = supplier_token
        self.delivery_partner = supplier_token.delivery_partner
        self.id = None  # not a real user
        self.pk = None

    def __str__(self):
        return f"SupplierToken({self.delivery_partner})"

    # Needed by auditlog / other middleware that calls get_full_name
    def get_full_name(self):
        return f"Supplier: {self.delivery_partner}"

    def get_short_name(self):
        return self.delivery_partner


class SupplierTokenAuthentication(authentication.BaseAuthentication):
    """
    Authenticates requests carrying a supplier token in the header:
        Authorization: SupplierToken <uuid>
    or via query param ?supplier_token=<uuid> (for direct link access).
    """

    keyword = "SupplierToken"

    def authenticate(self, request):
        # Check Authorization header first
        auth_header = authentication.get_authorization_header(request).decode("utf-8")
        if auth_header.startswith(self.keyword + " "):
            raw_token = auth_header[len(self.keyword) + 1:].strip()
        else:
            # Fall back to query param (used by the supplier portal page load)
            raw_token = request.query_params.get("supplier_token", "").strip()

        if not raw_token:
            return None

        return self._validate_token(raw_token)

    def _validate_token(self, raw_token):
        try:
            token_obj = SupplierToken.objects.get(token=raw_token)
        except (SupplierToken.DoesNotExist, Exception):
            raise exceptions.AuthenticationFailed("Invalid supplier token.")

        if not token_obj.is_valid:
            raise exceptions.AuthenticationFailed("Supplier token has expired or been revoked.")

        # Update last_used_at without triggering full save signals
        SupplierToken.objects.filter(pk=token_obj.pk).update(last_used_at=timezone.now())

        user = SupplierTokenUser(token_obj)
        return (user, token_obj)
