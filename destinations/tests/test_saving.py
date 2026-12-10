"""Saving destinations and My Saved (D4, D11, D18)."""

from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import make_user
from destinations.models import SavedDestination

from .factories import make_destination, save_for

HTMX = {"HTTP_HX_REQUEST": "true"}


def toggle_url(d):
    return reverse("destinations:toggle_save", args=[d.pk])


class ToggleTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.d = make_destination(name="Zion")
        self.client.force_login(self.user)

    def test_save_then_unsave(self):
        self.client.post(toggle_url(self.d), **HTMX)
        self.assertTrue(
            SavedDestination.objects.filter(user=self.user, destination=self.d).exists()
        )
        self.client.post(toggle_url(self.d), **HTMX)
        self.assertFalse(SavedDestination.objects.exists())

    def test_never_more_than_one_row(self):
        save_for(self.user, self.d)
        self.client.post(toggle_url(self.d), **HTMX)  # unsave
        self.client.post(toggle_url(self.d), **HTMX)  # save
        self.assertEqual(SavedDestination.objects.count(), 1)

    def test_htmx_returns_button_partial(self):
        response = self.client.post(toggle_url(self.d), **HTMX)
        self.assertTemplateUsed(response, "destinations/partials/save_button.html")
        self.assertNotContains(response, "<html")
        self.assertContains(response, 'aria-pressed="true"')
        self.assertContains(response, "Remove Zion from saved")

    def test_non_htmx_redirects_to_safe_next(self):
        response = self.client.post(toggle_url(self.d), {"next": "/destinations/explore/?q=z"})
        self.assertRedirects(response, "/destinations/explore/?q=z", fetch_redirect_response=False)

    def test_non_htmx_ignores_unsafe_next(self):
        response = self.client.post(toggle_url(self.d), {"next": "https://evil.example/"})
        self.assertRedirects(
            response,
            reverse("destinations:detail", args=[self.d.slug]),
            fetch_redirect_response=False,
        )

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(toggle_url(self.d)).status_code, 405)

    def test_unpublished_cannot_be_newly_saved(self):
        draft = make_destination(is_published=False, description="")
        self.assertEqual(self.client.post(toggle_url(draft), **HTMX).status_code, 404)
        self.assertFalse(SavedDestination.objects.exists())

    def test_unpublished_already_saved_can_be_unsaved(self):
        save_for(self.user, self.d)
        self.d.is_published = False
        self.d.save()
        self.assertEqual(self.client.post(toggle_url(self.d), **HTMX).status_code, 200)
        self.assertFalse(SavedDestination.objects.exists())

    def test_missing_destination_404(self):
        self.assertEqual(self.client.post("/destinations/999999/save/", **HTMX).status_code, 404)


class AnonymousSaveTests(TestCase):
    def test_anonymous_redirected_to_login_and_nothing_saved(self):
        d = make_destination()
        response = self.client.post(toggle_url(d))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response["Location"])
        self.assertFalse(SavedDestination.objects.exists())


class MySavedTests(TestCase):
    def setUp(self):
        self.alice, self.bob = make_user("alice"), make_user("bob")
        self.mine = make_destination(name="Mine")
        self.theirs = make_destination(name="Theirs")
        save_for(self.alice, self.mine)
        save_for(self.bob, self.theirs)
        self.client.force_login(self.alice)

    def test_lists_only_own_saves(self):
        response = self.client.get(reverse("destinations:saved"))
        self.assertContains(response, "Mine")
        self.assertNotContains(response, "Theirs")

    def test_unpublished_saved_shown_as_unavailable_without_link(self):
        self.mine.is_published = False
        self.mine.save()
        response = self.client.get(reverse("destinations:saved"))
        html = response.content.decode()
        self.assertIn("No longer available", html)
        self.assertIn("el-unavailable", html)
        self.assertNotIn(reverse("destinations:detail", args=[self.mine.slug]), html)
        self.assertIn("Remove Mine from saved", html)

    def test_republish_restores_link(self):
        self.mine.is_published = False
        self.mine.save()
        self.mine.is_published = True
        self.mine.save()
        html = self.client.get(reverse("destinations:saved")).content.decode()
        self.assertIn(reverse("destinations:detail", args=[self.mine.slug]), html)
        self.assertNotIn("No longer available", html)

    def test_publication_change_never_deletes_saves(self):
        self.mine.is_published = False
        self.mine.save()
        self.assertEqual(SavedDestination.objects.count(), 2)

    def test_empty_state(self):
        self.client.force_login(make_user("carol"))
        self.assertContains(self.client.get(reverse("destinations:saved")), "Nothing saved yet")
