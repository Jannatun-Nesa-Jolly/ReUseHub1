from django.urls import path

from . import views

app_name = "moderation"

urlpatterns = [
    # Members
    path("report/<int:listing_pk>/", views.report_create, name="report_create"),
    path("my-reports/", views.my_reports, name="my_reports"),
    # Administrators
    path("reports/", views.ReportListView.as_view(), name="report_list"),
    path("reports/<int:pk>/", views.ReportReviewView.as_view(), name="report_review"),
    path("reports/<int:pk>/delete/", views.ReportDeleteView.as_view(), name="report_delete"),
]
