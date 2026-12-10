"""Pure mapping between OpenTripMap data and Destination fields (D7, per the catalog)."""

from decimal import Decimal, InvalidOperation

from destinations.models import Destination

C = Destination.Category

SEARCH_KINDS = {
    C.NATIONAL_PARK: "national_parks",
    C.BEACH: "beaches",
    C.WATERFALL: "waterfalls",
    C.HOT_SPRING: "hot_springs,geysers",
    C.MOUNTAIN: "mountain_peaks,volcanoes",
    C.LAKE: "crater_lakes,rift_lakes,salt_lakes,other_lakes,lagoons",
    C.CAVE: "caves",
    C.LANDMARK: "monuments_and_memorials,historic_architecture,towers,bridges,lighthouses",
}
ANY_KINDS = "natural,architecture,historic"

# Most specific first; the first match wins (docs/research/opentripmap.md).
PRECEDENCE = [
    (C.HOT_SPRING, {"hot_springs", "geysers", "natural_springs"}),
    (C.WATERFALL, {"waterfalls"}),
    (C.CAVE, {"caves"}),
    (C.LAKE, {"crater_lakes", "rift_lakes", "salt_lakes", "other_lakes", "lagoons"}),
    (C.BEACH, {"beaches"}),
    (C.MOUNTAIN, {"mountain_peaks", "volcanoes"}),
    (C.NATIONAL_PARK, {"national_parks"}),
    (
        C.LANDMARK,
        {
            "monuments_and_memorials",
            "monuments",
            "historic_architecture",
            "architecture",
            "towers",
            "bridges",
            "lighthouses",
            "historic",
        },
    ),
]


class ImportRejected(ValueError):
    """The place data can't become a Destination; the message says why."""


def kinds_for_category(category):
    return SEARCH_KINDS.get(category, ANY_KINDS)


def category_for_kinds(kinds):
    found = {k.strip() for k in (kinds or "").split(",") if k.strip()}
    if any(k.endswith("_beaches") for k in found):
        found.add("beaches")
    for category, wanted in PRECEDENCE:
        if found & wanted:
            return category.value
    return C.OTHER.value


def _http_url(value, max_length=500):
    value = str(value or "").strip()
    if value.startswith(("http://", "https://")) and len(value) <= max_length:
        return value
    return ""


def _coordinate(point, key, limit):
    try:
        value = Decimal(str(point[key]))
    except KeyError, TypeError, InvalidOperation:
        raise ImportRejected(f"missing or invalid {key}") from None
    if not value.is_finite() or not -limit <= value <= limit:
        raise ImportRejected(f"{key} out of range")
    return value.quantize(Decimal("0.000001"))  # the model stores 6 decimal places


def destination_fields_from_detail(detail, country):
    if not isinstance(detail, dict):
        raise ImportRejected("the response wasn't a place object")
    xid = str(detail.get("xid") or "").strip()
    name = str(detail.get("name") or "").strip()[:200]
    if not xid:
        raise ImportRejected("the place has no id")
    if not name:
        raise ImportRejected("the place has no name")
    point = detail.get("point")
    if not isinstance(point, dict):
        raise ImportRejected("the place has no coordinates")

    extracts = detail.get("wikipedia_extracts")
    info = detail.get("info")
    description = (extracts.get("text") if isinstance(extracts, dict) else "") or (
        info.get("descr") if isinstance(info, dict) else ""
    )
    preview = detail.get("preview")
    image_url = _http_url(preview.get("source")) if isinstance(preview, dict) else ""
    return {
        "otm_xid": xid,
        "name": name,
        "category": category_for_kinds(detail.get("kinds")),
        "country": (str(country or "").strip() or "Unknown")[:100],
        "region": "",  # not in the API response; the admin fills it in during review
        "latitude": _coordinate(point, "lat", 90),
        "longitude": _coordinate(point, "lon", 180),
        "description": str(description or "").strip(),
        "image_url": image_url,
        # Pre-filled so the reviewer knows the photo's origin; they verify the license (D12).
        "image_credit": "Image via OpenTripMap preview. Verify the license before publishing."
        if image_url
        else "",
        "external_url": _http_url(detail.get("wikipedia"))
        or _http_url(detail.get("url"))
        or _http_url(detail.get("otm")),
    }
