"""Корневая маршрутизация проекта."""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("projects/", include("projects.urls")),
    path("tasks/", include("tasks.urls")),
    path("api/", include("api.urls")),
    path("", RedirectView.as_view(pattern_name="accounts:profile", permanent=False), name="home"),
]
