"""Serializers for Billing and Invoice endpoints."""
from rest_framework import serializers


class InvoiceLineItemSerializer(serializers.Serializer):
    product_id = serializers.CharField(required=True)
    quantity = serializers.DecimalField(max_digits=14, decimal_places=3, required=True)
    rate_mode = serializers.ChoiceField(
        choices=['wholesale', 'retail', 'custom'], required=False, default='retail'
    )
    unit_rate = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False, allow_null=True
    )
    discount = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False, default=0
    )


class InvoiceCreateUpdateSerializer(serializers.Serializer):
    invoice_number = serializers.CharField(required=False, allow_blank=True, max_length=40, default='')
    invoice_date = serializers.CharField(required=False, allow_blank=True, default='')
    customer_name = serializers.CharField(required=False, allow_blank=True, max_length=140, default='')
    customer_phone = serializers.CharField(required=False, allow_blank=True, max_length=30, default='')
    wholesale_rate_enabled = serializers.BooleanField(required=False, default=False)
    items = InvoiceLineItemSerializer(many=True, required=True, allow_empty=False)
    invoice_discount = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False, default=0
    )
    payment_status = serializers.ChoiceField(
        choices=['paid', 'pending', 'partial'], required=False, default='paid'
    )
    payment_mode_id = serializers.CharField(required=False, allow_blank=True, default='')
    payment_mode_name = serializers.CharField(required=False, allow_blank=True, max_length=80, default='')
    notes = serializers.CharField(required=False, allow_blank=True, max_length=600, default='')


class CancelInvoiceSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, max_length=300, default='')
