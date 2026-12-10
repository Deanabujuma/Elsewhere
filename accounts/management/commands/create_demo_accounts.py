"""Create local demo accounts for evaluating Elsewhere (D20, amends D14).

- Local development only: refuses to run unless DEBUG is on, so the documented passwords
  can never be created on a production deployment.
- Never overwrites: an existing username is left completely unchanged (password, data, flags).
- Idempotent: re-running reports "already exists" and changes nothing.
- Separate from seed_destinations, which still never creates users.
"""

import datetime

from django.conf import settings
from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from destinations.models import Destination, SavedDestination
from trips import services
from trips.models import Itinerary

# Local-only demo credentials, also documented in README.md.
DEMO = ("demo", "Explore-Demo-2026!")
STAFF = ("demo-staff", "Import-Staff-2026!")

SAVED_SLUGS = ["navagio-beach", "moraine-lake", "skogafoss", "mount-fuji", "pamukkale"]
TRIP_TITLE = "Iceland Ring Road (demo)"
TRIP_STOPS = [("skogafoss", 1), ("reynisfjara", 1), ("strokkur", 2), ("moraine-lake", None)]
STAFF_PERMISSIONS = ["add_destination", "change_destination", "view_destination"]


class Command(BaseCommand):
    help = "Create local-only demo accounts (demo, demo-staff) with sample saves and a trip."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                "Refusing to create demo accounts: they're for local development only "
                "(set DJANGO_DEBUG=True in your local .env)."
            )
        published = {d.slug: d for d in Destination.objects.published()}
        if not all(slug in published for slug, _ in TRIP_STOPS):
            raise CommandError("Load the sample destinations first: manage.py seed_destinations")

        with transaction.atomic():
            demo = self._create(*DEMO, staff=False)
            if demo:
                self._add_sample_data(demo, published)
            staff = self._create(*STAFF, staff=True)
            if staff:
                staff.user_permissions.set(
                    Permission.objects.filter(
                        content_type__app_label="destinations", codename__in=STAFF_PERMISSIONS
                    )
                )

        self.stdout.write("Local demo logins (see README.md):")
        self.stdout.write(f"  regular: {DEMO[0]} / {DEMO[1]}")
        self.stdout.write(f"  staff:   {STAFF[0]} / {STAFF[1]}")

    def _create(self, username, password, staff):
        if User.objects.filter(username=username).exists():
            self.stdout.write(f"{username} already exists; left unchanged.")
            return None
        user = User.objects.create_user(username=username, password=password, is_staff=staff)
        self.stdout.write(self.style.SUCCESS(f"Created {username}."))
        return user

    def _add_sample_data(self, user, published):
        for slug in SAVED_SLUGS:
            if slug in published:
                SavedDestination.objects.get_or_create(user=user, destination=published[slug])
        start = timezone.localdate() + datetime.timedelta(days=30)
        trip = Itinerary(
            user=user,
            title=TRIP_TITLE,
            start_date=start,
            end_date=start + datetime.timedelta(days=2),
            notes="Sample trip created by create_demo_accounts.",
        )
        trip.full_clean()
        trip.save()
        for slug, day in TRIP_STOPS:
            services.add_stop(trip, published[slug], day)  # same validated path as the UI
