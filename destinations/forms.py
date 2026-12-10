from django import forms

from .models import REVIEW_MAX_LENGTH, Review

RATING_MESSAGE = "Choose a rating from 1 to 5 stars."


class ReviewForm(forms.ModelForm):
    """Rating is rendered as five star radio buttons in the template (real inputs: keyboard and
    no-JS friendly). user and destination come from the view, never from the form (D22)."""

    rating = forms.TypedChoiceField(
        choices=[(n, f"{n} star{'s' if n > 1 else ''}") for n in range(1, 6)],
        coerce=int,
        error_messages={"required": RATING_MESSAGE, "invalid_choice": RATING_MESSAGE},
    )

    class Meta:
        model = Review
        fields = ["rating", "body"]
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "rows": 4,
                    "maxlength": REVIEW_MAX_LENGTH,
                    "class": "form-control el-review-text",
                    "placeholder": "What made it special? The best time to visit, what to bring, "
                    "a tip for fellow travelers…",
                }
            )
        }
        error_messages = {"body": {"required": "Write a few words about your visit."}}
