from django.conf import settings


def site_nav(request):
    """Values every page needs: category menu, saved-item badge, open-report badge for staff."""
    from listings.models import Category
    from moderation.models import Report
    from wishlist.models import SavedItem

    context = {
        "nav_categories": Category.objects.all()[:12],
        "currency": settings.CURRENCY_SYMBOL,
    }
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        context["saved_count"] = SavedItem.objects.filter(user=user).count()
        if user.is_staff:
            context["open_reports_count"] = Report.objects.filter(status=Report.Status.OPEN).count()
    return context
