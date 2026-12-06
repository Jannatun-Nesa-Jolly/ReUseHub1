from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from core.testutils import make_listing, make_staff, make_user
from listings.models import ItemListing

from .models import Report


class ReportTests(TestCase):
    def setUp(self):
        self.owner, self.reporter, self.staff = make_user("owner"), make_user("reporter"), make_staff()
        self.listing = make_listing(self.owner)
        self.create_url = reverse("moderation:report_create", args=[self.listing.pk])

    def test_member_can_report_once(self):
        self.client.force_login(self.reporter)
        response = self.client.post(self.create_url, {"reason": "outdated", "details": "Already given away"})
        self.assertRedirects(response, self.listing.get_absolute_url())
        self.assertEqual(Report.objects.get().status, Report.Status.OPEN)
        self.client.post(self.create_url, {"reason": "spam", "details": ""})
        self.assertEqual(Report.objects.count(), 1)

    def test_can_report_again_after_the_first_is_closed(self):
        self.client.force_login(self.reporter)
        self.client.post(self.create_url, {"reason": "spam", "details": ""})
        Report.objects.update(status=Report.Status.DISMISSED)
        self.client.post(self.create_url, {"reason": "unsafe", "details": ""})
        self.assertEqual(Report.objects.count(), 2)

    def test_database_allows_only_one_open_report_per_member_and_listing(self):
        Report.objects.create(reporter=self.reporter, listing=self.listing, reason="spam")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Report.objects.create(reporter=self.reporter, listing=self.listing, reason="other")

    def test_owner_cannot_report_own_listing_and_anonymous_is_sent_to_login(self):
        self.client.force_login(self.owner)
        self.client.post(self.create_url, {"reason": "spam", "details": ""})
        self.assertEqual(Report.objects.count(), 0)
        self.client.logout()
        self.assertEqual(self.client.get(self.create_url).status_code, 302)

    def test_a_reason_is_required(self):
        self.client.force_login(self.reporter)
        response = self.client.post(self.create_url, {"reason": "", "details": "x"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Report.objects.count(), 0)

    def test_my_reports_shows_only_my_reports(self):
        Report.objects.create(reporter=self.reporter, listing=self.listing, reason="spam", admin_note="Checked, thanks")
        other = make_user("someone")
        Report.objects.create(reporter=other, listing=self.listing, reason="unsafe")
        self.client.force_login(self.reporter)
        page = self.client.get(reverse("moderation:my_reports"))
        self.assertEqual(len(page.context["reports"]), 1)
        self.assertContains(page, "Checked, thanks")


class ModerationQueueTests(TestCase):
    def setUp(self):
        self.owner, self.reporter, self.staff = make_user("owner"), make_user("reporter"), make_staff()
        self.listing = make_listing(self.owner)
        self.report = Report.objects.create(reporter=self.reporter, listing=self.listing, reason="outdated")

    def test_queue_is_staff_only(self):
        url = reverse("moderation:report_list")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.reporter)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.get(reverse("moderation:report_review", args=[self.report.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("moderation:report_delete", args=[self.report.pk])).status_code, 403)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(url), self.listing.title)

    def test_status_tabs(self):
        self.client.force_login(self.staff)
        Report.objects.update(status=Report.Status.RESOLVED)
        url = reverse("moderation:report_list")
        self.assertEqual(len(self.client.get(url).context["reports"]), 0)
        self.assertEqual(len(self.client.get(url, {"status": "resolved"}).context["reports"]), 1)
        self.assertEqual(len(self.client.get(url, {"status": "all"}).context["reports"]), 1)
        self.assertEqual(self.client.get(url, {"status": "junk"}).status_code, 200)

    def test_review_records_the_reviewer_and_can_archive_the_listing(self):
        self.client.force_login(self.staff)
        response = self.client.post(
            reverse("moderation:report_review", args=[self.report.pk]),
            {"status": "resolved", "admin_note": "Confirmed outdated.", "archive_listing": "on"},
        )
        self.assertRedirects(response, reverse("moderation:report_list"))
        self.report.refresh_from_db()
        self.listing.refresh_from_db()
        self.assertEqual(self.report.status, Report.Status.RESOLVED)
        self.assertEqual(self.report.reviewed_by, self.staff)
        self.assertIsNotNone(self.report.reviewed_at)
        self.assertEqual(self.listing.status, ItemListing.Status.ARCHIVED)

    def test_dismissing_leaves_the_listing_alone(self):
        self.client.force_login(self.staff)
        self.client.post(reverse("moderation:report_review", args=[self.report.pk]), {"status": "dismissed", "admin_note": ""})
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.status, ItemListing.Status.ACTIVE)

    def test_staff_can_delete_a_report(self):
        self.client.force_login(self.staff)
        self.client.post(reverse("moderation:report_delete", args=[self.report.pk]))
        self.assertFalse(Report.objects.exists())

    def test_staff_see_the_open_report_badge_in_the_menu(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("core:home")).context["open_reports_count"], 1)
