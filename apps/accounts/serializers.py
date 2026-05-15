from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import SupplierToken

User = get_user_model()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Adds user info to the token response so the frontend doesn't need a second call."""

    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user
        data["user"] = {
            "id": str(user.id),
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "full_name": user.get_full_name(),
            "role": user.role,
            "delivery_partner": user.delivery_partner,
        }
        return data


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "role",
            "phone",
            "delivery_partner",
            "is_active",
            "date_joined",
            "last_login",
        ]
        read_only_fields = ["id", "date_joined", "last_login"]

    def get_full_name(self, obj):
        return obj.get_full_name()


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = [
            "email",
            "first_name",
            "last_name",
            "role",
            "phone",
            "delivery_partner",
            "password",
        ]

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_current_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value


class SupplierTokenSerializer(serializers.ModelSerializer):
    access_url = serializers.SerializerMethodField()
    is_valid = serializers.BooleanField(read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = SupplierToken
        fields = [
            "id",
            "token",
            "delivery_partner",
            "label",
            "created_by",
            "created_by_name",
            "created_at",
            "expires_at",
            "is_active",
            "is_valid",
            "last_used_at",
            "access_url",
        ]
        read_only_fields = ["id", "token", "created_by", "created_at", "last_used_at"]

    def get_access_url(self, obj):
        request = self.context.get("request")
        return obj.get_access_url(request)

    def get_created_by_name(self, obj):
        if obj.created_by:
            return obj.created_by.get_full_name()
        return None

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)


class SupplierTokenVerifySerializer(serializers.Serializer):
    """Used by the frontend to exchange a token UUID for supplier identity."""

    token = serializers.UUIDField()

    def validate_token(self, value):
        try:
            obj = SupplierToken.objects.get(token=value)
        except SupplierToken.DoesNotExist:
            raise serializers.ValidationError("Invalid token.")
        if not obj.is_valid:
            raise serializers.ValidationError("Token has expired or been revoked.")
        return obj
