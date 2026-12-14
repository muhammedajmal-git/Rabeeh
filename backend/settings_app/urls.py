"""URL patterns for settings."""
from django.urls import path
from settings_app.views import AppSettingsView, PublicBrandingView

urlpatterns = [
    path('public-branding/', PublicBrandingView.as_view(), name='public-branding'),
    path('', AppSettingsView.as_view(), name='app-settings'),
]
