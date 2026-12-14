"""Business logic for authentication, user profile, and password management via Django ORM."""
import re
from django.contrib.auth import get_user_model
from django.db.models import Q
from accounts.authentication import (
    blacklist_token,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from config.exceptions import AuthenticationError, ConflictError, NotFoundError, ValidationError
from config.utils import parse_pk
from settings_app.bootstrap import ensure_defaults_seeded


def serialize_user(user):
    """Return safe public user fields (never expose password hash)."""
    return {
        'id': str(user.id),
        'username': user.username,
        'email': user.email,
        'full_name': user.full_name,
        'phone': user.phone,
        'role': user.role,
        'is_active': bool(user.is_active),
        'created_at': user.created_at.isoformat() if user.created_at else None,
        'updated_at': user.updated_at.isoformat() if user.updated_at else None,
    }


def login_user(identifier, password):
    """Authenticate user by username or email and return JWT token pair + user profile."""
    ident = (identifier or '').strip()
    if not ident or not password:
        raise ValidationError('Username/email and password are required.')

    ensure_defaults_seeded()

    User = get_user_model()
    user = User.objects.filter(
        Q(username__iexact=ident) | Q(email__iexact=ident)
    ).first()

    if not user or not user.check_password(password):
        raise AuthenticationError('Invalid username/email or password.')

    if not user.is_active:
        raise AuthenticationError('Your account is currently disabled.')

    return {
        'access': create_access_token(user),
        'refresh': create_refresh_token(user),
        'user': serialize_user(user),
    }


def refresh_user_token(refresh_token):
    """Issue a new access token from a valid, non-revoked refresh token."""
    if not refresh_token:
        raise ValidationError('Refresh token is required.')
    try:
        payload = decode_token(refresh_token, expected_type='refresh')
    except Exception as exc:
        raise AuthenticationError('Refresh token is invalid or expired.') from exc

    user_id = parse_pk(payload.get('sub'), 'user id')
    User = get_user_model()
    user = User.objects.filter(id=user_id).first()
    if not user or not user.is_active:
        raise AuthenticationError('User account is inactive or unavailable.')

    return {
        'access': create_access_token(user),
        'user': serialize_user(user),
    }


def logout_user(access_token=None, refresh_token=None):
    """Revoke provided access and refresh tokens."""
    blacklist_token(access_token)
    blacklist_token(refresh_token)
    return {'logged_out': True}


def get_profile(user_id):
    """Fetch current user profile."""
    pk = parse_pk(user_id, 'user id')
    User = get_user_model()
    user = User.objects.filter(id=pk).first()
    if not user:
        raise NotFoundError('User profile not found.')
    return serialize_user(user)


def update_profile(user_id, data):
    """Update editable user profile fields cleanly."""
    pk = parse_pk(user_id, 'user id')
    User = get_user_model()
    user = User.objects.filter(id=pk).first()
    if not user:
        raise NotFoundError('User profile not found.')

    update_fields = ['updated_at']
    if 'username' in data:
        uname = (data['username'] or '').strip()
        if not uname:
            raise ValidationError('Username cannot be empty.')
        if not re.match(r'^[A-Za-z0-9._@-]{3,60}$', uname):
            raise ValidationError('Username must be 3-60 characters (letters, numbers, ., _, @, -).')
        if User.objects.filter(username__iexact=uname).exclude(id=user.id).exists():
            raise ConflictError('Another account already uses this username.')
        user.username = uname
        update_fields.append('username')

    if 'full_name' in data:
        user.full_name = (data['full_name'] or '').strip()
        update_fields.append('full_name')

    if 'email' in data:
        email = (data['email'] or '').strip()
        if not email or '@' not in email:
            raise ValidationError('Please provide a valid email address.')
        if User.objects.filter(email__iexact=email).exclude(id=user.id).exists():
            raise ConflictError('Another user already uses this email address.')
        user.email = email
        update_fields.append('email')

    if 'phone' in data:
        user.phone = (data['phone'] or '').strip()
        update_fields.append('phone')

    user.save(update_fields=update_fields)
    return serialize_user(user)


def change_password(user_id, current_password, new_password):
    """Verify current password and store new hashed password."""
    if not current_password or not new_password:
        raise ValidationError('Current password and new password are required.')
    if len(new_password) < 8:
        raise ValidationError('New password must be at least 8 characters long.')
    if current_password == new_password:
        raise ValidationError('New password must be different from your current password.')

    pk = parse_pk(user_id, 'user id')
    User = get_user_model()
    user = User.objects.filter(id=pk).first()
    if not user:
        raise NotFoundError('User account not found.')

    if not user.check_password(current_password):
        raise ValidationError('Current password is incorrect.')

    user.set_password(new_password)
    user.save(update_fields=['password', 'updated_at'])
    return {'password_changed': True}
