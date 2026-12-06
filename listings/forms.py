from django import forms

from core.forms import BootstrapFormMixin

from .models import Category, ItemListing


class ItemListingForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ItemListing
        fields = ["title", "category", "listing_type", "condition", "price", "description", "pickup_location", "image"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "image": forms.ClearableFileInput(
                attrs={"accept": "image/jpeg,image/png,image/webp", "data-preview": "image-preview", "data-max-mb": "2"}
            ),
        }
        labels = {"image": "Choose a photo"}
        help_texts = {"image": "Optional. JPG, PNG or WebP, up to 2 MB."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].empty_label = "Choose a category"

    def clean_title(self):
        title = " ".join(self.cleaned_data["title"].split())
        if len(title) < 4:
            raise forms.ValidationError("Give the item a title of at least 4 characters.")
        return title

    def clean_description(self):
        description = self.cleaned_data["description"].strip()
        if len(description) < 10:
            raise forms.ValidationError("Describe the item in at least 10 characters so people know what they get.")
        return description


class ListingFilterForm(BootstrapFormMixin, forms.Form):
    SORT_CHOICES = [
        ("reuse_first", "Free and swaps first"),
        ("newest", "Newest first"),
        ("oldest", "Oldest first"),
        ("title", "Title A to Z"),
    ]

    q = forms.CharField(
        required=False,
        label="Search",
        widget=forms.TextInput(attrs={"placeholder": "Search books, lab coats, kettles"}),
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(), required=False, to_field_name="slug", empty_label="All categories"
    )
    condition = forms.ChoiceField(
        required=False, choices=[("", "Any condition"), *ItemListing.Condition.choices]
    )
    listing_type = forms.ChoiceField(
        required=False, label="Type", choices=[("", "Any type"), *ItemListing.ListingType.choices]
    )
    sort = forms.ChoiceField(required=False, choices=SORT_CHOICES)


class CategoryForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "description", "icon"]
