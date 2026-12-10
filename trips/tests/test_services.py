"""Service rules: positions, reorder within day groups (D9), date changes (D10)."""

import datetime
from unittest import mock

from django.test import TestCase

from accounts.tests.factories import make_user
from destinations.models import Destination
from destinations.tests.factories import make_destination
from trips import services
from trips.models import ItineraryItem

from .factories import JUNE_1, add_item, make_trip


def state(trip):
    """{name: (day, position)} re-read from the database."""
    return {
        i.destination.name: (i.day_number, i.position)
        for i in ItineraryItem.objects.filter(itinerary=trip).select_related("destination")
    }


class PositionTests(TestCase):
    def test_new_stop_goes_to_end_of_its_group(self):
        trip = make_trip(make_user())
        a = services.add_stop(trip, make_destination(name="A"), 1)
        b = services.add_stop(trip, make_destination(name="B"), 1)
        c = services.add_stop(trip, make_destination(name="C"), 2)
        u = services.add_stop(trip, make_destination(name="U"), None)
        self.assertLess(a.position, b.position)
        self.assertEqual(c.position, 1)
        self.assertEqual(u.position, 1)


class GroupingTests(TestCase):
    def test_days_ascending_then_unscheduled_last_empty_days_included(self):
        # D21 (Phase 5) replaced "empty days omitted": every day up to the last one is listed.
        trip = make_trip(make_user())
        add_item(trip, make_destination(name="U1"))
        add_item(trip, make_destination(name="D3"), day=3)
        add_item(trip, make_destination(name="D1b"), day=1, position=5)
        add_item(trip, make_destination(name="D1a"), day=1, position=2)
        groups = services.group_stops(trip)
        self.assertEqual([g["day"] for g in groups], [1, 2, 3, None])
        self.assertEqual([g["label"] for g in groups], ["Day 1", "Day 2", "Day 3", "Unscheduled"])
        self.assertEqual(groups[1]["items"], [])
        self.assertEqual([i.destination.name for i in groups[0]["items"]], ["D1a", "D1b"])


class MoveTests(TestCase):
    def setUp(self):
        self.trip = make_trip(make_user())
        self.a = add_item(self.trip, make_destination(name="A"), day=1)
        self.b = add_item(self.trip, make_destination(name="B"), day=1)
        self.c = add_item(self.trip, make_destination(name="C"), day=1)
        self.d2 = add_item(self.trip, make_destination(name="D2"), day=2)
        self.u1 = add_item(self.trip, make_destination(name="U1"))
        self.u2 = add_item(self.trip, make_destination(name="U2"))

    def order(self, day):
        groups = services.group_stops(self.trip)
        return [i.destination.name for g in groups if g["day"] == day for i in g["items"]]

    def test_move_up_and_down_in_middle(self):
        self.assertTrue(services.move_stop(self.b, "up"))
        self.assertEqual(self.order(1), ["B", "A", "C"])
        b = ItineraryItem.objects.get(pk=self.b.pk)
        self.assertTrue(services.move_stop(b, "down"))
        self.assertEqual(self.order(1), ["A", "B", "C"])

    def test_boundaries_are_no_ops_and_never_change_day(self):
        before = state(self.trip)
        self.assertFalse(services.move_stop(self.a, "up"))
        self.assertFalse(services.move_stop(self.c, "down"))  # last of Day 1 doesn't enter Day 2
        self.assertFalse(services.move_stop(self.d2, "up"))  # single-stop group
        self.assertFalse(services.move_stop(self.d2, "down"))
        self.assertEqual(state(self.trip), before)

    def test_unscheduled_reorders_only_among_itself(self):
        self.assertTrue(services.move_stop(self.u2, "up"))
        self.assertEqual(self.order(None), ["U2", "U1"])
        self.assertFalse(services.move_stop(ItineraryItem.objects.get(pk=self.u2.pk), "up"))
        self.assertEqual(state(self.trip)["D2"], (2, 1))

    def test_change_day_goes_to_end_of_new_group_old_group_keeps_order(self):
        services.set_stop_day(self.a, 2)
        self.assertEqual(self.order(2), ["D2", "A"])
        self.assertEqual(self.order(1), ["B", "C"])
        services.set_stop_day(ItineraryItem.objects.get(pk=self.b.pk), None)
        self.assertEqual(self.order(None), ["U1", "U2", "B"])

    def test_change_day_validates_against_trip_length(self):
        trip = make_trip(make_user("bob"), days=2)
        item = add_item(trip, make_destination(), day=1)
        with self.assertRaises(services.ValidationError):
            services.set_stop_day(item, 3)
        self.assertEqual(ItineraryItem.objects.get(pk=item.pk).day_number, 1)


class UpdateDatesTests(TestCase):
    def setUp(self):
        self.trip = make_trip(make_user(), days=5)

    def dates(self, days=None, start=JUNE_1, end=None):
        if days:
            end = start + datetime.timedelta(days=days - 1)
        return services.update_itinerary_dates(self.trip, start, end)

    def test_shortening_unschedules_out_of_range_only(self):
        keep = add_item(self.trip, make_destination(name="Two"), day=2)
        add_item(self.trip, make_destination(name="Four"), day=4)
        add_item(self.trip, make_destination(name="Five"), day=5)
        moved = self.dates(days=3)
        self.assertEqual([i.destination.name for i in moved], ["Four", "Five"])
        s = state(self.trip)
        self.assertEqual(s["Two"], (2, keep.position))
        self.assertIsNone(s["Four"][0])
        self.assertIsNone(s["Five"][0])
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.length, 3)

    def test_boundary_exactly_last_occupied_day(self):
        add_item(self.trip, make_destination(), day=3)
        self.assertEqual(self.dates(days=3), [])

    def test_adding_dates_to_undated_trip(self):
        trip = make_trip(make_user("bob"))
        for day in (1, 3, 7):
            add_item(trip, make_destination(name=f"D{day}"), day=day)
        self.trip = trip
        moved = self.dates(days=3)
        self.assertEqual([i.destination.name for i in moved], ["D7"])

    def test_removing_dates_changes_nothing(self):
        add_item(self.trip, make_destination(name="A"), day=5)
        before = state(self.trip)
        self.assertEqual(services.update_itinerary_dates(self.trip, JUNE_1, None), [])
        self.assertEqual(services.update_itinerary_dates(self.trip, None, None), [])
        self.assertEqual(state(self.trip), before)

    def test_moving_trip_same_length_and_lengthening_change_nothing(self):
        add_item(self.trip, make_destination(name="A"), day=5)
        before = state(self.trip)
        self.dates(days=5, start=JUNE_1 + datetime.timedelta(days=10))
        self.dates(days=9)
        self.assertEqual(state(self.trip), before)

    def test_moved_stops_append_after_existing_unscheduled_in_old_order(self):
        add_item(self.trip, make_destination(name="U"))
        add_item(self.trip, make_destination(name="Five-a"), day=5)
        add_item(self.trip, make_destination(name="Four"), day=4)
        add_item(self.trip, make_destination(name="Five-b"), day=5)
        self.dates(days=2)
        names = [
            i.destination.name
            for g in services.group_stops(self.trip)
            if g["day"] is None
            for i in g["items"]
        ]
        self.assertEqual(names, ["U", "Four", "Five-a", "Five-b"])

    def test_nothing_deleted(self):
        for day in (1, 4, 5):
            add_item(self.trip, make_destination(), day=day)
        counts = (ItineraryItem.objects.count(), Destination.objects.count())
        self.dates(days=1)
        self.assertEqual((ItineraryItem.objects.count(), Destination.objects.count()), counts)

    def test_invalid_dates_change_nothing(self):
        add_item(self.trip, make_destination(name="A"), day=5)
        before = state(self.trip)
        with self.assertRaises(services.ValidationError):
            services.update_itinerary_dates(self.trip, JUNE_1, JUNE_1 - datetime.timedelta(days=1))
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.length, 5)
        self.assertEqual(state(self.trip), before)

    def test_atomic_when_a_stop_save_fails(self):
        add_item(self.trip, make_destination(name="A"), day=5)
        before = state(self.trip)
        with mock.patch.object(ItineraryItem, "save", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                self.dates(days=2)
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.length, 5)
        self.assertEqual(state(self.trip), before)

    def test_moved_message(self):
        self.assertEqual(services.moved_message([]), "Trip updated.")
        one = [mock.Mock(destination=mock.Mock(name="x"))]
        one[0].destination.name = "Half Dome"
        self.assertEqual(
            services.moved_message(one),
            "Trip updated. 1 stop was moved to Unscheduled because it's outside the new dates: "
            "Half Dome.",
        )
        two = one + [mock.Mock()]
        two[1].destination.name = "Glacier Point"
        self.assertEqual(
            services.moved_message(two),
            "Trip updated. 2 stops were moved to Unscheduled because they're outside the "
            "new dates: Half Dome, Glacier Point.",
        )
