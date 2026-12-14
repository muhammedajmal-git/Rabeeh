"""DRF serializers for authentication and account endpoints."""
from rest_framework import serializers


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(required=True, allow_blank=False, trim_whitespace=True)
    password = serializers.CharField(required=True, allow_blank=False, write_only=True)


class RefreshTokenSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=True, allow_blank=False)


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=False, allow_blank=True, default='')


class ProfileUpdateSerializer(serializers.Serializer):
    username = serializers.CharField(required=False, min_length=3, max_length=60, trim_whitespace=True)
    full_name = serializers.CharField(required=False, allow_blank=True, max_length=120, trim_whitespace=True)
    email = serializers.EmailField(required=False, max_length=160)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=30, trim_whitespace=True)


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(required=True, allow_blank=False, write_only=True)
    new_password = serializers.CharField(required=True, allow_blank=False, min_length=8, write_only=True)
    confirm_password = serializers.CharField(required=True, allow_blank=False, write_only=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        return attrs
