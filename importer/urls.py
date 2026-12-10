from django.urls import path

from . import views

app_name = "importer"

urlpatterns = [
    path("", views.search, name="search"),
    path("place/", views.import_place, name="import_place"),
]
