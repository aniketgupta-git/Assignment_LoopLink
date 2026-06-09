from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import Campaign, Offer, CampaignOffer
from .forms import CampaignForm, OfferForm, CampaignOfferForm


# ── Campaign CRUD ────────────────────────────────────────────────────────────

def campaign_list(request):
    campaigns = Campaign.objects.prefetch_related("campaign_offers__offer")
    return render(request, "campaigns/list.html", {"campaigns": campaigns})


def campaign_detail(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk)
    campaign_offers = campaign.campaign_offers.select_related("offer")
    attach_form = CampaignOfferForm()
    # Build shareable link for live campaigns
    share_url = None
    if campaign.status == Campaign.Status.LIVE:
        share_url = request.build_absolute_uri(f"/shop/{campaign.pk}/")
    return render(request, "campaigns/detail.html", {
        "campaign": campaign,
        "campaign_offers": campaign_offers,
        "attach_form": attach_form,
        "share_url": share_url,
    })


def campaign_create(request):
    form = CampaignForm(request.POST or None)
    if form.is_valid():
        campaign = form.save()
        messages.success(request, f"Campaign '{campaign.name}' created.")
        return redirect("campaigns:detail", pk=campaign.pk)
    return render(request, "campaigns/form.html", {"form": form, "title": "New campaign"})


def campaign_edit(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk)
    if not campaign.is_editable:
        messages.error(request, "Only draft campaigns can be edited.")
        return redirect("campaigns:detail", pk=pk)
    form = CampaignForm(request.POST or None, instance=campaign)
    if form.is_valid():
        form.save()
        messages.success(request, "Campaign updated.")
        return redirect("campaigns:detail", pk=pk)
    return render(request, "campaigns/form.html", {
        "form": form,
        "title": f"Edit — {campaign.name}",
        "campaign": campaign,
    })


def _validate_for_launch(campaign):
    """Return a list of validation errors that block schedule/launch."""
    errors = []
    if not campaign.campaign_offers.exists():
        errors.append("Campaign must have at least one offer attached.")
    if not campaign.start_at or not campaign.end_at:
        errors.append("Campaign must have a valid start and end time.")
    elif campaign.end_at <= campaign.start_at:
        errors.append("End time must be after start time.")
    return errors


@require_POST
def campaign_schedule(request, pk):
    """draft → scheduled  (validates window + ≥1 offer)."""
    campaign = get_object_or_404(Campaign, pk=pk)
    errors = _validate_for_launch(campaign)
    if errors:
        for e in errors:
            messages.error(request, e)
        return redirect("campaigns:detail", pk=pk)
    try:
        campaign.transition_to(Campaign.Status.SCHEDULED)
        messages.success(request, "Campaign scheduled.")
    except ValueError as e:
        messages.error(request, str(e))
    return redirect("campaigns:detail", pk=pk)


@require_POST
def campaign_launch(request, pk):
    """draft or scheduled → live  (validates window + ≥1 offer)."""
    campaign = get_object_or_404(Campaign, pk=pk)
    # Allow launch from draft (skip scheduled) or from scheduled
    if campaign.status not in (Campaign.Status.DRAFT, Campaign.Status.SCHEDULED):
        messages.error(request, "Campaign can only be launched from draft or scheduled state.")
        return redirect("campaigns:detail", pk=pk)
    errors = _validate_for_launch(campaign)
    if errors:
        for e in errors:
            messages.error(request, e)
        return redirect("campaigns:detail", pk=pk)
    try:
        # If draft, skip straight to live
        if campaign.status == Campaign.Status.DRAFT:
            campaign.transition_to(Campaign.Status.SCHEDULED)
            campaign.transition_to(Campaign.Status.LIVE)
        else:
            campaign.transition_to(Campaign.Status.LIVE)
        messages.success(request, "Campaign is now live. Shoppers can enroll.")
    except ValueError as e:
        messages.error(request, str(e))
    return redirect("campaigns:detail", pk=pk)


@require_POST
def campaign_end(request, pk):
    """live → ended."""
    campaign = get_object_or_404(Campaign, pk=pk)
    try:
        campaign.transition_to(Campaign.Status.ENDED)
        messages.success(request, "Campaign ended. Enrollment is now closed.")
    except ValueError as e:
        messages.error(request, str(e))
    return redirect("campaigns:detail", pk=pk)


# ── Offer CRUD ───────────────────────────────────────────────────────────────

def offer_list(request):
    offers = Offer.objects.all().order_by("offer_type", "name")
    return render(request, "campaigns/offer_list.html", {"offers": offers})


def offer_create(request):
    form = OfferForm(request.POST or None)
    if form.is_valid():
        offer = form.save()
        messages.success(request, f"Offer '{offer.name}' created.")
        next_url = request.GET.get("next") or "campaigns:offer_list"
        return redirect(next_url)
    return render(request, "campaigns/offer_form.html", {"form": form, "title": "New offer"})


def offer_edit(request, pk):
    offer = get_object_or_404(Offer, pk=pk)
    form = OfferForm(request.POST or None, instance=offer)
    if form.is_valid():
        form.save()
        messages.success(request, "Offer updated.")
        return redirect("campaigns:offer_list")
    return render(request, "campaigns/offer_form.html", {
        "form": form,
        "title": f"Edit — {offer.name}",
    })


# ── Offer attachment ─────────────────────────────────────────────────────────

@require_POST
def attach_offer(request, campaign_pk):
    campaign = get_object_or_404(Campaign, pk=campaign_pk)
    if not campaign.is_editable:
        messages.error(request, "Offers can only be attached to draft campaigns.")
        return redirect("campaigns:detail", pk=campaign_pk)
    form = CampaignOfferForm(request.POST)
    if form.is_valid():
        co = form.save(commit=False)
        co.campaign = campaign
        co.save()
        messages.success(request, "Offer attached.")
    else:
        messages.error(request, "Invalid offer selection.")
    return redirect("campaigns:detail", pk=campaign_pk)


@require_POST
def detach_offer(request, campaign_pk, campaign_offer_pk):
    campaign = get_object_or_404(Campaign, pk=campaign_pk)
    if not campaign.is_editable:
        messages.error(request, "Cannot detach offers from a non-draft campaign.")
        return redirect("campaigns:detail", pk=campaign_pk)
    co = get_object_or_404(CampaignOffer, pk=campaign_offer_pk, campaign=campaign)
    co.delete()
    messages.success(request, "Offer removed.")
    return redirect("campaigns:detail", pk=campaign_pk)
