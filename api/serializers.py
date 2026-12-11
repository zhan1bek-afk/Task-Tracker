from django.contrib.auth import get_user_model
from rest_framework import serializers

from projects.models import Project
from tasks.models import Task
from tasks.services import assignable_users

User = get_user_model()


class VisibleProjectField(serializers.PrimaryKeyRelatedField):
    """Поле проекта: допускает только проекты, доступные текущему пользователю."""

    def get_queryset(self):
        request = self.context.get("request")
        if request is None:
            return Project.objects.none()
        return Project.objects.visible_to(request.user)


class AssigneeField(serializers.PrimaryKeyRelatedField):
    """Поле исполнителя: только пользователи, которых видит текущий пользователь."""

    def get_queryset(self):
        request = self.context.get("request")
        if request is None:
            return User.objects.none()
        return assignable_users(request.user)


class ProjectSerializer(serializers.ModelSerializer):
    members = serializers.PrimaryKeyRelatedField(
        many=True, required=False, queryset=User.objects.filter(is_active=True)
    )
    progress_percent = serializers.IntegerField(read_only=True)

    class Meta:
        model = Project
        fields = ["id", "name", "description", "owner", "members", "progress_percent", "created_at"]
        read_only_fields = ["owner", "created_at"]


class TaskSerializer(serializers.ModelSerializer):
    project = VisibleProjectField()
    assignee = AssigneeField(required=False, allow_null=True)

    class Meta:
        model = Task
        fields = [
            "id",
            "project",
            "title",
            "description",
            "status",
            "due_date",
            "created_at",
            "created_by",
            "assignee",
        ]
        read_only_fields = ["created_at", "created_by"]

    def validate(self, attrs):
        project = attrs.get("project") or (self.instance.project if self.instance else None)
        if "assignee" in attrs:
            assignee = attrs["assignee"]
        else:
            assignee = self.instance.assignee if self.instance else None
        if project and assignee and not project.has_participant(assignee):
            raise serializers.ValidationError(
                {"assignee": "Исполнитель должен быть владельцем или участником проекта."}
            )
        return attrs


class TaskStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Task.Status.choices)
