import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserRole(models.TextChoices):
    ADMIN = "admin", "Admin"
    MANAGER = "manager", "Manager"
    OPERATIVE = "operative", "Operative"
    VIEWER = "viewer", "Viewer"
    # Supplier is handled via SupplierToken, not a login-based role,
    # but kept here for any supplier staff who need full accounts.
    SUPPLIER_STAFF = "supplier_staff", "Supplier Staff"


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("role", UserRole.ADMIN)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=64)
    last_name = models.CharField(max_length=64)
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.OPERATIVE)
    phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    last_login = models.DateTimeField(null=True, blank=True)

    # Supplier staff link — if this user belongs to a delivery partner
    delivery_partner = models.CharField(max_length=100, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        verbose_name = "user"
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"{self.get_full_name()} ({self.email})"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def is_admin(self):
        return self.role == UserRole.ADMIN

    @property
    def is_manager(self):
        return self.role in (UserRole.ADMIN, UserRole.MANAGER)

    @property
    def is_operative(self):
        return self.role == UserRole.OPERATIVE

    @property
    def is_viewer(self):
        return self.role == UserRole.VIEWER


class SupplierToken(models.Model):
    """
    Shareable no-login link for suppliers.

    A supplier visits /supplier/<token>/ and sees only schedule rows
    where delivery_partner matches this token's delivery_partner.
    They can create, edit, and delete their own rows.
    All actions are audit-logged against the token.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False, db_index=True)
    delivery_partner = models.CharField(max_length=100)
    label = models.CharField(max_length=100, help_text="Human-readable label, e.g. 'Atkins Q1 2026'")
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="created_supplier_tokens"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True, help_text="Leave blank for no expiry")
    is_active = models.BooleanField(default=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.delivery_partner} — {self.label}"

    @property
    def is_valid(self):
        if not self.is_active:
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        return True

    def get_access_url(self, request=None):
        url = f"/supplier/{self.token}/"
        if request:
            return request.build_absolute_uri(url)
        return url
