from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Case, IntegerField, Q, Value, When
from django.urls import reverse
from django.utils.text import slugify

from core.models import TimeStampedModel
from core.validators import IMAGE_VALIDATORS


class Category(TimeStampedModel):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True, blank=True)
    description = models.CharField(max_length=200, blank=True)
    icon = models.CharField(
        max_length=40,
        default="bi-box-seam",
        help_text="A Bootstrap Icons class, for example bi-book or bi-laptop.",
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "category"
            slug, n = base, 2
            while Category.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        super().save(*args, **kwargs)


class ItemListingQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=self.model.Status.ACTIVE)

    def search(self, text):
        """Every word must appear in the title, description or category name."""
        qs = self
        for word in (text or "").split():
            qs = qs.filter(
                Q(title__icontains=word) | Q(description__icontains=word) | Q(category__name__icontains=word)
            )
        return qs

    def reuse_first(self):
        """Donations first, then exchanges, then sales; newest first inside each group."""
        T = self.model.ListingType
        rank = Case(
            When(listing_type=T.DONATION, then=Value(0)),
            When(listing_type=T.EXCHANGE, then=Value(1)),
            default=Value(2),
            output_field=IntegerField(),
        )
        return self.annotate(reuse_rank=rank).order_by("reuse_rank", "-created_at")


class ItemListing(TimeStampedModel):
    class Condition(models.TextChoices):
        NEW = "new", "Brand new"
        LIKE_NEW = "like_new", "Like new"
        GOOD = "good", "Good"
        FAIR = "fair", "Fair, shows wear"

    class ListingType(models.TextChoices):
        SALE = "sale", "For sale"
        EXCHANGE = "exchange", "Exchange"
        DONATION = "donation", "Donation (free)"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        ARCHIVED = "archived", "Archived"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="listings")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="listings")
    title = models.CharField(max_length=120)
    description = models.TextField()
    condition = models.CharField(max_length=10, choices=Condition.choices, default=Condition.GOOD)
    listing_type = models.CharField(max_length=10, choices=ListingType.choices, default=ListingType.DONATION)
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Only for items that are for sale.",
    )
    pickup_location = models.CharField(
        max_length=120, blank=True, help_text="Where you can hand it over, for example Library entrance."
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    image = models.ImageField(upload_to="listings/%Y/%m/", blank=True, null=True, validators=IMAGE_VALIDATORS)
    views_count = models.PositiveIntegerField(default=0, editable=False)

    objects = ItemListingQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "listing_type"])]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("listings:detail", args=[self.pk])

    def clean(self):
        if self.listing_type == self.ListingType.SALE:
            if self.price is None:
                raise ValidationError({"price": "Enter a price for an item that is for sale."})
        else:
            self.price = None

    # --- small helpers used by views and templates ---
    @property
    def type_word(self):
        return {"donation": "Free", "exchange": "Swap", "sale": "For sale"}[self.listing_type]

    @property
    def is_active(self):
        return self.status == self.Status.ACTIVE

    def is_owned_by(self, user):
        return user.is_authenticated and self.owner_id == user.pk

    def _set_status(self, status):
        self.status = status
        self.save(update_fields=["status", "updated_at"])

    def mark_completed(self):
        self._set_status(self.Status.COMPLETED)

    def archive(self):
        self._set_status(self.Status.ARCHIVED)

    def restore(self):
        self._set_status(self.Status.ACTIVE)
