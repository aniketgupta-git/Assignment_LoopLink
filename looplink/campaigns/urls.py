from django.urls import path
from . import views

app_name = "campaigns"

urlpatterns = [
    # Campaigns
    path("",                               views.campaign_list,    name="list"),
    path("new/",                           views.campaign_create,  name="create"),
    path("<uuid:pk>/",                     views.campaign_detail,  name="detail"),
    path("<uuid:pk>/edit/",                views.campaign_edit,    name="edit"),
    path("<uuid:pk>/schedule/",            views.campaign_schedule, name="schedule"),
    path("<uuid:pk>/launch/",              views.campaign_launch,  name="launch"),
    path("<uuid:pk>/end/",                 views.campaign_end,     name="end"),

    # Offer library
    path("offers/",                        views.offer_list,       name="offer_list"),
    path("offers/new/",                    views.offer_create,     name="offer_create"),
    path("offers/<uuid:pk>/edit/",         views.offer_edit,       name="offer_edit"),

    # Attaching offers to a campaign
    path("<uuid:campaign_pk>/attach/",     views.attach_offer,     name="attach_offer"),
    path("<uuid:campaign_pk>/detach/<uuid:campaign_offer_pk>/",
                                           views.detach_offer,     name="detach_offer"),
]
