import shutil
import tempfile
from io import StringIO

from django.contrib.admin.sites import site as admin_site
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from listings.models import ItemListing

from .testutils import make_category, make_listing, make_staff, make_user

TEMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class CoreTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def test_home_loads_empty_and_with_data(self):
        self.assertEqual(self.client.get(reverse("core:home")).status_code, 200)
        owner = make_user("owner")
        make_listing(owner, make_category("Electronics"))
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "Algorithms textbook")

    def test_home_never_shows_an_item_twice(self):
        owner = make_user("owner")
        cat = make_category()
        for n in range(8):
            make_listing(owner, cat, title=f"Free thing {n}")
        response = self.client.get(reverse("core:home"))
        for n in range(8):
            self.assertContains(response, f"Free thing {n}</a>", count=1)

    def test_about_page(self):
        self.assertContains(self.client.get(reverse("core:about")), "How ReUseHub works")

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("core:dashboard"))
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={reverse('core:dashboard')}")

    def test_dashboard_counts(self):
        user = make_user("owner")
        make_listing(user, title="One")
        make_listing(user, title="Two").mark_completed()
        self.client.force_login(user)
        response = self.client.get(reverse("core:dashboard"))
        self.assertEqual(response.context["counts"]["active"], 1)
        self.assertEqual(response.context["counts"]["completed"], 1)

    def test_missing_page_uses_custom_404(self):
        response = self.client.get("/listings/99999/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "We could not find that page", status_code=404)

    def test_every_model_is_registered_in_the_admin(self):
        registered = {m._meta.label for m in admin_site._registry}
        for label in ["accounts.Profile", "listings.Category", "listings.ItemListing", "wishlist.SavedItem",
                      "moderation.Report", "auth.User"]:
            self.assertIn(label, registered)

    def test_admin_changelists_and_add_forms_load(self):
        admin_user = make_user("root", is_staff=True, is_superuser=True)
        make_listing(make_user("someone"))
        self.client.force_login(admin_user)
        for label in ["accounts/profile", "listings/category", "listings/itemlisting", "wishlist/saveditem",
                      "moderation/report", "auth/user"]:
            for page in ("changelist", "add"):
                url = reverse(f"admin:{label.replace('/', '_')}_{page}")
                self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_admin_actions_change_listing_status(self):
        admin_user = make_user("root", is_staff=True, is_superuser=True)
        listing = make_listing(make_user("someone"))
        self.client.force_login(admin_user)
        response = self.client.post(
            reverse("admin:listings_itemlisting_changelist"),
            {"action": "archive_listings", "_selected_action": [listing.pk]},
        )
        self.assertEqual(response.status_code, 302)
        listing.refresh_from_db()
        self.assertEqual(listing.status, ItemListing.Status.ARCHIVED)

    def test_seed_demo_runs_twice_without_duplicates(self):
        call_command("seed_demo", "--no-images", stdout=StringIO())
        first = ItemListing.objects.count()
        call_command("seed_demo", "--no-images", stdout=StringIO())
        self.assertEqual(ItemListing.objects.count(), first)
        self.assertGreater(first, 10)
