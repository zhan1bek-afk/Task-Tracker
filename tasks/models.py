from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from common.roles import is_manager


class TaskQuerySet(models.QuerySet):
    def involving(self, user):
        """Задачи, назначенные пользователю или созданные им."""
        return self.filter(Q(assignee=user) | Q(created_by=user))

    def visible_to(self, user):
        """Задачи, которые пользователь вправе видеть. Менеджер видит все."""
        if not user.is_authenticated:
            return self.none()
        if is_manager(user):
            return self
        return self.involving(user)

    def editable_by(self, user):
        """Задачи, которые пользователь вправе редактировать и удалять."""
        if not user.is_authenticated:
            return self.none()
        if is_manager(user):
            return self
        return self.filter(created_by=user)


class Task(models.Model):
    class Status(models.TextChoices):
        TODO = "todo", "To Do"
        IN_PROGRESS = "in_progress", "In Progress"
        DONE = "done", "Done"

    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.CASCADE,
        related_name="tasks",
        verbose_name="Проект",
    )
    title = models.CharField("Название", max_length=200)
    description = models.TextField("Описание", blank=True)
    status = models.CharField("Статус", max_length=20, choices=Status.choices, default=Status.TODO)
    due_date = models.DateField("Срок выполнения", null=True, blank=True)
    created_at = models.DateTimeField("Создана", auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_tasks",
        verbose_name="Автор",
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tasks",
        verbose_name="Исполнитель",
    )

    objects = TaskQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Задача"
        verbose_name_plural = "Задачи"
        permissions = [("view_all_tasks", "Может видеть все задачи")]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("tasks:detail", kwargs={"pk": self.pk})

    @property
    def is_overdue(self) -> bool:
        return bool(
            self.due_date
            and self.status != self.Status.DONE
            and self.due_date < timezone.localdate()
        )
