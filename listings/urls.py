from django.urls import path

from . import views

app_name = "listings"

urlpatterns = [
    # Listings (function-based views)
    path("", views.listing_list, name="list"),
    path("new/", views.listing_create, name="create"),
    path("mine/", views.my_listings, name="mine"),
    path("<int:pk>/", views.listing_detail, name="detail"),
    path("<int:pk>/edit/", views.listing_update, name="update"),
    path("<int:pk>/delete/", views.listing_delete, name="delete"),
    path("<int:pk>/complete/", views.listing_set_status, {"action": "complete"}, name="complete"),
    path("<int:pk>/archive/", views.listing_set_status, {"action": "archive"}, name="archive"),
    path("<int:pk>/restore/", views.listing_set_status, {"action": "restore"}, name="restore"),
    # Categories (class-based views, staff only)
    path("categories/", views.CategoryListView.as_view(), name="category_list"),
    path("categories/new/", views.CategoryCreateView.as_view(), name="category_create"),
    path("categories/<int:pk>/edit/", views.CategoryUpdateView.as_view(), name="category_update"),
    path("categories/<int:pk>/delete/", views.CategoryDeleteView.as_view(), name="category_delete"),
]
