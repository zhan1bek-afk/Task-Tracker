from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from common.testing import make_manager, make_user
from projects.models import Project
from tasks.models import Task


class ApiTestBase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = make_user("alice")
        cls.bob = make_user("bob")
        cls.manager = make_manager("boss")
        cls.project = Project.objects.create(name="Alpha", owner=cls.manager)
        cls.project.members.add(cls.alice, cls.bob)
        cls.hidden_project = Project.objects.create(name="Secret", owner=cls.manager)
        cls.alice_task = Task.objects.create(
            project=cls.project, title="Алиса", assignee=cls.alice, created_by=cls.manager
        )
        cls.bob_task = Task.objects.create(
            project=cls.project, title="Боб", assignee=cls.bob, created_by=cls.manager
        )


class ApiAuthenticationTests(ApiTestBase):
    def test_anonymous_cannot_list_tasks_or_projects(self):
        for name in ("api:task-list", "api:project-list"):
            response = self.client.get(reverse(name))
            self.assertIn(
                response.status_code,
                (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
            )

    def test_anonymous_cannot_create_task(self):
        response = self.client.post(reverse("api:task-list"), {"title": "x"})
        self.assertIn(
            response.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)
        )

    def test_api_root_is_available_to_authenticated_user(self):
        self.client.force_authenticate(self.alice)
        self.assertEqual(self.client.get(reverse("api:api-root")).status_code, 200)

    def test_browsable_api_renders_html(self):
        self.client.force_authenticate(self.manager)
        response = self.client.get(reverse("api:project-list"), HTTP_ACCEPT="text/html")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response["Content-Type"])

    def test_json_is_default_for_api_clients(self):
        self.client.force_authenticate(self.alice)
        response = self.client.get(reverse("api:task-list"), HTTP_ACCEPT="application/json")
        self.assertIn("application/json", response["Content-Type"])


class ApiTaskTests(ApiTestBase):
    def test_user_sees_only_own_tasks(self):
        self.client.force_authenticate(self.alice)
        response = self.client.get(reverse("api:task-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([task["id"] for task in response.data], [self.alice_task.pk])

    def test_manager_sees_all_tasks(self):
        self.client.force_authenticate(self.manager)
        response = self.client.get(reverse("api:task-list"))
        self.assertEqual(
            {task["id"] for task in response.data}, {self.alice_task.pk, self.bob_task.pk}
        )

    def test_idor_foreign_task_returns_404(self):
        self.client.force_authenticate(self.alice)
        own = self.client.get(reverse("api:task-detail", args=[self.alice_task.pk]))
        foreign = self.client.get(reverse("api:task-detail", args=[self.bob_task.pk]))
        self.assertEqual(own.status_code, status.HTTP_200_OK)
        self.assertEqual(foreign.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_task(self):
        self.client.force_authenticate(self.alice)
        response = self.client.post(
            reverse("api:task-list"),
            {
                "project": self.project.pk,
                "title": "Через API",
                "status": "todo",
                "due_date": "2030-05-01",
                "assignee": self.alice.pk,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        task = Task.objects.get(pk=response.data["id"])
        self.assertEqual(task.created_by, self.alice)
        self.assertEqual(task.assignee, self.alice)

    def test_cannot_create_task_in_foreign_project(self):
        self.client.force_authenticate(self.alice)
        response = self.client.post(
            reverse("api:task-list"),
            {"project": self.hidden_project.pk, "title": "Взлом"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("project", response.data)
        self.assertFalse(Task.objects.filter(title="Взлом").exists())

    def test_cannot_assign_to_non_participant(self):
        outsider = make_user("outsider")
        self.client.force_authenticate(self.manager)
        response = self.client.post(
            reverse("api:task-list"),
            {"project": self.project.pk, "title": "x", "assignee": outsider.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_author_can_update_and_delete_own_task(self):
        task = Task.objects.create(project=self.project, title="Моя", created_by=self.alice)
        self.client.force_authenticate(self.alice)
        url = reverse("api:task-detail", args=[task.pk])
        patch = self.client.patch(url, {"title": "Новая"}, format="json")
        self.assertEqual(patch.status_code, status.HTTP_200_OK)
        task.refresh_from_db()
        self.assertEqual(task.title, "Новая")
        delete = self.client.delete(url)
        self.assertEqual(delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Task.objects.filter(pk=task.pk).exists())

    def test_assignee_who_is_not_author_cannot_edit_or_delete(self):
        self.client.force_authenticate(self.alice)
        url = reverse("api:task-detail", args=[self.alice_task.pk])
        self.assertEqual(
            self.client.patch(url, {"title": "x"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Task.objects.filter(pk=self.alice_task.pk).exists())

    def test_user_cannot_modify_foreign_task(self):
        self.client.force_authenticate(self.alice)
        url = reverse("api:task-detail", args=[self.bob_task.pk])
        self.assertEqual(
            self.client.patch(url, {"title": "x"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)

    def test_assignee_can_change_status(self):
        self.client.force_authenticate(self.alice)
        response = self.client.post(
            reverse("api:task-status", args=[self.alice_task.pk]),
            {"status": "in_progress"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.alice_task.refresh_from_db()
        self.assertEqual(self.alice_task.status, Task.Status.IN_PROGRESS)

    def test_invalid_status_is_rejected(self):
        self.client.force_authenticate(self.alice)
        response = self.client.post(
            reverse("api:task-status", args=[self.alice_task.pk]),
            {"status": "bogus"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_change_status_of_foreign_task(self):
        self.client.force_authenticate(self.alice)
        response = self.client.post(
            reverse("api:task-status", args=[self.bob_task.pk]), {"status": "done"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.bob_task.refresh_from_db()
        self.assertEqual(self.bob_task.status, Task.Status.TODO)

    def test_manager_can_edit_any_task(self):
        self.client.force_authenticate(self.manager)
        response = self.client.patch(
            reverse("api:task-detail", args=[self.bob_task.pk]),
            {"title": "Менеджер"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class ApiProjectTests(ApiTestBase):
    def test_user_sees_only_own_projects(self):
        self.client.force_authenticate(self.alice)
        response = self.client.get(reverse("api:project-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([project["name"] for project in response.data], ["Alpha"])

    def test_manager_sees_all_projects(self):
        self.client.force_authenticate(self.manager)
        response = self.client.get(reverse("api:project-list"))
        self.assertEqual({project["name"] for project in response.data}, {"Alpha", "Secret"})

    def test_foreign_project_returns_404(self):
        self.client.force_authenticate(self.alice)
        response = self.client.get(reverse("api:project-detail", args=[self.hidden_project.pk]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_regular_user_cannot_create_project(self):
        self.client.force_authenticate(self.alice)
        response = self.client.post(reverse("api:project-list"), {"name": "Hack"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Project.objects.filter(name="Hack").exists())

    def test_manager_can_create_update_and_delete_project(self):
        self.client.force_authenticate(self.manager)
        created = self.client.post(
            reverse("api:project-list"),
            {"name": "Новый", "description": "d", "members": [self.alice.pk]},
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)
        self.assertEqual(created.data["owner"], self.manager.pk)
        url = reverse("api:project-detail", args=[created.data["id"]])
        updated = self.client.patch(url, {"name": "Переименован"}, format="json")
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(updated.data["name"], "Переименован")
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_204_NO_CONTENT)

    def test_regular_user_cannot_update_or_delete_project(self):
        self.client.force_authenticate(self.alice)
        url = reverse("api:project-detail", args=[self.project.pk])
        self.assertEqual(
            self.client.patch(url, {"name": "x"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_403_FORBIDDEN)
