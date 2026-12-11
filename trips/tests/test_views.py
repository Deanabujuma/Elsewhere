"""Trip pages: CRUD, ownership, stops, HTMX reorder, date edits, unpublished (D4, D9-D11)."""

import datetime

from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import make_user
from destinations.tests.factories import make_destination
from trips.models import Itinerary, ItineraryItem

from .factories import JUNE_1, add_item, make_trip

HTMX = {"HTTP_HX_REQUEST": "true"}


def move_url(item, direction):
    return reverse("trips:move_stop", args=[item.itinerary_id, item.pk, direction])


class TripCrudTests(TestCase):
    def setUp(self):
        self.alice = make_user("alice")
        self.client.force_login(self.alice)

    def test_login_required(self):
        self.client.logout()
        for url in [reverse("trips:list"), reverse("trips:create")]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse("accounts:login"), response.url)

    def test_create_belongs_to_user(self):
        response = self.client.post(
            reverse("trips:create"),
            {"title": "Iceland", "start_date": "2027-06-01", "end_date": "2027-06-05", "notes": ""},
        )
        trip = Itinerary.objects.get()
        self.assertEqual(trip.user, self.alice)
        self.assertRedirects(response, reverse("trips:detail", args=[trip.pk]))

    def test_create_without_dates(self):
        self.client.post(reverse("trips:create"), {"title": "Someday"})
        self.assertIsNone(Itinerary.objects.get().start_date)

    def test_end_before_start_shows_error_and_saves_nothing(self):
        response = self.client.post(
            reverse("trips:create"),
            {"title": "Bad", "start_date": "2027-06-05", "end_date": "2027-06-01"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "End date can")
        self.assertFalse(Itinerary.objects.exists())

    def test_list_shows_only_own_trips(self):
        make_trip(self.alice, "Mine")
        make_trip(make_user("bob"), "Bobs")
        response = self.client.get(reverse("trips:list"))
        self.assertContains(response, "Mine")
        self.assertNotContains(response, "Bobs")

    def test_empty_list_state(self):
        self.assertContains(self.client.get(reverse("trips:list")), "No trips yet")

    def test_delete(self):
        trip = make_trip(self.alice)
        add_item(trip, make_destination())
        self.assertEqual(self.client.get(reverse("trips:delete", args=[trip.pk])).status_code, 200)
        response = self.client.post(reverse("trips:delete", args=[trip.pk]))
        self.assertRedirects(response, reverse("trips:list"))
        self.assertFalse(Itinerary.objects.exists())
        self.assertFalse(ItineraryItem.objects.exists())


class OwnershipTests(TestCase):
    """Another user's trip → 404 everywhere, and nothing changes (D4 #9, D9 #10, D10 #12)."""

    def setUp(self):
        self.trip = make_trip(make_user("alice"), days=5)
        self.a = add_item(self.trip, make_destination(name="A"), day=1)
        self.b = add_item(self.trip, make_destination(name="B"), day=1)
        self.client.force_login(make_user("bob"))

    def test_views_404(self):
        pk = self.trip.pk
        for name in ["trips:detail", "trips:edit", "trips:delete"]:
            self.assertEqual(self.client.get(reverse(name, args=[pk])).status_code, 404, name)
        self.assertEqual(self.client.post(reverse("trips:delete", args=[pk])).status_code, 404)
        self.assertEqual(
            self.client.post(reverse("trips:edit", args=[pk]), {"title": "Hacked"}).status_code, 404
        )
        self.assertEqual(self.client.post(move_url(self.b, "up")).status_code, 404)
        self.assertEqual(
            self.client.post(
                reverse("trips:set_day", args=[pk, self.a.pk]), {"day_number": 2}
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse("trips:remove_stop", args=[pk, self.a.pk])).status_code, 404
        )
        response = self.client.post(
            reverse("trips:add_stop"), {"itinerary": pk, "destination": make_destination().pk}
        )
        self.assertEqual(response.status_code, 404)
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.title, "Iceland")
        self.assertEqual(ItineraryItem.objects.count(), 2)
        self.assertLess(
            ItineraryItem.objects.get(pk=self.a.pk).position,
            ItineraryItem.objects.get(pk=self.b.pk).position,
        )


class AddStopTests(TestCase):
    def setUp(self):
        self.alice = make_user("alice")
        self.client.force_login(self.alice)
        self.trip = make_trip(self.alice, days=5)
        self.d = make_destination(name="Skógafoss")

    def post(self, destination=None, **extra):
        data = {"itinerary": self.trip.pk, "destination": (destination or self.d).pk}
        data.update(extra)
        return self.client.post(reverse("trips:add_stop"), data)

    def test_add_redirects_to_destination_with_message(self):
        response = self.post(day_number=2)
        self.assertRedirects(response, self.d.get_absolute_url(), fetch_redirect_response=False)
        item = ItineraryItem.objects.get()
        self.assertEqual((item.day_number, item.destination), (2, self.d))
        page = self.client.get(self.d.get_absolute_url())
        self.assertContains(page, "Added Skógafoss to Iceland")

    def test_duplicate_rejected_with_message(self):
        self.post()
        self.post()
        self.assertEqual(ItineraryItem.objects.count(), 1)
        self.assertContains(self.client.get(self.d.get_absolute_url()), "already in")

    def test_day_outside_trip_rejected(self):
        self.post(day_number=6)
        self.assertFalse(ItineraryItem.objects.exists())
        self.assertContains(self.client.get(self.d.get_absolute_url()), "outside")

    def test_unpublished_destination_404_and_nothing_created(self):
        hidden = make_destination(is_published=False, description="")
        self.assertEqual(self.post(destination=hidden).status_code, 404)
        self.assertFalse(ItineraryItem.objects.exists())

    def test_get_not_allowed_and_anonymous_redirected(self):
        self.assertEqual(self.client.get(reverse("trips:add_stop")).status_code, 405)
        self.client.logout()
        self.assertEqual(self.post().status_code, 302)
        self.assertFalse(ItineraryItem.objects.exists())

    def test_detail_page_offers_own_trips_only(self):
        make_trip(make_user("bob"), "Bobs trip")
        html = self.client.get(self.d.get_absolute_url()).content.decode()
        self.assertIn("Add to trip", html)
        self.assertIn("Iceland", html)
        self.assertNotIn("Bobs trip", html)

    def test_detail_page_without_trips_links_to_create(self):
        self.trip.delete()
        self.assertContains(self.client.get(self.d.get_absolute_url()), reverse("trips:create"))

    def test_unpublished_preview_has_no_add_form(self):
        staff = make_user("boss", staff=True)
        self.client.force_login(staff)
        make_trip(staff)
        hidden = make_destination(is_published=False, description="")
        self.assertNotContains(self.client.get(hidden.get_absolute_url()), "Add to trip")


class TripDetailTests(TestCase):
    def setUp(self):
        self.alice = make_user("alice")
        self.client.force_login(self.alice)
        self.trip = make_trip(self.alice, days=5)
        self.a = add_item(self.trip, make_destination(name="Alpha"), day=1)
        self.b = add_item(self.trip, make_destination(name="Bravo"), day=1)
        self.c = add_item(self.trip, make_destination(name="Charlie"), day=1)
        self.solo = add_item(self.trip, make_destination(name="Solo"), day=3)
        self.u = add_item(self.trip, make_destination(name="Later"))

    def html(self):
        return self.client.get(reverse("trips:detail", args=[self.trip.pk])).content.decode()

    def test_groups_in_order(self):
        html = self.html()
        positions = [
            html.index(t)
            for t in [
                ">Day 1<",
                "Alpha",
                "Bravo",
                "Charlie",
                ">Day 3<",
                "Solo",
                ">Unscheduled<",
                "Later",
            ]
        ]
        self.assertEqual(positions, sorted(positions))
        # D21 (Phase 5): empty days are now shown, between the days that have stops.
        self.assertLess(html.index(">Day 1<"), html.index(">Day 2<"))
        self.assertLess(html.index(">Day 2<"), html.index(">Day 3<"))

    def test_boundary_buttons_disabled(self):
        html = self.html()
        self.assertIn('aria-label="Move Alpha up" disabled', html)
        self.assertNotIn('aria-label="Move Alpha down" disabled', html)
        self.assertNotIn('aria-label="Move Bravo up" disabled', html)
        self.assertNotIn('aria-label="Move Bravo down" disabled', html)
        self.assertIn('aria-label="Move Charlie down" disabled', html)
        self.assertIn('aria-label="Move Solo up" disabled', html)
        self.assertIn('aria-label="Move Solo down" disabled', html)

    def test_htmx_move_returns_partial_with_status(self):
        response = self.client.post(move_url(self.b, "up"), **HTMX)
        self.assertTemplateUsed(response, "trips/partials/item_list.html")
        self.assertNotContains(response, "<html")
        self.assertContains(response, "Moved Bravo up.")
        self.assertContains(response, 'aria-live="polite"')
        self.assertLess(
            ItineraryItem.objects.get(pk=self.b.pk).position,
            ItineraryItem.objects.get(pk=self.a.pk).position,
        )

    def test_non_htmx_move_redirects(self):
        response = self.client.post(move_url(self.b, "down"))
        self.assertRedirects(response, reverse("trips:detail", args=[self.trip.pk]))

    def test_move_rules(self):
        self.assertEqual(self.client.get(move_url(self.b, "up")).status_code, 405)
        self.assertEqual(self.client.post(move_url(self.b, "sideways")).status_code, 404)
        other = make_trip(self.alice, "Other")
        stray = add_item(other, make_destination())
        url = reverse("trips:move_stop", args=[self.trip.pk, stray.pk, "up"])
        self.assertEqual(self.client.post(url).status_code, 404)  # item from another trip
        response = self.client.post(move_url(self.c, "down"), **HTMX)  # boundary: no-op
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ItineraryItem.objects.get(pk=self.c.pk).day_number, 1)

    def test_set_day_moves_to_end_of_group(self):
        response = self.client.post(
            reverse("trips:set_day", args=[self.trip.pk, self.a.pk]), {"day_number": 3}, **HTMX
        )
        self.assertTemplateUsed(response, "trips/partials/item_list.html")
        a = ItineraryItem.objects.get(pk=self.a.pk)
        self.assertEqual(a.day_number, 3)
        self.assertGreater(a.position, self.solo.position)

    def test_set_day_outside_trip_shows_error(self):
        response = self.client.post(
            reverse("trips:set_day", args=[self.trip.pk, self.a.pk]), {"day_number": 9}, **HTMX
        )
        self.assertContains(response, "outside")
        self.assertEqual(ItineraryItem.objects.get(pk=self.a.pk).day_number, 1)

    def test_set_day_blank_unschedules(self):
        self.client.post(
            reverse("trips:set_day", args=[self.trip.pk, self.a.pk]), {"day_number": ""}
        )
        self.assertIsNone(ItineraryItem.objects.get(pk=self.a.pk).day_number)

    def test_remove_stop(self):
        response = self.client.post(
            reverse("trips:remove_stop", args=[self.trip.pk, self.a.pk]), **HTMX
        )
        self.assertContains(response, "Removed Alpha")
        self.assertFalse(ItineraryItem.objects.filter(pk=self.a.pk).exists())
        response = self.client.post(reverse("trips:remove_stop", args=[self.trip.pk, self.b.pk]))
        self.assertRedirects(response, reverse("trips:detail", args=[self.trip.pk]))


class EditDatesViewTests(TestCase):
    def setUp(self):
        self.alice = make_user("alice")
        self.client.force_login(self.alice)
        self.trip = make_trip(self.alice, days=5)

    def edit(self, start, end):
        return self.client.post(
            reverse("trips:edit", args=[self.trip.pk]),
            {"title": "Iceland", "start_date": start, "end_date": end, "notes": ""},
            follow=True,
        )

    def test_shortening_reports_moved_stops(self):
        add_item(self.trip, make_destination(name="Half Dome"), day=2)
        response = self.edit("2027-06-01", "2027-06-01")
        self.assertContains(response, "1 stop was moved to Unscheduled")
        self.assertContains(response, "Half Dome")
        self.assertIsNone(ItineraryItem.objects.get().day_number)

    def test_plain_update_message(self):
        response = self.edit("2027-06-01", "2027-06-09")
        self.assertContains(response, "Trip updated.")
        self.assertNotContains(response, "moved to Unscheduled")

    def test_invalid_dates_change_nothing(self):
        add_item(self.trip, make_destination(), day=5)
        response = self.edit("2027-06-05", "2027-06-01")
        self.assertContains(response, "End date can")
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.end_date, JUNE_1 + datetime.timedelta(days=4))
        self.assertEqual(ItineraryItem.objects.get().day_number, 5)


class UnpublishedStopTests(TestCase):
    """D11 on trip pages."""

    def setUp(self):
        self.alice = make_user("alice")
        self.client.force_login(self.alice)
        self.trip = make_trip(self.alice)
        self.gone = make_destination(name="Gone Place")
        self.other = make_destination(name="Still Here")
        self.g = add_item(self.trip, self.gone, day=1)
        self.o = add_item(self.trip, self.other, day=1)
        self.gone.is_published = False
        self.gone.save()

    def test_shown_muted_without_link_and_still_reorders_and_removes(self):
        html = self.client.get(reverse("trips:detail", args=[self.trip.pk])).content.decode()
        self.assertIn("No longer available", html)
        self.assertIn("el-unavailable", html)
        self.assertNotIn(f'href="{self.gone.get_absolute_url()}"', html)
        self.assertIn(f'href="{self.other.get_absolute_url()}"', html)
        self.client.post(move_url(self.o, "up"))
        self.assertLess(
            ItineraryItem.objects.get(pk=self.o.pk).position,
            ItineraryItem.objects.get(pk=self.g.pk).position,
        )
        self.client.post(reverse("trips:remove_stop", args=[self.trip.pk, self.g.pk]))
        self.assertFalse(ItineraryItem.objects.filter(pk=self.g.pk).exists())

    def test_republishing_restores_link(self):
        self.gone.is_published = True
        self.gone.save()
        html = self.client.get(reverse("trips:detail", args=[self.trip.pk])).content.decode()
        self.assertIn(f'href="{self.gone.get_absolute_url()}"', html)
        self.assertEqual(ItineraryItem.objects.count(), 2)
