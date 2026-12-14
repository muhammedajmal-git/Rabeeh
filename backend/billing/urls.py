"""URL patterns for billing."""
from django.urls import path
from billing.views import (
    InvoiceCancelView,
    InvoiceDetailView,
    InvoiceListCreateView,
    InvoiceReprintView,
)

urlpatterns = [
    path('invoices/', InvoiceListCreateView.as_view(), name='invoice-list-create'),
    path('invoices/<str:invoice_id>/', InvoiceDetailView.as_view(), name='invoice-detail'),
    path('invoices/<str:invoice_id>/cancel/', InvoiceCancelView.as_view(), name='invoice-cancel'),
    path('invoices/<str:invoice_id>/reprint/', InvoiceReprintView.as_view(), name='invoice-reprint'),
]
