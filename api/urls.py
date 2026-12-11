from django.urls import include, path
from rest_framework.routers import DefaultRouter

from api.views import ProjectViewSet, TaskViewSet

app_name = "api"

router = DefaultRouter()
router.register("projects", ProjectViewSet, basename="project")
router.register("tasks", TaskViewSet, basename="task")

urlpatterns = [
    path("", include(router.urls)),
    # Вход/выход для Browsable API.
    path("auth/", include("rest_framework.urls")),
]
