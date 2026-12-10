from django import forms

from destinations.models import Destination

RADIUS_CHOICES = [(10, "10 km"), (50, "50 km"), (100, "100 km")]


class SearchForm(forms.Form):
    location = forms.CharField(max_length=100, label="Location")
    category = forms.ChoiceField(
        required=False,
        choices=[("", "Any")]
        + [c for c in Destination.Category.choices if c[0] != Destination.Category.OTHER],
    )
    radius = forms.TypedChoiceField(choices=RADIUS_CHOICES, coerce=int, initial=50, label="Radius")
