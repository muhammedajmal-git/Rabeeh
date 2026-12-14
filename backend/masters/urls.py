"""URL patterns for masters."""
from django.urls import path
from masters.views import (
    BrandDetailView,
    BrandListCreateView,
    PaymentModeDetailView,
    PaymentModeListCreateView,
    UnitDetailView,
    UnitListCreateView,
)

urlpatterns = [
    path('units/', UnitListCreateView.as_view(), name='unit-list-create'),
    path('units/<str:unit_id>/', UnitDetailView.as_view(), name='unit-detail'),
    path('brands/', BrandListCreateView.as_view(), name='brand-list-create'),
    path('brands/<str:brand_id>/', BrandDetailView.as_view(), name='brand-detail'),
    path('payment-modes/', PaymentModeListCreateView.as_view(), name='payment-mode-list-create'),
    path('payment-modes/<str:mode_id>/', PaymentModeDetailView.as_view(), name='payment-mode-detail'),
]
