import uuid
from django.db import models
from django.core.exceptions import ValidationError
from campaigns.models import Campaign


class Enrollment(models.Model):
    class IdentityType(models.TextChoices):
        PHONE = "phone", "PHONE"
        EMAIL = "email", "EMAIL"
    
    id       = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(
        Campaign, on_delete=models.CASCADE, related_name="enrollments"
    )
    
    identity = models.CharField(max_length=255, null=True, blank=True)
    identity_type = models.CharField(max_length=20, choices=IdentityType.choices, null=True, blank=True )
    enrolled_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["campaign", "identity"],
                condition=models.Q(identity__isnull=False),
                name="unique_enrollment_identity_per_campaign",
            )
        ]
        ordering = ["-enrolled_at"]

    def __str__(self):
        identifier = self.identity
        return f"{identifier} → {self.campaign.name}"

    def clean(self):
        if not self.identity:
            raise ValidationError("Provide an identity.")

    @property
    def display_identity(self):
        return self.identity