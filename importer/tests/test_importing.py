"""import_place and cached search (D7 #13–17, #24–25)."""

from unittest import mock

import responses
from django.core.cache import cache
from django.test import TestCase, override_settings

from destinations.models import Destination
from destinations.tests.factories import make_destination
from importer.services import importing
from importer.services import opentripmap as otm
from importer.services.mapping import ImportRejected

from .fixtures import (
    DETAIL_FULL,
    DETAIL_MINIMAL,
    GEONAME_OK,
    GEONAME_URL,
    RADIUS_OK,
    RADIUS_URL,
    xid_url,
)


@override_settings(OPENTRIPMAP_API_KEY="k")
class ImportPlaceTests(TestCase):
    @responses.activate
    def test_creates_unpublished_draft(self):
        responses.get(xid_url("N123"), json=DETAIL_FULL)
        d, created = importing.import_place("N123", "IS")
        self.assertTrue(created)
        d.refresh_from_db()
        self.assertEqual(d.source, Destination.Source.OPENTRIPMAP)
        self.assertFalse(d.is_published)
        self.assertEqual((d.otm_xid, d.name, d.category), ("N123", "Elliðaárfoss", "waterfall"))
        self.assertTrue(d.slug)
        self.assertFalse(Destination.objects.published().exists())

    @responses.activate
    def test_duplicate_makes_no_api_call(self):
        existing = make_destination(source="opentripmap", otm_xid="N123")
        d, created = importing.import_place("N123", "IS")
        self.assertFalse(created)
        self.assertEqual(d, existing)
        self.assertEqual(len(responses.calls), 0)
        self.assertEqual(Destination.objects.count(), 1)

    @responses.activate
    def test_race_integrity_error_treated_as_duplicate(self):
        """Another request imported the xid after our duplicate check: the DB constraint wins."""
        responses.get(xid_url("N123"), json=DETAIL_FULL)
        winner = make_destination(name="Winner", source="opentripmap", otm_xid="N123")
        real_filter = Destination.objects.filter

        def filter_missing_the_race(*args, **kwargs):
            if "otm_xid" in kwargs:  # the early duplicate check doesn't see the winner yet
                return Destination.objects.none()
            return real_filter(*args, **kwargs)

        with mock.patch.object(Destination.objects, "filter", side_effect=filter_missing_the_race):
            d, created = importing.import_place("N123", "IS")
        self.assertFalse(created)
        self.assertEqual(d.pk, winner.pk)
        self.assertEqual(Destination.objects.count(), 1)

    @responses.activate
    def test_invalid_detail_rejected_nothing_saved(self):
        responses.get(xid_url("W456"), json=dict(DETAIL_MINIMAL, point={"lat": 95, "lon": 0}))
        with self.assertRaises(ImportRejected):
            importing.import_place("W456", "IS")
        self.assertFalse(Destination.objects.exists())

    @responses.activate
    def test_api_error_nothing_saved(self):
        responses.get(xid_url("N123"), status=503)
        with self.assertRaises(otm.Unavailable):
            importing.import_place("N123", "IS")
        self.assertFalse(Destination.objects.exists())

    def test_blank_xid_rejected_without_call(self):
        with responses.RequestsMock() as rsps:
            with self.assertRaises(ImportRejected):
                importing.import_place("  ", "IS")
            self.assertEqual(len(rsps.calls), 0)


@override_settings(OPENTRIPMAP_API_KEY="k")
class SearchCacheTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_same_search_cached_different_radius_not(self):
        with responses.RequestsMock() as rsps:
            rsps.get(GEONAME_URL, json=GEONAME_OK)
            rsps.get(RADIUS_URL, json=RADIUS_OK)
            first = importing.search_places("Reykjavik", "waterfall", 50)
            importing.search_places("  reykjavik ", "waterfall", 50)
            self.assertEqual(len(rsps.calls), 2)
            importing.search_places("Reykjavik", "waterfall", 10)
            self.assertEqual(len(rsps.calls), 3)  # geoname cached; new radius call
        self.assertEqual(first.location.country, "IS")
        self.assertEqual([p.name for p in first.places], ["Elliðaárfoss", "Hot Pot"])
        self.assertEqual(first.places[0].category, "waterfall")

    def test_errors_not_cached(self):
        with responses.RequestsMock() as rsps:
            rsps.get(GEONAME_URL, status=503)
            with self.assertRaises(otm.Unavailable):
                importing.search_places("Reykjavik", "", 50)
        with responses.RequestsMock() as rsps:
            rsps.get(GEONAME_URL, json=GEONAME_OK)
            rsps.get(RADIUS_URL, json=RADIUS_OK)
            importing.search_places("Reykjavik", "", 50)
            self.assertEqual(len(rsps.calls), 2)
