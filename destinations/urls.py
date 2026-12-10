from django.urls import path

from . import views

app_name = "destinations"

urlpatterns = [
    path("explore/", views.explore, name="explore"),
    path("saved/", views.saved, name="saved"),
    path("<int:pk>/save/", views.toggle_save, name="toggle_save"),
    path("<slug:slug>/", views.detail, name="detail"),
]
