"""Root URL configuration: every app owns its own urls.py and is included here."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("accounts/", include("accounts.urls")),
    path("listings/", include("listings.urls")),
    path("wishlist/", include("wishlist.urls")),
    path("moderation/", include("moderation.urls")),
]

# Uploaded images are served by Django only while developing (DEBUG=True).
# In production, let the web server (Nginx, Apache) serve MEDIA_ROOT.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
