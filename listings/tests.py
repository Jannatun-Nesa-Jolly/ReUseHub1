import os
import shutil
import tempfile
from types import SimpleNamespace

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from core.testutils import image_file, make_category, make_listing, make_staff, make_user
from core.validators import validate_image_size
from wishlist.models import SavedItem

from .models import Category, ItemListing

T, S = ItemListing.ListingType, ItemListing.Status
TEMP_MEDIA = tempfile.mkdtemp()


def listing_data(category, **overrides):
    data = {
        "title": "Calculus textbook", "category": category.pk, "listing_type": "donation", "condition": "good",
        "description": "Stewart, 8th edition, no missing pages.", "pickup_location": "Library",
    }
    data.update(overrides)
    return data


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class ListingCrudTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.owner = make_user("owner")
        self.other = make_user("other")
        self.category = make_category()

    # ---- create
    def test_create_requires_login(self):
        url = reverse("listings:create")
        self.assertRedirects(self.client.get(url), f"{reverse('accounts:login')}?next={url}")

    def test_create_saves_owner_and_image(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("listings:create"), {**listing_data(self.category), "image": image_file()}
        )
        listing = ItemListing.objects.get()
        self.assertRedirects(response, listing.get_absolute_url())
        self.assertEqual(listing.owner, self.owner)
        self.assertTrue(os.path.exists(listing.image.path))

    def test_sale_needs_a_price_and_other_types_drop_it(self):
        self.client.force_login(self.owner)
        url = reverse("listings:create")
        response = self.client.post(url, listing_data(self.category, listing_type="sale"))
        self.assertContains(response, "Enter a price")
        self.client.post(url, listing_data(self.category, listing_type="sale", price="250"))
        self.client.post(url, listing_data(self.category, title="Free notes", price="999"))
        self.assertEqual(ItemListing.objects.get(title="Calculus textbook").price, 250)
        self.assertIsNone(ItemListing.objects.get(title="Free notes").price)

    def test_short_title_and_description_are_rejected(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("listings:create"), listing_data(self.category, title="ab", description="short"))
        self.assertContains(response, "at least 4 characters")
        self.assertContains(response, "at least 10 characters")
        self.assertEqual(ItemListing.objects.count(), 0)

    # ---- image rules from the proposal
    def test_rejects_wrong_type_and_fake_images(self):
        self.client.force_login(self.owner)
        url = reverse("listings:create")
        gif = image_file("anim.gif", fmt="GIF", content_type="image/gif")
        self.assertContains(self.client.post(url, {**listing_data(self.category), "image": gif}), "Upload a JPG, PNG or WebP")
        fake = SimpleUploadedFile("fake.png", b"this is not an image", content_type="image/png")
        self.assertContains(self.client.post(url, {**listing_data(self.category), "image": fake}), "valid image")
        self.assertEqual(ItemListing.objects.count(), 0)

    def test_size_limit_validator(self):
        validate_image_size(SimpleNamespace(size=1024))
        with self.assertRaises(ValidationError):
            validate_image_size(SimpleNamespace(size=3 * 1024 * 1024))

    # ---- read
    def test_list_shows_only_active_and_detail_hides_archived(self):
        active = make_listing(self.owner, title="Visible thing")
        done = make_listing(self.owner, title="Handed over thing")
        done.mark_completed()
        hidden = make_listing(self.owner, title="Archived thing")
        hidden.archive()
        page = self.client.get(reverse("listings:list"))
        self.assertContains(page, "Visible thing")
        self.assertNotContains(page, "Handed over thing")
        self.assertNotContains(page, "Archived thing")
        self.assertEqual(self.client.get(hidden.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(done.get_absolute_url()).status_code, 200)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(hidden.get_absolute_url()).status_code, 200)

    def test_contact_details_only_for_signed_in_members(self):
        listing = make_listing(self.owner)
        self.assertNotContains(self.client.get(listing.get_absolute_url()), "owner@example.com")
        self.client.force_login(self.other)
        self.assertContains(self.client.get(listing.get_absolute_url()), "owner@example.com")

    def test_views_count_ignores_the_owner(self):
        listing = make_listing(self.owner)
        self.client.force_login(self.owner)
        self.client.get(listing.get_absolute_url())
        listing.refresh_from_db()
        self.assertEqual(listing.views_count, 0)
        self.client.force_login(self.other)
        self.client.get(listing.get_absolute_url())
        listing.refresh_from_db()
        self.assertEqual(listing.views_count, 1)

    # ---- update + delete: owner only
    def test_only_the_owner_can_edit_or_delete(self):
        listing = make_listing(self.owner)
        edit, delete = reverse("listings:update", args=[listing.pk]), reverse("listings:delete", args=[listing.pk])
        self.assertEqual(self.client.get(edit).status_code, 302)  # anonymous goes to login
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(edit).status_code, 403)
        self.assertEqual(self.client.post(edit, listing_data(self.category, title="Hacked title")).status_code, 403)
        self.assertEqual(self.client.post(delete).status_code, 403)
        self.assertTrue(ItemListing.objects.filter(pk=listing.pk, title="Algorithms textbook").exists())
        self.client.force_login(make_staff())
        self.assertEqual(self.client.get(edit).status_code, 403)  # staff moderate through reports and admin instead

    def test_owner_can_update(self):
        listing = make_listing(self.owner)
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("listings:update", args=[listing.pk]), listing_data(self.category, title="Updated title here")
        )
        self.assertRedirects(response, listing.get_absolute_url())
        listing.refresh_from_db()
        self.assertEqual(listing.title, "Updated title here")

    def test_delete_removes_listing_and_its_image_file(self):
        self.client.force_login(self.owner)
        self.client.post(reverse("listings:create"), {**listing_data(self.category), "image": image_file()})
        listing = ItemListing.objects.get()
        path = listing.image.path
        self.assertEqual(self.client.get(reverse("listings:delete", args=[listing.pk])).status_code, 200)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("listings:delete", args=[listing.pk]))
        self.assertFalse(ItemListing.objects.exists())
        self.assertFalse(os.path.exists(path))

    def test_replacing_and_clearing_the_image_removes_old_files(self):
        self.client.force_login(self.owner)
        self.client.post(reverse("listings:create"), {**listing_data(self.category), "image": image_file("a.png")})
        listing = ItemListing.objects.get()
        first = listing.image.path
        url = reverse("listings:update", args=[listing.pk])
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(url, {**listing_data(self.category), "image": image_file("b.png")})
        self.assertFalse(os.path.exists(first))
        listing.refresh_from_db()
        second = listing.image.path
        self.assertTrue(os.path.exists(second))
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(url, {**listing_data(self.category), "image-clear": "on"})
        self.assertFalse(os.path.exists(second))

    # ---- status actions
    def test_status_actions_are_post_only_and_owner_only(self):
        listing = make_listing(self.owner)
        complete = reverse("listings:complete", args=[listing.pk])
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(complete).status_code, 405)
        self.client.post(complete)
        listing.refresh_from_db()
        self.assertEqual(listing.status, S.COMPLETED)
        self.client.post(reverse("listings:archive", args=[listing.pk]))
        listing.refresh_from_db()
        self.assertEqual(listing.status, S.ARCHIVED)
        self.client.post(reverse("listings:restore", args=[listing.pk]))
        listing.refresh_from_db()
        self.assertEqual(listing.status, S.ACTIVE)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(complete).status_code, 403)

    def test_my_listings_filters_by_status(self):
        make_listing(self.owner, title="Live one")
        make_listing(self.owner, title="Old one").archive()
        make_listing(self.other, title="Someone else's")
        self.client.force_login(self.owner)
        page = self.client.get(reverse("listings:mine"), {"status": "archived"})
        self.assertContains(page, "Old one")
        self.assertNotContains(page, "Live one")
        self.assertNotContains(page, "Someone else's")


class SearchAndFilterTests(TestCase):
    def setUp(self):
        owner = make_user("owner")
        self.books, self.tech = make_category("Books and notes"), make_category("Electronics")
        make_listing(owner, self.books, title="Physics textbook", listing_type=T.SALE, price="300", condition="fair")
        make_listing(owner, self.books, title="Chemistry notes", listing_type=T.DONATION, condition="good")
        make_listing(owner, self.tech, title="Scientific calculator", listing_type=T.EXCHANGE, condition="like_new")
        make_listing(owner, self.tech, title="USB charger", listing_type=T.DONATION, condition="good",
                     description="Fast charger for phones, works with a cable.")

    def titles(self, **params):
        response = self.client.get(reverse("listings:list"), params)
        return [l.title for l in response.context["listings"]]

    def test_keyword_search_matches_title_description_and_category(self):
        self.assertEqual(self.titles(q="calculator"), ["Scientific calculator"])
        self.assertEqual(self.titles(q="phones cable"), ["USB charger"])
        self.assertEqual(sorted(self.titles(q="electronics")), ["Scientific calculator", "USB charger"])
        self.assertEqual(self.titles(q="nothing like this"), [])

    def test_category_condition_and_type_filters(self):
        self.assertEqual(sorted(self.titles(category=self.books.slug)), ["Chemistry notes", "Physics textbook"])
        self.assertEqual(self.titles(condition="fair"), ["Physics textbook"])
        self.assertEqual(self.titles(listing_type="exchange"), ["Scientific calculator"])
        self.assertEqual(self.titles(listing_type="donation", category=self.tech.slug), ["USB charger"])

    def test_reuse_first_puts_donations_and_exchanges_before_sales(self):
        order = self.titles()
        self.assertEqual(order[-1], "Physics textbook")
        self.assertEqual(self.titles(sort="oldest")[0], "Physics textbook")
        self.assertEqual(self.titles(sort="title")[0], "Chemistry notes")

    def test_bad_filter_values_do_not_crash(self):
        response = self.client.get(reverse("listings:list"), {"category": "nope", "sort": "banana", "page": "abc"})
        self.assertEqual(response.status_code, 200)

    def test_pagination_keeps_filters(self):
        owner = make_user("bulk")
        for n in range(12):
            make_listing(owner, self.books, title=f"Extra book {n}")
        response = self.client.get(reverse("listings:list"), {"q": "Extra", "page": 2})
        self.assertEqual(len(response.context["listings"]), 3)
        self.assertContains(response, "q=Extra&amp;page=1")


class CategoryCrudTests(TestCase):
    def setUp(self):
        self.staff, self.member = make_staff(), make_user("member")

    def test_slug_is_generated_and_unique(self):
        a = Category.objects.create(name="Lab gear")
        b = Category.objects.create(name="Lab  gear!")  # different name, same slug base
        self.assertEqual(a.slug, "lab-gear")
        self.assertEqual(b.slug, "lab-gear-2")

    def test_only_staff_can_manage_categories(self):
        url = reverse("listings:category_list")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.member)
        for name in ("category_list", "category_create"):
            self.assertEqual(self.client.get(reverse(f"listings:{name}")).status_code, 403)

    def test_staff_create_update_delete(self):
        self.client.force_login(self.staff)
        self.client.post(reverse("listings:category_create"), {"name": "Music", "description": "", "icon": "bi-music-note"})
        category = Category.objects.get(name="Music")
        self.client.post(reverse("listings:category_update", args=[category.pk]),
                         {"name": "Music and instruments", "description": "", "icon": "bi-music-note"})
        category.refresh_from_db()
        self.assertEqual(category.name, "Music and instruments")
        self.client.post(reverse("listings:category_delete", args=[category.pk]))
        self.assertFalse(Category.objects.filter(pk=category.pk).exists())

    def test_category_with_listings_cannot_be_deleted(self):
        category = make_category("Books and notes")
        make_listing(make_user("owner"), category)
        self.client.force_login(self.staff)
        response = self.client.post(reverse("listings:category_delete", args=[category.pk]), follow=True)
        self.assertContains(response, "still has listings")
        self.assertTrue(Category.objects.filter(pk=category.pk).exists())
