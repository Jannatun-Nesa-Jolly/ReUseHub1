from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm

from core.forms import BootstrapFormMixin

from .models import Profile

User = get_user_model()


class RegisterForm(BootstrapFormMixin, UserCreationForm):
    email = forms.EmailField(help_text="Used for sign-in recovery. It is shared only if you choose to.")
    display_name = forms.CharField(
        max_length=100, required=False, help_text="The name other members see. Defaults to your username."
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            profile = user.profile  # created by the post_save signal
            profile.display_name = self.cleaned_data.get("display_name", "")
            profile.save(update_fields=["display_name", "updated_at"])
        return user


class BootstrapAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    pass


class BootstrapPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    pass


class UserEmailForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ["email"]

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Another account already uses this email.")
        return email


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["display_name", "department", "phone", "contact_preference", "bio", "avatar"]
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 3}),
            "avatar": forms.ClearableFileInput(
                attrs={"accept": "image/jpeg,image/png,image/webp", "data-preview": "avatar-preview", "data-max-mb": "2"}
            ),
        }

    def clean(self):
        cleaned = super().clean()
        preference = cleaned.get("contact_preference")
        phone = cleaned.get("phone")
        if preference in (Profile.ContactPreference.PHONE, Profile.ContactPreference.BOTH) and not phone:
            self.add_error("phone", "Add a phone number, or choose to share only your email.")
        return cleaned
