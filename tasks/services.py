"""Вспомогательная логика для задач (общая для форм и API)."""

from django.contrib.auth import get_user_model
from django.db.models import Q

from common.roles import is_manager
from projects.models import Project


def assignable_users(user):
    """Пользователи, которых текущий пользователь может видеть в списке исполнителей."""
    User = get_user_model()
    active = User.objects.filter(is_active=True)
    if is_manager(user):
        return active.order_by("username")
    projects = Project.objects.visible_to(user)
    return (
        active.filter(Q(owned_projects__in=projects) | Q(projects__in=projects))
        .distinct()
        .order_by("username")
    )
