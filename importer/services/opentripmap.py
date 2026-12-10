"""OpenTripMap HTTP client (D7). The ONLY module in Elsewhere that imports `requests`.

Every call uses a 5-second timeout and maps failures to OpenTripMapError subclasses whose
`user_message` is safe to show (it never contains the API key or the request URL).
"""

from dataclasses import dataclass

import requests
from django.conf import settings

BASE_URL = "https://api.opentripmap.com/0.1/en/places/"
TIMEOUT = 5
RESULT_LIMIT = 20


class OpenTripMapError(Exception):
    user_message = "OpenTripMap couldn't complete that request."

    def __init__(self, user_message=None):
        if user_message:
            self.user_message = user_message
        super().__init__(self.user_message)


class NotConfigured(OpenTripMapError):
    user_message = (
        "OpenTripMap is not configured: the API key is missing or invalid. "
        "Set OPENTRIPMAP_API_KEY in .env and restart the server."
    )


class Unavailable(OpenTripMapError):
    user_message = (
        "OpenTripMap is unavailable right now. Try again in a minute. "
        "The rest of Elsewhere keeps working."
    )


class RateLimited(OpenTripMapError):
    user_message = "Too many requests to OpenTripMap. Wait a moment, then try again."


class NotFound(OpenTripMapError):
    user_message = "Location not found. Check the spelling or try a nearby town."


class BadResponse(OpenTripMapError):
    user_message = "OpenTripMap sent a response Elsewhere couldn't read. Try another search."


@dataclass(frozen=True)
class Location:
    name: str
    country: str
    lat: float
    lon: float


@dataclass(frozen=True)
class PlaceSummary:
    xid: str
    name: str
    kinds: str
    dist_km: float


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise BadResponse()
    return float(value)


class OpenTripMapClient:
    def __init__(self, api_key=None):
        self.api_key = (settings.OPENTRIPMAP_API_KEY if api_key is None else api_key).strip()

    def _get(self, path, params, expect):
        if not self.api_key:
            raise NotConfigured()  # fail before any network call
        try:
            response = requests.get(
                BASE_URL + path, params={**params, "apikey": self.api_key}, timeout=TIMEOUT
            )
        except (requests.Timeout, requests.ConnectionError) as exc:
            raise Unavailable() from exc
        except requests.RequestException as exc:
            raise Unavailable() from exc
        status = response.status_code
        if status in (401, 403):
            raise NotConfigured()
        if status == 404:
            raise NotFound()
        if status == 429:
            raise RateLimited()
        if status >= 500:
            raise Unavailable()
        if status != 200:
            raise BadResponse()
        try:
            data = response.json()
        except ValueError as exc:
            raise BadResponse() from exc
        if not isinstance(data, expect):
            raise BadResponse()
        return data

    def geoname(self, name):
        data = self._get("geoname", {"name": name}, dict)
        if "lat" not in data or "lon" not in data:
            raise NotFound()
        return Location(
            name=str(data.get("name") or name),
            country=str(data.get("country") or ""),
            lat=_number(data["lat"]),
            lon=_number(data["lon"]),
        )

    def radius(self, lat, lon, radius_km, kinds):
        params = {
            "lat": lat,
            "lon": lon,
            "radius": int(radius_km) * 1000,
            "rate": 2,
            "format": "json",  # the API default is geojson
            "limit": RESULT_LIMIT,  # the API default is 500
        }
        if kinds:
            params["kinds"] = kinds
        data = self._get("radius", params, list)
        places = []
        for item in data:
            if not isinstance(item, dict):
                continue
            xid, name = str(item.get("xid") or "").strip(), str(item.get("name") or "").strip()
            if not xid or not name:  # unnamed objects are common; skip them
                continue
            dist = item.get("dist")
            dist_km = round(float(dist) / 1000, 1) if isinstance(dist, (int, float)) else 0.0
            places.append(PlaceSummary(xid, name, str(item.get("kinds") or ""), dist_km))
        return places

    def details(self, xid):
        return self._get(f"xid/{xid}", {}, dict)
