from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from common.roles import is_manager
from projects.models import Project
from tasks.forms import TaskForm
from tasks.models import Task


class TaskFormMixin:
    model = Task
    form_class = TaskForm
    template_name = "tasks/task_form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class TaskListView(LoginRequiredMixin, ListView):
    """Задачи пользователя. Менеджер может переключиться на все задачи (?scope=all)."""

    template_name = "tasks/task_list.html"
    context_object_name = "tasks"

    def show_all(self):
        return is_manager(self.request.user) and self.request.GET.get("scope") == "all"

    def get_queryset(self):
        user = self.request.user
        queryset = Task.objects.select_related("project", "assignee", "created_by")
        queryset = queryset.visible_to(user) if self.show_all() else queryset.involving(user)
        status = self.request.GET.get("status")
        if status in Task.Status.values:
            queryset = queryset.filter(status=status)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        status = self.request.GET.get("status")
        context["current_status"] = status if status in Task.Status.values else ""
        context["show_all"] = self.show_all()
        return context


class TaskDetailView(LoginRequiredMixin, DetailView):
    template_name = "tasks/task_detail.html"
    context_object_name = "task"

    def get_queryset(self):
        # Защита от IDOR: чужая задача не попадает в queryset, поэтому ответ — 404.
        return Task.objects.visible_to(self.request.user).select_related(
            "project", "assignee", "created_by"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context["can_edit"] = is_manager(user) or self.object.created_by_id == user.id
        return context


class TaskCreateView(LoginRequiredMixin, TaskFormMixin, CreateView):
    def get_initial(self):
        initial = super().get_initial()
        project_id = self.request.GET.get("project", "")
        if project_id.isdigit():
            if Project.objects.visible_to(self.request.user).filter(pk=project_id).exists():
                initial["project"] = project_id
        return initial

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, "Задача создана.")
        return super().form_valid(form)


class TaskUpdateView(LoginRequiredMixin, TaskFormMixin, UpdateView):
    context_object_name = "task"

    def get_queryset(self):
        return Task.objects.editable_by(self.request.user)

    def form_valid(self, form):
        messages.success(self.request, "Задача обновлена.")
        return super().form_valid(form)


class TaskDeleteView(LoginRequiredMixin, DeleteView):
    template_name = "tasks/task_confirm_delete.html"
    context_object_name = "task"
    success_url = reverse_lazy("tasks:list")

    def get_queryset(self):
        return Task.objects.editable_by(self.request.user)

    def form_valid(self, form):
        messages.success(self.request, "Задача удалена.")
        return super().form_valid(form)


class TaskStatusUpdateView(LoginRequiredMixin, View):
    """Смена статуса задачи (только POST)."""

    http_method_names = ["post"]

    def post(self, request, pk):
        task = get_object_or_404(Task.objects.visible_to(request.user), pk=pk)
        new_status = request.POST.get("status")
        if new_status in Task.Status.values:
            task.status = new_status
            task.save(update_fields=["status"])
            messages.success(request, f"Статус задачи изменён: {task.get_status_display()}.")
        else:
            messages.error(request, "Недопустимый статус.")

        next_url = request.POST.get("next", "")
        if next_url and url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return redirect(next_url)
        return redirect(task)
