"""Test data helpers for trips (CLAUDE.md: factories live in <app>/tests/factories.py)."""

import datetime

from trips.models import Itinerary, ItineraryItem
from trips.services import next_position

JUNE_1 = datetime.date(2027, 6, 1)


def make_trip(user, title="Iceland", start=None, end=None, days=None):
    """days=N sets an N-day trip starting June 1, 2027."""
    if days:
        start, end = JUNE_1, JUNE_1 + datetime.timedelta(days=days - 1)
    trip = Itinerary(user=user, title=title, start_date=start, end_date=end)
    trip.full_clean()
    trip.save()
    return trip


def add_item(trip, destination, day=None, position=None):
    item = ItineraryItem(
        itinerary=trip,
        destination=destination,
        day_number=day,
        position=position if position is not None else next_position(trip, day),
    )
    item.full_clean()
    item.save()
    return item
