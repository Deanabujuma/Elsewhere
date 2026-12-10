from django.urls import path

from . import views

app_name = "destinations"

urlpatterns = [
    path("saved/", views.saved, name="saved"),
]
