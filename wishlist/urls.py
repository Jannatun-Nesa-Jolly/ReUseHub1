from django.urls import path

from . import views

app_name = "wishlist"

urlpatterns = [
    path("", views.saved_list, name="list"),
    path("toggle/<int:listing_pk>/", views.saved_toggle, name="toggle"),
    path("<int:pk>/note/", views.saved_edit, name="edit"),
    path("<int:pk>/remove/", views.saved_remove, name="remove"),
]
