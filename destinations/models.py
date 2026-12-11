from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import (
    MaxLengthValidator,
    MaxValueValidator,
    MinValueValidator,
    URLValidator,
)
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils.text import slugify

HTTP_URL = [URLValidator(schemes=["http", "https"])]


class DestinationQuerySet(models.QuerySet):
    def published(self):
        return self.filter(is_published=True)


class Destination(models.Model):
    """A place in the catalog: curated seed data or an OpenTripMap import (D5, D12)."""

    class Category(models.TextChoices):
        NATIONAL_PARK = "national_park", "National Park"
        BEACH = "beach", "Beach"
        WATERFALL = "waterfall", "Waterfall"
        HOT_SPRING = "hot_spring", "Hot Spring"
        MOUNTAIN = "mountain", "Mountain"
        LAKE = "lake", "Lake"
        CAVE = "cave", "Cave"
        LANDMARK = "landmark", "Landmark"
        OTHER = "other", "Other"

    class Climate(models.TextChoices):
        """Feeds the Somewhere Warm / Somewhere Cold home collections (D19)."""

        WARM = "warm", "Warm"
        COLD = "cold", "Cold"
        MILD = "mild", "Mild"

    class Source(models.TextChoices):
        SEED = "seed", "Curated seed"
        OPENTRIPMAP = "opentripmap", "OpenTripMap import"

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    country = models.CharField(max_length=100)
    region = models.CharField(max_length=100, blank=True)
    climate = models.CharField(
        max_length=10,
        choices=Climate.choices,
        blank=True,
        help_text="Typical feel of a visit; places it in Somewhere Warm or Somewhere Cold.",
    )
    description = models.TextField(
        blank=True,
        help_text="Required before publishing. Say what makes this place worth the detour.",
    )
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    image_url = models.URLField(max_length=500, blank=True, validators=HTTP_URL)
    image_credit = models.CharField(
        max_length=300,
        blank=True,
        help_text="Photographer, license and source, e.g. "
        "'Photo: Jane Doe · CC BY-SA 4.0 · via Wikimedia Commons'. Verify before publishing.",
    )
    external_url = models.URLField(max_length=500, blank=True, validators=HTTP_URL)
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.SEED)
    otm_xid = models.CharField(
        "OpenTripMap xid", max_length=50, unique=True, null=True, blank=True, editable=False
    )
    # Many-to-many declared through the SavedDestination junction model (D4); saving still goes
    # through toggle_save so the published-only rule (D11) applies.
    saved_by = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="SavedDestination",
        related_name="saved_places",
        blank=True,
    )
    is_published = models.BooleanField(
        default=True,
        help_text="Only published destinations appear on Explore. Imports start unpublished; "
        "review the name, description, category, region, image and credit first.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = DestinationQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=Q(is_published=False) | ~Q(description=""),
                name="published_requires_description",
            ),
            models.CheckConstraint(
                condition=Q(latitude__gte=-90, latitude__lte=90), name="latitude_in_range"
            ),
            models.CheckConstraint(
                condition=Q(longitude__gte=-180, longitude__lte=180), name="longitude_in_range"
            ),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.description = (self.description or "").strip()
        self.otm_xid = self.otm_xid or None
        if not self.slug:
            self.slug = self._unique_slug()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("destinations:detail", args=[self.slug])

    def _unique_slug(self):
        base = slugify(self.name, allow_unicode=False)[:200] or "destination"
        slug, n = base, 2
        while Destination.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            slug, n = f"{base}-{n}", n + 1
        return slug

    @property
    def is_imported(self):
        return self.source == self.Source.OPENTRIPMAP

    def clean(self):
        super().clean()
        self.description = (self.description or "").strip()
        if self.is_published and not self.description:
            raise ValidationError(
                {
                    "description": "A published destination needs a description. "
                    "Add one, or leave it unpublished."
                }
            )


class SavedDestination(models.Model):
    """A user's wishlist entry (D4). Each user can save a destination once."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_destinations"
    )
    destination = models.ForeignKey(Destination, on_delete=models.PROTECT, related_name="saves")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["user", "destination"], name="unique_saved_destination")
        ]

    def __str__(self):
        return f"{self.user} saved {self.destination}"


REVIEW_MAX_LENGTH = 2000


class Review(models.Model):
    """A traveler's rating and written experience of a destination (D22). One per user."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews"
    )
    # PROTECT like saves and stops: destinations are unpublished, never deleted (D11).
    destination = models.ForeignKey(Destination, on_delete=models.PROTECT, related_name="reviews")
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    body = models.TextField(validators=[MaxLengthValidator(REVIEW_MAX_LENGTH)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "destination"],
                name="one_review_per_user_destination",
                violation_error_message="You've already reviewed this place.",
            ),
            models.CheckConstraint(
                condition=Q(rating__gte=1) & Q(rating__lte=5), name="review_rating_1_to_5"
            ),
        ]

    def __str__(self):
        return f"{self.user} on {self.destination} ({self.rating}/5)"

    @property
    def was_edited(self):
        return (self.updated_at - self.created_at).total_seconds() > 60

    def clean(self):
        super().clean()
        self.body = (self.body or "").strip()
        if not self.body:
            raise ValidationError({"body": "Write a few words about your visit."})
