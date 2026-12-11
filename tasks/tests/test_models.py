from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from common.testing import make_manager, make_user
from projects.models import Project
from tasks.models import Task


class TaskModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = make_user("alice")
        cls.bob = make_user("bob")
        cls.carol = make_user("carol")
        cls.manager = make_manager("boss")
        cls.project = Project.objects.create(name="Alpha", owner=cls.manager)
        cls.task = Task.objects.create(
            project=cls.project, title="Задача", assignee=cls.alice, created_by=cls.manager
        )

    def test_default_status_is_todo(self):
        self.assertEqual(self.task.status, Task.Status.TODO)

    def test_three_statuses_exist(self):
        self.assertEqual(Task.Status.values, ["todo", "in_progress", "done"])
        self.assertEqual(
            [label for _, label in Task.Status.choices], ["To Do", "In Progress", "Done"]
        )

    def test_str_and_url(self):
        self.assertEqual(str(self.task), "Задача")
        self.assertEqual(self.task.get_absolute_url(), reverse("tasks:detail", args=[self.task.pk]))

    def test_created_at_is_set_automatically(self):
        self.assertIsNotNone(self.task.created_at)

    def test_is_overdue(self):
        today = timezone.localdate()
        task = Task(title="t", due_date=today - timedelta(days=1), status=Task.Status.TODO)
        self.assertTrue(task.is_overdue)
        task.status = Task.Status.DONE
        self.assertFalse(task.is_overdue)
        task.status = Task.Status.TODO
        task.due_date = today + timedelta(days=1)
        self.assertFalse(task.is_overdue)
        task.due_date = None
        self.assertFalse(task.is_overdue)

    def test_deleting_project_deletes_tasks(self):
        self.project.delete()
        self.assertFalse(Task.objects.filter(pk=self.task.pk).exists())

    def test_deleting_assignee_keeps_task(self):
        self.alice.delete()
        self.task.refresh_from_db()
        self.assertIsNone(self.task.assignee)

    def test_visible_to_returns_only_own_tasks(self):
        self.assertIn(self.task, Task.objects.visible_to(self.alice))
        self.assertNotIn(self.task, Task.objects.visible_to(self.bob))

    def test_creator_sees_task_assigned_to_someone_else(self):
        task = Task.objects.create(project=self.project, title="x", created_by=self.bob)
        self.assertIn(task, Task.objects.visible_to(self.bob))
        self.assertNotIn(task, Task.objects.visible_to(self.carol))

    def test_manager_sees_all_tasks(self):
        self.assertIn(self.task, Task.objects.visible_to(self.manager))

    def test_editable_by(self):
        self.assertNotIn(self.task, Task.objects.editable_by(self.alice))
        self.assertIn(self.task, Task.objects.editable_by(self.manager))
