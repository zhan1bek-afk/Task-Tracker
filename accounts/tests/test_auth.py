from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from common.roles import MANAGERS_GROUP
from common.testing import PASSWORD, make_manager, make_user
from projects.models import Project
from tasks.models import Task

User = get_user_model()


class RegistrationTests(TestCase):
    def registration_data(self, **overrides):
        data = {
            "username": "newuser",
            "first_name": "Иван",
            "last_name": "Иванов",
            "email": "new@example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }
        data.update(overrides)
        return data

    def test_register_page_is_available(self):
        self.assertEqual(self.client.get(reverse("accounts:register")).status_code, 200)

    def test_successful_registration_logs_user_in(self):
        response = self.client.post(reverse("accounts:register"), self.registration_data())
        self.assertRedirects(response, reverse("accounts:profile"))
        user = User.objects.get(username="newuser")
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))

    def test_new_user_is_not_a_manager(self):
        self.client.post(reverse("accounts:register"), self.registration_data())
        user = User.objects.get(username="newuser")
        self.assertFalse(user.groups.filter(name=MANAGERS_GROUP).exists())
        self.assertFalse(user.is_staff)

    def test_password_mismatch_is_rejected(self):
        response = self.client.post(
            reverse("accounts:register"), self.registration_data(password2="another-Pass-1")
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_duplicate_email_is_rejected(self):
        make_user("existing", email="new@example.com")
        response = self.client.post(reverse("accounts:register"), self.registration_data())
        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["form"].errors)
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_authenticated_user_is_redirected_from_register(self):
        self.client.force_login(make_user("alice"))
        response = self.client.get(reverse("accounts:register"))
        self.assertRedirects(response, reverse("accounts:profile"))


class LoginLogoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = make_user("alice")

    def test_login_page_is_available(self):
        self.assertEqual(self.client.get(reverse("accounts:login")).status_code, 200)

    def test_login_with_valid_credentials(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": PASSWORD}
        )
        self.assertRedirects(response, reverse("accounts:profile"))
        self.assertEqual(self.client.session["_auth_user_id"], str(self.user.pk))

    def test_login_with_wrong_password(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": "wrong-password"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_requires_post_and_logs_out(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("accounts:login"))
        self.assertNotIn("_auth_user_id", self.client.session)


class ProfileTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = make_user("alice", email="alice@example.com")
        cls.manager = make_manager("boss")
        cls.project = Project.objects.create(name="Alpha", owner=cls.manager)
        cls.project.members.add(cls.alice)
        Task.objects.create(
            project=cls.project, title="a", assignee=cls.alice, status=Task.Status.TODO
        )
        Task.objects.create(
            project=cls.project, title="b", assignee=cls.alice, status=Task.Status.DONE
        )

    def test_profile_requires_login(self):
        url = reverse("accounts:profile")
        response = self.client.get(url)
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={url}", fetch_redirect_response=False
        )

    def test_profile_shows_personal_statistics(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("accounts:profile"))
        counts = {stat["value"]: stat["count"] for stat in response.context["stats"]}
        self.assertEqual(counts, {"todo": 1, "in_progress": 0, "done": 1})
        self.assertEqual(response.context["projects_count"], 1)
        self.assertEqual(response.context["role"], "Пользователь")

    def test_manager_role_is_shown(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.context["role"], "Менеджер")

    def test_user_can_edit_own_profile(self):
        self.client.force_login(self.alice)
        response = self.client.post(
            reverse("accounts:profile_edit"),
            {"first_name": "Алиса", "last_name": "Смит", "email": "alice@example.com"},
        )
        self.assertRedirects(response, reverse("accounts:profile"))
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.first_name, "Алиса")

    def test_root_redirects_to_profile(self):
        self.client.force_login(self.alice)
        response = self.client.get("/")
        self.assertRedirects(response, reverse("accounts:profile"))
