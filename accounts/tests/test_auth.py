"""Accounts and authentication business rules (D3)."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .factories import PASSWORD, make_user


class UserModelTests(TestCase):
    def test_get_user_model_is_custom_user(self):
        self.assertIs(get_user_model(), User)
        self.assertEqual(User._meta.label, "accounts.User")


class SignUpTests(TestCase):
    url = reverse("accounts:signup")

    def post(self, **overrides):
        data = {"username": "newbie", "password1": PASSWORD, "password2": PASSWORD}
        data.update(overrides)
        return self.client.post(self.url, data)

    def test_get_renders_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "registration/signup.html")

    def test_valid_signup_creates_user_and_logs_in(self):
        response = self.post()
        self.assertRedirects(response, reverse("home"))
        user = User.objects.get(username="newbie")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_new_users_are_not_staff_or_superuser(self):
        self.post(is_staff="on", is_superuser="on")
        user = User.objects.get(username="newbie")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_duplicate_username_rejected(self):
        make_user("newbie")
        response = self.post()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors.get("username"))
        self.assertEqual(User.objects.filter(username="newbie").count(), 1)

    def test_mismatched_passwords_rejected(self):
        response = self.post(password2="Different-pass-99")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors.get("password2"))
        self.assertFalse(User.objects.filter(username="newbie").exists())

    def test_weak_password_rejected(self):
        response = self.post(password1="123", password2="123")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="newbie").exists())


class LoginLogoutTests(TestCase):
    def setUp(self):
        self.user = make_user()

    def test_login_with_valid_credentials(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": PASSWORD}
        )
        self.assertRedirects(response, reverse("home"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_login_with_invalid_credentials_shows_error(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "alice", "password": "wrong"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].non_field_errors())
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)

    def test_logout_post_ends_session(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)
