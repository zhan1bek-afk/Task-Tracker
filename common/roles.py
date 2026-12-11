"""Роли пользователей.

Роль «Менеджер» — это группа Django с набором прав на проекты и задачи.
Менеджером считается пользователь, у которого есть право «видеть все проекты».
"""

MANAGERS_GROUP = "Managers"
VIEW_ALL_PERMISSION = "projects.view_all_projects"


def is_manager(user) -> bool:
    return bool(user and user.is_authenticated and user.has_perm(VIEW_ALL_PERMISSION))
