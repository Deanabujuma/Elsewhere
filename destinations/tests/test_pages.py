"""Home, detail page, image partial and attribution (D5, D11, D12, D18)."""

from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import make_user

from .factories import make_destination


class HomeTests(TestCase):
    def test_home_keeps_hero_text_search_and_links(self):
        make_destination(name="Navagio Beach", category="beach")
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Find your elsewhere")
        self.assertContains(response, "Navagio Beach")
        self.assertContains(response, f'action="{reverse("destinations:explore")}"')
        self.assertContains(response, "?category=beach")
        self.assertContains(response, "Explore all")
        self.assertNotContains(response, "el-masonry")


class CollectionTests(TestCase):
    """Horizontal home collections with independent arrows (D19)."""

    def setUp(self):
        self.beach = make_destination(name="Warm Beach", category="beach", climate="warm")
        self.peak = make_destination(name="Cold Peak", category="mountain", climate="cold")
        self.cave = make_destination(name="Odd Cave", category="cave", climate="mild")
        self.hidden = make_destination(
            name="Draft Lake", category="lake", climate="warm", is_published=False, description=""
        )

    def rows(self):
        return {
            c["key"]: [d.name for d in c["destinations"]]
            for c in self.client.get(reverse("home")).context["collections"]
        }

    def test_membership(self):
        rows = self.rows()
        self.assertEqual(rows["warm"], ["Warm Beach"])
        self.assertEqual(rows["cold"], ["Cold Peak"])
        self.assertEqual(rows["water"], ["Warm Beach"])
        self.assertEqual(rows["views"], ["Cold Peak"])
        self.assertEqual(rows["extraordinary"], ["Odd Cave"])

    def test_titles_in_order(self):
        html = self.client.get(reverse("home")).content.decode()
        titles = [
            "Somewhere Warm",
            "Somewhere Cold",
            "By the Water",
            "Views Worth the Trip",
            "Somewhere Extraordinary",
        ]
        positions = [html.index(t) for t in titles]
        self.assertEqual(positions, sorted(positions))

    def test_unpublished_never_listed(self):
        self.assertNotIn("Draft Lake", self.client.get(reverse("home")).content.decode())

    def test_empty_collection_hidden(self):
        self.cave.delete()
        self.assertNotIn("extraordinary", self.rows())
        self.assertNotContains(self.client.get(reverse("home")), "Somewhere Extraordinary")

    def test_each_row_has_its_own_arrows(self):
        html = self.client.get(reverse("home")).content.decode()
        for key in ["warm", "cold", "water", "views", "extraordinary"]:
            self.assertIn(f'id="row-{key}"', html)
            self.assertEqual(html.count(f'aria-controls="row-{key}"'), 2, key)
        self.assertIn('aria-label="Scroll Somewhere Warm left"', html)
        self.assertIn('aria-label="Scroll Somewhere Warm right"', html)

    def test_row_cap(self):
        for _ in range(15):
            make_destination(category="beach", climate="warm")
        self.assertEqual(len(self.rows()["warm"]), 12)


class HeroTests(TestCase):
    """Rotating, attributed destination photos behind the hero (D19)."""

    def test_slides_use_published_destination_photos_with_credits(self):
        from destinations.views import HERO_SLUGS

        a = make_destination(name="Navagio Beach", slug=HERO_SLUGS[0], image_credit="Photo: A")
        b = make_destination(name="Matterhorn", slug=HERO_SLUGS[1], image_credit="Photo: B")
        make_destination(name="Hidden", slug=HERO_SLUGS[2], is_published=False, description="")
        html = self.client.get(reverse("home")).content.decode()
        self.assertEqual(html.count('class="el-hero-slide'), 2)
        self.assertIn(a.image_url, html)
        self.assertIn(b.image_url, html)
        self.assertIn("Photo: A", html)
        self.assertIn('data-credit="Photo: B"', html)
        self.assertIn("el-hero-slide is-active", html)  # first slide visible without JS

    def test_pause_control_and_no_slides_fallback(self):
        html = self.client.get(reverse("home")).content.decode()
        self.assertNotIn("el-hero-slide", html)
        self.assertNotIn("el-hero-toggle", html)
        from destinations.views import HERO_SLUGS

        make_destination(slug=HERO_SLUGS[0])
        html = self.client.get(reverse("home")).content.decode()
        self.assertIn('class="el-hero-toggle', html)
        self.assertIn('aria-pressed="false"', html)
        self.assertIn("Pause background slideshow", html)
        self.assertIn("js/elsewhere.js", html)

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
