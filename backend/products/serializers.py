"""Serializers for Product Management endpoints (only Product Name and Purchase Price required)."""
from rest_framework import serializers


class ProductCreateSerializer(serializers.Serializer):
    name = serializers.CharField(required=True, max_length=180, trim_whitespace=True)
    purchase_price = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=0, required=True)

    product_code = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=60, trim_whitespace=True, default='')
    category_id = serializers.CharField(required=False, allow_blank=True, allow_null=True, default='')
    brand_id = serializers.CharField(required=False, allow_blank=True, allow_null=True, default='')
    brand_name = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=100, default='')
    unit_id = serializers.CharField(required=False, allow_blank=True, allow_null=True, default='')
    wholesale_rate = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False, allow_null=True, default=0
    )
    mrp = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False, allow_null=True, default=0
    )
    retail_price = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False, allow_null=True, default=0
    )
    opening_stock = serializers.DecimalField(
        max_digits=14, decimal_places=3, min_value=0, required=False, allow_null=True, default=0
    )
    min_stock_alert = serializers.DecimalField(
        max_digits=14, decimal_places=3, min_value=0, required=False, allow_null=True
    )
    description = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=1000, default='')
    status = serializers.ChoiceField(
        choices=['active', 'inactive'], required=False, allow_blank=True, default='active'
    )


class ProductUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, max_length=180, trim_whitespace=True)
    product_code = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=60, trim_whitespace=True)
    category_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    brand_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    brand_name = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=100)
    unit_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    wholesale_rate = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False, allow_null=True
    )
    mrp = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False, allow_null=True
    )
    retail_price = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False, allow_null=True
    )
    purchase_price = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=0, required=False)
    opening_stock = serializers.DecimalField(
        max_digits=14, decimal_places=3, min_value=0, required=False, allow_null=True
    )
    available_stock = serializers.DecimalField(
        max_digits=14, decimal_places=3, min_value=0, required=False, allow_null=True
    )
    min_stock_alert = serializers.DecimalField(
        max_digits=14, decimal_places=3, min_value=0, required=False, allow_null=True
    )
    description = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=1000)
    status = serializers.ChoiceField(choices=['active', 'inactive', 'archived'], required=False)
