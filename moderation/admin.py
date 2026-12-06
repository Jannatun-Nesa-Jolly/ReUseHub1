from django.contrib import admin
from django.utils import timezone

from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("listing", "reason", "reporter", "status", "reviewed_by", "created_at")
    list_filter = ("status", "reason", "created_at")
    search_fields = ("listing__title", "reporter__username", "details", "admin_note")
    raw_id_fields = ("listing", "reporter", "reviewed_by")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"
    list_select_related = ("listing", "reporter", "reviewed_by")
    actions = ["mark_resolved", "mark_dismissed"]

    def _review(self, request, queryset, status):
        count = queryset.update(status=status, reviewed_by=request.user, reviewed_at=timezone.now())
        self.message_user(request, f"{count} report(s) marked {status}.")

    @admin.action(description="Mark selected reports as resolved")
    def mark_resolved(self, request, queryset):
        self._review(request, queryset, Report.Status.RESOLVED)

    @admin.action(description="Dismiss selected reports")
    def mark_dismissed(self, request, queryset):
        self._review(request, queryset, Report.Status.DISMISSED)
