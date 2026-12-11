from django import forms

from common.forms import StyledFormMixin
from projects.models import Project
from tasks.models import Task
from tasks.services import assignable_users


class TaskForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Task
        fields = ["project", "title", "description", "status", "due_date", "assignee"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        # Выбор ограничен тем, что доступно пользователю: нельзя создать задачу в чужом проекте.
        self.fields["project"].queryset = Project.objects.visible_to(user)
        self.fields["assignee"].queryset = assignable_users(user)
        self.fields["assignee"].required = False
        self.fields["assignee"].empty_label = "— не назначен —"

    def clean(self):
        cleaned = super().clean()
        project = cleaned.get("project")
        assignee = cleaned.get("assignee")
        if project and assignee and not project.has_participant(assignee):
            self.add_error(
                "assignee",
                "Исполнитель должен быть владельцем или участником проекта.",
            )
        return cleaned
