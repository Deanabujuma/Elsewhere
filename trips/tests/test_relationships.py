"""Declared many-to-many relationships through the existing junction models (F1, D-impl-6)."""

from django.db import IntegrityError, transaction
from django.test import TestCase

from accounts.models import User
from accounts.tests.factories import make_user
from destinations.models import Destination, SavedDestination
from destinations.tests.factories import make_destination, save_for
from trips.models import Itinerary, ItineraryItem

from .factories import add_item, make_trip


class ManyToManyDeclarationTests(TestCase):
    def test_fields_are_many_to_many_through_junction_models(self):
        trip_field = Itinerary._meta.get_field("destinations")
        self.assertTrue(trip_field.many_to_many)
        self.assertIs(trip_field.remote_field.through, ItineraryItem)
        self.assertIs(trip_field.related_model, Destination)
        saved_field = Destination._meta.get_field("saved_by")
        self.assertTrue(saved_field.many_to_many)
        self.assertIs(saved_field.remote_field.through, SavedDestination)
        self.assertIs(saved_field.related_model, User)

    def test_both_directions_follow_junction_rows(self):
        alice = make_user()
        a, b = make_destination(name="A"), make_destination(name="B")
        trip = make_trip(alice)
        add_item(trip, a, day=1)
        add_item(trip, b)
        save_for(alice, a)
        self.assertEqual(set(trip.destinations.all()), {a, b})
        self.assertEqual(list(a.itineraries.all()), [trip])
        self.assertEqual(list(a.saved_by.all()), [alice])
        self.assertEqual(list(alice.saved_places.all()), [a])

    def test_junction_rules_still_apply(self):
        """The declarations add no shortcuts: rows still use the validated junction models."""
        alice = make_user()
        d = make_destination()
        trip = make_trip(alice)
        add_item(trip, d)
        # Unique (itinerary, destination) still holds via the junction model's constraint.

        with self.assertRaises(IntegrityError), transaction.atomic():
            ItineraryItem.objects.create(itinerary=trip, destination=d, position=5)
        save_for(alice, d)
        with self.assertRaises(IntegrityError), transaction.atomic():
            SavedDestination.objects.create(user=alice, destination=d)
