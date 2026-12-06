from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse

from core.models import TimeStampedModel
from core.validators import IMAGE_VALIDATORS

phone_validator = RegexValidator(
    regex=r"^\+?[0-9][0-9\s-]{6,18}$",
    message="Enter a phone number such as 01712 345678 or +880 1712-345678.",
)


class Profile(TimeStampedModel):
    """Extra details for a user: who they are on campus and which contact details they share."""

    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        ADMIN = "admin", "Admin"

    class ContactPreference(models.TextChoices):
        EMAIL = "email", "Share my email"
        PHONE = "phone", "Share my phone number"
        BOTH = "both", "Share both"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    display_name = models.CharField(max_length=100, blank=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT)
    department = models.CharField(max_length=100, blank=True, help_text="For example CSE, EEE, BBA.")
    phone = models.CharField(max_length=20, blank=True, validators=[phone_validator])
    contact_preference = models.CharField(
        max_length=10,
        choices=ContactPreference.choices,
        default=ContactPreference.EMAIL,
        help_text="Only these details are shown, and only to signed-in members.",
    )
    bio = models.TextField(max_length=300, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True, validators=IMAGE_VALIDATORS)

    class Meta:
        ordering = ["user__username"]

    def __str__(self):
        return self.name

    @property
    def name(self):
        return self.display_name or self.user.get_username()

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN or self.user.is_staff

    def get_absolute_url(self):
        return reverse("accounts:public_profile", args=[self.user.get_username()])

    def contact_details(self):
        """Return only the (label, value) pairs this person chose to share."""
        details = []
        wants_email = self.contact_preference in (self.ContactPreference.EMAIL, self.ContactPreference.BOTH)
        wants_phone = self.contact_preference in (self.ContactPreference.PHONE, self.ContactPreference.BOTH)
        if wants_email and self.user.email:
            details.append(("Email", self.user.email))
        if wants_phone and self.phone:
            details.append(("Phone", self.phone))
        return details
