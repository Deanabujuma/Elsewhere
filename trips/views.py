from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def trip_list(request):
    # Phase 2 replaces this placeholder with the real trip list.
    return render(request, "placeholder.html", {"title": "My Trips"})
