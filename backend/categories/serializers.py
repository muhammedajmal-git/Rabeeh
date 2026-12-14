"""DRF serializers for Category Master."""
from rest_framework import serializers


class CategoryCreateUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(required=True, max_length=100, trim_whitespace=True)
    description = serializers.CharField(required=False, allow_blank=True, max_length=400, default='')
    is_active = serializers.BooleanField(required=False, default=True)


class CategoryPatchSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, max_length=100, trim_whitespace=True)
    description = serializers.CharField(required=False, allow_blank=True, max_length=400)
    is_active = serializers.BooleanField(required=False)
