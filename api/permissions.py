"""
Custom permissions for role-based access.
Fixes: Explicit admin-only vs authenticated (member/viewer) so we don't rely on
missing permission checks and inconsistent role names (e.g. member vs viewer).
"""
from rest_framework.permissions import BasePermission


class IsAdminUser(BasePermission):
    """Only users with role 'admin' can access. Use for user/device management."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and getattr(request.user, "role", None) == "admin")


class IsAuthenticatedReadOnly(BasePermission):
    """Any authenticated user can read; only admin can write. Use for dashboard/machine data read."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return getattr(request.user, "role", None) == "admin"
