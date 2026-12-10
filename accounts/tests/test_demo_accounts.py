"""create_demo_accounts: local-only, idempotent, never overwrites real users (D20, amends D14)."""

from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from accounts.models import User
from accounts.tests.factories import make_user
from destinations.models import Destination, SavedDestination
from trips.models import Itinerary, ItineraryItem

DEMO_PASSWORD = "Explore-Demo-2026!"
STAFF_PASSWORD = "Import-Staff-2026!"


def run(*args):
    out = StringIO()
    call_command("create_demo_accounts", *args, stdout=out, stderr=out)
    return out.getvalue()


@override_settings(DEBUG=True)
class DemoAccountTests(TestCase):
    def setUp(self):
        call_command("seed_destinations", stdout=StringIO())

    def test_creates_regular_and_staff_accounts(self):
        out = run()
        demo = User.objects.get(username="demo")
        staff = User.objects.get(username="demo-staff")
        self.assertTrue(demo.check_password(DEMO_PASSWORD))
        self.assertFalse(demo.is_staff)
        self.assertTrue(staff.check_password(STAFF_PASSWORD))
        self.assertTrue(staff.is_staff)
        self.assertFalse(staff.is_superuser)
        self.assertTrue(staff.has_perm("destinations.change_destination"))
        self.assertIn("Created demo", out)

    def test_regular_account_has_saves_and_a_sample_trip(self):
        run()
        demo = User.objects.get(username="demo")
        self.assertGreaterEqual(SavedDestination.objects.filter(user=demo).count(), 3)
        trip = Itinerary.objects.get(user=demo)
        self.assertIsNotNone(trip.length)
        items = ItineraryItem.objects.filter(itinerary=trip)
        self.assertGreaterEqual(items.count(), 3)
        self.assertTrue(items.filter(day_number__isnull=False).exists())
        for item in items:
            item.full_clean()  # every sample stop obeys the day rules

    def test_idempotent(self):
        run()
        counts = (
            User.objects.count(),
            SavedDestination.objects.count(),
            Itinerary.objects.count(),
            ItineraryItem.objects.count(),
        )
        out = run()
        self.assertEqual(
            counts,
            (
                User.objects.count(),
                SavedDestination.objects.count(),
                Itinerary.objects.count(),
                ItineraryItem.objects.count(),
            ),
        )
        self.assertIn("already exists", out)

    def test_never_overwrites_existing_users(self):
        real = make_user("demo")  # someone already uses this name
        real.set_password("their-own-password-1")
        real.save()
        run()
        real.refresh_from_db()
        self.assertTrue(real.check_password("their-own-password-1"))
        self.assertFalse(Itinerary.objects.filter(user=real).exists())
        self.assertFalse(SavedDestination.objects.filter(user=real).exists())
        self.assertTrue(User.objects.filter(username="demo-staff").exists())

    def test_needs_seed_data_first(self):
        Destination.objects.all().delete()
        with self.assertRaises(CommandError):
            run()
        self.assertFalse(User.objects.exists())


class DemoAccountSafetyTests(TestCase):
    @override_settings(DEBUG=False)
    def test_refuses_outside_local_development(self):
        with self.assertRaises(CommandError) as ctx:
            run()
        self.assertIn("local development", str(ctx.exception))
        self.assertFalse(User.objects.exists())

    def test_seed_destinations_still_creates_no_users(self):
        call_command("seed_destinations", stdout=StringIO())
        self.assertFalse(User.objects.exists())
