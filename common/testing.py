"""Вспомогательные функции для тестов."""

from django.contrib.auth import get_user_model

from accounts.setup import ensure_manager_group

PASSWORD = "S3cure-Pass-2024"


def make_user(username="user", password=PASSWORD, **extra):
    return get_user_model().objects.create_user(username=username, password=password, **extra)


def make_manager(username="manager", password=PASSWORD, **extra):
    user = make_user(username=username, password=password, **extra)
    user.groups.add(ensure_manager_group())
    return user
