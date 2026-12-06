from django import forms

from core.forms import BootstrapFormMixin

from .models import SavedItem


class SavedItemNoteForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = SavedItem
        fields = ["note"]
        widgets = {"note": forms.TextInput(attrs={"placeholder": "For example: ask about the edition"})}
