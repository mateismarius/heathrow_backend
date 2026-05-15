from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import SupplierToken
from .permissions import IsAdmin, IsManagerOrAbove
from .serializers import (
    ChangePasswordSerializer,
    CustomTokenObtainPairSerializer,
    SupplierTokenSerializer,
    SupplierTokenVerifySerializer,
    UserCreateSerializer,
    UserSerializer,
)

User = get_user_model()


class LoginView(TokenObtainPairView):
    """POST /api/auth/login/ — returns access + refresh + user object."""
    serializer_class = CustomTokenObtainPairSerializer


class LogoutView(APIView):
    """POST /api/auth/logout/ — blacklists the refresh token."""

    def post(self, request):
        try:
            refresh_token = request.data.get("refresh")
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({"detail": "Successfully logged out."})
        except Exception:
            return Response({"detail": "Invalid token."}, status=status.HTTP_400_BAD_REQUEST)


class MeView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/auth/me/ — current user profile."""

    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        return Response({"detail": "Password updated."})


# ── User management (admin/manager only) ────────────────────────────────────

class UserListCreateView(generics.ListCreateAPIView):
    """GET /api/auth/users/ — list all users (admin/manager)."""

    queryset = User.objects.all().order_by("last_name")
    permission_classes = [IsManagerOrAbove]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return UserCreateSerializer
        return UserSerializer


class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/auth/users/<id>/"""

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsManagerOrAbove]


# ── Supplier tokens ──────────────────────────────────────────────────────────

class SupplierTokenListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/auth/supplier-tokens/ — admin/manager only."""

    serializer_class = SupplierTokenSerializer
    permission_classes = [IsManagerOrAbove]

    def get_queryset(self):
        return SupplierToken.objects.select_related("created_by").all()


class SupplierTokenDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/auth/supplier-tokens/<id>/"""

    serializer_class = SupplierTokenSerializer
    permission_classes = [IsManagerOrAbove]
    queryset = SupplierToken.objects.all()


class SupplierTokenVerifyView(APIView):
    """
    POST /api/auth/supplier-tokens/verify/
    Public endpoint — no auth required.
    The supplier portal calls this on load with the UUID from the URL
    to get back the delivery_partner info and confirm the token is valid.
    """

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = SupplierTokenVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj: SupplierToken = serializer.validated_data["token"]
        return Response(
            {
                "delivery_partner": token_obj.delivery_partner,
                "label": token_obj.label,
                "expires_at": token_obj.expires_at,
            }
        )
