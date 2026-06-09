from django import forms
from .models import Campaign, Offer, CampaignOffer


class CampaignForm(forms.ModelForm):
    class Meta:
        model  = Campaign
        fields = ["name", "description", "start_at", "end_at"]
        widgets = {
            "start_at": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "end_at":   forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_at")
        end   = cleaned.get("end_at")
        if start and end and end <= start:
            raise forms.ValidationError("End time must be after start time.")
        return cleaned


class OfferForm(forms.ModelForm):
    class Meta:
        model  = Offer
        fields = [
            "offer_type", "name", "is_active", "applies_to",
            "discount_value", "discount_type",
            "min_order_value", "cap_value",
            "usage_limit", "description",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
        }
        help_texts = {
            "applies_to": "Free-text label shown to shoppers, e.g. 'All footwear'.",
        }


class CampaignOfferForm(forms.ModelForm):
    """Attach an existing Offer to a Campaign."""
    class Meta:
        model  = CampaignOffer
        fields = ["offer"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["offer"].queryset = Offer.objects.filter(
            is_active=True
        ).order_by("name")
