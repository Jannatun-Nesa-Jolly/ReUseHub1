from django.conf import settings
from django.db import models


class SavedItem(models.Model):
    """A listing a member has put on their personal wishlist."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_items")
    listing = models.ForeignKey("listings.ItemListing", on_delete=models.CASCADE, related_name="saved_by")
    note = models.CharField(max_length=200, blank=True, help_text="A reminder for yourself. Only you see it.")
    saved_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-saved_date"]
        constraints = [models.UniqueConstraint(fields=["user", "listing"], name="one_save_per_user_listing")]

    def __str__(self):
        return f"{self.user} saved {self.listing}"
