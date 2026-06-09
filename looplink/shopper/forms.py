import re
from django import forms

_PHONE_RE = re.compile(r"^[+\d][\d\s\-(). ]{2,19}$")


def _normalise_phone(value: str) -> str:
    """Strip spaces and dashes for storage, keep leading +."""
    return re.sub(r"[\s\-().]", "", value)


class EnrollmentForm(forms.Form):
    email = forms.EmailField(
        required=False,
        label="Email address",
        widget=forms.EmailInput(attrs={
            "placeholder": "you@example.com",
            "autocomplete": "email",
            "class": "shopper-input",
        }),
    )
    phone_number = forms.CharField(
        required=False,
        label="Phone number",
        max_length=20,
        widget=forms.TextInput(attrs={
            "placeholder": "+91 98765 43210",
            "autocomplete": "tel",
            "inputmode": "tel",
            "class": "shopper-input",
        }),
    )

    def clean_email(self):
        value = self.cleaned_data.get("email", "").strip().lower()
        return value or None

    def clean_phone_number(self):
        value = self.cleaned_data.get("phone_number", "").strip()
        if not value:
            return None
        digits = re.sub(r"\D", "", value)
        if len(digits) < 7 or len(digits) > 15:
            raise forms.ValidationError(
                "Enter a valid phone number (7–15 digits)."
            )
        if not _PHONE_RE.match(value):
            raise forms.ValidationError(
                "Use digits, spaces, +, or dashes only — e.g. +91 98765 43210."
            )
        return _normalise_phone(value)

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get("email")
        phone = cleaned.get("phone_number")
        if not email and not phone:
            raise forms.ValidationError(
                "Please provide your email address or phone number."
            )
        return cleaned