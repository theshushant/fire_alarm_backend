"""
Serializers for API request/response validation and transformation.
Fixes:
- UserSerializer: never expose password in read; write_only for create/update.
- SignUpSerializer: uses our User model create_user(user_id, email, name, password, role)
  instead of default User(username, ...) and non-existent profile.
- LoginSerializer: validates email/password and attaches user to validated_data for view.
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password

from .models import User, Device, MachineData, Company

User = get_user_model()


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ["id", "name", "created_at"]
        read_only_fields = ["id", "created_at"]


class UserSerializer(serializers.ModelSerializer):
    """Read/write users; password is write-only and hashed in create/update. Fixes password leakage in API responses."""

    company = CompanySerializer(read_only=True, allow_null=True)

    class Meta:
        model = User
        fields = ["user_id", "name", "email", "password", "role", "company"]
        extra_kwargs = {
            "password": {"write_only": True, "required": False},
        }

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        if not password:
            raise serializers.ValidationError({"password": "This field is required."})
        company = validated_data.pop("company", None)
        return User.objects.create_user(
            user_id=validated_data["user_id"],
            name=validated_data["name"],
            email=validated_data["email"],
            password=password,
            role=validated_data.get("role", "member"),
            company=company,
        )

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password is not None:
            instance.set_password(password)
        instance.save()
        return instance


class DeviceSerializer(serializers.ModelSerializer):
    company = CompanySerializer(read_only=True, allow_null=True)

    class Meta:
        model = Device
        fields = ["id", "device_id", "company", "created_at"]
        read_only_fields = ["id", "created_at"]


class MachineDataSerializer(serializers.ModelSerializer):
    class Meta:
        model = MachineData
        fields = ["id", "device_id", "zone_1", "zone_2", "zone_3", "zone_4", "zone_5", "zone_6", "zone_7", "zone_8", "timestamp"]
        read_only_fields = ["id", "timestamp"]


class SignUpSerializer(serializers.Serializer):
    """Registration: validates input and creates User via User.objects.create_user. Fixes broken SignUp that used username/profile."""

    user_id = serializers.CharField(max_length=32)
    name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=5)
    role = serializers.CharField(max_length=32, default="member")

    def validate_user_id(self, value):
        if User.objects.filter(user_id=value).exists():
            raise serializers.ValidationError("A user with this user ID already exists.")
        return value

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def create(self, validated_data):
        return User.objects.create_user(
            user_id=validated_data["user_id"],
            name=validated_data["name"],
            email=validated_data["email"],
            password=validated_data["password"],
            role=validated_data.get("role", "member"),
        )


class LoginSerializer(serializers.Serializer):
    """Validates email/password and sets validated_data['user']. Fixes generic 'Invalid credentials' by checking email then password."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        email = data.get("email")
        password = data.get("password")
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError({"email": "Invalid email or password."})
        if not user.is_active:
            raise serializers.ValidationError({"email": "User account is disabled."})
        if not check_password(password, user.password):
            raise serializers.ValidationError({"email": "Invalid email or password."})
        data["user"] = user
        return data
