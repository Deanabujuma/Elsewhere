from django.contrib import admin

from .models import Itinerary, ItineraryItem


class ItineraryItemInline(admin.TabularInline):
    model = ItineraryItem
    extra = 0
    raw_id_fields = ("destination",)


@admin.register(Itinerary)
class ItineraryAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "start_date", "end_date", "created_at")
    list_select_related = ("user",)
    search_fields = ("title", "user__username")
    inlines = [ItineraryItemInline]
