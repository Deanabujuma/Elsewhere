"""Explore: card grid, chips, search, sort, Load more, non-JS pagination (D5, D18, D19)."""

import responses
from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import make_user
from destinations.models import Destination

from .factories import make_destination, save_for

URL = reverse("destinations:explore")
HTMX = {"HTTP_HX_REQUEST": "true"}


def names(response):
    return [d.name for d in response.context["page_obj"].object_list]


class FeedTests(TestCase):
    def test_opens_directly_into_published_feed_newest_first(self):
        older = make_destination(name="Older")
        newer = make_destination(name="Newer")
        make_destination(name="Draft", is_published=False, description="")
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "destinations/explore.html")
        self.assertEqual(names(response), [newer.name, older.name])
        self.assertNotContains(response, "Draft")

    def test_first_load_shows_twelve(self):
        for _ in range(14):
            make_destination()
        response = self.client.get(URL)
        self.assertEqual(len(names(response)), 12)

    def test_card_content(self):
        d = make_destination(name="Skógafoss", country="Iceland")
        html = self.client.get(URL).content.decode()
        self.assertIn("Skógafoss", html)
        self.assertIn("Iceland", html)
        self.assertIn(reverse("destinations:detail", args=[d.slug]), html)
        self.assertIn("stretched-link", html)
        self.assertIn('class="el-grid"', html)  # landscape grid, not masonry (D19)
        self.assertNotIn("el-masonry", html)
        self.assertIn("img/placeholder.svg", html)  # onerror fallback (D12)

    def test_empty_state(self):
        response = self.client.get(URL, {"q": "zzzz"})
        self.assertContains(response, "No destinations match")

    @responses.activate
    def test_no_outbound_http(self):
        make_destination()
        self.client.get(URL)
        self.client.get(URL, {"q": "place", "category": "waterfall"})
        self.assertEqual(len(responses.calls), 0)


class FilterSearchSortTests(TestCase):
    def setUp(self):
        self.falls = make_destination(name="Alpha Falls", category="waterfall", country="Iceland")
        self.beach = make_destination(
            name="Zulu Beach", category="beach", country="Greece", region="Zakynthos"
        )
        self.lake = make_destination(
            name="Moraine Lake",
            category="lake",
            country="Canada",
            description="Glacier-fed turquoise water.",
        )

    def test_category_chip_filters(self):
        self.assertEqual(names(self.client.get(URL, {"category": "beach"})), ["Zulu Beach"])

    def test_active_chip_marked_current(self):
        html = self.client.get(URL, {"category": "beach"}).content.decode()
        self.assertRegex(html, r'href="\?category=beach"[^>]*aria-current="page"')

    def test_invalid_category_ignored(self):
        self.assertEqual(len(names(self.client.get(URL, {"category": "nope"}))), 3)

    def test_search_fields_case_insensitive(self):
        for q, expected in [
            ("ALPHA", ["Alpha Falls"]),
            ("zakynthos", ["Zulu Beach"]),
            ("canada", ["Moraine Lake"]),
            ("turquoise", ["Moraine Lake"]),
        ]:
            self.assertEqual(names(self.client.get(URL, {"q": q})), expected, q)

    def test_search_and_category_combine(self):
        self.assertEqual(
            names(self.client.get(URL, {"q": "a", "category": "lake"})), ["Moraine Lake"]
        )

    def test_sorting(self):
        self.assertEqual(
            names(self.client.get(URL, {"sort": "name"})),
            ["Alpha Falls", "Moraine Lake", "Zulu Beach"],
        )
        self.assertEqual(
            names(self.client.get(URL, {"sort": "-name"})),
            ["Zulu Beach", "Moraine Lake", "Alpha Falls"],
        )
        self.assertEqual(
            names(self.client.get(URL, {"sort": "newest"})),
            ["Moraine Lake", "Zulu Beach", "Alpha Falls"],
        )

    def test_invalid_sort_falls_back_to_newest(self):
        self.assertEqual(names(self.client.get(URL, {"sort": "bogus"}))[0], "Moraine Lake")

    def test_search_panel_open_only_when_active(self):
        self.assertNotContains(self.client.get(URL), '<details class="el-tools" open')
        self.assertContains(self.client.get(URL, {"q": "x"}), '<details class="el-tools" open')
        self.assertContains(
            self.client.get(URL, {"sort": "name"}), '<details class="el-tools" open'
        )

    def test_htmx_filter_returns_feed_partial(self):
        response = self.client.get(URL, {"category": "beach"}, **HTMX, HTTP_HX_TARGET="feed")
        self.assertTemplateUsed(response, "destinations/partials/feed.html")
        self.assertTemplateNotUsed(response, "destinations/explore.html")
        self.assertNotContains(response, "<html")
        self.assertIn("HX-Request", response["Vary"])


class LoadMoreTests(TestCase):
    def setUp(self):
        for i in range(30):
            make_destination(name=f"Spot {i:02d}", category="beach" if i % 2 else "lake")

    def test_load_more_link_works_without_js(self):
        html = self.client.get(URL, {"category": "beach", "sort": "name"}).content.decode()
        self.assertIn('id="load-more"', html)
        self.assertIn('href="?category=beach&amp;sort=name&amp;page=2"', html)

    def test_htmx_load_more_returns_only_next_block(self):
        response = self.client.get(URL, {"page": 2}, **HTMX, HTTP_HX_TARGET="load-more")
        self.assertTemplateUsed(response, "destinations/partials/feed_block.html")
        self.assertTemplateNotUsed(response, "destinations/partials/chips.html")
        self.assertNotContains(response, "<html")
        self.assertEqual(len(names(response)), 12)
        self.assertContains(response, 'id="load-more"')  # page 3 exists

    def test_last_page_has_end_message_and_no_button(self):
        response = self.client.get(URL, {"page": 3}, **HTMX, HTTP_HX_TARGET="load-more")
        self.assertEqual(len(names(response)), 6)
        self.assertNotContains(response, 'id="load-more"')
        self.assertContains(response, "seen everything")

    def test_full_page_two_has_previous_next_links(self):
        response = self.client.get(URL, {"page": 2})
        self.assertTemplateUsed(response, "destinations/explore.html")
        self.assertContains(response, "Page 2 of 3")
        self.assertContains(response, 'href="?page=1"')
        self.assertContains(response, 'href="?page=3"')

    def test_invalid_pages_do_not_crash(self):
        for page in ["abc", "999", "-1"]:
            self.assertEqual(self.client.get(URL, {"page": page}).status_code, 200, page)


class SaveControlOnCardsTests(TestCase):
    def test_anonymous_sees_login_link_with_next(self):
        make_destination(name="Zion")
        html = self.client.get(URL).content.decode()
        self.assertIn(f"{reverse('accounts:login')}?next=", html)
        self.assertIn("Log in to save Zion", html)

    def test_signed_in_sees_toggle_with_pressed_state(self):
        user = make_user()
        saved, other = make_destination(name="Zion"), make_destination(name="Fuji")
        save_for(user, saved)
        self.client.force_login(user)
        html = self.client.get(URL).content.decode()
        self.assertIn('aria-pressed="true" aria-label="Remove Zion from saved"', html)
        self.assertIn('aria-pressed="false" aria-label="Save Fuji"', html)
        self.assertEqual(Destination.objects.count(), 2)
        self.assertNotEqual(saved, other)
