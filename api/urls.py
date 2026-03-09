"""
API URL routing. Single list, no duplicate paths.
Fixes: Duplicate entries (e.g. devices listed twice, machine_data twice) cause confusion and bugs.
"""
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    HealthView,
    LoginView,
    SignUpView,
    UserListView,
    DeviceListView,
    DeviceDetailView,
    MachineDataView,
    MachineDataLatestBulkView,
    DashboardView,
)

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("login/", LoginView.as_view(), name="login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("signup/", SignUpView.as_view(), name="signup"),
    path("signup/<str:user_id>/", SignUpView.as_view(), name="signup-detail"),
    path("users/", UserListView.as_view(), name="user-list"),
    path("devices/", DeviceListView.as_view(), name="devices"),
    path("devices/<uuid:pk>/", DeviceDetailView.as_view(), name="device-detail"),
    path("machine-data/", MachineDataView.as_view(), name="machine-data"),
    path("machine-data/latest/", MachineDataLatestBulkView.as_view(), name="machine-data-latest-bulk"),
    path("machine-data/<str:device_id>/", MachineDataView.as_view(), name="machine-data-device"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
]
