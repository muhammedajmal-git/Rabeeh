"""Django ORM models for Units, Brands, and Payment Modes."""
from django.db import models
from django.db.models.functions import Lower


class Unit(models.Model):
    name = models.CharField(max_length=80)
    symbol = models.CharField(max_length=20)
    allow_decimal = models.BooleanField(default=False)
    decimal_places = models.PositiveSmallIntegerField(default=0)
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stockora_units'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name='uniq_unit_name_ci'),
            models.UniqueConstraint(Lower('symbol'), name='uniq_unit_symbol_ci'),
        ]

    def __str__(self):
        return f'{self.name} ({self.symbol})'


class Brand(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stockora_brands'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name='uniq_brand_name_ci'),
        ]

    def __str__(self):
        return self.name


class PaymentMode(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stockora_payment_modes'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name='uniq_payment_mode_name_ci'),
        ]

    def __str__(self):
        return self.name
