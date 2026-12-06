from django.conf import settings
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel


class Report(TimeStampedModel):
    """A member's report of a suspicious, outdated or unsafe listing, reviewed by an administrator."""

    class Reason(models.TextChoices):
        SPAM = "spam", "Spam or advertising"
        OUTDATED = "outdated", "Outdated or already given away"
        UNSAFE = "unsafe", "Unsafe or prohibited item"
        MISLEADING = "misleading", "Misleading description or photos"
        INAPPROPRIATE = "inappropriate", "Inappropriate content"
        OTHER = "other", "Something else"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        RESOLVED = "resolved", "Resolved"
        DISMISSED = "dismissed", "Dismissed"

    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports_filed")
    listing = models.ForeignKey("listings.ItemListing", on_delete=models.CASCADE, related_name="reports")
    reason = models.CharField(max_length=15, choices=Reason.choices)
    details = models.TextField(blank=True, max_length=1000)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN, db_index=True)
    admin_note = models.TextField(blank=True, max_length=1000, help_text="Visible to administrators and the reporter.")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="reports_reviewed"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["reporter", "listing"],
                condition=Q(status="open"),
                name="one_open_report_per_user_listing",
            )
        ]

    def __str__(self):
        return f"Report on '{self.listing}' ({self.get_reason_display()})"
