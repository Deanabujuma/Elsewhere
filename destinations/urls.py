from django.urls import path

from . import views

app_name = "destinations"

urlpatterns = [
    path("explore/", views.explore, name="explore"),
    path("saved/", views.saved, name="saved"),
    path("<int:pk>/save/", views.toggle_save, name="toggle_save"),
    path("<slug:slug>/reviews/new/", views.review_create, name="review_create"),
    path("<slug:slug>/reviews/mine/edit/", views.review_edit, name="review_edit"),
    path("<slug:slug>/reviews/mine/delete/", views.review_delete, name="review_delete"),
    path("<slug:slug>/quick/", views.quick_view, name="quick_view"),
    path("<slug:slug>/", views.detail, name="detail"),
]
