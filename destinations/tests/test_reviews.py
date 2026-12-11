"""Phase 5 Traveler Reviews (D22): validation, one per user, ownership, public reading, HTMX."""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import make_user
from destinations.models import Review

from .factories import make_destination, make_review


class ReviewModelTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.place = make_destination(name="Skógafoss")

    def test_rating_must_be_one_to_five(self):
        for rating in (0, 6):
            with self.assertRaises(ValidationError):
                Review(user=self.user, destination=self.place, rating=rating, body="x").full_clean()

    def test_rating_check_constraint_in_database(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Review.objects.create(user=self.user, destination=self.place, rating=9, body="x")

    def test_body_required_and_limited(self):
        with self.assertRaises(ValidationError):
            Review(user=self.user, destination=self.place, rating=4, body="  ").full_clean()
        with self.assertRaises(ValidationError):
            Review(user=self.user, destination=self.place, rating=4, body="a" * 2001).full_clean()

    def test_one_review_per_user_per_destination(self):
        make_review(self.user, self.place)
        with self.assertRaises(ValidationError):
            Review(user=self.user, destination=self.place, rating=3, body="Again").full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Review.objects.create(user=self.user, destination=self.place, rating=3, body="Again")

    def test_other_users_and_places_are_independent(self):
        make_review(self.user, self.place)
        make_review(make_user("bob"), self.place)
        make_review(self.user, make_destination())
        self.assertEqual(Review.objects.count(), 3)


class ReviewDisplayTests(TestCase):
    def setUp(self):
        self.place = make_destination(name="Skógafoss")
        self.url = self.place.get_absolute_url()

    def test_visitor_sees_empty_state_and_login_prompt(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Traveler Experiences")  # renamed in Phase 6 (D23)
        self.assertContains(response, "No experiences shared yet")
        self.assertContains(response, f"{reverse('accounts:login')}?next={self.url}")
        self.assertNotContains(response, 'name="rating"')

    def test_visitor_reads_reviews_with_average_and_count(self):
        make_review(make_user("alice"), self.place, rating=4, body="Bring a rain jacket.")
        make_review(make_user("bob"), self.place, rating=5, body="Climb the stairs at sunset.")
        response = self.client.get(self.url)
        self.assertContains(response, "4.5")
        self.assertContains(response, "2 reviews")
        self.assertContains(response, "alice")
        self.assertContains(response, "Bring a rain jacket.")
        self.assertContains(response, "Rated 4 out of 5")
        self.assertContains(response, "<time")

    def test_single_review_count_is_singular(self):
        make_review(make_user(), self.place, rating=3)
        self.assertContains(self.client.get(self.url), "1 review<")

    def test_review_text_is_escaped(self):
        make_review(make_user(), self.place, body="<script>alert(1)</script>")
        response = self.client.get(self.url)
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;")

    def test_logged_in_user_without_review_sees_star_form(self):
        self.client.force_login(make_user())
        response = self.client.get(self.url)
        self.assertContains(response, 'name="rating"', count=5)
        self.assertContains(response, 'name="body"')

    def test_author_sees_edit_and_delete_instead_of_form(self):
        user = make_user()
        make_review(user, self.place)
        self.client.force_login(user)
        response = self.client.get(self.url)
        self.assertNotContains(response, 'name="rating"')
        self.assertContains(response, reverse("destinations:review_edit", args=[self.place.slug]))
        self.assertContains(response, reverse("destinations:review_delete", args=[self.place.slug]))

    def test_other_users_review_has_no_edit_controls(self):
        make_review(make_user("bob"), self.place)
        self.client.force_login(make_user())
        response = self.client.get(self.url)
        self.assertNotContains(
            response, reverse("destinations:review_delete", args=[self.place.slug])
        )


class ReviewActionTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.place = make_destination(name="Skógafoss")
        self.client.force_login(self.user)

    def url(self, action, place=None):
        return reverse(f"destinations:review_{action}", args=[(place or self.place).slug])

    def test_create_without_htmx_redirects_to_reviews(self):
        response = self.client.post(self.url("create"), {"rating": 5, "body": "Unforgettable."})
        self.assertRedirects(response, self.place.get_absolute_url() + "#reviews")
        review = Review.objects.get()
        self.assertEqual((review.user, review.rating), (self.user, 5))

    def test_create_with_htmx_returns_section(self):
        response = self.client.post(
            self.url("create"), {"rating": 4, "body": "Lovely."}, HTTP_HX_REQUEST="true"
        )
        self.assertTemplateUsed(response, "destinations/partials/reviews.html")
        self.assertContains(response, "Thanks for sharing your review.")
        self.assertContains(response, "Lovely.")

    def test_invalid_review_shows_errors_and_saves_nothing(self):
        response = self.client.post(
            self.url("create"), {"rating": "", "body": ""}, HTTP_HX_REQUEST="true"
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Choose a rating")
        self.assertFalse(Review.objects.exists())

    def test_duplicate_create_is_refused(self):
        make_review(self.user, self.place, rating=2, body="First")
        response = self.client.post(
            self.url("create"), {"rating": 5, "body": "Second"}, HTTP_HX_REQUEST="true"
        )
        self.assertContains(response, "already reviewed")
        self.assertEqual(Review.objects.get().body, "First")

    def test_edit_own_review(self):
        review = make_review(self.user, self.place, rating=2, body="Old")
        form = self.client.get(self.url("edit"), HTTP_HX_REQUEST="true")
        self.assertContains(form, "Old")
        self.assertContains(form, 'value="2" checked')
        self.client.post(self.url("edit"), {"rating": 5, "body": "New"}, HTTP_HX_REQUEST="true")
        review.refresh_from_db()
        self.assertEqual((review.rating, review.body), (5, "New"))

    def test_edit_without_htmx_shows_full_page(self):
        make_review(self.user, self.place, body="Old")
        response = self.client.get(self.url("edit"))
        self.assertTemplateUsed(response, "destinations/detail.html")
        self.assertContains(response, "Edit your review")

    def test_delete_own_review(self):
        make_review(self.user, self.place)
        response = self.client.post(self.url("delete"), HTTP_HX_REQUEST="true")
        self.assertContains(response, "Your review was deleted.")
        self.assertFalse(Review.objects.exists())

    def test_cannot_edit_or_delete_someone_elses_review(self):
        others = make_review(make_user("bob"), self.place, body="Bob's")
        self.assertEqual(self.client.get(self.url("edit")).status_code, 404)
        self.assertEqual(
            self.client.post(self.url("edit"), {"rating": 1, "body": "Hacked"}).status_code, 404
        )
        self.assertEqual(self.client.post(self.url("delete")).status_code, 404)
        others.refresh_from_db()
        self.assertEqual(others.body, "Bob's")

    def test_anonymous_cannot_write(self):
        self.client.logout()
        response = self.client.post(self.url("create"), {"rating": 5, "body": "x"})
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response["Location"])
        self.assertFalse(Review.objects.exists())

    def test_create_and_delete_require_post(self):
        self.assertEqual(self.client.get(self.url("create")).status_code, 405)
        self.assertEqual(self.client.get(self.url("delete")).status_code, 405)

    def test_unpublished_destination_cannot_be_reviewed(self):
        draft = make_destination(is_published=False)
        response = self.client.post(self.url("create", draft), {"rating": 5, "body": "x"})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Review.objects.exists())
