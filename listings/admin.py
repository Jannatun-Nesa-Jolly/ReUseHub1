from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html

from .models import Category, ItemListing


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon", "listing_count", "created_at")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "updated_at")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_listing_count=Count("listings"))

    @admin.display(description="Listings", ordering="_listing_count")
    def listing_count(self, obj):
        return obj._listing_count


@admin.register(ItemListing)
class ItemListingAdmin(admin.ModelAdmin):
    list_display = ("thumb", "title", "owner", "category", "listing_type", "condition", "status", "views_count", "created_at")
    list_display_links = ("thumb", "title")
    list_filter = ("status", "listing_type", "condition", "category", "created_at")
    search_fields = ("title", "description", "owner__username", "owner__email", "pickup_location")
    date_hierarchy = "created_at"
    raw_id_fields = ("owner",)
    readonly_fields = ("views_count", "created_at", "updated_at", "image_preview")
    list_select_related = ("owner", "category")
    actions = ["mark_completed", "archive_listings", "restore_listings"]
    fieldsets = (
        ("What is it", {"fields": ("title", "category", "description", "condition", "image", "image_preview")}),
        ("Terms", {"fields": ("listing_type", "price", "pickup_location")}),
        ("Status", {"fields": ("owner", "status", "views_count", "created_at", "updated_at")}),
    )

    @admin.display(description="Photo")
    def thumb(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="48" height="36" style="object-fit:cover;border-radius:4px">', obj.image.url)
        return "-"

    @admin.display(description="Current image")
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="max-width:260px;border-radius:6px">', obj.image.url)
        return "No image"

    @admin.action(description="Mark selected listings as completed")
    def mark_completed(self, request, queryset):
        self.message_user(request, f"{queryset.update(status=ItemListing.Status.COMPLETED)} listing(s) marked completed.")

    @admin.action(description="Archive selected listings")
    def archive_listings(self, request, queryset):
        self.message_user(request, f"{queryset.update(status=ItemListing.Status.ARCHIVED)} listing(s) archived.")

    @admin.action(description="Make selected listings active again")
    def restore_listings(self, request, queryset):
        self.message_user(request, f"{queryset.update(status=ItemListing.Status.ACTIVE)} listing(s) set to active.")
