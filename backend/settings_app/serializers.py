"""Serializers for Settings endpoints."""
from rest_framework import serializers


class SettingsUpdateSerializer(serializers.Serializer):
    general = serializers.DictField(required=False)
    business = serializers.DictField(required=False)
    invoice = serializers.DictField(required=False)
    stock = serializers.DictField(required=False)
