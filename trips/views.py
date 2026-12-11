from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from destinations.models import Destination

from . import services
from .forms import ItineraryForm, StopDayForm
from .models import Itinerary, ItineraryItem


def _own_trip(request, pk):
    """Ownership rule: another user's trip is a 404, never a 403 (CLAUDE.md)."""
    return get_object_or_404(Itinerary, pk=pk, user=request.user)


def _own_stop(request, pk, item_id):
    trip = _own_trip(request, pk)
    item = get_object_or_404(
        ItineraryItem.objects.select_related("destination"), pk=item_id, itinerary=trip
    )
    return trip, item


def _int_or_404(value):
    try:
        return int(value)
    except TypeError, ValueError:
        raise Http404("Not found.") from None


def _stops_response(request, trip, status="", error=""):
    """HTMX → stop list partial with an aria-live status; otherwise redirect with a message."""
    if request.htmx:
        return render(
            request,
            "trips/partials/item_list.html",
            {"trip": trip, "groups": services.group_stops(trip), "status": status, "error": error},
        )
    if error:
        messages.error(request, error)
    elif status:
        messages.success(request, status)
    return redirect(trip)


@login_required
def trip_list(request):
    trips = request.user.itineraries.annotate(stop_count=Count("items"))
    return render(request, "trips/list.html", {"trips": trips})


@login_required
def trip_create(request):
    form = ItineraryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        trip = form.save(commit=False)
        trip.user = request.user
        trip.save()
        messages.success(
            request, f"Trip “{trip.title}” created. Add stops from any destination page."
        )
        return redirect(trip)
    return render(request, "trips/form.html", {"form": form, "is_new": True})


@login_required
def trip_detail(request, pk):
    trip = _own_trip(request, pk)
    return render(
        request, "trips/detail.html", {"trip": trip, "groups": services.group_stops(trip)}
    )


@login_required
def trip_edit(request, pk):
    trip = _own_trip(request, pk)
    form = ItineraryForm(request.POST or None, instance=trip)
    if request.method == "POST" and form.is_valid():
        edited = form.save(commit=False)  # title/notes; the service saves dates + stops atomically
        moved = services.update_itinerary_dates(edited, edited.start_date, edited.end_date)
        (messages.warning if moved else messages.success)(request, services.moved_message(moved))
        return redirect(trip)
    return render(request, "trips/form.html", {"form": form, "trip": trip, "is_new": False})


@login_required
def trip_delete(request, pk):
    trip = _own_trip(request, pk)
    if request.method == "POST":
        title = trip.title
        trip.delete()
        messages.success(request, f"Deleted “{title}”.")
        return redirect("trips:list")
    return render(request, "trips/confirm_delete.html", {"trip": trip})


@login_required
@require_POST
def add_stop(request):
    """Add a published destination to one of the user's trips (D4, D11)."""
    trip = _own_trip(request, _int_or_404(request.POST.get("itinerary")))
    destination = get_object_or_404(
        Destination.objects.published(), pk=_int_or_404(request.POST.get("destination"))
    )
    form = StopDayForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Day must be a whole number of 1 or more, or left blank.")
        return redirect(destination)
    day = form.cleaned_data["day_number"]
    try:
        services.add_stop(trip, destination, day)
    except services.ValidationError as exc:
        messages.error(
            request, f"Couldn't add {destination.name} to {trip.title}: " + " ".join(exc.messages)
        )
    else:
        where = f"Day {day}" if day else "Unscheduled"
        messages.success(request, f"Added {destination.name} to {trip.title} ({where}).")
    return redirect(destination)


@login_required
@require_POST
def move_stop(request, pk, item_id, direction):
    if direction not in ("up", "down"):
        raise Http404("Unknown direction.")
    trip, item = _own_stop(request, pk, item_id)
    name = item.destination.name
    if services.move_stop(item, direction):
        status = f"Moved {name} {direction}."
    else:
        status = f"{name} is already at the {'top' if direction == 'up' else 'bottom'} of its day."
    return _stops_response(request, trip, status=status)


@login_required
@require_POST
def set_day(request, pk, item_id):
    trip, item = _own_stop(request, pk, item_id)
    form = StopDayForm(request.POST)
    if not form.is_valid():
        return _stops_response(request, trip, error="Day must be a whole number of 1 or more.")
    day = form.cleaned_data["day_number"]
    try:
        services.set_stop_day(item, day)
    except services.ValidationError as exc:
        return _stops_response(request, trip, error=" ".join(exc.messages))
    where = f"Day {day}" if day else "Unscheduled"
    return _stops_response(request, trip, status=f"Moved {item.destination.name} to {where}.")


@login_required
@require_POST
def remove_stop(request, pk, item_id):
    """Uses the user's own stop, not the published queryset, so removal always works (D11)."""
    trip, item = _own_stop(request, pk, item_id)
    name = item.destination.name
    item.delete()
    return _stops_response(request, trip, status=f"Removed {name} from this trip.")


@require_POST
@login_required
def add_day(request, pk):
    """Undated trips only (D21); dated trips take their days from the dates."""
    trip = _own_trip(request, pk)
    try:
        day = services.add_day(trip)
    except services.ValidationError as exc:
        return _stops_response(request, trip, error=" ".join(exc.messages))
    return _stops_response(request, trip, status=f"Added Day {day}.")


@require_POST
@login_required
def remove_day(request, pk):
    trip = _own_trip(request, pk)
    try:
        day = services.remove_last_day(trip)
    except services.ValidationError as exc:
        return _stops_response(request, trip, error=" ".join(exc.messages))
    return _stops_response(request, trip, status=f"Removed Day {day}.")
