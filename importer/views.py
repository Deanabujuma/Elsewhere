"""Staff-only OpenTripMap import (D2, D7). Views call services only; they never import requests."""

from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import staff_required
from destinations.models import Destination

from .forms import SearchForm
from .services import importing
from .services.mapping import ImportRejected
from .services.opentripmap import OpenTripMapError


@staff_required
def search(request):
    form = SearchForm(request.GET or None)
    context = {"form": form, "results": None, "error": ""}
    if form.is_valid():
        data = form.cleaned_data
        try:
            found = importing.search_places(data["location"], data["category"], data["radius"])
        except OpenTripMapError as exc:
            context["error"] = exc.user_message
        else:
            imported = set(
                Destination.objects.filter(otm_xid__in=[r.xid for r in found.places]).values_list(
                    "otm_xid", flat=True
                )
            )
            context.update(location=found.location, results=found.places, imported=imported)
    template = "importer/partials/results.html" if request.htmx else "importer/search.html"
    return render(request, template, context)


@staff_required
@require_POST
def import_place(request):
    xid = request.POST.get("xid", "").strip()
    country = request.POST.get("country", "")
    if not xid:
        return render(
            request,
            "importer/partials/row.html",
            {"error": "No place id was sent; nothing was imported."},
            status=400,
        )
    context = {"xid": xid, "name": request.POST.get("name", ""), "country": country}
    try:
        destination, created = importing.import_place(xid, country)
    except OpenTripMapError as exc:
        context["error"] = exc.user_message
    except ImportRejected as exc:
        context["error"] = f"Couldn't import: {exc}."
    else:
        context.update(destination=destination, created=created)

    if request.htmx:
        return render(request, "importer/partials/row.html", context)
    if context.get("error"):
        messages.error(request, context["error"])
    elif created:
        messages.success(
            request, f"Imported {destination.name} as a draft. Review and publish it in the admin."
        )
    else:
        messages.info(request, f"{destination.name} was already imported.")
    return redirect("importer:search")
