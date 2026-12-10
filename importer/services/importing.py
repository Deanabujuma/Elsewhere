"""Search (cached) and import (D7). Views call these and catch OpenTripMapError / ImportRejected."""

import hashlib
from dataclasses import dataclass

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from destinations.models import Destination

from . import mapping
from .opentripmap import Location, OpenTripMapClient

CACHE_SECONDS = 600


@dataclass(frozen=True)
class Result:
    xid: str
    name: str
    category: str
    dist_km: float


@dataclass(frozen=True)
class Search:
    location: Location
    places: list


def _key(*parts):
    raw = "|".join(str(p) for p in parts)
    return "otm:" + hashlib.sha256(raw.encode()).hexdigest()


def search_places(location, category, radius_km, client=None):
    """geoname → radius, each cached 10 minutes. Errors raise and are never cached."""
    client = client or OpenTripMapClient()
    normalized = " ".join(location.lower().split())
    geo_key = _key("geo", normalized)
    loc = cache.get(geo_key)
    if loc is None:
        loc = client.geoname(location.strip())
        cache.set(geo_key, loc, CACHE_SECONDS)
    kinds = mapping.kinds_for_category(category)
    radius_key = _key("radius", loc.lat, loc.lon, radius_km, kinds)
    places = cache.get(radius_key)
    if places is None:
        places = client.radius(loc.lat, loc.lon, radius_km, kinds)
        cache.set(radius_key, places, CACHE_SECONDS)
    results = [
        Result(p.xid, p.name, mapping.category_for_kinds(p.kinds), p.dist_km) for p in places
    ]
    return Search(loc, results)


def import_place(xid, country, client=None):
    """Create an unpublished draft from OpenTripMap. Returns (destination, created).

    A duplicate xid returns the existing record without calling the API.
    """
    xid = (xid or "").strip()
    if not xid:
        raise mapping.ImportRejected("no place id was sent")
    existing = Destination.objects.filter(otm_xid=xid).first()
    if existing:
        return existing, False

    detail = (client or OpenTripMapClient()).details(xid)  # network call outside the transaction
    fields = mapping.destination_fields_from_detail(detail, country)
    fields["otm_xid"] = xid
    destination = Destination(**fields, source=Destination.Source.OPENTRIPMAP, is_published=False)
    try:
        destination.full_clean(validate_unique=False)
        with transaction.atomic():
            destination.save()
    except ValidationError as exc:
        raise mapping.ImportRejected("; ".join(exc.messages)) from exc
    except IntegrityError:
        # Another request imported the same xid between the check and the insert.
        return Destination.objects.get(otm_xid=xid), False
    return destination, True
