"""seed_destinations management command (D14)."""

import json
import tempfile
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.core.management import CommandError, call_command
from django.test import TestCase

from accounts.models import User
from destinations.models import Destination

from .factories import make_destination

REAL_SEED = Path(settings.BASE_DIR) / "destinations" / "seed" / "destinations.json"


def record(slug="zion", **overrides):
    data = {
        "slug": slug,
        "name": slug.title(),
        "category": "national_park",
        "country": "United States",
        "region": "Utah",
        "description": "Sandstone cliffs.",
        "latitude": 37.3,
        "longitude": -113.0,
        "image_url": "https://upload.wikimedia.org/a.jpg",
        "image_credit": "Photo: A · CC BY-SA 3.0 · via Wikimedia Commons",
        "external_url": "https://en.wikipedia.org/wiki/Zion_National_Park",
        "climate": "warm",
    }
    data.update(overrides)
    return data


class SeedCommandTests(TestCase):
    def test_climate_is_loaded_and_validated(self):
        self.run_seed([record()])
        self.assertEqual(Destination.objects.get(slug="zion").climate, "warm")
        with self.assertRaises(CommandError):
            self.run_seed([record("bad", climate="balmy")])

    def run_seed(self, records, *args):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            f.write(records if isinstance(records, str) else json.dumps(records))
        out = StringIO()
        call_command("seed_destinations", "--file", f.name, *args, stdout=out, stderr=out)
        return out.getvalue()

    def test_first_run_creates_published_seed_records(self):
        out = self.run_seed([record("zion"), record("fuji", category="mountain")])
        self.assertEqual(Destination.objects.count(), 2)
        self.assertTrue(
            all(d.source == "seed" and d.is_published for d in Destination.objects.all())
        )
        self.assertIn("Created 2", out)

    def test_file_order_is_feed_order(self):
        self.run_seed([record("first"), record("second"), record("third")])
        newest_first = list(
            Destination.objects.order_by("-created_at", "-pk").values_list("slug", flat=True)
        )
        self.assertEqual(newest_first, ["first", "second", "third"])

    def test_repeat_run_creates_no_duplicates(self):
        self.run_seed([record()])
        out = self.run_seed([record()])
        self.assertEqual(Destination.objects.count(), 1)
        self.assertIn("Created 0", out)
        self.assertIn("Unchanged 1", out)

    def test_default_run_preserves_admin_edits(self):
        self.run_seed([record()])
        Destination.objects.filter(slug="zion").update(
            description="Edited by admin", is_published=False
        )
        self.run_seed([record(description="File text")])
        d = Destination.objects.get(slug="zion")
        self.assertEqual(d.description, "Edited by admin")
        self.assertFalse(d.is_published)

    def test_update_flag_updates_seed_records_but_not_publication(self):
        self.run_seed([record(), record("fuji")])
        Destination.objects.filter(slug="zion").update(is_published=False)
        out = self.run_seed([record(description="New text"), record("fuji")], "--update")
        d = Destination.objects.get(slug="zion")
        self.assertEqual(d.description, "New text")
        self.assertFalse(d.is_published)
        self.assertIn("Updated 1", out)
        self.assertIn("Unchanged 1", out)

    def test_update_never_touches_imported_records(self):
        imported = make_destination(
            slug="zion", source="opentripmap", otm_xid="N1", description="From OTM"
        )
        out = self.run_seed([record(description="File text")], "--update")
        imported.refresh_from_db()
        self.assertEqual(imported.description, "From OTM")
        self.assertIn("Skipped 1", out)
        self.assertEqual(Destination.objects.count(), 1)

    def test_default_run_with_imported_slug_creates_no_duplicate(self):
        make_destination(slug="zion", source="opentripmap", otm_xid="N1")
        self.run_seed([record()])
        self.assertEqual(Destination.objects.count(), 1)

    def test_duplicate_slugs_in_file_rejected_atomically(self):
        with self.assertRaisesMessage(CommandError, "duplicate slug"):
            self.run_seed([record("a"), record("b"), record("a")])
        self.assertEqual(Destination.objects.count(), 0)

    def test_invalid_records_rejected_atomically_listing_problems(self):
        bad = [
            record("ok"),
            record("bad-cat", category="volcano"),
            record("bad-lat", latitude=95),
            record("bad-url", image_url="javascript:alert(1)"),
            record("blank", description="  "),
        ]
        missing = record("missing")
        del missing["country"]
        with self.assertRaises(CommandError) as ctx:
            self.run_seed(bad + [missing])
        message = str(ctx.exception)
        for slug in ["bad-cat", "bad-lat", "bad-url", "blank", "missing"]:
            self.assertIn(slug, message)
        self.assertEqual(Destination.objects.count(), 0)

    def test_malformed_json_and_wrong_shape(self):
        for content in ["{not json", json.dumps({"slug": "x"})]:
            with self.assertRaises(CommandError):
                self.run_seed(content)
        self.assertEqual(Destination.objects.count(), 0)

    def test_never_creates_users(self):
        self.run_seed([record()])
        self.assertEqual(User.objects.count(), 0)


class RealSeedFileTests(TestCase):
    def test_real_seed_file_is_valid_and_complete(self):
        call_command("seed_destinations", stdout=StringIO())
        qs = Destination.objects.all()
        self.assertTrue(20 <= qs.count() <= 30)
        self.assertEqual(
            set(qs.values_list("category", flat=True)) - {"other"},
            {c for c in Destination.Category.values if c != "other"},
        )
        self.assertTrue(qs.filter(country="United States").exists())
        self.assertTrue(qs.exclude(country="United States").exists())
        for d in qs:
            self.assertTrue(d.image_url.startswith("https://"), d.slug)
            self.assertTrue(d.image_credit.strip(), d.slug)
            self.assertTrue(d.description.strip(), d.slug)
            self.assertIn(d.climate, Destination.Climate.values, d.slug)
        # Every home collection has enough seed places to fill a row (D19).
        self.assertGreaterEqual(qs.filter(climate="warm").count(), 5)
        self.assertGreaterEqual(qs.filter(climate="cold").count(), 5)

    def test_real_seed_file_contains_no_secrets_or_accounts(self):
        text = REAL_SEED.read_text(encoding="utf-8").lower()
        for word in ["password", "apikey", "api_key", "username"]:
            self.assertNotIn(word, text)
