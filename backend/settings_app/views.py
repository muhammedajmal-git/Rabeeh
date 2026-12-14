"""API views for Settings."""
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from config.responses import api_success
from settings_app import services
from settings_app.serializers import SettingsUpdateSerializer


class PublicBrandingView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return api_success(data=services.get_public_branding())


class AppSettingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return api_success(data=services.get_settings())

    def put(self, request):
        serializer = SettingsUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_settings(serializer.validated_data)
        return api_success(data=updated, message='Settings saved successfully.')

    def patch(self, request):
        serializer = SettingsUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_settings(serializer.validated_data)
        return api_success(data=updated, message='Settings saved successfully.')
