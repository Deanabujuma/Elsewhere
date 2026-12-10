"""Settings helpers and .env.example (D15)."""

import os
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config.env import env_bool, env_list, require_env

BASE_DIR = Path(settings.BASE_DIR)


class EnvBoolTests(SimpleTestCase):
    def test_unset_uses_default_false(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(env_bool("DJANGO_DEBUG"))

    def test_truthy_values(self):
        for value in ["True", "true", "1", "TRUE"]:
            with mock.patch.dict(os.environ, {"DJANGO_DEBUG": value}, clear=True):
                self.assertTrue(env_bool("DJANGO_DEBUG"), value)

    def test_anything_else_is_false(self):
        for value in ["False", "0", "", "no", "yes please", "debug"]:
            with mock.patch.dict(os.environ, {"DJANGO_DEBUG": value}, clear=True):
                self.assertFalse(env_bool("DJANGO_DEBUG"), value)


class EnvListTests(SimpleTestCase):
    def test_default_when_unset(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                env_list("DJANGO_ALLOWED_HOSTS", ["localhost", "127.0.0.1"]),
                ["localhost", "127.0.0.1"],
            )

    def test_comma_separated_and_trimmed(self):
        with mock.patch.dict(os.environ, {"DJANGO_ALLOWED_HOSTS": " a.com , b.com,,"}, clear=True):
            self.assertEqual(env_list("DJANGO_ALLOWED_HOSTS", []), ["a.com", "b.com"])


class RequireEnvTests(SimpleTestCase):
    def test_missing_raises_clear_error(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesMessage(ImproperlyConfigured, "DJANGO_SECRET_KEY"):
                require_env("DJANGO_SECRET_KEY")

    def test_blank_raises(self):
        with mock.patch.dict(os.environ, {"DJANGO_SECRET_KEY": "  "}, clear=True):
            with self.assertRaises(ImproperlyConfigured):
                require_env("DJANGO_SECRET_KEY")

    def test_present_returns_value(self):
        with mock.patch.dict(os.environ, {"DJANGO_SECRET_KEY": "abc"}, clear=True):
            self.assertEqual(require_env("DJANGO_SECRET_KEY"), "abc")


class EnvExampleTests(SimpleTestCase):
    def setUp(self):
        self.text = (BASE_DIR / ".env.example").read_text(encoding="utf-8")

    def test_lists_every_variable(self):
        for name in [
            "DJANGO_SECRET_KEY",
            "DJANGO_DEBUG",
            "DJANGO_ALLOWED_HOSTS",
            "OPENTRIPMAP_API_KEY",
        ]:
            self.assertIn(f"{name}=", self.text)

    def test_contains_no_real_secrets(self):
        values = dict(
            line.split("=", 1)
            for line in self.text.splitlines()
            if "=" in line and not line.lstrip().startswith("#")
        )
        self.assertIn("change-me", values["DJANGO_SECRET_KEY"])
        self.assertEqual(values["OPENTRIPMAP_API_KEY"].strip(), "")
        self.assertNotIn("django-insecure-_k3", self.text)


class SettingsTests(SimpleTestCase):
    def test_old_startproject_secret_key_not_used(self):
        self.assertFalse(settings.SECRET_KEY.startswith("django-insecure-_k3"))

    def test_custom_user_model(self):
        self.assertEqual(settings.AUTH_USER_MODEL, "accounts.User")
