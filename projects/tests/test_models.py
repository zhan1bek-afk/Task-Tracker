from django.test import TestCase
from django.urls import reverse

from common.testing import make_manager, make_user
from projects.models import Project
from tasks.models import Task


class ProjectModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = make_user("owner")
        cls.member = make_user("member")
        cls.outsider = make_user("outsider")
        cls.manager = make_manager("boss")
        cls.project = Project.objects.create(name="Alpha", owner=cls.owner)
        cls.project.members.add(cls.member)

    def test_str_returns_name(self):
        self.assertEqual(str(self.project), "Alpha")

    def test_get_absolute_url(self):
        self.assertEqual(
            self.project.get_absolute_url(), reverse("projects:detail", args=[self.project.pk])
        )

    def test_has_participant(self):
        self.assertTrue(self.project.has_participant(self.owner))
        self.assertTrue(self.project.has_participant(self.member))
        self.assertFalse(self.project.has_participant(self.outsider))

    def test_progress_percent_without_tasks_is_zero(self):
        self.assertEqual(self.project.progress_percent, 0)

    def test_progress_percent_counts_done_tasks(self):
        Task.objects.create(project=self.project, title="a", status=Task.Status.DONE)
        Task.objects.create(project=self.project, title="b", status=Task.Status.TODO)
        self.assertEqual(self.project.progress_percent, 50)

    def test_visible_to_regular_users(self):
        self.assertIn(self.project, Project.objects.visible_to(self.owner))
        self.assertIn(self.project, Project.objects.visible_to(self.member))
        self.assertNotIn(self.project, Project.objects.visible_to(self.outsider))

    def test_visible_to_manager_sees_everything(self):
        self.assertIn(self.project, Project.objects.visible_to(self.manager))

    def test_manager_has_expected_permissions(self):
        manager = type(self.manager).objects.get(pk=self.manager.pk)
        self.assertTrue(manager.has_perm("projects.add_project"))
        self.assertTrue(manager.has_perm("projects.delete_project"))
        self.assertFalse(self.outsider.has_perm("projects.add_project"))
