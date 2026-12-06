from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from core.testutils import make_listing, make_user

from .models import SavedItem


class WishlistTests(TestCase):
    def setUp(self):
        self.owner, self.member = make_user("owner"), make_user("member")
        self.listing = make_listing(self.owner)
        self.toggle = reverse("wishlist:toggle", args=[self.listing.pk])

    def test_toggle_saves_then_removes(self):
        self.client.force_login(self.member)
        self.client.post(self.toggle)
        self.assertTrue(SavedItem.objects.filter(user=self.member, listing=self.listing).exists())
        self.client.post(self.toggle)
        self.assertFalse(SavedItem.objects.exists())

    def test_toggle_needs_post_and_login(self):
        self.assertEqual(self.client.post(self.toggle).status_code, 302)
        self.assertFalse(SavedItem.objects.exists())
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(self.toggle).status_code, 405)

    def test_cannot_save_your_own_listing(self):
        self.client.force_login(self.owner)
        self.client.post(self.toggle)
        self.assertFalse(SavedItem.objects.exists())

    def test_database_blocks_duplicates(self):
        SavedItem.objects.create(user=self.member, listing=self.listing)
        with self.assertRaises(IntegrityError), transaction.atomic():
            SavedItem.objects.create(user=self.member, listing=self.listing)

    def test_redirect_stays_on_this_site(self):
        self.client.force_login(self.member)
        response = self.client.post(self.toggle, {"next": "https://evil.example/phish"})
        self.assertEqual(response.url, self.listing.get_absolute_url())
        response = self.client.post(self.toggle, {"next": "/listings/?q=book"})
        self.assertEqual(response.url, "/listings/?q=book")

    def test_list_shows_only_my_items_and_note_update(self):
        mine = SavedItem.objects.create(user=self.member, listing=self.listing)
        other_listing = make_listing(self.owner, title="Another thing")
        SavedItem.objects.create(user=self.owner, listing=make_listing(self.member, title="Member's own"))
        self.client.force_login(self.member)
        page = self.client.get(reverse("wishlist:list"))
        self.assertContains(page, "Algorithms textbook")
        self.assertNotContains(page, "Member&#x27;s own")
        self.client.post(reverse("wishlist:edit", args=[mine.pk]), {"note": "Ask about the edition"})
        mine.refresh_from_db()
        self.assertEqual(mine.note, "Ask about the edition")

    def test_cannot_touch_someone_elses_saved_item(self):
        theirs = SavedItem.objects.create(user=self.owner, listing=make_listing(self.member, title="Theirs"))
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(reverse("wishlist:edit", args=[theirs.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("wishlist:remove", args=[theirs.pk])).status_code, 404)
        self.assertTrue(SavedItem.objects.filter(pk=theirs.pk).exists())

    def test_remove(self):
        saved = SavedItem.objects.create(user=self.member, listing=self.listing)
        self.client.force_login(self.member)
        self.client.post(reverse("wishlist:remove", args=[saved.pk]))
        self.assertFalse(SavedItem.objects.exists())
