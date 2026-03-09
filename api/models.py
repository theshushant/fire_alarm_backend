"""
Models for Fire Alarm API.
Fixes:
- Custom User with email as USERNAME_FIELD and role; no reliance on Django's
  default User (username). Password is hashed via set_password (stored in password field).
- Device: unique device_id for registration; MachineData links to Device via FK (device_id exposed as property for API).
- All models use UUID primary key.
"""
import uuid
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager


class Company(models.Model):
    """Company/organization; users and devices belong to a company."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Companies"

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    """Creates and saves users with hashed password; fixes plain-text password storage."""

    def create_user(self, user_id, email, name, password=None, role="member", company=None):
        if not email:
            raise ValueError("Email is required")
        if not user_id:
            raise ValueError("User ID is required")
        user = self.model(
            user_id=user_id,
            email=self.normalize_email(email),
            name=name,
            role=role,
            company=company,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, user_id, email, name, password=None, role="admin", company=None):
        user = self.create_user(user_id, email, name, password=password, role=role, company=company)
        user.is_admin = True
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    """
    Custom user: email for login, role for admin vs member/viewer.
    Fixes: Single user model with role-based access; no duplicate auth backends.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)  # hashed
    role = models.CharField(max_length=32, default="member")  # admin | member (viewer)
    company = models.ForeignKey(
        Company,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )
    is_admin = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["user_id", "name"]

    def __str__(self):
        return self.email

    def has_perm(self, perm, obj=None):
        return self.is_admin

    def has_module_perms(self, app_label):
        return self.is_admin

    @property
    def is_staff(self):
        return self.is_admin


class Device(models.Model):
    """
    Registered fire alarm device. device_id is the unique hardware identifier.
    Fixes: Clear separation between device registry (this) and telemetry (MachineData).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device_id = models.CharField(max_length=100, unique=True)
    company = models.ForeignKey(
        Company,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="devices",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["device_id"]

    def __str__(self):
        return self.device_id


class MachineData(models.Model):
    """
    One row per device per sample: zone values and timestamp.
    Linked to Device via FK; API still uses device_id (device.device_id) so flow is unchanged.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(
        Device,
        on_delete=models.CASCADE,
        related_name="machine_data",
        db_index=True,
        db_column="device_ref_id",  # migration used this to avoid duplicate device_id column
    )
    zone_1 = models.IntegerField(default=0)
    zone_2 = models.IntegerField(default=0)
    zone_3 = models.IntegerField(default=0)
    zone_4 = models.IntegerField(default=0)
    zone_5 = models.IntegerField(default=0)
    zone_6 = models.IntegerField(default=0)
    zone_7 = models.IntegerField(default=0)
    zone_8 = models.IntegerField(default=0)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]
        constraints = [
            models.UniqueConstraint(fields=["device"], name="unique_machinedata_per_device"),
        ]
        indexes = [
            models.Index(fields=["device", "-timestamp"]),
        ]

    def __str__(self):
        return f"{self.device_id} @ {self.timestamp}"

    @property
    def device_id(self):
        """Expose device_id for API compatibility; current flow unchanged."""
        return self.device.device_id if self.device else ""
