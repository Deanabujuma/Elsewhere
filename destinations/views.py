from django.contrib.auth.decorators import login_required
from django.shortcuts import render


def home(request):
    return render(request, "home.html")


@login_required
def saved(request):
    # Phase 2 replaces this placeholder with the real My Saved list.
    return render(request, "placeholder.html", {"title": "My Saved"})
