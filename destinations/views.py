from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.decorators.vary import vary_on_headers

from .models import Destination, SavedDestination

PAGE_SIZE = 12
SORTS = {
    "newest": ("Newest first", ("-created_at", "-pk")),
    "name": ("A–Z", ("name", "pk")),
    "-name": ("Z–A", ("-name", "-pk")),
}
DEFAULT_SORT = "newest"

C = Destination.Category
# Home collections (D19): (key, title, blurb, filter). Rows overlap on purpose.
COLLECTIONS = [
    ("warm", "Somewhere Warm", "Sun, sand, and sun-baked stone.", Q(climate="warm")),
    ("cold", "Somewhere Cold", "Ice, snow, and crisp mountain air.", Q(climate="cold")),
    (
        "water",
        "By the Water",
        "Beaches, lakes, and waterfalls.",
        Q(category__in=[C.BEACH, C.LAKE, C.WATERFALL]),
    ),
    (
        "views",
        "Views Worth the Trip",
        "Peaks and parks that earn the climb.",
        Q(category__in=[C.MOUNTAIN, C.NATIONAL_PARK]),
    ),
    (
        "extraordinary",
        "Somewhere Extraordinary",
        "Caves, hot springs, and landscapes that look unreal.",
        Q(category__in=[C.CAVE, C.HOT_SPRING, C.LANDMARK]),
    ),
]
ROW_SIZE = 12
# Hero slideshow (D19): seed destinations chosen for visual variety. Photos and credits come
# from the destination records; missing or unpublished slugs are skipped.
HERO_SLUGS = [
    "navagio-beach",  # tropical beach
    "matterhorn",  # snowy mountain
    "moraine-lake",  # colorful lake
    "plitvice-lakes",  # waterfalls and forest
    "grand-prismatic-spring",  # unusual landscape
    "lake-hillier",  # pink lake
    "skogafoss",  # waterfall
    "antelope-canyon",  # unusual landscape
]


def _saved_ids(user):
    if not user.is_authenticated:
        return set()
    return set(user.saved_destinations.values_list("destination_id", flat=True))


def _feed_context(request):
    """Apply Explore's filters (D5, D18) and return the template context."""
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    if category not in Destination.Category.values:
        category = ""
    sort = request.GET.get("sort", DEFAULT_SORT)
    if sort not in SORTS:
        sort = DEFAULT_SORT

    qs = Destination.objects.published()
    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(region__icontains=q)
            | Q(country__icontains=q)
            | Q(description__icontains=q)
        )
    if category:
        qs = qs.filter(category=category)
    qs = qs.order_by(*SORTS[sort][1])

    page_obj = Paginator(qs, PAGE_SIZE).get_page(request.GET.get("page"))

    # Query string without "page", reused by Load more, pagination and chips.
    filters = {k: v for k, v in (("q", q), ("category", category)) if v}
    if sort != DEFAULT_SORT:
        filters["sort"] = sort
    base_query = urlencode(filters)
    chip_query = urlencode({k: v for k, v in filters.items() if k != "category"})

    return {
        "page_obj": page_obj,
        "q": q,
        "category": category,
        "sort": sort,
        "sorts": [(key, label) for key, (label, _) in SORTS.items()],
        "categories": [c for c in Destination.Category.choices if c[0] != "other"],
        "base_query": base_query,
        "page_prefix": f"?{base_query}&page=" if base_query else "?page=",
        "chip_prefix": f"?{chip_query}&" if chip_query else "?",
        "tools_open": bool(q) or sort != DEFAULT_SORT,
        "saved_ids": _saved_ids(request.user),
        "next_url": request.get_full_path(),
    }


def home(request):
    published = Destination.objects.published().order_by("-created_at", "-pk")
    collections = []
    for key, title, blurb, rule in COLLECTIONS:
        destinations = list(published.filter(rule)[:ROW_SIZE])
        if destinations:  # an empty row would only show two dead arrows
            collections.append(
                {"key": key, "title": title, "blurb": blurb, "destinations": destinations}
            )
    by_slug = {d.slug: d for d in published.filter(slug__in=HERO_SLUGS).exclude(image_url="")}
    return render(
        request,
        "home.html",
        {
            "collections": collections,
            "hero_slides": [by_slug[s] for s in HERO_SLUGS if s in by_slug],
            "categories": [c for c in Destination.Category.choices if c[0] != "other"],
            "saved_ids": _saved_ids(request.user),
            "next_url": request.get_full_path(),
        },
    )


@vary_on_headers("HX-Request", "HX-Target")
def explore(request):
    context = _feed_context(request)
    if request.htmx and request.htmx.target == "load-more":
        return render(request, "destinations/partials/feed_block.html", context)
    if request.htmx:
        return render(request, "destinations/partials/feed.html", context)
    return render(request, "destinations/explore.html", context)


def detail(request, slug):
    destination = get_object_or_404(Destination, slug=slug)
    if not destination.is_published and not request.user.is_staff:
        raise Http404("No destination found.")
    return render(
        request,
        "destinations/detail.html",
        {
            "destination": destination,
            "saved_ids": _saved_ids(request.user),
            "next_url": request.get_full_path(),
            # Only the user's own trips are offered (D4); trips app owns the add-stop rules.
            "user_trips": request.user.itineraries.all() if request.user.is_authenticated else [],
        },
    )


@require_POST
@login_required
def toggle_save(request, pk):
    """Save or unsave (D4, D11). Unsaving always works; saving requires a published destination."""
    existing = SavedDestination.objects.filter(user=request.user, destination_id=pk).first()
    if existing:
        destination = existing.destination
        existing.delete()
    else:
        destination = get_object_or_404(Destination.objects.published(), pk=pk)
        SavedDestination.objects.get_or_create(user=request.user, destination=destination)

    if request.htmx:
        return render(
            request,
            "destinations/partials/save_button.html",
            {
                "destination": destination,
                "saved_ids": _saved_ids(request.user),
                "next_url": request.POST.get("next", ""),
            },
        )
    next_url = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(next_url)
    return redirect(destination)


@login_required
def saved(request):
    saves = request.user.saved_destinations.select_related("destination")
    return render(
        request,
        "destinations/saved.html",
        {
            "saves": saves,
            "saved_ids": _saved_ids(request.user),
            "next_url": request.get_full_path(),
        },
    )
