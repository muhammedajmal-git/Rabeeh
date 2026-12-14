"""Serializers for Inventory endpoints."""
from rest_framework import serializers


class StockAdjustmentSerializer(serializers.Serializer):
    product_id = serializers.CharField(required=True)
    adjustment_type = serializers.ChoiceField(choices=['add', 'subtract'], required=True)
    quantity = serializers.DecimalField(max_digits=14, decimal_places=3, required=True)
    note = serializers.CharField(required=False, allow_blank=True, max_length=300, default='')
