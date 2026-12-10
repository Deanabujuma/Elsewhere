"""Itinerary and ItineraryItem rules enforced by the model and database (D4)."""

import datetime

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from accounts.tests.factories import make_user
from destinations.tests.factories import make_destination
from trips.models import Itinerary, ItineraryItem

from .factories import JUNE_1, add_item, make_trip


class ItineraryModelTests(TestCase):
    def setUp(self):
        self.user = make_user()

    def test_dates_optional(self):
        make_trip(self.user)
        make_trip(self.user, start=JUNE_1)
        make_trip(self.user, end=JUNE_1)
        self.assertEqual(Itinerary.objects.count(), 3)

    def test_end_before_start_rejected_by_validation(self):
        with self.assertRaises(ValidationError) as ctx:
            make_trip(self.user, start=JUNE_1, end=JUNE_1 - datetime.timedelta(days=1))
        self.assertIn("end_date", ctx.exception.message_dict)

    def test_end_before_start_rejected_by_database(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Itinerary.objects.create(
                user=self.user,
                title="X",
                start_date=JUNE_1,
                end_date=JUNE_1 - datetime.timedelta(1),
            )

    def test_length(self):
        self.assertEqual(make_trip(self.user, days=5).length, 5)
        self.assertEqual(make_trip(self.user, start=JUNE_1, end=JUNE_1).length, 1)
        self.assertIsNone(make_trip(self.user, start=JUNE_1).length)
        self.assertIsNone(make_trip(self.user).length)

    def test_deleting_trip_deletes_items_not_destinations(self):
        trip = make_trip(self.user)
        d = make_destination()
        add_item(trip, d)
        trip.delete()
        self.assertEqual(ItineraryItem.objects.count(), 0)
        self.assertTrue(type(d).objects.filter(pk=d.pk).exists())

    def test_deleting_user_cascades(self):
        add_item(make_trip(self.user), make_destination())
        self.user.delete()
        self.assertEqual(Itinerary.objects.count(), 0)
        self.assertEqual(ItineraryItem.objects.count(), 0)


class ItineraryItemModelTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.d = make_destination()

    def test_same_destination_twice_rejected(self):
        trip = make_trip(self.user)
        add_item(trip, self.d)
        with self.assertRaises(ValidationError):
            add_item(trip, self.d)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ItineraryItem.objects.create(itinerary=trip, destination=self.d, position=9)

    def test_same_destination_in_different_trips_ok(self):
        add_item(make_trip(self.user, "A"), self.d)
        add_item(make_trip(self.user, "B"), self.d)
        self.assertEqual(ItineraryItem.objects.count(), 2)

    def test_day_must_fit_dated_trip(self):
        trip = make_trip(self.user, days=5)
        for bad in (0, 6):
            with self.assertRaises(ValidationError) as ctx:
                add_item(trip, make_destination(), day=bad)
            self.assertIn("day_number", ctx.exception.message_dict)
        add_item(trip, make_destination(), day=1)
        add_item(trip, make_destination(), day=5)

    def test_undated_trip_accepts_any_positive_day_or_none(self):
        trip = make_trip(self.user)
        add_item(trip, make_destination(), day=40)
        add_item(trip, make_destination(), day=None)
        with self.assertRaises(ValidationError):
            add_item(trip, make_destination(), day=0)

    def test_one_date_means_no_upper_limit(self):
        add_item(make_trip(self.user, start=JUNE_1), self.d, day=30)

    def test_day_zero_rejected_by_database(self):
        trip = make_trip(self.user)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ItineraryItem.objects.create(
                itinerary=trip, destination=self.d, day_number=0, position=1
            )

    def test_any_destination_can_be_added_saved_or_not(self):
        add_item(make_trip(self.user), self.d)  # never saved
        self.assertEqual(ItineraryItem.objects.count(), 1)


class ProtectTests(TestCase):
    def test_referenced_destination_cannot_be_deleted(self):
        d = make_destination()
        add_item(make_trip(make_user()), d)
        with self.assertRaises(ProtectedError):
            d.delete()

    def test_unreferenced_destination_can_be_deleted(self):
        d = make_destination()
        d.delete()
        self.assertFalse(type(d).objects.exists())
