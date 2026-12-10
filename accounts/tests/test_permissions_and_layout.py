"""Login-required and staff-only access, navigation by role, base template (D3, D6, D7)."""

from django.test import TestCase
from django.urls import reverse

from .factories import make_user

LOGIN_REQUIRED = ["destinations:saved", "trips:list"]


class AccessTests(TestCase):
    def test_visitors_can_open_home(self):
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)

    def test_login_required_pages_redirect_anonymous(self):
        for name in LOGIN_REQUIRED:
            url = reverse(name)
            response = self.client.get(url)
            self.assertRedirects(response, f"{reverse('accounts:login')}?next={url}")

    def test_login_required_pages_open_for_users(self):
        self.client.force_login(make_user())
        for name in LOGIN_REQUIRED:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_import_page_anonymous_redirects_to_login(self):
        url = reverse("importer:search")
        response = self.client.get(url)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={url}")

    def test_import_page_forbidden_for_regular_users(self):
        self.client.force_login(make_user())
        self.assertEqual(self.client.get(reverse("importer:search")).status_code, 403)

    def test_import_page_open_for_staff(self):
        self.client.force_login(make_user("staffer", staff=True))
        self.assertEqual(self.client.get(reverse("importer:search")).status_code, 200)


class NavigationTests(TestCase):
    def nav(self):
        return self.client.get(reverse("home")).content.decode()

    def test_anonymous_nav(self):
        html = self.nav()
        self.assertIn(reverse("accounts:login"), html)
        self.assertIn(reverse("accounts:signup"), html)
        self.assertNotIn(reverse("accounts:logout"), html)
        self.assertNotIn(reverse("importer:search"), html)

    def test_regular_user_nav(self):
        self.client.force_login(make_user())
        html = self.nav()
        self.assertIn(reverse("accounts:logout"), html)
        self.assertIn(reverse("destinations:saved"), html)
        self.assertIn(reverse("trips:list"), html)
        self.assertNotIn(reverse("importer:search"), html)
        self.assertNotIn(f'href="{reverse("accounts:signup")}"', html)

    def test_staff_nav_shows_import(self):
        self.client.force_login(make_user("staffer", staff=True))
        self.assertIn(reverse("importer:search"), self.nav())


class BaseTemplateTests(TestCase):
    def setUp(self):
        self.html = self.client.get(reverse("home")).content.decode()

    def test_vendored_assets_and_no_cdn(self):
        for asset in [
            "vendor/bootstrap.min.css",
            "vendor/bootstrap.bundle.min.js",
            "vendor/htmx.min.js",
            "css/elsewhere.css",
        ]:
            self.assertIn(f"/static/{asset}", self.html)
        for cdn in ["cdn.jsdelivr", "unpkg.com", "cdnjs", "googleapis"]:
            self.assertNotIn(cdn, self.html)

    def test_skip_link_landmarks_and_attribution(self):
        self.assertIn('href="#main"', self.html)
        self.assertIn('<main id="main"', self.html)
        self.assertIn("OpenStreetMap contributors", self.html)
        self.assertIn("OpenTripMap", self.html)

    def test_htmx_csrf_header_on_body(self):
        self.assertIn("hx-headers", self.html)
        self.assertIn("X-CSRFToken", self.html)
