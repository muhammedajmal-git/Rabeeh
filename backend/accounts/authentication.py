"""Custom JWT authentication backed by PostgreSQL User and RevokedToken models."""
from datetime import datetime, timedelta, timezone
import hashlib
import uuid
import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from accounts.models import RevokedToken
from config.utils import parse_pk, utcnow


def _jwt_signing_key():
    raw = (settings.SECRET_KEY or '').encode('utf-8')
    if len(raw) >= 32:
        return settings.SECRET_KEY
    return hashlib.sha256(b'stockora-jwt:' + raw).hexdigest()


def create_access_token(user):
    """Issue short-lived JWT access token."""
    now = utcnow()
    minutes = getattr(settings, 'JWT_ACCESS_TOKEN_MINUTES', 60)
    exp = now + timedelta(minutes=minutes)
    payload = {
        'sub': str(user.id),
        'username': user.username,
        'role': user.role,
        'type': 'access',
        'jti': uuid.uuid4().hex,
        'iat': int(now.timestamp()),
        'exp': int(exp.timestamp()),
    }
    return jwt.encode(payload, _jwt_signing_key(), algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user):
    """Issue long-lived JWT refresh token."""
    now = utcnow()
    days = getattr(settings, 'JWT_REFRESH_TOKEN_DAYS', 7)
    exp = now + timedelta(days=days)
    payload = {
        'sub': str(user.id),
        'type': 'refresh',
        'jti': uuid.uuid4().hex,
        'iat': int(now.timestamp()),
        'exp': int(exp.timestamp()),
    }
    return jwt.encode(payload, _jwt_signing_key(), algorithm=settings.JWT_ALGORITHM)


def decode_token(token, expected_type='access'):
    """Decode and validate JWT signature, expiry, type, and revocation status."""
    try:
        payload = jwt.decode(
            token,
            _jwt_signing_key(),
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationFailed('Session token has expired.') from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationFailed('Invalid authentication token.') from exc

    if payload.get('type') != expected_type:
        raise AuthenticationFailed('Invalid token type.')

    jti = payload.get('jti')
    if jti and RevokedToken.objects.filter(jti=jti).exists():
        raise AuthenticationFailed('Session token has been revoked.')

    return payload


def blacklist_token(token):
    """Persist revoked token JTI in PostgreSQL until expiration."""
    if not token:
        return
    try:
        payload = jwt.decode(
            token,
            _jwt_signing_key(),
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.InvalidTokenError:
        return

    jti = payload.get('jti')
    exp_ts = payload.get('exp')
    if not jti or not exp_ts:
        return
    expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc)
    RevokedToken.objects.get_or_create(
        jti=jti,
        defaults={'expires_at': expires_at},
    )


class JWTAuthentication(BaseAuthentication):
    """DRF authentication class verifying Bearer JWT tokens against PostgreSQL users."""

    keyword = 'Bearer'

    def authenticate(self, request):
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth_header:
            return None

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != self.keyword.lower():
            raise AuthenticationFailed('Invalid Authorization header format.')

        token = parts[1].strip()
        payload = decode_token(token, expected_type='access')
        try:
            user_id = parse_pk(payload.get('sub'), 'user id')
        except Exception as exc:
            raise AuthenticationFailed('Invalid token subject.') from exc

        User = get_user_model()
        user = User.objects.filter(id=user_id).first()
        if not user or not user.is_active:
            raise AuthenticationFailed('User account is inactive or no longer exists.')

        return user, token

    def authenticate_header(self, request):
        return 'Bearer'
