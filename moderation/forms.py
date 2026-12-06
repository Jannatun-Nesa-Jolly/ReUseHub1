from django import forms

from core.forms import BootstrapFormMixin

from .models import Report


class ReportForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Report
        fields = ["reason", "details"]
        widgets = {
            "details": forms.Textarea(attrs={"rows": 4, "placeholder": "Anything that helps an administrator check it"}),
        }


class ReportReviewForm(BootstrapFormMixin, forms.ModelForm):
    archive_listing = forms.BooleanField(
        required=False, label="Also archive the listing so it disappears from search and browsing"
    )

    class Meta:
        model = Report
        fields = ["status", "admin_note"]
        widgets = {"admin_note": forms.Textarea(attrs={"rows": 3})}
