"""Phase 6 (D23): climate filter, rating distribution, quick view, synced Save buttons,
hero search, and the destination page's trip-planning panel."""

from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import make_user
from destinations.models import Destination
from destinations.views import rating_distribution
from trips.tests.factories import make_trip

from .factories import make_destination, make_review, save_for

WARM, COLD, MILD = Destination.Climate.WARM, Destination.Climate.COLD, Destination.Climate.MILD


class ClimateFilterTests(TestCase):
    def setUp(self):
        self.url = reverse("destinations:explore")
        self.beach = make_destination(name="Hot Beach", category="beach", climate=WARM)
        self.glacier = make_destination(name="Ice Lake", category="lake", climate=COLD)
        self.cold_beach = make_destination(name="Cold Beach", category="beach", climate=COLD)

    def test_filters_by_climate(self):
        html = self.client.get(self.url, {"climate": "cold"}).content.decode()
        self.assertIn("Ice Lake", html)
        self.assertIn("Cold Beach", html)
        self.assertNotIn("Hot Beach", html)

    def test_combines_with_category_and_search(self):
        response = self.client.get(self.url, {"climate": "cold", "category": "beach", "q": "beach"})
        self.assertContains(response, "Cold Beach")
        self.assertNotContains(response, "Ice Lake")
        self.assertNotContains(response, "Hot Beach")

    def test_unknown_climate_is_ignored(self):
        response = self.client.get(self.url, {"climate": "tropical"})
        for name in ("Hot Beach", "Ice Lake", "Cold Beach"):
            self.assertContains(response, name)

    def test_climate_kept_in_chip_and_load_more_links(self):
        for n in range(12):
            make_destination(name=f"Fjord {n}", climate=COLD)
        html = self.client.get(self.url, {"climate": "cold"}).content.decode()
        self.assertIn('href="?climate=cold&amp;page=2"', html)
        self.assertIn('href="?climate=cold&amp;category=beach"', html)

    def test_climate_choice_shown_as_selected(self):
        response = self.client.get(self.url, {"climate": "mild"})
        self.assertContains(response, 'value="mild" selected')


class HeroSearchTests(TestCase):
    def test_home_search_has_destination_experience_and_climate(self):
        make_destination(slug="skogafoss", name="Skógafoss")
        html = self.client.get(reverse("home")).content.decode()
        self.assertIn(f'action="{reverse("destinations:explore")}"', html)
        self.assertIn('name="q"', html)
        self.assertIn('<select class="el-glass-select" id="hero-category" name="category"', html)
        self.assertIn('<select class="el-glass-select" id="hero-climate" name="climate"', html)
        self.assertIn('<option value="cold">Cold</option>', html)
        self.assertIn('<option value="beach">Beach</option>', html)


class RatingDistributionTests(TestCase):
    """Every number comes from real Review rows; percentages are rounded per bar (half up)."""

    def setUp(self):
        self.place = make_destination(name="Skógafoss")
        self.users = [make_user(f"traveler{n}") for n in range(8)]

    def rows(self):
        return {row["stars"]: (row["count"], row["percent"]) for row in self.dist()["rows"]}

    def dist(self):
        return rating_distribution(self.place)

    def test_zero_reviews(self):
        dist = self.dist()
        self.assertEqual((dist["count"], dist["average"]), (0, None))
        self.assertEqual([r["stars"] for r in dist["rows"]], [5, 4, 3, 2, 1])
        self.assertTrue(all(r["count"] == 0 and r["percent"] == 0 for r in dist["rows"]))

    def test_one_review(self):
        make_review(self.users[0], self.place, rating=4)
        dist = self.dist()
        self.assertEqual((dist["count"], dist["average"]), (1, 4.0))
        self.assertEqual(self.rows()[4], (1, 100))
        self.assertEqual(self.rows()[5], (0, 0))

    def test_mixed_ratings_round_each_bar_independently(self):
        for user, rating in zip(self.users, [5, 5, 5, 5, 4, 4, 4, 3], strict=True):
            make_review(user, self.place, rating=rating)
        dist = self.dist()
        self.assertEqual(dist["count"], 8)
        self.assertAlmostEqual(dist["average"], 4.375)
        rows = self.rows()
        self.assertEqual(rows[5], (4, 50))
        self.assertEqual(rows[4], (3, 38))  # 37.5 rounds half up
        self.assertEqual(rows[3], (1, 13))  # 12.5 rounds half up; total shows 101, by design
        self.assertEqual(rows[1], (0, 0))

    def test_thirds(self):
        for user, rating in zip(self.users[:3], [5, 5, 2], strict=True):
            make_review(user, self.place, rating=rating)
        self.assertEqual(self.rows()[5], (2, 67))
        self.assertEqual(self.rows()[2], (1, 33))

    def test_changes_after_editing_a_review(self):
        review = make_review(self.users[0], self.place, rating=5)
        make_review(self.users[1], self.place, rating=5)
        review.rating = 1
        review.save()
        self.assertEqual(self.rows()[5], (1, 50))
        self.assertEqual(self.rows()[1], (1, 50))
        self.assertEqual(self.dist()["average"], 3.0)

    def test_changes_after_deleting_a_review(self):
        make_review(self.users[0], self.place, rating=5)
        make_review(self.users[1], self.place, rating=2).delete()
        self.assertEqual(self.rows()[5], (1, 100))
        self.assertEqual(self.rows()[2], (0, 0))

    def test_only_this_destinations_reviews_count(self):
        make_review(self.users[0], make_destination(name="Elsewhere"), rating=1)
        self.assertEqual(self.dist()["count"], 0)


class TravelerExperiencesPageTests(TestCase):
    def setUp(self):
        self.place = make_destination(name="Skógafoss")
        self.url = self.place.get_absolute_url()

    def test_heading_and_distribution_bars_from_real_reviews(self):
        make_review(make_user("alice"), self.place, rating=5)
        make_review(make_user("bob"), self.place, rating=4)
        response = self.client.get(self.url)
        self.assertContains(response, "Traveler Experiences")
        self.assertContains(response, "5 stars: 50% of reviews (1)")
        self.assertContains(response, "4 stars: 50% of reviews (1)")
        self.assertContains(response, "1 star: 0% of reviews (0)")
        self.assertContains(response, 'class="el-avatar"', count=2)

    def test_empty_state_shows_no_numbers(self):
        response = self.client.get(self.url)
        self.assertContains(response, "No experiences shared yet")
        self.assertNotContains(response, "% of reviews")
        self.assertNotContains(response, "el-xp-score")

    def test_write_button_and_modal_for_signed_in_user(self):
        self.client.force_login(make_user())
        response = self.client.get(self.url)
        self.assertContains(response, "Write a review")
        self.assertContains(response, 'id="review-dialog"')
        self.assertContains(response, 'data-count-for="id_body"')

    def test_review_new_link_opens_form_without_javascript(self):
        self.client.force_login(make_user())
        response = self.client.get(self.url, {"review": "new"})
        self.assertContains(response, '<dialog class="el-modal el-review-modal" id="review-dialog"')
        self.assertContains(response, "data-open-on-load")

    def test_visitor_gets_sign_in_invitation(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Join the Elsewhere community")
        self.assertContains(response, reverse("accounts:signup"))
        self.assertNotContains(response, 'id="review-dialog"')

    def test_validation_error_reopens_modal(self):
        self.client.force_login(make_user())
        response = self.client.post(
            reverse("destinations:review_create", args=[self.place.slug]),
            {"rating": "", "body": ""},
            HTTP_HX_REQUEST="true",
        )
        self.assertContains(response, "Choose a rating")
        self.assertContains(response, "data-open-on-load")


class QuickViewTests(TestCase):
    def setUp(self):
        self.place = make_destination(name="Skógafoss", region="South Region", climate=COLD)
        self.url = reverse("destinations:quick_view", args=[self.place.slug])

    def test_htmx_returns_partial_with_details_and_explore_link(self):
        response = self.client.get(self.url, HTTP_HX_REQUEST="true")
        self.assertTemplateUsed(response, "destinations/partials/quick_view.html")
        self.assertNotContains(response, "<html")
        self.assertContains(response, "Skógafoss")
        self.assertContains(response, "South Region")
        self.assertContains(response, "Cold")
        self.assertContains(response, self.place.image_credit)
        self.assertContains(response, f'href="{self.place.get_absolute_url()}"')
        self.assertContains(response, "Explore destination")

    def test_without_htmx_redirects_to_full_page(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, self.place.get_absolute_url())

    def test_draft_is_404_for_visitors(self):
        draft = make_destination(name="Draft", is_published=False)
        url = reverse("destinations:quick_view", args=[draft.slug])
        self.assertEqual(self.client.get(url, HTTP_HX_REQUEST="true").status_code, 404)
        self.client.force_login(make_user())
        self.assertEqual(self.client.get(url, HTTP_HX_REQUEST="true").status_code, 404)

    def test_save_button_reflects_current_user(self):
        user = make_user()
        save_for(user, self.place)
        self.client.force_login(user)
        response = self.client.get(self.url, HTTP_HX_REQUEST="true")
        self.assertContains(
            response, 'aria-pressed="true" aria-label="Remove Skógafoss from saved"'
        )

    def test_cards_open_quick_view_but_link_to_full_page(self):
        html = self.client.get(reverse("destinations:explore")).content.decode()
        self.assertIn(f'href="{self.place.get_absolute_url()}"', html)
        self.assertIn(f'hx-get="{self.url}"', html)
        self.assertIn('id="quick-view"', html)


class SyncedSaveButtonTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.place = make_destination(name="Zion")
        self.client.force_login(self.user)
        self.url = reverse("destinations:toggle_save", args=[self.place.pk])

    def test_every_save_control_is_tagged_with_its_destination(self):
        html = self.client.get(reverse("home")).content.decode()
        self.assertIn(f'data-save-for="{self.place.pk}"', html)
        self.assertIn('data-name="Zion"', html)

    def test_htmx_toggle_keeps_the_requested_style(self):
        response = self.client.post(
            self.url, {"variant": "pill", "next": "/"}, HTTP_HX_REQUEST="true"
        )
        self.assertContains(response, "el-save-pill")
        self.assertContains(response, 'aria-pressed="true" aria-label="Remove Zion from saved"')
        icon = self.client.post(self.url, {"variant": "icon"}, HTTP_HX_REQUEST="true")
        self.assertContains(icon, "el-save-icon")
        self.assertContains(icon, 'aria-pressed="false" aria-label="Save Zion"')

    def test_unknown_variant_falls_back_to_icon(self):
        response = self.client.post(self.url, {"variant": "<b>"}, HTTP_HX_REQUEST="true")
        self.assertContains(response, "el-save-icon")
        self.assertNotContains(response, "<b>")


class TripPlanningPanelTests(TestCase):
    def setUp(self):
        self.place = make_destination(name="Skógafoss")
        self.url = self.place.get_absolute_url()

    def test_signed_in_user_with_trips_sees_selector_day_and_new_trip(self):
        user = make_user()
        make_trip(user, title="Ring Road")
        self.client.force_login(user)
        response = self.client.get(self.url)
        self.assertContains(response, "Plan your visit")
        self.assertContains(response, "Ring Road")
        self.assertContains(response, 'id="add-day"')
        self.assertContains(response, "Add to trip")
        self.assertContains(response, reverse("trips:create"))

    def test_signed_in_user_without_trips_is_offered_a_new_trip(self):
        self.client.force_login(make_user())
        response = self.client.get(self.url)
        self.assertContains(response, "Create a new trip")
        self.assertNotContains(response, 'id="add-trip"')

    def test_other_users_trips_are_not_offered(self):
        make_trip(make_user("bob"), title="Bob's Secret Trip")
        self.client.force_login(make_user())
        self.assertNotContains(self.client.get(self.url), "Bob&#x27;s Secret Trip")

    def test_no_booking_or_payment_language(self):
        html = self.client.get(self.url).content.decode().lower()
        for word in ("book now", "reserve", "checkout", "payment"):
            self.assertNotIn(word, html)


class FloatingSelectMenuTests(TestCase):
    """The hero and Explore filters opt in to the floating menu; the native <select> stays as the
    no-JavaScript fallback with the same names and options. Other forms keep plain selects."""

    def test_hero_and_explore_filters_opt_in_and_keep_native_selects(self):
        make_destination(name="Ice Lake", category="lake", climate="cold")
        home = self.client.get(reverse("home")).content.decode()
        explore = self.client.get(reverse("destinations:explore")).content.decode()
        self.assertIn('id="hero-category" name="category" data-el-select', home)
        self.assertIn('id="hero-climate" name="climate" data-el-select', home)
        self.assertIn('id="explore-climate" name="climate" data-el-select', explore)
        self.assertIn('id="explore-sort" name="sort" data-el-select', explore)
        self.assertIn('<option value="lake">Lake</option>', home)
        self.assertIn('<option value="cold">Cold</option>', explore)

    def test_trip_and_importer_selects_are_unchanged(self):
        place = make_destination(slug="ice-lake", name="Ice Lake")
        user = make_user()
        make_trip(user)
        self.client.force_login(user)
        html = self.client.get(place.get_absolute_url()).content.decode()
        self.assertIn('id="add-trip"', html)
        self.assertNotIn("data-el-select", html)
