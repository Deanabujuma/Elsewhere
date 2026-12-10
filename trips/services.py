"""Trip business rules as plain functions (D4, D9, D10). Views call these; no network access."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max

from .models import ItineraryItem

__all__ = [
    "ValidationError",
    "add_stop",
    "group_stops",
    "move_stop",
    "moved_message",
    "next_position",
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
    """[{day, label, items}]: days ascending, Unscheduled last, empty days omitted (D9)."""
    groups = []
    for item in itinerary.items.select_related("destination"):  # Meta ordering: day, position
        if not groups or groups[-1]["day"] != item.day_number:
            label = f"Day {item.day_number}" if item.day_number else "Unscheduled"
            groups.append({"day": item.day_number, "label": label, "items": []})
        groups[-1]["items"].append(item)
    return groups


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
        itinerary.start_date, itinerary.end_date = start_date, end_date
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
