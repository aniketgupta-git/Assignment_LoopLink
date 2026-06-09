import uuid
from django.db import models
from django.core.exceptions import ValidationError


class Campaign(models.Model):
    class Status(models.TextChoices):
        DRAFT     = "draft",     "Draft"
        SCHEDULED = "scheduled", "Scheduled"
        LIVE      = "live",      "Live"
        ENDED     = "ended",     "Ended"

    VALID_TRANSITIONS = {
        Status.DRAFT:     {Status.SCHEDULED},
        Status.SCHEDULED: {Status.LIVE},
        Status.LIVE:      {Status.ENDED},
        Status.ENDED:     set(),
    }

    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name        = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    start_at    = models.DateTimeField()
    end_at      = models.DateTimeField()
    status      = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    offers = models.ManyToManyField(
        "Offer",
        through="CampaignOffer",
        through_fields=("campaign", "offer"),
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.status})"

    def clean(self):
        if self.start_at and self.end_at and self.end_at <= self.start_at:
            raise ValidationError("end_at must be after start_at.")

    def transition_to(self, new_status):
        """Advance status forward; raises ValueError if the move is illegal."""
        allowed = self.VALID_TRANSITIONS.get(self.status, set())
        if new_status not in allowed:
            raise ValueError(
                f"Cannot transition from '{self.status}' to '{new_status}'. "
                f"Allowed: {allowed or 'none (terminal state)'}."
            )
        self.status = new_status
        self.save(update_fields=["status", "updated_at"])

    @property
    def is_editable(self):
        return self.status == self.Status.DRAFT

    @property
    def next_status(self):
        transitions = self.VALID_TRANSITIONS.get(self.status, set())
        return next(iter(transitions), None)


class Offer(models.Model):
    class OfferType(models.TextChoices):
        PRODUCT_PERCENTAGE_DISCOUNT = "product_percentage_discount", "Product Percentage discount"
        CART_FIXED_DISCOUNT       = "cart_fixed_discount",       "Cart Fixed discount"
        STICKER_EARN = "sticker_earn", "Sticker earn"
    
    class DiscountType(models.TextChoices):
        PERCENT = "percent", "Percent"
        FIXED   = "fixed",   "Fixed amount"

    id            = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    offer_type    = models.CharField(max_length=50, choices=OfferType.choices)
    name          = models.CharField(max_length=255, help_text="Internal label for this offer.")
    description   = models.TextField(blank=True, help_text="Optional description shown to shoppers.")
    is_active    = models.BooleanField(default=True)  

    # What the discount applies to — free-text display label, not validated against SKUs
    applies_to    = models.CharField(
        max_length=255, blank=True,
        help_text="Display label, e.g. 'All footwear' or 'SKU: ABC123'."
    )

    # Monetary / rate fields (plain numbers, single implied currency)
    discount_value  = models.FloatField(null=True, blank=True,
                        help_text="Amount or percentage, depending on offer type.")
    discount_type   = models.CharField(max_length=10, choices=DiscountType.choices,
                        blank=True, default="")
    min_order_value = models.FloatField(null=True, blank=True,
                        help_text="Minimum basket value to unlock offer.")
    cap_value       = models.FloatField(null=True, blank=True,
                        help_text="Maximum discount amount (for percentage offers).")
    usage_limit     = models.PositiveIntegerField(null=True, blank=True,
                        help_text="Max redemptions; blank = unlimited.")

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_offer_type_display()} — {self.name}"


class CampaignOffer(models.Model):
    """
    Explicit through-table so campaigns can attach the same Offer more than once
    """
    id       = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="campaign_offers")
    offer    = models.ForeignKey(Offer, on_delete=models.PROTECT, related_name="campaign_offers")
    
    def __str__(self):
        return f"{self.id} → {self.campaign.name} → {self.offer.name}"