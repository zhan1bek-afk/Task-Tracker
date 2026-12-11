from django.contrib import admin

from tasks.models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "project", "status", "assignee", "due_date", "created_at")
    list_filter = ("status", "project")
    search_fields = ("title", "description")
