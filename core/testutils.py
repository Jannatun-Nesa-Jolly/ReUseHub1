"""Small helpers shared by every app's tests."""
import io

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from listings.models import Category, ItemListing

User = get_user_model()


def make_user(username="alice", password="pass12345!", **extra):
    extra.setdefault("email", f"{username}@example.com")
    return User.objects.create_user(username=username, password=password, **extra)


def make_staff(username="boss", password="pass12345!"):
    return User.objects.create_user(
        username=username, password=password, email=f"{username}@example.com", is_staff=True
    )


def make_category(name="Books and notes", **extra):
    return Category.objects.create(name=name, **extra)


def make_listing(owner, category=None, **extra):
    defaults = dict(
        title="Algorithms textbook",
        description="A well-kept copy with a few notes in the margins.",
        listing_type=ItemListing.ListingType.DONATION,
        condition=ItemListing.Condition.GOOD,
    )
    defaults.update(extra)
    return ItemListing.objects.create(owner=owner, category=category or make_category_once(), **defaults)


def make_category_once():
    return Category.objects.get_or_create(name="Books and notes")[0]


def image_file(name="photo.png", fmt="PNG", size=(40, 30), content_type="image/png"):
    buffer = io.BytesIO()
    Image.new("RGB", size, (30, 120, 90)).save(buffer, format=fmt)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=content_type)
