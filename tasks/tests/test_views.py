from django.test import TestCase
from django.urls import reverse

from common.testing import make_manager, make_user
from projects.models import Project
from tasks.models import Task


class TaskViewTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = make_user("alice")
        cls.bob = make_user("bob")
        cls.manager = make_manager("boss")
        cls.project = Project.objects.create(name="Alpha", owner=cls.manager)
        cls.project.members.add(cls.alice, cls.bob)
        cls.other_project = Project.objects.create(name="Other", owner=cls.manager)
        cls.alice_task = Task.objects.create(
            project=cls.project, title="Задача Алисы", assignee=cls.alice, created_by=cls.manager
        )
        cls.bob_task = Task.objects.create(
            project=cls.project, title="Задача Боба", assignee=cls.bob, created_by=cls.manager
        )

    def form_data(self, **overrides):
        data = {
            "project": self.project.pk,
            "title": "Новая задача",
            "description": "Описание",
            "status": Task.Status.TODO,
            "due_date": "2030-01-31",
            "assignee": self.alice.pk,
        }
        data.update(overrides)
        return data


class TaskAccessControlTests(TaskViewTestCase):
    def test_anonymous_is_redirected_to_login(self):
        url = reverse("tasks:list")
        response = self.client.get(url)
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={url}", fetch_redirect_response=False
        )

    def test_idor_user_cannot_open_foreign_task_by_id(self):
        """Алиса меняет ID в URL и пытается открыть задачу Боба — получает 404."""
        self.client.force_login(self.alice)
        own = self.client.get(reverse("tasks:detail", args=[self.alice_task.pk]))
        foreign = self.client.get(reverse("tasks:detail", args=[self.bob_task.pk]))
        self.assertEqual(own.status_code, 200)
        self.assertEqual(foreign.status_code, 404)

    def test_idor_user_cannot_edit_foreign_task(self):
        self.client.force_login(self.alice)
        url = reverse("tasks:update", args=[self.bob_task.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        response = self.client.post(url, self.form_data(title="Взлом", assignee=self.bob.pk))
        self.assertEqual(response.status_code, 404)
        self.bob_task.refresh_from_db()
        self.assertEqual(self.bob_task.title, "Задача Боба")

    def test_idor_user_cannot_delete_foreign_task(self):
        self.client.force_login(self.alice)
        response = self.client.post(reverse("tasks:delete", args=[self.bob_task.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Task.objects.filter(pk=self.bob_task.pk).exists())

    def test_idor_user_cannot_change_status_of_foreign_task(self):
        self.client.force_login(self.alice)
        response = self.client.post(
            reverse("tasks:status", args=[self.bob_task.pk]), {"status": Task.Status.DONE}
        )
        self.assertEqual(response.status_code, 404)
        self.bob_task.refresh_from_db()
        self.assertEqual(self.bob_task.status, Task.Status.TODO)

    def test_list_shows_only_own_tasks(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("tasks:list"))
        self.assertEqual(list(response.context["tasks"]), [self.alice_task])

    def test_regular_user_cannot_use_scope_all(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("tasks:list"), {"scope": "all"})
        self.assertEqual(list(response.context["tasks"]), [self.alice_task])

    def test_manager_can_see_all_tasks_with_scope_all(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("tasks:list"), {"scope": "all"})
        self.assertEqual(set(response.context["tasks"]), {self.alice_task, self.bob_task})

    def test_manager_can_open_any_task(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("tasks:detail", args=[self.bob_task.pk]))
        self.assertEqual(response.status_code, 200)

    def test_status_filter(self):
        self.alice_task.status = Task.Status.DONE
        self.alice_task.save()
        self.client.force_login(self.alice)
        done = self.client.get(reverse("tasks:list"), {"status": "done"})
        todo = self.client.get(reverse("tasks:list"), {"status": "todo"})
        self.assertEqual(list(done.context["tasks"]), [self.alice_task])
        self.assertEqual(list(todo.context["tasks"]), [])


class TaskCrudTests(TaskViewTestCase):
    def test_create_task(self):
        self.client.force_login(self.alice)
        response = self.client.post(reverse("tasks:create"), self.form_data())
        task = Task.objects.get(title="Новая задача")
        self.assertRedirects(response, task.get_absolute_url())
        self.assertEqual(task.created_by, self.alice)
        self.assertEqual(task.assignee, self.alice)
        self.assertEqual(str(task.due_date), "2030-01-31")

    def test_create_task_in_foreign_project_is_rejected(self):
        self.client.force_login(self.alice)
        response = self.client.post(
            reverse("tasks:create"), self.form_data(project=self.other_project.pk)
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("project", response.context["form"].errors)
        self.assertFalse(Task.objects.filter(title="Новая задача").exists())

    def test_assignee_must_be_project_participant(self):
        outsider = make_user("outsider")
        self.client.force_login(self.manager)
        response = self.client.post(reverse("tasks:create"), self.form_data(assignee=outsider.pk))
        self.assertEqual(response.status_code, 200)
        self.assertIn("assignee", response.context["form"].errors)

    def test_create_form_preselects_project(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("tasks:create"), {"project": self.project.pk})
        self.assertEqual(response.context["form"].initial["project"], str(self.project.pk))

    def test_creator_can_update_task(self):
        task = Task.objects.create(project=self.project, title="Моя", created_by=self.alice)
        self.client.force_login(self.alice)
        response = self.client.post(
            reverse("tasks:update", args=[task.pk]),
            self.form_data(title="Обновлено", status=Task.Status.IN_PROGRESS),
        )
        self.assertRedirects(response, task.get_absolute_url())
        task.refresh_from_db()
        self.assertEqual(task.title, "Обновлено")
        self.assertEqual(task.status, Task.Status.IN_PROGRESS)

    def test_assignee_who_is_not_author_cannot_edit_but_can_view(self):
        self.client.force_login(self.alice)
        self.assertEqual(
            self.client.get(reverse("tasks:detail", args=[self.alice_task.pk])).status_code, 200
        )
        self.assertEqual(
            self.client.get(reverse("tasks:update", args=[self.alice_task.pk])).status_code, 404
        )

    def test_creator_can_delete_task(self):
        task = Task.objects.create(project=self.project, title="Удалить", created_by=self.alice)
        self.client.force_login(self.alice)
        response = self.client.post(reverse("tasks:delete", args=[task.pk]))
        self.assertRedirects(response, reverse("tasks:list"))
        self.assertFalse(Task.objects.filter(pk=task.pk).exists())

    def test_manager_can_update_and_delete_any_task(self):
        self.client.force_login(self.manager)
        update = self.client.post(
            reverse("tasks:update", args=[self.bob_task.pk]),
            self.form_data(title="Правка менеджера", assignee=self.bob.pk),
        )
        self.assertEqual(update.status_code, 302)
        self.bob_task.refresh_from_db()
        self.assertEqual(self.bob_task.title, "Правка менеджера")
        delete = self.client.post(reverse("tasks:delete", args=[self.bob_task.pk]))
        self.assertEqual(delete.status_code, 302)
        self.assertFalse(Task.objects.filter(pk=self.bob_task.pk).exists())


class TaskStatusChangeTests(TaskViewTestCase):
    def test_assignee_can_change_status(self):
        self.client.force_login(self.alice)
        response = self.client.post(
            reverse("tasks:status", args=[self.alice_task.pk]),
            {"status": Task.Status.IN_PROGRESS},
        )
        self.assertRedirects(response, self.alice_task.get_absolute_url())
        self.alice_task.refresh_from_db()
        self.assertEqual(self.alice_task.status, Task.Status.IN_PROGRESS)

    def test_invalid_status_is_ignored(self):
        self.client.force_login(self.alice)
        self.client.post(reverse("tasks:status", args=[self.alice_task.pk]), {"status": "bogus"})
        self.alice_task.refresh_from_db()
        self.assertEqual(self.alice_task.status, Task.Status.TODO)

    def test_status_change_requires_post(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("tasks:status", args=[self.alice_task.pk]))
        self.assertEqual(response.status_code, 405)

    def test_redirects_to_safe_next_url(self):
        self.client.force_login(self.alice)
        response = self.client.post(
            reverse("tasks:status", args=[self.alice_task.pk]),
            {"status": Task.Status.DONE, "next": reverse("tasks:list")},
        )
        self.assertRedirects(response, reverse("tasks:list"))

    def test_external_next_url_is_ignored(self):
        self.client.force_login(self.alice)
        response = self.client.post(
            reverse("tasks:status", args=[self.alice_task.pk]),
            {"status": Task.Status.DONE, "next": "https://evil.example.com/"},
        )
        self.assertRedirects(response, self.alice_task.get_absolute_url())
