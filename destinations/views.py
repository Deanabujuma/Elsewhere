from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.decorators.vary import vary_on_headers

from .forms import ReviewForm
from .models import Destination, Review, SavedDestination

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


SAVE_VARIANTS = ("icon", "pill")  # card heart vs. labeled button (D23); both share one partial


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
    climate = request.GET.get("climate", "")
    if climate not in Destination.Climate.values:
        climate = ""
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
    if climate:
        qs = qs.filter(climate=climate)
    qs = qs.order_by(*SORTS[sort][1])

    page_obj = Paginator(qs, PAGE_SIZE).get_page(request.GET.get("page"))

    # Query string without "page", reused by Load more, pagination and chips.
    filters = {k: v for k, v in (("q", q), ("climate", climate), ("category", category)) if v}
    if sort != DEFAULT_SORT:
        filters["sort"] = sort
    base_query = urlencode(filters)
    chip_query = urlencode({k: v for k, v in filters.items() if k != "category"})

    return {
        "page_obj": page_obj,
        "q": q,
        "category": category,
        "climate": climate,
        "climates": Destination.Climate.choices,
        "sort": sort,
        "sorts": [(key, label) for key, (label, _) in SORTS.items()],
        "categories": [c for c in Destination.Category.choices if c[0] != "other"],
        "base_query": base_query,
        "page_prefix": f"?{base_query}&page=" if base_query else "?page=",
        "chip_prefix": f"?{chip_query}&" if chip_query else "?",
        "tools_open": bool(q) or bool(climate) or sort != DEFAULT_SORT,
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
            "climates": Destination.Climate.choices,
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


def _detail_context(request, destination):
    return {
        "destination": destination,
        "saved_ids": _saved_ids(request.user),
        "next_url": request.get_full_path(),
        # Only the user's own trips are offered (D4); trips app owns the add-stop rules.
        "user_trips": request.user.itineraries.all() if request.user.is_authenticated else [],
    }


def rating_distribution(destination):
    """Average, count, and five bars (5 to 1 stars) from the destination's real reviews (D23).

    One grouped query. Each bar's percentage is rounded on its own, half up, so the five can
    total 99-101%: every bar stays faithful to its own count. No reviews → average None.
    """
    counts = dict(
        destination.reviews.values_list("rating").annotate(n=Count("pk")).values_list("rating", "n")
    )
    total = sum(counts.values())
    rows = []
    for stars in range(5, 0, -1):
        n = counts.get(stars, 0)
        percent = (n * 200 + total) // (2 * total) if total else 0  # integer half-up rounding
        rows.append({"stars": stars, "count": n, "percent": percent})
    average = sum(s * n for s, n in counts.items()) / total if total else None
    return {"count": total, "average": average, "rows": rows}


def _review_context(
    request, destination, form=None, editing=False, status="", error="", compose=False
):
    """Everything the Traveler Experiences section needs (D22, D23). Anyone can read reviews."""
    reviews = list(destination.reviews.select_related("user"))
    dist = rating_distribution(destination)
    own = None
    if request.user.is_authenticated:
        own = next((r for r in reviews if r.user_id == request.user.pk), None)
        if form is None and (own is None or editing):
            form = ReviewForm(instance=own if editing else None)
    return {
        "destination": destination,
        "reviews": reviews,
        "review_count": dist["count"],
        "review_avg": dist["average"],
        "review_avg_stars": round(dist["average"]) if dist["average"] else 0,
        "rating_rows": dist["rows"],
        # The review modal opens itself when editing, after a validation error, or for
        # ?review=new (the no-JavaScript route to the form).
        "review_dialog_open": bool(form is not None and (editing or form.is_bound or compose)),
        "own_review": own,
        "review_form": form,
        "editing": editing,
        "review_status": status,
        "review_error": error,
    }


def detail(request, slug):
    destination = get_object_or_404(Destination, slug=slug)
    if not destination.is_published and not request.user.is_staff:
        raise Http404("No destination found.")
    compose = request.GET.get("review") == "new"
    context = _detail_context(request, destination) | _review_context(
        request, destination, compose=compose
    )
    return render(request, "destinations/detail.html", context)


def quick_view(request, slug):
    """Card pop-up (D23): the same visibility rule as the detail page. Without HTMX → full page."""
    destination = get_object_or_404(Destination, slug=slug)
    if not destination.is_published and not request.user.is_staff:
        raise Http404("No destination found.")
    if not request.htmx:
        return redirect(destination)
    return render(
        request,
        "destinations/partials/quick_view.html",
        {
            "destination": destination,
            "saved_ids": _saved_ids(request.user),
            "next_url": destination.get_absolute_url(),
        },
    )


def _reviews_response(request, destination, **review_kwargs):
    """HTMX → the reviews section only; otherwise the full page (forms) or a redirect (D7)."""
    context = _review_context(request, destination, **review_kwargs)
    if request.htmx:
        return render(request, "destinations/partials/reviews.html", context)
    if review_kwargs.get("editing") or review_kwargs.get("form") is not None:
        context = _detail_context(request, destination) | context
        return render(request, "destinations/detail.html", context)
    if review_kwargs.get("error"):
        messages.error(request, review_kwargs["error"])
    elif review_kwargs.get("status"):
        messages.success(request, review_kwargs["status"])
    return redirect(destination.get_absolute_url() + "#reviews")


@require_POST
@login_required
def review_create(request, slug):
    """Reviews are written only on published destinations, by the signed-in user (D11, D22)."""
    destination = get_object_or_404(Destination.objects.published(), slug=slug)
    if Review.objects.filter(user=request.user, destination=destination).exists():
        return _reviews_response(
            request,
            destination,
            error="You've already reviewed this place. Edit your review instead.",
        )
    form = ReviewForm(request.POST, instance=Review(user=request.user, destination=destination))
    if not form.is_valid():
        return _reviews_response(request, destination, form=form)
    try:
        with transaction.atomic():
            form.save()
    except IntegrityError:  # a double-submit raced past the check above
        return _reviews_response(
            request,
            destination,
            error="You've already reviewed this place. Edit your review instead.",
        )
    return _reviews_response(request, destination, status="Thanks for sharing your review.")


@login_required
def review_edit(request, slug):
    """Only the author's own review is ever loaded, so another user's review is a 404."""
    destination = get_object_or_404(Destination.objects.published(), slug=slug)
    review = get_object_or_404(Review, destination=destination, user=request.user)
    if request.method == "POST":
        form = ReviewForm(request.POST, instance=review)
        if form.is_valid():
            form.save()
            return _reviews_response(request, destination, status="Your review was updated.")
        return _reviews_response(request, destination, form=form, editing=True)
    return _reviews_response(request, destination, editing=True)


@require_POST
@login_required
def review_delete(request, slug):
    """Uses the user's own row, not the published queryset, so deleting always works (D11)."""
    review = get_object_or_404(
        Review.objects.select_related("destination"), destination__slug=slug, user=request.user
    )
    destination = review.destination
    review.delete()
    if not destination.is_published and not request.user.is_staff:
        messages.success(request, "Your review was deleted.")
        return redirect("destinations:explore")
    return _reviews_response(request, destination, status="Your review was deleted.")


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
        variant = request.POST.get("variant")
        return render(
            request,
            "destinations/partials/save_button.html",
            {
                "destination": destination,
                "saved_ids": _saved_ids(request.user),
                "next_url": request.POST.get("next", ""),
                "variant": variant if variant in SAVE_VARIANTS else "icon",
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
