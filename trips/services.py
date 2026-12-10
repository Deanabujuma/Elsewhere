"""Trip business rules as plain functions (D4, D9, D10, D21). Views call these; no network."""

import datetime

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max

from .models import MAX_TRIP_DAYS, Itinerary, ItineraryItem

__all__ = [
    "ValidationError",
    "add_day",
    "add_stop",
    "group_stops",
    "move_stop",
    "moved_message",
    "next_position",
    "remove_last_day",
    "set_stop_day",
    "update_itinerary_dates",
]


def _group(itinerary, day):
    """Stops in one day group; day=None is the Unscheduled group."""
    items = ItineraryItem.objects.filter(itinerary=itinerary)
    return items.filter(day_number__isnull=True) if day is None else items.filter(day_number=day)


def next_position(itinerary, day):
    """New and re-dayed stops go to the end of their group (D9)."""
    return (_group(itinerary, day).aggregate(top=Max("position"))["top"] or 0) + 1


def add_stop(itinerary, destination, day_number=None):
    """Callers pass a destination from the published queryset (D11). Raises ValidationError."""
    with transaction.atomic():
        item = ItineraryItem(
            itinerary=itinerary,
            destination=destination,
            day_number=day_number,
            position=next_position(itinerary, day_number),
        )
        item.full_clean()
        item.save()
    return item


def group_stops(itinerary):
    """[{day, label, date, items}]: every day from 1 to day_count, including empty days (D21),
    then Unscheduled last when it has stops. Items keep their (day, position) order (D9)."""
    items = list(itinerary.items.select_related("destination"))  # Meta ordering: day, position
    by_day = {}
    for item in items:
        by_day.setdefault(item.day_number, []).append(item)
    highest = max((d for d in by_day if d is not None), default=0)
    groups = []
    for day in range(1, max(itinerary.day_count, highest) + 1):
        date = itinerary.start_date + datetime.timedelta(days=day - 1) if itinerary.length else None
        groups.append(
            {"day": day, "label": f"Day {day}", "date": date, "items": by_day.get(day, [])}
        )
    if None in by_day:
        groups.append({"day": None, "label": "Unscheduled", "date": None, "items": by_day[None]})
    return groups


def _require_undated(itinerary):
    if itinerary.length:
        raise ValidationError(
            "This trip's days follow its dates. Edit the trip's dates to change its length."
        )


def add_day(itinerary):
    """Add one day to an undated trip (D21), up to MAX_TRIP_DAYS."""
    with transaction.atomic():
        trip = Itinerary.objects.select_for_update().get(pk=itinerary.pk)
        _require_undated(trip)
        if trip.day_count >= MAX_TRIP_DAYS:
            raise ValidationError(f"Trips can be up to {MAX_TRIP_DAYS} days long.")
        trip.planned_days = trip.day_count + 1
        trip.full_clean()
        trip.save(update_fields=["planned_days", "updated_at"])
    itinerary.planned_days = trip.planned_days
    return trip.day_count


def remove_last_day(itinerary):
    """Remove the last day of an undated trip, only if no stop is on it (D21)."""
    with transaction.atomic():
        trip = Itinerary.objects.select_for_update().get(pk=itinerary.pk)
        _require_undated(trip)
        last = trip.day_count
        if last == 0:
            raise ValidationError("This trip has no days to remove.")
        if trip.items.filter(day_number=last).exists():
            raise ValidationError(
                f"Day {last} has stops. Move them to another day or Unscheduled first."
            )
        trip.planned_days = last - 1
        trip.save(update_fields=["planned_days", "updated_at"])
    itinerary.planned_days = trip.planned_days
    return last


def move_stop(item, direction):
    """Swap with the same-group neighbor; boundary moves are no-ops (D9). Returns True if moved."""
    if direction not in ("up", "down"):
        raise ValueError(f"Unknown direction: {direction}")
    with transaction.atomic():
        item = ItineraryItem.objects.select_for_update().get(pk=item.pk)
        group = _group(item.itinerary_id, item.day_number).select_for_update()
        if direction == "up":
            neighbor = group.filter(position__lt=item.position).order_by("-position", "-pk").first()
        else:
            neighbor = group.filter(position__gt=item.position).order_by("position", "pk").first()
        if neighbor is None:
            return False
        item.position, neighbor.position = neighbor.position, item.position
        item.save(update_fields=["position"])
        neighbor.save(update_fields=["position"])
    return True


def set_stop_day(item, day_number):
    """Change a stop's day; it goes to the end of the new group (D9). Raises ValidationError."""
    if item.day_number == day_number:
        return item
    with transaction.atomic():
        item.day_number = day_number
        item.position = next_position(item.itinerary_id, day_number)
        item.full_clean()
        item.save()
    return item


def update_itinerary_dates(itinerary, start_date, end_date):
    """Save new dates; stops past the new length move to the end of Unscheduled (D10).

    Everything runs in one transaction, so a failure leaves the dates and every stop unchanged.
    Returns the moved stops, in their old (day, position) order.
    """
    with transaction.atomic():
        old_length = Itinerary.objects.get(pk=itinerary.pk).length if itinerary.pk else None
        itinerary.start_date, itinerary.end_date = start_date, end_date
        if old_length and itinerary.length is None:
            # Dates removed: keep the same days on screen so no day silently disappears (D21).
            itinerary.planned_days = max(itinerary.planned_days, old_length)
        itinerary.full_clean()
        itinerary.save()
        length = itinerary.length
        if length is None:  # one date or none: no upper limit, nothing moves
            return []
        moved = list(
            itinerary.items.select_related("destination")
            .select_for_update()
            .filter(day_number__gt=length)
            .order_by("day_number", "position", "pk")
        )
        base = next_position(itinerary, None)
        for offset, item in enumerate(moved):
            item.day_number = None
            item.position = base + offset
            item.save(update_fields=["day_number", "position"])
    return moved


def moved_message(moved):
    if not moved:
        return "Trip updated."
    names = ", ".join(item.destination.name for item in moved)
    if len(moved) == 1:
        return (
            "Trip updated. 1 stop was moved to Unscheduled because it's outside the new dates: "
            f"{names}."
        )
    return (
        f"Trip updated. {len(moved)} stops were moved to Unscheduled because they're outside the "
        f"new dates: {names}."
    )
