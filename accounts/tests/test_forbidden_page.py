"""The 403 page keeps the site layout so users can see who they are and log out (browser check 3.2 fix)."""

from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import make_user

IMPORT = reverse("importer:search")


class ForbiddenPageTests(TestCase):
    def test_non_staff_still_gets_403_with_layout_and_logout(self):
        self.client.force_login(make_user("demo"))
        response = self.client.get(IMPORT)
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "403.html")
        self.assertContains(response, "Log out (demo)", status_code=403)
        self.assertContains(response, f'action="{reverse("accounts:logout")}"', status_code=403)
        self.assertContains(response, "signed in as", status_code=403)
        self.assertContains(response, "staff", status_code=403)

    def test_anonymous_still_redirected_to_login(self):
        response = self.client.get(IMPORT)
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={IMPORT}", fetch_redirect_response=False
        )

    def test_staff_still_allowed(self):
        self.client.force_login(make_user("boss", staff=True))
        self.assertEqual(self.client.get(IMPORT).status_code, 200)
