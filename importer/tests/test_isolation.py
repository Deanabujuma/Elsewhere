"""Only the importer touches the network (D2 #4, D7 #26–28)."""

import ast
import os
import unittest
from pathlib import Path

import responses
from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from accounts.tests.factories import make_user
from destinations.tests.factories import make_destination
from trips.tests.factories import add_item, make_trip


class NoNetworkOutsideImporterTests(TestCase):
    def test_public_and_user_pages_make_no_http_calls(self):
        d = make_destination()
        user = make_user()
        trip = make_trip(user)
        add_item(trip, d)
        self.client.force_login(user)
        with responses.RequestsMock() as rsps:  # nothing registered: any call would raise
            for url in [
                reverse("home"),
                reverse("destinations:explore"),
                d.get_absolute_url(),
                reverse("destinations:saved"),
                reverse("trips:list"),
                trip.get_absolute_url(),
            ]:
                self.assertEqual(self.client.get(url).status_code, 200, url)
            self.client.post(reverse("destinations:toggle_save", args=[d.pk]))
            self.assertEqual(len(rsps.calls), 0)

    def test_only_the_client_module_imports_requests(self):
        root = Path(settings.BASE_DIR)
        allowed = root / "importer" / "services" / "opentripmap.py"
        offenders = []
        for path in root.rglob("*.py"):
            parts = set(path.relative_to(root).parts)
            if parts & {".venv", "tests", "migrations"} or path == allowed:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):  # real import statements only, not comments/docstrings
                names = (
                    [a.name for a in node.names]
                    if isinstance(node, ast.Import)
                    else [node.module or ""]
                    if isinstance(node, ast.ImportFrom)
                    else []
                )
                if any(n == "requests" or n.startswith("requests.") for n in names):
                    offenders.append(str(path.relative_to(root)))
        self.assertEqual(offenders, [])


@unittest.skipUnless(
    os.environ.get("OPENTRIPMAP_LIVE_TESTS") == "1" and settings.OPENTRIPMAP_API_KEY,
    "Live OpenTripMap smoke test: set OPENTRIPMAP_LIVE_TESTS=1 and an API key to run.",
)
class LiveSmokeTest(TestCase):
    def test_geoname_radius_details(self):
        from importer.services.opentripmap import OpenTripMapClient

        client = OpenTripMapClient()
        loc = client.geoname("Reykjavik")
        places = client.radius(loc.lat, loc.lon, 50, "waterfalls")
        self.assertTrue(places)
        self.assertIn("xid", client.details(places[0].xid))
