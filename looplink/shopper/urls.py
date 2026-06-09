from django.urls import path
from . import views

app_name = "shopper"

urlpatterns = [
    path("<str:share_token>/", views.campaign_page, name="campaign"),
]