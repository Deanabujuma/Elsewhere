"""OpenTripMap response fixtures.

# synthesized from openapi.en.json
No API key was available, so these follow the official spec (docs/research/opentripmap.md),
not recorded traffic.
Replace them with scrubbed live recordings (no apikey) once the live checklist has been run.
"""

BASE = "https://api.opentripmap.com/0.1/en/places/"
GEONAME_URL = BASE + "geoname"
RADIUS_URL = BASE + "radius"


def xid_url(xid):
    return f"{BASE}xid/{xid}"


GEONAME_OK = {
    "name": "Reykjavik",
    "country": "IS",
    "lat": 64.13548,
    "lon": -21.89541,
    "timezone": "Atlantic/Reykjavik",
    "population": 118918,
    "partial_match": False,
}

RADIUS_OK = [
    {
        "xid": "N123",
        "name": "Elliðaárfoss",
        "kinds": "natural,waterfalls,interesting_places",
        "dist": 4321.12,
        "point": {"lon": -21.84, "lat": 64.12},
    },
    {
        "xid": "W456",
        "name": "Hot Pot",
        "kinds": "natural,natural_springs,hot_springs",
        "dist": 12001.5,
        "point": {"lon": -21.7, "lat": 64.1},
    },
    {  # unnamed objects are dropped
        "xid": "N789",
        "name": "",
        "kinds": "natural",
        "dist": 50.0,
        "point": {"lon": -21.8, "lat": 64.1},
    },
]

DETAIL_FULL = {
    "xid": "N123",
    "name": "  Elliðaárfoss  ",
    "kinds": "natural,waterfalls,interesting_places",
    "point": {"lon": -21.8412345678, "lat": 64.1198765432},
    "rate": "2",
    "wikipedia": "https://en.wikipedia.org/wiki/Elli%C3%B0a%C3%A1r",
    "url": "https://example.org/falls",
    "otm": "https://opentripmap.com/en/card/N123",
    "preview": {"source": "https://upload.wikimedia.org/x/falls.jpg", "width": 400, "height": 300},
    "wikipedia_extracts": {"title": "Elliðaár", "text": "A river with small falls in the city."},
    "info": {"descr": "Info description."},
}

DETAIL_MINIMAL = {
    "xid": "W456",
    "name": "Hot Pot",
    "kinds": "natural_springs,hot_springs",
    "point": {"lon": -21.7, "lat": 64.1},
}
