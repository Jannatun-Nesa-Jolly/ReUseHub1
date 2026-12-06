from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.utils import safe_next_url
from listings.models import ItemListing

from .forms import SavedItemNoteForm
from .models import SavedItem


@login_required
def saved_list(request):
    """READ the signed-in member's wishlist."""
    saved = SavedItem.objects.filter(user=request.user).select_related(
        "listing", "listing__category", "listing__owner"
    )
    return render(request, "wishlist/saved_list.html", {"saved_items": saved})


@login_required
@require_POST
def saved_toggle(request, listing_pk):
    """CREATE or DELETE a saved item from the heart button on a card or detail page."""
    listing = get_object_or_404(ItemListing, pk=listing_pk)
    fallback = listing.get_absolute_url()
    if listing.is_owned_by(request.user):
        messages.info(request, "This is your own listing, so there is nothing to save.")
        return redirect(safe_next_url(request, fallback))
    existing = SavedItem.objects.filter(user=request.user, listing=listing)
    if existing.exists():
        existing.delete()
        messages.info(request, f"Removed '{listing.title}' from your saved items.")
    else:
        SavedItem.objects.create(user=request.user, listing=listing)
        messages.success(request, f"Saved '{listing.title}'.")
    return redirect(safe_next_url(request, fallback))


@login_required
def saved_edit(request, pk):
    """UPDATE the private note on a saved item."""
    saved = get_object_or_404(SavedItem, pk=pk, user=request.user)
    if request.method == "POST":
        form = SavedItemNoteForm(request.POST, instance=saved)
        if form.is_valid():
            form.save()
            messages.success(request, "Note saved.")
            return redirect("wishlist:list")
    else:
        form = SavedItemNoteForm(instance=saved)
    return render(request, "wishlist/saved_form.html", {"form": form, "saved": saved})


@login_required
@require_POST
def saved_remove(request, pk):
    """DELETE a saved item from the wishlist page."""
    saved = get_object_or_404(SavedItem, pk=pk, user=request.user)
    saved.delete()
    messages.info(request, "Removed from your saved items.")
    return redirect("wishlist:list")
