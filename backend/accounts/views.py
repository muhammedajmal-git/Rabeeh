"""API views for authentication and user account management."""
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from accounts.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    ProfileUpdateSerializer,
    RefreshTokenSerializer,
)
from accounts import services
from config.responses import api_success


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = services.login_user(
            identifier=serializer.validated_data['username'],
            password=serializer.validated_data['password'],
        )
        return api_success(data=result, message='Signed in successfully.', status_code=status.HTTP_200_OK)


class RefreshView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = services.refresh_user_token(serializer.validated_data['refresh'])
        return api_success(data=result, message='Token refreshed.', status_code=status.HTTP_200_OK)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = services.logout_user(
            access_token=request.auth,
            refresh_token=serializer.validated_data.get('refresh'),
        )
        return api_success(data=result, message='Logged out successfully.', status_code=status.HTTP_200_OK)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = services.get_profile(request.user.id)
        return api_success(data=profile)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = services.update_profile(request.user.id, serializer.validated_data)
        return api_success(data=profile, message='Profile updated successfully.')


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = services.change_password(
            user_id=request.user.id,
            current_password=serializer.validated_data['current_password'],
            new_password=serializer.validated_data['new_password'],
        )
        return api_success(data=result, message='Password changed successfully.')
