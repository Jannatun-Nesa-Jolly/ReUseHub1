"""
Listings: full CRUD with function-based views (create, read, update, delete),
plus status actions. Categories use class-based views further down.
"""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView
from django.db.models import ProtectedError

from core.mixins import StaffRequiredMixin
from moderation.models import Report
from wishlist.models import SavedItem

from .forms import CategoryForm, ItemListingForm, ListingFilterForm
from .models import Category, ItemListing

SORTS = {"newest": "-created_at", "oldest": "created_at", "title": "title"}


def _saved_ids(user, listings):
    if not user.is_authenticated:
        return set()
    return set(
        SavedItem.objects.filter(user=user, listing__in=[l.pk for l in listings]).values_list("listing_id", flat=True)
    )


def _owned_or_403(request, pk):
    listing = get_object_or_404(ItemListing.objects.select_related("category"), pk=pk)
    if listing.owner_id != request.user.pk:
        raise PermissionDenied("Only the owner can change this listing.")
    return listing


# ---------------------------------------------------------------- READ (list + search)
def listing_list(request):
    form = ListingFilterForm(request.GET)
    qs = ItemListing.objects.active().select_related("category", "owner", "owner__profile")
    sort = "reuse_first"
    if form.is_valid():
        data = form.cleaned_data
        qs = qs.search(data["q"])
        if data["category"]:
            qs = qs.filter(category=data["category"])
        if data["condition"]:
            qs = qs.filter(condition=data["condition"])
        if data["listing_type"]:
            qs = qs.filter(listing_type=data["listing_type"])
        sort = data["sort"] or "reuse_first"
    qs = qs.reuse_first() if sort == "reuse_first" else qs.order_by(SORTS[sort])

    page = Paginator(qs, settings.LISTINGS_PER_PAGE).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    context = {
        "form": form,
        "page_obj": page,
        "listings": page.object_list,
        "saved_ids": _saved_ids(request.user, page.object_list),
        "query_string": params.urlencode(),
        "has_filters": any(v for k, v in params.items() if k != "sort"),
    }
    return render(request, "listings/listing_list.html", context)


# ---------------------------------------------------------------- READ (detail)
def listing_detail(request, pk):
    listing = get_object_or_404(ItemListing.objects.select_related("category", "owner", "owner__profile"), pk=pk)
    is_owner = listing.is_owned_by(request.user)
    if listing.status == ItemListing.Status.ARCHIVED and not (is_owner or request.user.is_staff):
        raise Http404("This listing is no longer available.")
    if not is_owner:
        ItemListing.objects.filter(pk=pk).update(views_count=F("views_count") + 1)
        listing.views_count += 1

    related = (
        ItemListing.objects.active()
        .filter(category=listing.category)
        .exclude(pk=listing.pk)
        .select_related("category")[:4]
    )
    context = {
        "listing": listing,
        "is_owner": is_owner,
        "is_saved": request.user.is_authenticated
        and SavedItem.objects.filter(user=request.user, listing=listing).exists(),
        "contact_details": listing.owner.profile.contact_details()
        if request.user.is_authenticated and listing.is_active
        else [],
        "already_reported": request.user.is_authenticated
        and Report.objects.filter(reporter=request.user, listing=listing, status=Report.Status.OPEN).exists(),
        "related": related,
        "saved_ids": _saved_ids(request.user, related),
    }
    return render(request, "listings/listing_detail.html", context)


# ---------------------------------------------------------------- CREATE
@login_required
def listing_create(request):
    if request.method == "POST":
        form = ItemListingForm(request.POST, request.FILES)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.owner = request.user
            listing.save()
            messages.success(request, f"'{listing.title}' is now listed.")
            return redirect(listing)
    else:
        form = ItemListingForm()
    return render(request, "listings/listing_form.html", {"form": form, "is_edit": False})


# ---------------------------------------------------------------- UPDATE
@login_required
def listing_update(request, pk):
    listing = _owned_or_403(request, pk)
    if request.method == "POST":
        form = ItemListingForm(request.POST, request.FILES, instance=listing)
        if form.is_valid():
            form.save()
            messages.success(request, "Listing updated.")
            return redirect(listing)
    else:
        form = ItemListingForm(instance=listing)
    return render(request, "listings/listing_form.html", {"form": form, "listing": listing, "is_edit": True})


# ---------------------------------------------------------------- DELETE
@login_required
def listing_delete(request, pk):
    listing = _owned_or_403(request, pk)
    if request.method == "POST":
        title = listing.title
        listing.delete()
        messages.success(request, f"'{title}' was deleted.")
        return redirect("listings:mine")
    return render(request, "listings/listing_confirm_delete.html", {"listing": listing})


# ---------------------------------------------------------------- status actions (POST only)
STATUS_ACTIONS = {
    # action: (allowed current statuses, method name, message)
    "complete": ({ItemListing.Status.ACTIVE}, "mark_completed", "Marked as completed. Thanks for giving it a second life."),
    "archive": ({ItemListing.Status.ACTIVE, ItemListing.Status.COMPLETED}, "archive", "Archived. Only you can see it now."),
    "restore": ({ItemListing.Status.ARCHIVED, ItemListing.Status.COMPLETED}, "restore", "Back on the listings page."),
}


@login_required
@require_POST
def listing_set_status(request, pk, action):
    listing = _owned_or_403(request, pk)
    allowed, method, message = STATUS_ACTIONS[action]
    if listing.status in allowed:
        getattr(listing, method)()
        messages.success(request, message)
    else:
        messages.info(request, "That change does not apply to this listing right now.")
    return redirect(listing)


@login_required
def my_listings(request):
    status = request.GET.get("status", "all")
    qs = ItemListing.objects.filter(owner=request.user).select_related("category")
    if status in ItemListing.Status.values:
        qs = qs.filter(status=status)
    else:
        status = "all"
    totals = ItemListing.objects.filter(owner=request.user).aggregate(
        all=Count("pk"),
        active=Count("pk", filter=Q(status="active")),
        completed=Count("pk", filter=Q(status="completed")),
        archived=Count("pk", filter=Q(status="archived")),
    )
    return render(request, "listings/my_listings.html", {"listings": qs, "status": status, "totals": totals})


# ================================================================ Categories (class-based CRUD, staff only)
class CategoryListView(StaffRequiredMixin, ListView):
    model = Category
    template_name = "listings/category_list.html"
    context_object_name = "categories"

    def get_queryset(self):
        return Category.objects.annotate(listing_count=Count("listings"))


class CategoryCreateView(StaffRequiredMixin, SuccessMessageMixin, CreateView):
    model = Category
    form_class = CategoryForm
    template_name = "listings/category_form.html"
    success_url = reverse_lazy("listings:category_list")
    success_message = "Category added."


class CategoryUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Category
    form_class = CategoryForm
    template_name = "listings/category_form.html"
    success_url = reverse_lazy("listings:category_list")
    success_message = "Category updated."


class CategoryDeleteView(StaffRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Category
    template_name = "listings/category_confirm_delete.html"
    success_url = reverse_lazy("listings:category_list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["listing_count"] = self.object.listings.count()
        return context

    def get_success_message(self, cleaned_data):
        return f"Category '{self.object.name}' deleted."

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request, "This category still has listings. Move or delete them first, then try again."
            )
            return redirect("listings:category_list")
