"""Destination and SavedDestination model rules (D4, D5, D12, D18)."""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from accounts.tests.factories import make_user
from destinations.models import Destination, SavedDestination

from .factories import make_destination, save_for


class PublishRuleTests(TestCase):
    def test_published_requires_description_in_validation(self):
        for blank in ["", "   "]:
            d = Destination(
                name="X", country="Y", latitude=1, longitude=1, description=blank, is_published=True
            )
            with self.assertRaises(ValidationError) as ctx:
                d.full_clean()
            self.assertIn("description", ctx.exception.message_dict)

    def test_db_constraint_rejects_published_without_description(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Destination.objects.create(
                name="X", slug="x", country="Y", latitude=1, longitude=1, is_published=True
            )

    def test_unpublished_draft_may_have_blank_description(self):
        d = make_destination(description="", is_published=False)
        self.assertFalse(d.is_published)

    def test_whitespace_description_is_stripped_on_save(self):
        d = make_destination(description="  Lovely.  ")
        self.assertEqual(d.description, "Lovely.")

    def test_published_manager_excludes_drafts(self):
        live = make_destination()
        make_destination(is_published=False, description="")
        self.assertEqual(list(Destination.objects.published()), [live])


class FieldValidationTests(TestCase):
    def test_coordinates_out_of_range_rejected(self):
        for lat, lon in [(91, 0), (-91, 0), (0, 181), (0, -181)]:
            d = Destination(name="X", country="Y", description="d", latitude=lat, longitude=lon)
            with self.assertRaises(ValidationError, msg=(lat, lon)):
                d.full_clean()

    def test_db_constraint_rejects_out_of_range_latitude(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Destination.objects.create(
                name="X", slug="x", country="Y", description="d", latitude=95, longitude=0
            )

    def test_only_http_urls_allowed(self):
        for field in ["image_url", "external_url"]:
            for bad in ["javascript:alert(1)", "ftp://example.com/a.jpg"]:
                d = Destination(
                    name="X", country="Y", description="d", latitude=0, longitude=0, **{field: bad}
                )
                with self.assertRaises(ValidationError, msg=(field, bad)):
                    d.full_clean()

    def test_invalid_category_rejected(self):
        d = Destination(name="X", country="Y", description="d", latitude=0, longitude=0)
        d.category = "volcano-ish"
        with self.assertRaises(ValidationError):
            d.full_clean()


class SlugTests(TestCase):
    def test_slug_generated_from_name(self):
        self.assertEqual(make_destination(name="Skógafoss Falls").slug, "skogafoss-falls")

    def test_slug_deduplicated_on_collision(self):
        a = make_destination(name="Blue Lagoon")
        b = make_destination(name="Blue Lagoon")
        c = make_destination(name="Blue Lagoon")
        self.assertEqual(
            [a.slug, b.slug, c.slug], ["blue-lagoon", "blue-lagoon-2", "blue-lagoon-3"]
        )

    def test_explicit_slug_kept(self):
        self.assertEqual(make_destination(slug="my-slug").slug, "my-slug")


class OtmXidTests(TestCase):
    def test_multiple_null_xids_allowed(self):
        make_destination()
        make_destination()
        self.assertEqual(Destination.objects.filter(otm_xid__isnull=True).count(), 2)

    def test_duplicate_xid_rejected_by_db(self):
        make_destination(otm_xid="N123", source=Destination.Source.OPENTRIPMAP)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Destination.objects.create(
                name="Dup", slug="dup", country="Y", latitude=0, longitude=0, otm_xid="N123"
            )

    def test_blank_xid_stored_as_null(self):
        self.assertIsNone(make_destination(otm_xid="").otm_xid)


class ClimateTests(TestCase):
    """Climate drives the Somewhere Warm / Somewhere Cold collections (D19)."""

    def test_climate_optional_and_validated(self):
        self.assertEqual(make_destination().climate, "")
        self.assertEqual(make_destination(climate="warm").climate, "warm")
        with self.assertRaises(ValidationError):
            make_destination(climate="tropical-ish")

    def test_choices(self):
        self.assertEqual(set(Destination.Climate.values), {"warm", "cold", "mild"})


class SavedDestinationModelTests(TestCase):
    def test_duplicate_save_rejected_by_db(self):
        user, d = make_user(), make_destination()
        save_for(user, d)
        with self.assertRaises(IntegrityError), transaction.atomic():
            save_for(user, d)

    def test_destination_with_saves_is_protected(self):
        d = make_destination()
        save_for(make_user(), d)
        with self.assertRaises(ProtectedError):
            d.delete()

    def test_unreferenced_destination_can_be_deleted(self):
        d = make_destination()
        d.delete()
        self.assertFalse(Destination.objects.exists())

    def test_deleting_user_removes_their_saves(self):
        user = make_user()
        save_for(user, make_destination())
        user.delete()
        self.assertFalse(SavedDestination.objects.exists())
