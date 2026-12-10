from django.contrib import admin

from .models import Destination, Review, SavedDestination


@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "country", "source", "is_published", "created_at")
    list_filter = ("is_published", "category", "climate", "source")
    search_fields = ("name", "country", "region", "description")
    readonly_fields = ("source", "otm_xid", "created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("name", "slug", "category", "description", "is_published")}),
        ("Location", {"fields": ("country", "region", "climate", "latitude", "longitude")}),
        ("Image and links", {"fields": ("image_url", "image_credit", "external_url")}),
        ("Origin", {"fields": ("source", "otm_xid", "created_at", "updated_at")}),
    )


@admin.register(SavedDestination)
class SavedDestinationAdmin(admin.ModelAdmin):
    list_display = ("user", "destination", "created_at")
    list_select_related = ("user", "destination")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Staff moderation only (D22): read, search, and remove reviews. Travelers edit their own."""

    list_display = ("destination", "user", "rating", "created_at")
    list_filter = ("rating",)
    search_fields = ("destination__name", "user__username", "body")
    readonly_fields = ("user", "destination", "created_at", "updated_at")
