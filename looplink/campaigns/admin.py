from django.contrib import admin
from .models import Campaign, Offer, CampaignOffer
# Register your models here.

class CampaignAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "description", "status", "start_at", "end_at")
    list_filter = ("status", "start_at", "end_at")
    search_fields = ("name", "description")

admin.site.register(Offer)
admin.site.register(CampaignOffer)
admin.site.register(Campaign, CampaignAdmin)