"""Django ORM models for user authentication and revoked JWT tokens."""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom Stockora user model persisted in PostgreSQL."""

    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('staff', 'Staff'),
    )

    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=120, blank=True, default='')
    phone = models.CharField(max_length=30, blank=True, default='')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='admin')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stockora_users'
        ordering = ['id']

    def __str__(self):
        return self.username


class RevokedToken(models.Model):
    """Stores revoked JWT token identifiers until expiration."""

    jti = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField(db_index=True)
    revoked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'stockora_revoked_tokens'
        indexes = [
            models.Index(fields=['expires_at']),
        ]
