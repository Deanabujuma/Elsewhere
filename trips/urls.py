from django.urls import path

from . import views

app_name = "trips"

urlpatterns = [
    path("", views.trip_list, name="list"),
    path("new/", views.trip_create, name="create"),
    path("add-stop/", views.add_stop, name="add_stop"),
    path("<int:pk>/", views.trip_detail, name="detail"),
    path("<int:pk>/edit/", views.trip_edit, name="edit"),
    path("<int:pk>/delete/", views.trip_delete, name="delete"),
    path("<int:pk>/days/add/", views.add_day, name="add_day"),
    path("<int:pk>/days/remove/", views.remove_day, name="remove_day"),
    path("<int:pk>/stops/<int:item_id>/move/<str:direction>/", views.move_stop, name="move_stop"),
    path("<int:pk>/stops/<int:item_id>/day/", views.set_day, name="set_day"),
    path("<int:pk>/stops/<int:item_id>/remove/", views.remove_stop, name="remove_stop"),
]
