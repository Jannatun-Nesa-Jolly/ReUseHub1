from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html

from .models import Profile

User = get_user_model()


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    extra = 0
    fields = ("display_name", "role", "department", "phone", "contact_preference", "bio", "avatar")


class UserAdmin(BaseUserAdmin):
    """The normal user admin, with the profile editable on the same page."""

    inlines = [ProfileInline]
    list_display = ("username", "email", "first_name", "last_name", "is_staff", "date_joined")
    list_filter = ("is_staff", "is_superuser", "is_active", "profile__role")


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("avatar_preview", "name", "user", "role", "department", "contact_preference", "created_at")
    list_filter = ("role", "contact_preference")
    search_fields = ("display_name", "user__username", "user__email", "department", "phone")
    raw_id_fields = ("user",)
    readonly_fields = ("created_at", "updated_at")

    @admin.display(description="Photo")
    def avatar_preview(self, obj):
        if obj.avatar:
            return format_html(
                '<img src="{}" width="36" height="36" style="object-fit:cover;border-radius:50%">', obj.avatar.url
            )
        return "-"
