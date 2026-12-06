from core.files import connect_image_cleanup

from .models import ItemListing

connect_image_cleanup(ItemListing, "image")
