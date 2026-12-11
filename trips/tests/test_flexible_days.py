"""Phase 5 flexible itineraries (D21): generated days, add/remove days, 60-day limit."""

import datetime

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import make_user
from destinations.tests.factories import make_destination
from trips import services
from trips.models import MAX_TRIP_DAYS, Itinerary, ItineraryItem

from .factories import JUNE_1, add_item, make_trip


class GeneratedDaysTests(TestCase):
    def test_dated_trip_shows_every_day_including_empty_ones(self):
        trip = make_trip(make_user(), days=5)
        add_item(trip, make_destination(name="One"), day=1)
        add_item(trip, make_destination(name="Three"), day=3)
        add_item(trip, make_destination(name="Later"))
        groups = services.group_stops(trip)
        self.assertEqual([g["day"] for g in groups], [1, 2, 3, 4, 5, None])
        self.assertEqual([len(g["items"]) for g in groups], [1, 0, 1, 0, 0, 1])
        self.assertEqual(groups[-1]["label"], "Unscheduled")

    def test_dated_days_carry_their_calendar_date(self):
        trip = make_trip(make_user(), days=3)
        groups = services.group_stops(trip)
        self.assertEqual(groups[0]["date"], JUNE_1)
        self.assertEqual(groups[2]["date"], JUNE_1 + datetime.timedelta(days=2))

    def test_no_unscheduled_group_without_unscheduled_stops(self):
        trip = make_trip(make_user(), days=2)
        self.assertEqual([g["day"] for g in services.group_stops(trip)], [1, 2])

    def test_long_vacation_is_supported(self):
        trip = make_trip(make_user(), days=MAX_TRIP_DAYS)
        self.assertEqual(trip.day_count, 60)
        self.assertEqual(len(services.group_stops(trip)), 60)

    def test_undated_trip_without_days_or_stops_has_no_groups(self):
        trip = make_trip(make_user())
        self.assertEqual(trip.day_count, 0)
        self.assertEqual(services.group_stops(trip), [])

    def test_undated_trip_shows_planned_days_and_any_higher_used_day(self):
        trip = make_trip(make_user())
        trip.planned_days = 2
        trip.save()
        add_item(trip, make_destination(name="Four"), day=4)
        self.assertEqual(trip.day_count, 4)
        self.assertEqual([g["day"] for g in services.group_stops(trip)], [1, 2, 3, 4])
        self.assertIsNone(services.group_stops(trip)[0]["date"])


class AddRemoveDayTests(TestCase):
    def setUp(self):
        self.trip = make_trip(make_user())

    def test_add_day_to_undated_trip(self):
        services.add_day(self.trip)
        services.add_day(self.trip)
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.planned_days, 2)
        self.assertEqual(self.trip.day_count, 2)

    def test_add_day_stops_at_the_limit(self):
        self.trip.planned_days = MAX_TRIP_DAYS
        self.trip.save()
        with self.assertRaises(ValidationError):
            services.add_day(self.trip)
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.planned_days, MAX_TRIP_DAYS)

    def test_add_day_counts_from_highest_used_day(self):
        add_item(self.trip, make_destination(), day=3)
        services.add_day(self.trip)
        self.assertEqual(self.trip.day_count, 4)

    def test_dated_trip_days_follow_the_dates(self):
        dated = make_trip(make_user("bob"), days=3)
        with self.assertRaisesMessage(ValidationError, "follow its dates"):
            services.add_day(dated)
        with self.assertRaisesMessage(ValidationError, "follow its dates"):
            services.remove_last_day(dated)

    def test_remove_last_empty_day(self):
        self.trip.planned_days = 3
        self.trip.save()
        services.remove_last_day(self.trip)
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.day_count, 2)

    def test_cannot_remove_a_day_that_has_stops(self):
        self.trip.planned_days = 2
        self.trip.save()
        stop = add_item(self.trip, make_destination(name="Keep"), day=2)
        with self.assertRaisesMessage(ValidationError, "Day 2 has stops"):
            services.remove_last_day(self.trip)
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.day_count, 2)
        self.assertEqual(ItineraryItem.objects.get(pk=stop.pk).day_number, 2)

    def test_cannot_remove_when_no_days(self):
        with self.assertRaisesMessage(ValidationError, "no days"):
            services.remove_last_day(self.trip)


class LimitAndPreservationTests(TestCase):
    def test_trip_longer_than_limit_is_rejected(self):
        trip = Itinerary(
            user=make_user(),
            title="Too long",
            start_date=JUNE_1,
            end_date=JUNE_1 + datetime.timedelta(days=MAX_TRIP_DAYS),
        )
        with self.assertRaisesMessage(ValidationError, "60 days"):
            trip.full_clean()

    def test_planned_days_over_limit_rejected(self):
        trip = Itinerary(user=make_user(), title="X", planned_days=MAX_TRIP_DAYS + 1)
        with self.assertRaises(ValidationError):
            trip.full_clean()

    def test_stop_day_over_limit_rejected_on_undated_trip(self):
        trip = make_trip(make_user())
        with self.assertRaisesMessage(ValidationError, "60"):
            add_item(trip, make_destination(), day=MAX_TRIP_DAYS + 1)

    def test_extending_dates_keeps_stops_on_their_days(self):
        trip = make_trip(make_user(), days=3)
        stop = add_item(trip, make_destination(), day=3)
        moved = services.update_itinerary_dates(trip, JUNE_1, JUNE_1 + datetime.timedelta(days=20))
        self.assertEqual(moved, [])
        self.assertEqual(ItineraryItem.objects.get(pk=stop.pk).day_number, 3)
        self.assertEqual(trip.day_count, 21)

    def test_removing_dates_keeps_the_day_structure_and_stops(self):
        trip = make_trip(make_user(), days=4)
        stop = add_item(trip, make_destination(), day=2)
        services.update_itinerary_dates(trip, None, None)
        trip.refresh_from_db()
        self.assertEqual(trip.planned_days, 4)
        self.assertEqual(trip.day_count, 4)
        self.assertEqual(ItineraryItem.objects.get(pk=stop.pk).day_number, 2)


class DayViewTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.client.force_login(self.user)
        self.trip = make_trip(self.user)

    def url(self, action, trip=None):
        return reverse(f"trips:{action}_day", args=[(trip or self.trip).pk])

    def test_trip_page_lists_empty_days(self):
        dated = make_trip(self.user, title="Dated", days=3)
        add_item(dated, make_destination(name="Geysir"), day=2)
        response = self.client.get(dated.get_absolute_url())
        self.assertContains(response, ">Day 1<")
        self.assertContains(response, ">Day 3<")
        self.assertContains(response, "Nothing planned yet", count=2)
        self.assertContains(response, "Tue, Jun 1")
        self.assertNotContains(response, "Add day")

    def test_undated_trip_offers_add_day(self):
        response = self.client.get(self.trip.get_absolute_url())
        self.assertContains(response, "Add day")

    def test_add_day_with_htmx_returns_partial(self):
        response = self.client.post(self.url("add"), HTTP_HX_REQUEST="true")
        self.assertTemplateUsed(response, "trips/partials/item_list.html")
        self.assertContains(response, ">Day 1<")
        self.assertContains(response, "Added Day 1.")
        self.assertEqual(Itinerary.objects.get(pk=self.trip.pk).planned_days, 1)

    def test_add_day_without_htmx_redirects(self):
        response = self.client.post(self.url("add"))
        self.assertRedirects(response, self.trip.get_absolute_url())

    def test_remove_day_blocked_shows_error(self):
        self.trip.planned_days = 1
        self.trip.save()
        add_item(self.trip, make_destination(), day=1)
        response = self.client.post(self.url("remove"), HTTP_HX_REQUEST="true")
        self.assertContains(response, "Day 1 has stops")
        self.assertEqual(Itinerary.objects.get(pk=self.trip.pk).planned_days, 1)

    def test_remove_day(self):
        self.trip.planned_days = 2
        self.trip.save()
        self.client.post(self.url("remove"), HTTP_HX_REQUEST="true")
        self.assertEqual(Itinerary.objects.get(pk=self.trip.pk).planned_days, 1)

    def test_other_users_trip_is_404(self):
        other = make_trip(make_user("bob"))
        self.assertEqual(self.client.post(self.url("add", other)).status_code, 404)
        self.assertEqual(Itinerary.objects.get(pk=other.pk).planned_days, 0)

    def test_anonymous_redirected_and_get_not_allowed(self):
        self.assertEqual(self.client.get(self.url("add")).status_code, 405)
        self.client.logout()
        response = self.client.post(self.url("add"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response["Location"])

    def test_form_rejects_trip_over_limit(self):
        response = self.client.post(
            reverse("trips:create"),
            {"title": "Huge", "start_date": "2027-06-01", "end_date": "2027-08-15"},
        )
        self.assertContains(response, "60 days")
        self.assertFalse(Itinerary.objects.filter(title="Huge").exists())


class ExtendTripRegressionTests(TestCase):
    """Phase 5 browser report: "Day 3 still appears to be the maximum." These follow the
    developer's steps through the real views: a 3-day trip is extended, then used past Day 3."""

    def setUp(self):
        self.user = make_user()
        self.client.force_login(self.user)
        self.trip = make_trip(self.user, title="Ring Road", days=3)
        self.place = make_destination(name="Dettifoss")

    def extend_to(self, days):
        end = JUNE_1 + datetime.timedelta(days=days - 1)
        return self.client.post(
            reverse("trips:edit", args=[self.trip.pk]),
            {"title": "Ring Road", "start_date": JUNE_1.isoformat(), "end_date": end.isoformat()},
        )

    def test_extending_end_date_adds_days_on_trip_page(self):
        self.assertRedirects(self.extend_to(10), self.trip.get_absolute_url())
        response = self.client.get(self.trip.get_absolute_url())
        self.assertContains(response, ">Day 10<")
        self.assertNotContains(response, ">Day 11<")
        self.assertContains(response, "Nothing planned yet", count=10)

    def test_day_inputs_allow_the_new_length(self):
        add_item(self.trip, make_destination(name="Geysir"), day=1)
        self.extend_to(10)
        response = self.client.get(self.trip.get_absolute_url())
        self.assertContains(response, 'max="10"')
        self.assertNotContains(response, 'max="3"')

    def test_add_to_trip_accepts_day_beyond_three_after_extending(self):
        self.extend_to(10)
        self.client.post(
            reverse("trips:add_stop"),
            {"itinerary": self.trip.pk, "destination": self.place.pk, "day_number": 10},
        )
        self.assertEqual(ItineraryItem.objects.get(destination=self.place).day_number, 10)

    def test_add_to_trip_rejects_day_beyond_dates_with_clear_message(self):
        response = self.client.post(
            reverse("trips:add_stop"),
            {"itinerary": self.trip.pk, "destination": self.place.pk, "day_number": 4},
            follow=True,
        )
        self.assertContains(response, "Day 4 is outside this 3-day trip")
        self.assertFalse(ItineraryItem.objects.filter(destination=self.place).exists())

    def test_add_to_trip_day_field_has_no_fixed_maximum(self):
        response = self.client.get(self.place.get_absolute_url())
        self.assertContains(response, 'id="add-day"')
        self.assertNotRegex(response.content.decode(), r'id="add-day"[^>]*max=')

    def test_undated_trip_grows_and_shrinks_past_three_days(self):
        undated = make_trip(self.user, title="Someday")
        url = reverse("trips:add_day", args=[undated.pk])
        for _ in range(5):
            self.client.post(url, HTTP_HX_REQUEST="true")
        response = self.client.get(undated.get_absolute_url())
        self.assertContains(response, ">Day 5<")
        self.client.post(reverse("trips:remove_day", args=[undated.pk]), HTTP_HX_REQUEST="true")
        self.assertEqual(Itinerary.objects.get(pk=undated.pk).day_count, 4)
