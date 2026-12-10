from django.contrib import admin
from django.urls import include, path

from destinations import views as destination_views

urlpatterns = [
    path("", destination_views.home, name="home"),
    path("accounts/", include("accounts.urls")),
    path("destinations/", include("destinations.urls")),
    path("trips/", include("trips.urls")),
    path("import/", include("importer.urls")),
    path("admin/", admin.site.urls),
]
