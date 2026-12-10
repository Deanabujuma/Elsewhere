"""Staff import page: permissions, HTMX search, import, friendly errors (D2, D7 #18–23)."""

import responses
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.tests.factories import make_user
from destinations.models import Destination
from destinations.tests.factories import make_destination

from .fixtures import DETAIL_FULL, GEONAME_OK, GEONAME_URL, RADIUS_OK, RADIUS_URL, xid_url

KEY = "secret-test-key-9f8e"
SEARCH = reverse("importer:search")
IMPORT = reverse("importer:import_place")
HTMX = {"HTTP_HX_REQUEST": "true"}
QUERY = {"location": "Reykjavik", "category": "waterfall", "radius": "50"}


@override_settings(OPENTRIPMAP_API_KEY=KEY)
class PermissionTests(TestCase):
    def test_anonymous_redirected_to_login(self):
        for response in (self.client.get(SEARCH), self.client.post(IMPORT, {"xid": "N123"})):
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse("accounts:login"), response.url)

    def test_non_staff_forbidden(self):
        self.client.force_login(make_user("alice"))
        self.assertEqual(self.client.get(SEARCH).status_code, 403)
        self.assertEqual(self.client.post(IMPORT, {"xid": "N123"}).status_code, 403)
        self.assertFalse(Destination.objects.exists())


@override_settings(OPENTRIPMAP_API_KEY=KEY)
class StaffSearchTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client.force_login(make_user("boss", staff=True))

    def test_empty_page_makes_no_call(self):
        with responses.RequestsMock() as rsps:
            response = self.client.get(SEARCH)
            self.assertEqual(len(rsps.calls), 0)
        self.assertTemplateUsed(response, "importer/search.html")

    @responses.activate
    def test_htmx_results_show_import_and_already_imported(self):
        responses.get(GEONAME_URL, json=GEONAME_OK)
        responses.get(RADIUS_URL, json=RADIUS_OK)
        make_destination(
            name="Hot Pot", source="opentripmap", otm_xid="W456", is_published=False, description=""
        )
        response = self.client.get(SEARCH, QUERY, **HTMX)
        self.assertTemplateUsed(response, "importer/partials/results.html")
        self.assertNotContains(response, "<html")
        self.assertContains(response, "Elliðaárfoss")
        self.assertContains(response, "Already imported")
        self.assertContains(response, 'value="N123"')
        self.assertNotContains(response, 'value="W456"')
        self.assertContains(response, "4.3 km")
        self.assertNotContains(response, KEY)

    @responses.activate
    def test_full_page_includes_results(self):
        responses.get(GEONAME_URL, json=GEONAME_OK)
        responses.get(RADIUS_URL, json=RADIUS_OK)
        response = self.client.get(SEARCH, QUERY)
        self.assertTemplateUsed(response, "importer/search.html")
        self.assertContains(response, "Elliðaárfoss")

    def test_invalid_form_makes_no_call(self):
        with responses.RequestsMock() as rsps:
            response = self.client.get(SEARCH, {"location": "", "radius": "999"}, **HTMX)
            self.assertEqual(len(rsps.calls), 0)
        self.assertEqual(response.status_code, 200)

    def test_each_error_is_friendly_never_500(self):
        cases = [
            ({"status": 404, "json": {"error": "not found"}}, "Location not found"),
            ({"status": 503}, "unavailable"),
            ({"status": 429}, "Too many requests"),
            ({"status": 401}, "API key"),
            ({"body": "not json"}, "couldn"),
        ]
        for kwargs, text in cases:
            cache.clear()
            with responses.RequestsMock() as rsps:
                rsps.get(GEONAME_URL, **kwargs)
                response = self.client.get(SEARCH, QUERY, **HTMX)
            self.assertEqual(response.status_code, 200, text)
            self.assertContains(response, text)
            self.assertNotContains(response, KEY)

    @override_settings(OPENTRIPMAP_API_KEY="")
    def test_not_configured(self):
        with responses.RequestsMock() as rsps:
            response = self.client.get(SEARCH, QUERY, **HTMX)
            self.assertEqual(len(rsps.calls), 0)
        self.assertContains(response, "not configured")


@override_settings(OPENTRIPMAP_API_KEY=KEY)
class StaffImportTests(TestCase):
    def setUp(self):
        self.client.force_login(make_user("boss", staff=True))

    @responses.activate
    def test_htmx_import_returns_imported_row(self):
        responses.get(xid_url("N123"), json=DETAIL_FULL)
        response = self.client.post(IMPORT, {"xid": "N123", "country": "IS"}, **HTMX)
        self.assertTemplateUsed(response, "importer/partials/row.html")
        d = Destination.objects.get(otm_xid="N123")
        self.assertFalse(d.is_published)
        self.assertContains(response, "Imported")
        self.assertContains(response, reverse("admin:destinations_destination_change", args=[d.pk]))

    @responses.activate
    def test_non_htmx_import_redirects_with_message(self):
        responses.get(xid_url("N123"), json=DETAIL_FULL)
        response = self.client.post(IMPORT, {"xid": "N123", "country": "IS"}, follow=True)
        self.assertRedirects(response, SEARCH)
        self.assertContains(response, "Imported Elliðaárfoss as a draft")

    def test_duplicate_import_shows_already_imported_without_call(self):
        make_destination(source="opentripmap", otm_xid="N123")
        with responses.RequestsMock() as rsps:
            response = self.client.post(IMPORT, {"xid": "N123", "country": "IS"}, **HTMX)
            self.assertEqual(len(rsps.calls), 0)
        self.assertContains(response, "Already imported")
        self.assertEqual(Destination.objects.count(), 1)

    @responses.activate
    def test_api_error_during_import(self):
        responses.get(xid_url("N123"), status=429)
        response = self.client.post(IMPORT, {"xid": "N123", "country": "IS"}, **HTMX)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Too many requests")
        self.assertFalse(Destination.objects.exists())

    @responses.activate
    def test_rejected_data_message(self):
        responses.get(xid_url("N123"), json=dict(DETAIL_FULL, name=""))
        response = self.client.post(IMPORT, {"xid": "N123", "country": "IS"}, **HTMX)
        self.assertContains(response, "Couldn")
        self.assertFalse(Destination.objects.exists())

    def test_get_not_allowed_and_blank_xid(self):
        self.assertEqual(self.client.get(IMPORT).status_code, 405)
        with responses.RequestsMock() as rsps:
            response = self.client.post(IMPORT, {"xid": "  "}, **HTMX)
            self.assertEqual(len(rsps.calls), 0)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Destination.objects.exists())
