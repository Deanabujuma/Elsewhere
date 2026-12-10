"""OpenTripMap client: requests, parsing, error mapping (D7 #1–9). Offline via `responses`."""

from unittest import mock
from urllib.parse import parse_qs, urlparse

import requests
import responses
from django.test import SimpleTestCase, override_settings

from importer.services import opentripmap as otm

from .fixtures import (
    DETAIL_FULL,
    DETAIL_MINIMAL,
    GEONAME_OK,
    GEONAME_URL,
    RADIUS_OK,
    RADIUS_URL,
    xid_url,
)

KEY = "test-key-123"


def query(call):
    return {k: v[0] for k, v in parse_qs(urlparse(call.request.url).query).items()}


@override_settings(OPENTRIPMAP_API_KEY=KEY)
class ClientSuccessTests(SimpleTestCase):
    @responses.activate
    def test_geoname(self):
        responses.get(GEONAME_URL, json=GEONAME_OK)
        loc = otm.OpenTripMapClient().geoname("Reykjavik")
        self.assertEqual(
            (loc.name, loc.country, loc.lat, loc.lon), ("Reykjavik", "IS", 64.13548, -21.89541)
        )
        q = query(responses.calls[0])
        self.assertEqual((q["name"], q["apikey"]), ("Reykjavik", KEY))

    @responses.activate
    def test_radius_params_and_unnamed_dropped(self):
        responses.get(RADIUS_URL, json=RADIUS_OK)
        places = otm.OpenTripMapClient().radius(64.1, -21.9, 50, "waterfalls")
        self.assertEqual([p.xid for p in places], ["N123", "W456"])
        self.assertEqual(places[0].dist_km, 4.3)
        q = query(responses.calls[0])
        self.assertEqual(q["format"], "json")
        self.assertEqual(q["limit"], "20")
        self.assertEqual(q["rate"], "2")
        self.assertEqual(q["kinds"], "waterfalls")
        self.assertEqual(q["radius"], "50000")
        self.assertEqual(q["apikey"], KEY)

    @responses.activate
    def test_radius_skips_malformed_items(self):
        responses.get(RADIUS_URL, json=[{"name": "No xid"}, "junk", RADIUS_OK[0]])
        self.assertEqual([p.xid for p in otm.OpenTripMapClient().radius(1, 1, 10, "")], ["N123"])

    @responses.activate
    def test_details_full_and_minimal(self):
        responses.get(xid_url("N123"), json=DETAIL_FULL)
        responses.get(xid_url("W456"), json=DETAIL_MINIMAL)
        client = otm.OpenTripMapClient()
        self.assertEqual(client.details("N123")["xid"], "N123")
        self.assertEqual(client.details("W456")["name"], "Hot Pot")

    @responses.activate
    def test_every_request_uses_timeout(self):
        responses.get(GEONAME_URL, json=GEONAME_OK)
        responses.get(RADIUS_URL, json=RADIUS_OK)
        responses.get(xid_url("N123"), json=DETAIL_FULL)
        client = otm.OpenTripMapClient()
        with mock.patch.object(otm.requests, "get", wraps=requests.get) as spy:
            client.geoname("Reykjavik")
            client.radius(1, 1, 10, "")
            client.details("N123")
        self.assertEqual([c.kwargs["timeout"] for c in spy.call_args_list], [5, 5, 5])


@override_settings(OPENTRIPMAP_API_KEY=KEY)
class ClientFailureTests(SimpleTestCase):
    def assert_raises_for(self, exc, **kwargs):
        with responses.RequestsMock() as rsps:
            rsps.get(GEONAME_URL, **kwargs)
            with self.assertRaises(exc) as ctx:
                otm.OpenTripMapClient().geoname("Reykjavik")
        self.assertNotIn(KEY, ctx.exception.user_message)
        return ctx.exception

    def test_timeout_and_connection_errors(self):
        self.assert_raises_for(otm.Unavailable, body=requests.Timeout("slow"))
        self.assert_raises_for(otm.Unavailable, body=requests.ConnectionError("down"))

    def test_server_errors(self):
        self.assert_raises_for(otm.Unavailable, status=500)
        self.assert_raises_for(otm.Unavailable, status=503)

    def test_rate_limited(self):
        self.assert_raises_for(otm.RateLimited, status=429)

    def test_bad_key(self):
        self.assert_raises_for(otm.NotConfigured, status=401)
        self.assert_raises_for(otm.NotConfigured, status=403)

    def test_not_found_and_bad_request(self):
        self.assert_raises_for(otm.NotFound, status=404, json={"error": "Placename is not found"})
        self.assert_raises_for(otm.BadResponse, status=400)

    def test_invalid_json_and_wrong_shapes(self):
        self.assert_raises_for(otm.BadResponse, body="<html>not json</html>")
        self.assert_raises_for(otm.BadResponse, json=[1, 2, 3])  # list where object expected
        self.assert_raises_for(otm.BadResponse, json={"name": "X", "lat": "north", "lon": 1})
        with responses.RequestsMock() as rsps:
            rsps.get(RADIUS_URL, json={"not": "a list"})
            with self.assertRaises(otm.BadResponse):
                otm.OpenTripMapClient().radius(1, 1, 10, "")

    @override_settings(OPENTRIPMAP_API_KEY="")
    def test_missing_key_makes_no_request(self):
        with responses.RequestsMock() as rsps:  # no URLs registered: any call would fail
            with self.assertRaises(otm.NotConfigured):
                otm.OpenTripMapClient().geoname("Reykjavik")
            self.assertEqual(len(rsps.calls), 0)
