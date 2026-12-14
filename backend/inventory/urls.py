"""URL patterns for inventory."""
from django.urls import path
from inventory.views import StockAdjustView, StockMovementListView

urlpatterns = [
    path('movements/', StockMovementListView.as_view(), name='stock-movement-list'),
    path('adjust/', StockAdjustView.as_view(), name='stock-adjust'),
]
