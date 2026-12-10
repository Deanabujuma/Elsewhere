"""Home, detail page, image partial and attribution (D5, D11, D12, D18)."""

from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import make_user

from .factories import make_destination


class HomeTests(TestCase):
    def test_home_shows_hero_chips_and_real_feed(self):
        make_destination(name="Navagio Beach")
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Find your elsewhere")
        self.assertContains(response, "Navagio Beach")
        self.assertContains(response, f'action="{reverse("destinations:explore")}"')
        self.assertContains(response, "?category=beach")
        self.assertContains(response, "Explore all")

    def test_nav_says_explore(self):
        html = self.client.get(reverse("home")).content.decode()
        self.assertIn(f'href="{reverse("destinations:explore")}">Explore</a>', html)


class DetailTests(TestCase):
    def test_published_detail(self):
        d = make_destination(name="Antelope Canyon", external_url="https://en.wikipedia.org/wiki/X")
        response = self.client.get(reverse("destinations:detail", args=[d.slug]))
        self.assertContains(response, "Antelope Canyon")
        self.assertContains(response, d.description)
        self.assertContains(response, d.image_credit)
        self.assertContains(response, "https://en.wikipedia.org/wiki/X")

    def test_no_empty_credit_caption(self):
        d = make_destination(image_credit="")
        response = self.client.get(reverse("destinations:detail", args=[d.slug]))
        self.assertNotContains(response, 'class="el-credit"')

    def test_unpublished_404_for_anonymous_and_regular_users(self):
        d = make_destination(is_published=False, description="")
        url = reverse("destinations:detail", args=[d.slug])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(make_user())
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_staff_can_preview_unpublished(self):
        d = make_destination(is_published=False, description="")
        self.client.force_login(make_user("boss", staff=True))
        response = self.client.get(reverse("destinations:detail", args=[d.slug]))
        self.assertContains(response, "Draft: not visible to the public")

    def test_imported_place_shows_osm_attribution(self):
        d = make_destination(source="opentripmap", otm_xid="N1")
        response = self.client.get(reverse("destinations:detail", args=[d.slug]))
        self.assertContains(response, "Place data from OpenTripMap")


class ImagePartialTests(TestCase):
    def test_blank_image_uses_placeholder_without_external_src(self):
        d = make_destination(image_url="")
        html = self.client.get(reverse("destinations:detail", args=[d.slug])).content.decode()
        self.assertIn('src="/static/img/placeholder.svg"', html)
        self.assertNotIn("upload.wikimedia.org", html)

    def test_image_has_onerror_fallback_and_alt(self):
        d = make_destination(name="Zion")
        html = self.client.get(reverse("destinations:detail", args=[d.slug])).content.decode()
        self.assertIn(f'src="{d.image_url}"', html)
        self.assertIn("this.onerror=null;this.src='/static/img/placeholder.svg'", html)
        self.assertIn('alt="Zion"', html)

    def test_placeholder_file_exists(self):
        self.assertIsNotNone(finders.find("img/placeholder.svg"))
