from rest_framework import permissions

from common.roles import is_manager


class TaskPermission(permissions.BasePermission):
    """Права на задачи через API.

    * читать можно только видимые задачи (их отбирает queryset представления);
    * менять и удалять — менеджер или автор задачи;
    * менять статус через отдельное действие может любой, кто видит задачу.
    """

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        if getattr(view, "action", None) == "set_status":
            return True
        return is_manager(request.user) or obj.created_by_id == request.user.id
