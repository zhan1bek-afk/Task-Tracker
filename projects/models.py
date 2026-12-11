from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse

from common.roles import is_manager


class ProjectQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Проекты, доступные пользователю: свои и те, где он участник. Менеджер видит все."""
        if not user.is_authenticated:
            return self.none()
        if is_manager(user):
            return self
        return self.filter(Q(owner=user) | Q(pk__in=user.projects.values("pk")))


class Project(models.Model):
    name = models.CharField("Название", max_length=150)
    description = models.TextField("Описание", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_projects",
        verbose_name="Владелец",
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="projects",
        blank=True,
        verbose_name="Участники",
    )
    created_at = models.DateTimeField("Создан", auto_now_add=True)

    objects = ProjectQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"
        permissions = [("view_all_projects", "Может видеть все проекты")]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("projects:detail", kwargs={"pk": self.pk})

    def has_participant(self, user) -> bool:
        """Является ли пользователь владельцем или участником проекта."""
        if user is None:
            return False
        return self.owner_id == user.pk or self.members.filter(pk=user.pk).exists()

    @property
    def progress_percent(self) -> int:
        """Доля выполненных задач в процентах (использует аннотации списка, если они есть)."""
        total = getattr(self, "tasks_total", None)
        done = getattr(self, "tasks_done", None)
        if total is None or done is None:
            total = self.tasks.count()
            done = self.tasks.filter(status="done").count()
        return round(done * 100 / total) if total else 0
