from django.db.models import Count, Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import DjangoModelPermissions
from rest_framework.response import Response

from api.permissions import TaskPermission
from api.serializers import ProjectSerializer, TaskSerializer, TaskStatusSerializer
from projects.models import Project
from tasks.models import Task


class ProjectViewSet(viewsets.ModelViewSet):
    """Проекты. Читать может любой авторизованный (только доступные ему),
    изменять — менеджеры (через права Django)."""

    serializer_class = ProjectSerializer
    permission_classes = [DjangoModelPermissions]

    def get_queryset(self):
        return (
            Project.objects.visible_to(self.request.user)
            .prefetch_related("members")
            .annotate(
                tasks_total=Count("tasks"),
                tasks_done=Count("tasks", filter=Q(tasks__status=Task.Status.DONE)),
            )
        )

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class TaskViewSet(viewsets.ModelViewSet):
    """Задачи. Пользователь видит только свои, менеджер — все."""

    serializer_class = TaskSerializer
    permission_classes = [TaskPermission]

    def get_queryset(self):
        return Task.objects.visible_to(self.request.user).select_related(
            "project", "assignee", "created_by"
        )

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(
        detail=True,
        methods=["post"],
        url_path="status",
        url_name="status",
        serializer_class=TaskStatusSerializer,
    )
    def set_status(self, request, pk=None):
        task = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task.status = serializer.validated_data["status"]
        task.save(update_fields=["status"])
        return Response(TaskSerializer(task, context=self.get_serializer_context()).data)
