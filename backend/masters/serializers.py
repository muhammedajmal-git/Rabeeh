"""DRF serializers for Masters (Units, Brands, Payment Modes)."""
from rest_framework import serializers


class UnitSerializer(serializers.Serializer):
    name = serializers.CharField(required=True, max_length=80, trim_whitespace=True)
    symbol = serializers.CharField(required=True, max_length=20, trim_whitespace=True)
    allow_decimal = serializers.BooleanField(required=False, default=False)
    decimal_places = serializers.IntegerField(required=False, min_value=0, max_value=3, default=2)
    description = serializers.CharField(required=False, allow_blank=True, max_length=300, default='')
    is_active = serializers.BooleanField(required=False, default=True)


class UnitPatchSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, max_length=80, trim_whitespace=True)
    symbol = serializers.CharField(required=False, max_length=20, trim_whitespace=True)
    allow_decimal = serializers.BooleanField(required=False)
    decimal_places = serializers.IntegerField(required=False, min_value=0, max_value=3)
    description = serializers.CharField(required=False, allow_blank=True, max_length=300)
    is_active = serializers.BooleanField(required=False)


class SimpleMasterSerializer(serializers.Serializer):
    name = serializers.CharField(required=True, max_length=100, trim_whitespace=True)
    description = serializers.CharField(required=False, allow_blank=True, max_length=300, default='')
    is_active = serializers.BooleanField(required=False, default=True)


class SimpleMasterPatchSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, max_length=100, trim_whitespace=True)
    description = serializers.CharField(required=False, allow_blank=True, max_length=300)
    is_active = serializers.BooleanField(required=False)
