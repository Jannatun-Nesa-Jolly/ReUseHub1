import os
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from core.testutils import image_file, make_listing, make_user
from listings.models import ItemListing

from .models import Profile

User = get_user_model()
TEMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class AccountTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def register(self, **overrides):
        data = {
            "username": "newbie", "email": "newbie@example.com", "display_name": "New Bie",
            "password1": "a-Strong-pass-123", "password2": "a-Strong-pass-123",
        }
        data.update(overrides)
        return self.client.post(reverse("accounts:register"), data)

    def test_register_creates_user_profile_and_logs_in(self):
        response = self.register()
        self.assertRedirects(response, reverse("core:dashboard"))
        user = User.objects.get(username="newbie")
        self.assertEqual(user.profile.display_name, "New Bie")
        self.assertEqual(user.profile.role, Profile.Role.STUDENT)
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_register_rejects_duplicate_email(self):
        make_user("old", email="newbie@example.com")
        response = self.register()
        self.assertContains(response, "already exists")
        self.assertFalse(User.objects.filter(username="newbie").exists())

    def test_login_and_logout(self):
        make_user("sam", password="pass12345!")
        self.assertEqual(self.client.post(reverse("accounts:login"), {"username": "sam", "password": "pass12345!"}).status_code, 302)
        self.client.post(reverse("accounts:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_staff_user_gets_admin_role(self):
        staff = make_user("staffer", is_staff=True)
        self.assertEqual(staff.profile.role, Profile.Role.ADMIN)
        self.assertTrue(staff.profile.is_admin)

    def test_contact_details_follow_the_preference(self):
        user = make_user("sam", email="sam@example.com")
        profile = user.profile
        profile.phone = "01711 000111"
        profile.contact_preference = Profile.ContactPreference.EMAIL
        self.assertEqual(profile.contact_details(), [("Email", "sam@example.com")])
        profile.contact_preference = Profile.ContactPreference.PHONE
        self.assertEqual(profile.contact_details(), [("Phone", "01711 000111")])
        profile.contact_preference = Profile.ContactPreference.BOTH
        self.assertEqual(len(profile.contact_details()), 2)

    def test_profile_hides_contact_details_from_visitors(self):
        user = make_user("sam", email="sam@example.com")
        public_url = reverse("accounts:public_profile", args=["sam"])
        self.assertNotContains(self.client.get(public_url), "sam@example.com")
        self.client.force_login(make_user("viewer"))
        self.assertContains(self.client.get(public_url), "sam@example.com")

    def test_profile_edit_updates_and_validates_phone_preference(self):
        user = make_user("sam")
        self.client.force_login(user)
        url = reverse("accounts:profile_edit")
        bad = self.client.post(url, {"email": "sam@example.com", "display_name": "Sam", "contact_preference": "phone"})
        self.assertContains(bad, "Add a phone number")
        good = self.client.post(url, {
            "email": "sam2@example.com", "display_name": "Sam R", "department": "CSE",
            "phone": "01711 000111", "contact_preference": "both", "bio": "Hello",
        })
        self.assertRedirects(good, reverse("accounts:my_profile"))
        user.refresh_from_db()
        self.assertEqual(user.email, "sam2@example.com")
        self.assertEqual(user.profile.department, "CSE")

    def test_replacing_avatar_removes_the_old_file(self):
        user = make_user("sam")
        self.client.force_login(user)
        url = reverse("accounts:profile_edit")
        base = {"email": user.email, "display_name": "Sam", "contact_preference": "email"}
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(url, {**base, "avatar": image_file("first.png")})
        first_path = user.profile.__class__.objects.get(user=user).avatar.path
        self.assertTrue(os.path.exists(first_path))
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(url, {**base, "avatar": image_file("second.png")})
        self.assertFalse(os.path.exists(first_path))
        self.assertTrue(os.path.exists(Profile.objects.get(user=user).avatar.path))

    def test_delete_account_needs_the_right_password_and_removes_listings(self):
        user = make_user("sam", password="pass12345!")
        make_listing(user)
        self.client.force_login(user)
        url = reverse("accounts:account_delete")
        self.client.post(url, {"password": "wrong"})
        self.assertTrue(User.objects.filter(pk=user.pk).exists())
        self.assertRedirects(self.client.post(url, {"password": "pass12345!"}), reverse("core:home"))
        self.assertFalse(User.objects.filter(pk=user.pk).exists())
        self.assertEqual(ItemListing.objects.count(), 0)

    def test_password_change(self):
        user = make_user("sam", password="pass12345!")
        self.client.force_login(user)
        response = self.client.post(reverse("accounts:password_change"), {
            "old_password": "pass12345!", "new_password1": "a-Different-pass-9", "new_password2": "a-Different-pass-9",
        })
        self.assertRedirects(response, reverse("accounts:my_profile"))
        user.refresh_from_db()
        self.assertTrue(user.check_password("a-Different-pass-9"))
