from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.urls import reverse

from destinations.models import Destination

# Longest trip (D21): long vacations fit, and a typo can't render thousands of day headings.
MAX_TRIP_DAYS = 60


class Itinerary(models.Model):
    """A user's trip (D4). Dates are optional; when both are set, end >= start."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="itineraries"
    )
    title = models.CharField(max_length=120)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    # Days for trips without both dates (D21); dated trips take their days from the dates.
    planned_days = models.PositiveSmallIntegerField(
        default=0, validators=[MaxValueValidator(MAX_TRIP_DAYS)]
    )
    # Many-to-many declared through the junction model (D4). Stops are still created through
    # ItineraryItem and trips.services, so its constraints and day rules always apply.
    destinations = models.ManyToManyField(
        Destination, through="ItineraryItem", related_name="itineraries", blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name_plural = "itineraries"
        constraints = [
            models.CheckConstraint(
                condition=Q(start_date__isnull=True)
                | Q(end_date__isnull=True)
                | Q(end_date__gte=F("start_date")),
                name="itinerary_end_after_start",
                violation_error_message="End date can't be before the start date.",
            ),
            models.CheckConstraint(
                condition=Q(planned_days__lte=MAX_TRIP_DAYS),
                name="itinerary_planned_days_max",
            ),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("trips:detail", args=[self.pk])

    def clean(self):
        super().clean()
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "End date can't be before the start date."})
        if self.length and self.length > MAX_TRIP_DAYS:
            raise ValidationError(
                {
                    "end_date": f"Trips can be up to {MAX_TRIP_DAYS} days long (this one is "
                    f"{self.length}). Split a longer journey into two trips."
                }
            )

    @property
    def length(self):
        """Trip length in days, only when both dates are set (D10); otherwise no upper limit."""
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days + 1
        return None

    @property
    def day_count(self):
        """Days shown on the trip page (D21): the dates' length, or for an undated trip the
        planned days or the highest day a stop uses, whichever is larger."""
        if self.length:
            return self.length
        if not self.pk:
            return self.planned_days
        highest = self.items.aggregate(m=models.Max("day_number"))["m"] or 0
        return max(self.planned_days, highest)


class ItineraryItem(models.Model):
    """A stop on a trip (D4, D9). Day numbers are relative to the start date (D10)."""

    itinerary = models.ForeignKey(Itinerary, on_delete=models.CASCADE, related_name="items")
    destination = models.ForeignKey(
        Destination, on_delete=models.PROTECT, related_name="itinerary_items"
    )
    day_number = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(MAX_TRIP_DAYS)]
    )
    # Ordering within a day group (D9); values need not be contiguous.
    position = models.PositiveIntegerField(default=1)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = [F("day_number").asc(nulls_last=True), "position", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["itinerary", "destination"],
                name="unique_stop_per_itinerary",
                violation_error_message="This destination is already in this trip.",
            ),
            models.CheckConstraint(
                condition=Q(day_number__isnull=True) | Q(day_number__gte=1),
                name="day_number_positive",
            ),
        ]

    def __str__(self):
        return f"{self.destination} in {self.itinerary}"

    def clean(self):
        super().clean()
        if self.day_number is not None and self.itinerary_id:
            length = self.itinerary.length
            if length and self.day_number > length:
                raise ValidationError(
                    {
                        "day_number": f"Day {self.day_number} is outside this {length}-day trip. "
                        f"Choose a day from 1 to {length}, or leave it unscheduled."
                    }
                )
