"""
python manage.py seed_demo            create sample data (safe to run twice)
python manage.py seed_demo --reset    remove the sample users and their listings first
python manage.py seed_demo --no-images   skip the generated photos

For development and demos only: it creates accounts with well-known passwords.
"""
import io
import textwrap

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from accounts.models import Profile
from listings.models import Category, ItemListing
from moderation.models import Report
from wishlist.models import SavedItem

User = get_user_model()
T, C, S = ItemListing.ListingType, ItemListing.Condition, ItemListing.Status

CATEGORIES = [
    ("Books and notes", "bi-book", "Textbooks, lecture notes and novels"),
    ("Electronics", "bi-laptop", "Calculators, chargers, headphones"),
    ("Lab and engineering", "bi-cpu", "Lab coats, kits, drawing tools"),
    ("Stationery", "bi-pencil", "Notebooks, pens, folders"),
    ("Clothing and accessories", "bi-handbag", "Bags, jackets, uniforms"),
    ("Dorm and furniture", "bi-lamp", "Lamps, kettles, small furniture"),
    ("Sports and hobbies", "bi-bicycle", "Equipment, instruments, games"),
]

USERS = [
    # username, display name, department, phone, contact preference
    ("nusrat", "Nusrat Jahan", "CSE", "01711-000111", Profile.ContactPreference.BOTH),
    ("rafi", "Rafi Ahmed", "EEE", "01811-000222", Profile.ContactPreference.EMAIL),
    ("sadia", "Sadia Islam", "BBA", "01911-000333", Profile.ContactPreference.PHONE),
    ("tanvir", "Tanvir Hasan", "CSE", "", Profile.ContactPreference.EMAIL),
]

LISTINGS = [
    # owner, category, title, type, condition, price, location, description
    ("nusrat", "Books and notes", "Introduction to Algorithms, 3rd edition", T.DONATION, C.GOOD, None, "Library entrance",
     "Cormen et al. A few pencil notes in the margins. Great for the Data Structures and Algorithms courses."),
    ("nusrat", "Books and notes", "Digital Logic Design lecture notes", T.DONATION, C.LIKE_NEW, None, "CSE department office",
     "Handwritten notes for the whole semester, scanned and printed. Includes solved past questions."),
    ("rafi", "Electronics", "Casio fx-991EX scientific calculator", T.SALE, C.GOOD, "1200", "Cafeteria, ground floor",
     "Works perfectly, new batteries. Cover included. Price is negotiable for juniors."),
    ("rafi", "Lab and engineering", "Arduino Uno starter kit", T.EXCHANGE, C.GOOD, None, "EEE lab corridor",
     "Board, breadboard, jumper wires and sensors. Looking to swap for a Raspberry Pi Pico or a soldering iron."),
    ("sadia", "Stationery", "A3 drawing board with T-square", T.DONATION, C.FAIR, None, "Architecture building lobby",
     "Used for two semesters. One corner is chipped but it is still flat and usable."),
    ("sadia", "Dorm and furniture", "Electric kettle, 1.5 litre", T.SALE, C.LIKE_NEW, "450", "Girls' hostel gate",
     "Used for a few months. Auto shut-off works. Moving out, so I need it gone by Friday."),
    ("tanvir", "Clothing and accessories", "Black lab coat, size M", T.DONATION, C.GOOD, None, "Science block, room 204",
     "Washed and ironed. Fits a medium. Name tag has been removed."),
    ("tanvir", "Sports and hobbies", "Badminton racket pair with shuttles", T.EXCHANGE, C.FAIR, None, "Gymnasium",
     "Two rackets and six shuttles. Would swap for a football or a pair of running shoes in size 42."),
    ("nusrat", "Electronics", "Laptop cooling pad", T.SALE, C.GOOD, "600", "Library entrance",
     "Two fans, USB powered. Fits up to 15.6 inch laptops."),
    ("rafi", "Books and notes", "Engineering Mathematics (Kreyszig)", T.SALE, C.FAIR, "350", "EEE lab corridor",
     "Cover is worn, pages are intact. Highlighted chapters on Laplace transforms."),
    ("sadia", "Stationery", "Ring binders and folders, set of 10", T.DONATION, C.NEW, None, "Girls' hostel gate",
     "Bought too many. Unused, still in the plastic."),
    ("tanvir", "Dorm and furniture", "Study lamp with clamp", T.EXCHANGE, C.GOOD, None, "Science block, room 204",
     "LED, three brightness levels. Would swap for a power strip or a desk organiser."),
    ("nusrat", "Clothing and accessories", "Laptop backpack, 25 litre", T.DONATION, C.GOOD, None, "CSE department office",
     "Padded laptop compartment, strong zips. Has a small ink stain on the front pocket."),
    ("rafi", "Electronics", "Wired earphones with mic", T.DONATION, C.LIKE_NEW, None, "Cafeteria, ground floor",
     "Barely used. Right-angle jack. Free to anyone who needs them for online classes."),
]

TYPE_COLORS = {T.DONATION: (240, 169, 33), T.EXCHANGE: (43, 139, 168), T.SALE: (91, 107, 122)}


def make_image(title, category, listing_type):
    """A simple generated photo: coloured background, big initial, title on a label."""
    base = TYPE_COLORS[listing_type]
    img = Image.new("RGB", (800, 600), tuple(int(c * 0.25 + 255 * 0.75) for c in base))
    draw = ImageDraw.Draw(img)
    big, mid, small = (ImageFont.load_default(size=n) for n in (220, 38, 26))
    draw.ellipse((260, 60, 540, 340), fill=base)
    initial = category[0].upper()
    box = draw.textbbox((0, 0), initial, font=big)
    draw.text((400 - (box[2] - box[0]) / 2 - box[0], 200 - (box[3] - box[1]) / 2 - box[1]), initial, font=big, fill="white")
    draw.rounded_rectangle((60, 380, 740, 560), radius=18, fill="white", outline=base, width=6)
    draw.ellipse((84, 404, 108, 428), fill=tuple(int(c * 0.25 + 255 * 0.75) for c in base), outline=base, width=4)
    y = 410
    for line in textwrap.wrap(title, width=34)[:2]:
        draw.text((130, y), line, font=mid, fill=(23, 53, 46))
        y += 48
    draw.text((130, 510), category, font=small, fill=(90, 106, 100))
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=85)
    return ContentFile(buffer.getvalue())


class Command(BaseCommand):
    help = "Create sample categories, users, listings, saved items and reports for development."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete the sample users (and their listings) first.")
        parser.add_argument("--no-images", action="store_true", help="Do not generate photos for the listings.")

    def handle(self, *args, **opts):
        if opts["reset"]:
            deleted, _ = User.objects.filter(username__in=[u[0] for u in USERS]).delete()
            self.stdout.write(f"Removed {deleted} objects belonging to the sample users.")

        categories = {}
        for name, icon, description in CATEGORIES:
            categories[name], _ = Category.objects.get_or_create(name=name, defaults={"icon": icon, "description": description})

        admin, created = User.objects.get_or_create(
            username="admin", defaults={"email": "admin@reusehub.test", "is_staff": True, "is_superuser": True}
        )
        if created:
            admin.set_password("admin12345")
            admin.save()
            admin.profile.display_name = "Campus admin"
            admin.profile.role = Profile.Role.ADMIN
            admin.profile.save()

        users = {}
        for username, name, dept, phone, preference in USERS:
            user, created = User.objects.get_or_create(username=username, defaults={"email": f"{username}@reusehub.test"})
            if created:
                user.set_password("demo12345")
                user.save()
            profile = user.profile
            profile.display_name, profile.department, profile.phone, profile.contact_preference = name, dept, phone, preference
            profile.save()
            users[username] = user

        made = 0
        for owner, category, title, ltype, condition, price, place, description in LISTINGS:
            listing, created = ItemListing.objects.get_or_create(
                owner=users[owner], title=title,
                defaults=dict(
                    category=categories[category], listing_type=ltype, condition=condition,
                    price=price, pickup_location=place, description=description,
                ),
            )
            if created:
                made += 1
                if not opts["no_images"]:
                    listing.image.save(f"seed-{listing.pk}.jpg", make_image(title, category, ltype), save=True)

        # A finished handover, so the "handed over" counter and statuses have something to show.
        ItemListing.objects.filter(title="Wired earphones with mic").update(status=S.COMPLETED)

        by_title = {l.title: l for l in ItemListing.objects.all()}
        for who, title, note in [
            ("rafi", "Introduction to Algorithms, 3rd edition", "Ask about the lab edition"),
            ("rafi", "Black lab coat, size M", ""),
            ("sadia", "Arduino Uno starter kit", "Offer the drawing board?"),
        ]:
            SavedItem.objects.get_or_create(user=users[who], listing=by_title[title], defaults={"note": note})

        Report.objects.get_or_create(
            reporter=users["sadia"], listing=by_title["Laptop cooling pad"], status=Report.Status.OPEN,
            defaults={"reason": Report.Reason.OUTDATED, "details": "The owner said it was sold last week."},
        )
        Report.objects.get_or_create(
            reporter=users["tanvir"], listing=by_title["Electric kettle, 1.5 litre"], status=Report.Status.RESOLVED,
            defaults={
                "reason": Report.Reason.MISLEADING, "details": "Photo looks like a different kettle.",
                "admin_note": "Checked with the owner, who replaced the photo.",
                "reviewed_by": admin, "reviewed_at": timezone.now(),
            },
        )

        self.stdout.write(self.style.SUCCESS(f"Done. {made} new listing(s). {ItemListing.objects.count()} in total."))
        self.stdout.write("Admin login:    admin / admin12345")
        self.stdout.write("Student logins: nusrat, rafi, sadia, tanvir / demo12345")
