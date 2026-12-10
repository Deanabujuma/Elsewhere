from django.shortcuts import render

from accounts.decorators import staff_required


@staff_required
def search(request):
    # Phase 3 replaces this placeholder with the OpenTripMap search page.
    return render(request, "placeholder.html", {"title": "Import from OpenTripMap"})
