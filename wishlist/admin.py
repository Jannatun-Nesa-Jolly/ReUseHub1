from django.contrib import admin

from .models import SavedItem


@admin.register(SavedItem)
class SavedItemAdmin(admin.ModelAdmin):
    list_display = ("user", "listing", "note", "saved_date")
    list_filter = ("saved_date",)
    search_fields = ("user__username", "listing__title", "note")
    raw_id_fields = ("user", "listing")
    date_hierarchy = "saved_date"
    list_select_related = ("user", "listing")
