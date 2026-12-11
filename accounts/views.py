from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, TemplateView, UpdateView

from accounts.forms import ProfileForm, RegisterForm
from common.roles import is_manager
from projects.models import Project
from tasks.models import Task

User = get_user_model()


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("accounts:profile")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:profile")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(self.request, "Регистрация прошла успешно. Добро пожаловать!")
        return response


class ProfileView(LoginRequiredMixin, TemplateView):
    """Личный кабинет: сводка по задачам и проектам текущего пользователя."""

    template_name = "accounts/profile.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        tasks = Task.objects.involving(user)
        counts = {
            row["status"]: row["n"]
            for row in tasks.values("status").annotate(n=Count("id")).order_by()
        }
        context["stats"] = [
            {"value": value, "label": label, "count": counts.get(value, 0)}
            for value, label in Task.Status.choices
        ]
        context["overdue_count"] = (
            tasks.exclude(status=Task.Status.DONE).filter(due_date__lt=timezone.localdate()).count()
        )
        context["projects_count"] = Project.objects.visible_to(user).count()
        context["recent_tasks"] = tasks.select_related("project", "assignee")[:5]
        context["role"] = "Менеджер" if is_manager(user) else "Пользователь"
        return context


class ProfileEditView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = "accounts/profile_edit.html"
    success_url = reverse_lazy("accounts:profile")

    def get_object(self, queryset=None):
        # Объект берётся только из сессии, ID в URL нет — подмена невозможна.
        return User.objects.get(pk=self.request.user.pk)

    def form_valid(self, form):
        messages.success(self.request, "Профиль обновлён.")
        return super().form_valid(form)
