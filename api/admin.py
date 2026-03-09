from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Device, MachineData, Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ["name", "created_at"]
    search_fields = ["name"]


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ["email", "user_id", "name", "role", "company", "is_active", "date_joined"]
    list_filter = ["role", "is_active"]
    search_fields = ["email", "user_id", "name"]
    ordering = ["-date_joined"]
    filter_horizontal = ()  # api.User has no groups/user_permissions (AbstractBaseUser)
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("user_id", "name", "role", "company")}),
        ("Permissions", {"fields": ("is_active", "is_admin")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("user_id", "email", "name", "password1", "password2", "role", "company"),
        }),
    )


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ["device_id", "company", "created_at"]
    search_fields = ["device_id"]


@admin.register(MachineData)
class MachineDataAdmin(admin.ModelAdmin):
    list_display = ["device", "timestamp", "zone_1", "zone_2", "zone_3", "zone_4", "zone_5", "zone_6", "zone_7", "zone_8"]
    list_filter = ["device"]
    date_hierarchy = "timestamp"
