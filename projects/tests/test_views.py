from django.test import TestCase
from django.urls import reverse

from common.testing import make_manager, make_user
from projects.models import Project
from tasks.models import Task


class ProjectViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = make_user("owner")
        cls.member = make_user("member")
        cls.outsider = make_user("outsider")
        cls.manager = make_manager("boss")
        cls.project = Project.objects.create(name="Alpha", owner=cls.owner)
        cls.project.members.add(cls.member)
        cls.hidden = Project.objects.create(name="Secret", owner=cls.outsider)

    def test_anonymous_is_redirected_to_login(self):
        url = reverse("projects:list")
        response = self.client.get(url)
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={url}", fetch_redirect_response=False
        )

    def test_list_shows_only_available_projects(self):
        self.client.force_login(self.member)
        response = self.client.get(reverse("projects:list"))
        names = {project.name for project in response.context["projects"]}
        self.assertEqual(names, {"Alpha"})

    def test_manager_sees_all_projects(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("projects:list"))
        names = {project.name for project in response.context["projects"]}
        self.assertEqual(names, {"Alpha", "Secret"})

    def test_member_can_open_project(self):
        self.client.force_login(self.member)
        response = self.client.get(reverse("projects:detail", args=[self.project.pk]))
        self.assertEqual(response.status_code, 200)

    def test_foreign_project_returns_404(self):
        self.client.force_login(self.member)
        response = self.client.get(reverse("projects:detail", args=[self.hidden.pk]))
        self.assertEqual(response.status_code, 404)

    def test_project_detail_hides_foreign_tasks(self):
        mine = Task.objects.create(
            project=self.project, title="Моя", assignee=self.member, created_by=self.owner
        )
        Task.objects.create(
            project=self.project, title="Чужая", assignee=self.owner, created_by=self.owner
        )
        self.client.force_login(self.member)
        response = self.client.get(reverse("projects:detail", args=[self.project.pk]))
        self.assertEqual(response.context["tasks"], [mine])

    def test_regular_user_cannot_create_project(self):
        self.client.force_login(self.owner)
        url = reverse("projects:create")
        self.assertEqual(self.client.get(url).status_code, 403)
        response = self.client.post(url, {"name": "Hack", "description": ""})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Project.objects.filter(name="Hack").exists())

    def test_manager_can_create_project(self):
        self.client.force_login(self.manager)
        response = self.client.post(
            reverse("projects:create"),
            {"name": "New", "description": "Описание", "members": [self.member.pk]},
        )
        project = Project.objects.get(name="New")
        self.assertRedirects(response, project.get_absolute_url())
        self.assertEqual(project.owner, self.manager)
        self.assertEqual(list(project.members.all()), [self.member])

    def test_manager_can_update_project(self):
        self.client.force_login(self.manager)
        response = self.client.post(
            reverse("projects:update", args=[self.project.pk]),
            {"name": "Renamed", "description": "x"},
        )
        self.assertRedirects(response, self.project.get_absolute_url())
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "Renamed")

    def test_project_owner_without_manager_role_cannot_update_or_delete(self):
        self.client.force_login(self.owner)
        update = self.client.post(
            reverse("projects:update", args=[self.project.pk]), {"name": "X", "description": ""}
        )
        delete = self.client.post(reverse("projects:delete", args=[self.project.pk]))
        self.assertEqual(update.status_code, 403)
        self.assertEqual(delete.status_code, 403)
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "Alpha")

    def test_manager_can_delete_project(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse("projects:delete", args=[self.project.pk]))
        self.assertRedirects(response, reverse("projects:list"))
        self.assertFalse(Project.objects.filter(pk=self.project.pk).exists())
