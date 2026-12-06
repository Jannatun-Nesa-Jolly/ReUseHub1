from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import DeleteView, ListView, UpdateView

from core.mixins import StaffRequiredMixin
from listings.models import ItemListing

from .forms import ReportForm, ReportReviewForm
from .models import Report


# ---------------------------------------------------------------- members (function-based)
@login_required
def report_create(request, listing_pk):
    """CREATE a report about a listing."""
    listing = get_object_or_404(ItemListing, pk=listing_pk)
    if listing.is_owned_by(request.user):
        messages.info(request, "You cannot report your own listing. You can archive or delete it instead.")
        return redirect(listing)
    if Report.objects.filter(reporter=request.user, listing=listing, status=Report.Status.OPEN).exists():
        messages.info(request, "You have already reported this listing. An administrator will review it.")
        return redirect(listing)
    if request.method == "POST":
        form = ReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.reporter = request.user
            report.listing = listing
            report.save()
            messages.success(request, "Thanks. An administrator will review your report.")
            return redirect(listing)
    else:
        form = ReportForm()
    return render(request, "moderation/report_form.html", {"form": form, "listing": listing})


@login_required
def my_reports(request):
    """READ the reports the signed-in member has filed, and what happened to them."""
    reports = Report.objects.filter(reporter=request.user).select_related("listing")
    return render(request, "moderation/my_reports.html", {"reports": reports})


# ---------------------------------------------------------------- administrators (class-based)
class ReportListView(StaffRequiredMixin, ListView):
    model = Report
    template_name = "moderation/report_list.html"
    context_object_name = "reports"
    paginate_by = settings.REPORTS_PER_PAGE

    def get_status(self):
        status = self.request.GET.get("status", Report.Status.OPEN)
        return status if status in Report.Status.values or status == "all" else Report.Status.OPEN

    def get_queryset(self):
        qs = Report.objects.select_related("listing", "listing__owner", "reporter")
        status = self.get_status()
        return qs if status == "all" else qs.filter(status=status)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["status"] = self.get_status()
        context["query_string"] = f"status={context['status']}"
        context["totals"] = Report.objects.aggregate(
            all=Count("pk"),
            open=Count("pk", filter=Q(status="open")),
            resolved=Count("pk", filter=Q(status="resolved")),
            dismissed=Count("pk", filter=Q(status="dismissed")),
        )
        return context


class ReportReviewView(StaffRequiredMixin, UpdateView):
    """UPDATE a report: set its status, leave a note, optionally archive the listing."""

    model = Report
    form_class = ReportReviewForm
    template_name = "moderation/report_review.html"
    success_url = reverse_lazy("moderation:report_list")

    def get_queryset(self):
        return Report.objects.select_related("listing", "listing__owner", "reporter")

    def form_valid(self, form):
        report = form.save(commit=False)
        report.reviewed_by = self.request.user
        report.reviewed_at = timezone.now()
        report.save()
        messages.success(self.request, "Report updated.")
        if form.cleaned_data["archive_listing"] and report.listing.status != ItemListing.Status.ARCHIVED:
            report.listing.archive()
            messages.info(self.request, f"'{report.listing.title}' was archived.")
        return redirect(self.get_success_url())


class ReportDeleteView(StaffRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Report
    template_name = "moderation/report_confirm_delete.html"
    success_url = reverse_lazy("moderation:report_list")
    success_message = "Report deleted."
