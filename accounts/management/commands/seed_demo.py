from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.setup import ensure_manager_group
from projects.models import Project
from tasks.models import Task

DEMO_PASSWORD = "demo12345"


class Command(BaseCommand):
    help = "Создаёт демонстрационные данные: пользователей, проект и задачи (идемпотентно)."

    def handle(self, *args, **options):
        User = get_user_model()
        manager_group = ensure_manager_group()

        def get_or_create_user(username, password, **extra):
            user, created = User.objects.get_or_create(username=username, defaults=extra)
            if created:
                user.set_password(password)
                user.save()
            return user

        admin = get_or_create_user(
            "admin", DEMO_PASSWORD, is_staff=True, is_superuser=True, email="admin@example.com"
        )
        manager = get_or_create_user(
            "manager", DEMO_PASSWORD, first_name="Мария", email="manager@example.com"
        )
        manager.groups.add(manager_group)
        alice = get_or_create_user(
            "alice", DEMO_PASSWORD, first_name="Алиса", email="a@example.com"
        )
        bob = get_or_create_user("bob", DEMO_PASSWORD, first_name="Борис", email="b@example.com")

        project, _ = Project.objects.get_or_create(
            name="Сайт компании",
            defaults={"owner": manager, "description": "Разработка корпоративного сайта."},
        )
        project.members.add(alice, bob)

        secret, _ = Project.objects.get_or_create(
            name="Внутренний проект",
            defaults={"owner": manager, "description": "Виден только менеджеру."},
        )

        today = timezone.localdate()
        demo_tasks = [
            ("Сверстать главную страницу", alice, Task.Status.IN_PROGRESS, 3),
            ("Подключить форму обратной связи", alice, Task.Status.TODO, 7),
            ("Настроить деплой", bob, Task.Status.TODO, 10),
            ("Подготовить контент", bob, Task.Status.DONE, -2),
        ]
        for title, assignee, status, days in demo_tasks:
            Task.objects.get_or_create(
                project=project,
                title=title,
                defaults={
                    "assignee": assignee,
                    "status": status,
                    "due_date": today + timedelta(days=days),
                    "created_by": manager,
                    "description": "Демонстрационная задача.",
                },
            )
        Task.objects.get_or_create(
            project=secret,
            title="Закрытая задача менеджера",
            defaults={"created_by": manager, "assignee": manager},
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Демо-данные готовы. Пользователи (пароль для всех: "
                f"{DEMO_PASSWORD}): {admin.username}, {manager.username}, "
                f"{alice.username}, {bob.username}"
            )
        )
