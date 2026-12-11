"""Создание группы «Менеджеры» и выдача ей прав."""

from django.apps import apps as global_apps

from common.roles import MANAGERS_GROUP


def ensure_manager_group():
    """Создаёт (или обновляет) группу менеджеров со всеми правами на проекты и задачи."""
    from django.contrib.auth.management import create_permissions
    from django.contrib.auth.models import Group, Permission

    for label in ("projects", "tasks"):
        create_permissions(global_apps.get_app_config(label), verbosity=0)

    group, _ = Group.objects.get_or_create(name=MANAGERS_GROUP)
    permissions = Permission.objects.filter(content_type__app_label__in=["projects", "tasks"])
    group.permissions.set(permissions)
    return group


def create_manager_group(sender, **kwargs):
    """Обработчик сигнала post_migrate."""
    ensure_manager_group()
