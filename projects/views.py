from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Count, Q
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from projects.forms import ProjectForm
from projects.models import Project
from tasks.models import Task


class ProjectListView(LoginRequiredMixin, ListView):
    template_name = "projects/project_list.html"
    context_object_name = "projects"

    def get_queryset(self):
        return (
            Project.objects.visible_to(self.request.user)
            .select_related("owner")
            .annotate(
                tasks_total=Count("tasks"),
                tasks_done=Count("tasks", filter=Q(tasks__status=Task.Status.DONE)),
            )
        )


class ProjectDetailView(LoginRequiredMixin, DetailView):
    template_name = "projects/project_detail.html"
    context_object_name = "project"

    def get_queryset(self):
        return (
            Project.objects.visible_to(self.request.user)
            .select_related("owner")
            .prefetch_related("members")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Задачи проекта тоже фильтруются по пользователю: чужие задачи не показываются.
        tasks = list(
            Task.objects.visible_to(self.request.user)
            .filter(project=self.object)
            .select_related("assignee")
        )
        context["tasks"] = tasks
        context["columns"] = [
            {
                "value": value,
                "label": label,
                "tasks": [task for task in tasks if task.status == value],
            }
            for value, label in Task.Status.choices
        ]
        return context


class ProjectCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    permission_required = "projects.add_project"
    form_class = ProjectForm
    model = Project
    template_name = "projects/project_form.html"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, "Проект создан.")
        return super().form_valid(form)


class ProjectUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    permission_required = "projects.change_project"
    form_class = ProjectForm
    template_name = "projects/project_form.html"

    def get_queryset(self):
        return Project.objects.visible_to(self.request.user)

    def form_valid(self, form):
        messages.success(self.request, "Проект обновлён.")
        return super().form_valid(form)


class ProjectDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    permission_required = "projects.delete_project"
    template_name = "projects/project_confirm_delete.html"
    context_object_name = "project"
    success_url = reverse_lazy("projects:list")

    def get_queryset(self):
        return Project.objects.visible_to(self.request.user)

    def form_valid(self, form):
        messages.success(self.request, "Проект удалён.")
        return super().form_valid(form)
