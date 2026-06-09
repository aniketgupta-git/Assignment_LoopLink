from django.shortcuts import render, redirect
from django.db import IntegrityError

from campaigns.models import Campaign
from .models import Enrollment
from .forms import EnrollmentForm


def campaign_page(request, share_token):
    # ── Resolve token ─────────────────────────────────────────────────────────
    try:
        campaign = Campaign.objects.prefetch_related(
            "campaign_offers__offer"
        ).get(id=share_token)
    except (Campaign.DoesNotExist, Exception):
        return render(request, "shopper/not_found.html", status=404)

    # ── Non-live: holding page, offers not shown ──────────────────────────────
    if campaign.status != Campaign.Status.LIVE:
        return render(request, "shopper/campaign.html", {
            "campaign":        campaign,
            "campaign_offers": [],
            "state":           campaign.status,
            "enrollment":      None,
            "already_enrolled": False,
            "form":            None,
        })

    # ── Live: check session for a completed enrollment ────────────────────────
    session_key = f"enrolled_{campaign.pk}"
    enrolled_pk = request.session.get(session_key)
    campaign_offers = campaign.campaign_offers.select_related("offer")

    if enrolled_pk:
        try:
            enrollment = Enrollment.objects.get(pk=enrolled_pk, campaign=campaign)
            return render(request, "shopper/campaign.html", {
                "campaign":        campaign,
                "campaign_offers": campaign_offers,
                "state":           "live",
                "enrollment":      enrollment,
                "already_enrolled": True,
                "form":            None,
            })
        except Enrollment.DoesNotExist:
            del request.session[session_key]

    # ── Handle POST ───────────────────────────────────────────────────────────
    form = EnrollmentForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data.get("email")
        phone = form.cleaned_data.get("phone_number")

        identity = email or phone
        identity_type = (
            Enrollment.IdentityType.EMAIL if email
            else Enrollment.IdentityType.PHONE
        )

        # Check for duplicate enrollment first
        existing = Enrollment.objects.filter(
            campaign=campaign, identity=identity
        ).first()

        if existing:
            enrollment = existing
        else:
            try:
                enrollment = Enrollment.objects.create(
                    campaign=campaign,
                    identity=identity,
                    identity_type=identity_type,
                )
            except IntegrityError:
                # Race condition: duplicate inserted concurrently
                enrollment = Enrollment.objects.get(
                    campaign=campaign, identity=identity
                )

        request.session[session_key] = str(enrollment.pk)
        return redirect("shopper:campaign", share_token=share_token)

    # ── GET: show enrollment form ─────────────────────────────────────────────
    return render(request, "shopper/campaign.html", {
        "campaign":        campaign,
        "campaign_offers": campaign_offers,
        "state":           "live",
        "enrollment":      None,
        "already_enrolled": False,
        "form":            form,
    })
