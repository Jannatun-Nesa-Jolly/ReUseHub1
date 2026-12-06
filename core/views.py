from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import render

from listings.models import Category, ItemListing
from moderation.models import Report
from wishlist.models import SavedItem


def home(request):
    active = ItemListing.objects.active().select_related("category", "owner", "owner__profile")
    reuse = list(
        active.filter(listing_type__in=[ItemListing.ListingType.DONATION, ItemListing.ListingType.EXCHANGE])[:6]
    )
    hero_tags, free_and_swap = reuse[:2], reuse[2:]
    latest = active.exclude(pk__in=[l.pk for l in reuse])[:8]
    categories = Category.objects.annotate(
        active_count=Count("listings", filter=Q(listings__status=ItemListing.Status.ACTIVE))
    )
    shown = reuse + list(latest)
    saved_ids = set()
    if request.user.is_authenticated:
        saved_ids = set(
            SavedItem.objects.filter(user=request.user, listing__in=[l.pk for l in shown]).values_list(
                "listing_id", flat=True
            )
        )
    context = {
        "hero_tags": hero_tags,
        "free_and_swap": free_and_swap,
        "latest": latest,
        "categories": categories,
        "active_total": ItemListing.objects.active().count(),
        "handed_over_total": ItemListing.objects.filter(status=ItemListing.Status.COMPLETED).count(),
        "saved_ids": saved_ids,
    }
    return render(request, "core/home.html", context)


def about(request):
    return render(request, "core/about.html")


@login_required
def dashboard(request):
    mine = ItemListing.objects.filter(owner=request.user)
    counts = mine.aggregate(
        active=Count("pk", filter=Q(status=ItemListing.Status.ACTIVE)),
        completed=Count("pk", filter=Q(status=ItemListing.Status.COMPLETED)),
        archived=Count("pk", filter=Q(status=ItemListing.Status.ARCHIVED)),
    )
    context = {
        "counts": counts,
        "recent": mine.select_related("category")[:5],
        "saved_total": SavedItem.objects.filter(user=request.user).count(),
        "reports_total": Report.objects.filter(reporter=request.user).count(),
        "open_reports": Report.objects.filter(status=Report.Status.OPEN).count()
        if request.user.is_staff
        else None,
    }
    return render(request, "core/dashboard.html", context)
