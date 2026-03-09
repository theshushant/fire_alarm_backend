"""
Root URL configuration. All API routes are under api/ app.
Fixes: Single place for top-level routes; no duplicate or dead paths.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("api.urls")),
]
