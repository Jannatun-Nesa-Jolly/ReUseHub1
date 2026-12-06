from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy

from listings.models import ItemListing
from wishlist.models import SavedItem

from .forms import BootstrapPasswordChangeForm, ProfileForm, RegisterForm, UserEmailForm

User = get_user_model()


def register(request):
    """CREATE a user (and, through a signal, their profile)."""
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Welcome to ReUseHub. Your account is ready.")
            return redirect("core:dashboard")
    else:
        form = RegisterForm()
    return render(request, "accounts/register.html", {"form": form})


def _render_profile(request, profile_user):
    """READ a profile. Contact details are only revealed to signed-in members."""
    profile = profile_user.profile
    listings = (
        ItemListing.objects.active().filter(owner=profile_user).select_related("category")
    )
    saved_ids = set()
    if request.user.is_authenticated:
        saved_ids = set(
            SavedItem.objects.filter(user=request.user, listing__in=list(listings)).values_list(
                "listing_id", flat=True
            )
        )
    context = {
        "profile_user": profile_user,
        "profile": profile,
        "listings": listings,
        "saved_ids": saved_ids,
        "is_me": request.user.is_authenticated and request.user.pk == profile_user.pk,
        "contact_details": profile.contact_details() if request.user.is_authenticated else [],
    }
    return render(request, "accounts/profile_detail.html", context)


@login_required
def my_profile(request):
    return _render_profile(request, request.user)


def public_profile(request, username):
    return _render_profile(request, get_object_or_404(User.objects.select_related("profile"), username=username))


@login_required
def profile_edit(request):
    """UPDATE the signed-in user's email and profile in one page."""
    profile = request.user.profile
    if request.method == "POST":
        user_form = UserEmailForm(request.POST, instance=request.user)
        profile_form = ProfileForm(request.POST, request.FILES, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Profile updated.")
            return redirect("accounts:my_profile")
    else:
        user_form = UserEmailForm(instance=request.user)
        profile_form = ProfileForm(instance=profile)
    return render(request, "accounts/profile_form.html", {"user_form": user_form, "form": profile_form})


@login_required
def account_delete(request):
    """DELETE the account. The password is required, and all listings go with it."""
    if request.method == "POST":
        if request.user.check_password(request.POST.get("password", "")):
            user = request.user
            logout(request)
            user.delete()
            messages.success(request, "Your account and listings have been deleted.")
            return redirect("core:home")
        messages.error(request, "That password is not correct, so nothing was deleted.")
    listing_count = ItemListing.objects.filter(owner=request.user).count()
    return render(request, "accounts/account_confirm_delete.html", {"listing_count": listing_count})


class PasswordChange(SuccessMessageMixin, PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:my_profile")
    success_message = "Password changed."
    form_class = BootstrapPasswordChangeForm
