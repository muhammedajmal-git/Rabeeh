"""Django ORM models for Inventory state and Stock Movement audit logs."""
from django.conf import settings
from django.db import models


class Inventory(models.Model):
    """Current inventory summary linked one-to-one with a Product."""

    product = models.OneToOneField(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='inventory',
    )
    opening_stock = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    available_stock = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    min_stock_alert = models.DecimalField(max_digits=14, decimal_places=3, default=5)
    last_movement_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stockora_inventory'


class StockMovement(models.Model):
    """Immutable audit log of every stock change."""

    MOVEMENT_CHOICES = (
        ('OPENING', 'Opening'),
        ('INVOICE_SALE', 'Invoice Sale'),
        ('INVOICE_EDIT', 'Invoice Edit'),
        ('INVOICE_CANCEL', 'Invoice Cancel'),
        ('MANUAL_ADJUSTMENT', 'Manual Adjustment'),
    )

    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='movements',
    )
    product_code = models.CharField(max_length=60, blank=True, default='')
    product_code_display = models.CharField(max_length=32, blank=True, default='')
    product_name = models.CharField(max_length=180)
    unit_symbol = models.CharField(max_length=20, blank=True, default='')
    movement_type = models.CharField(max_length=30, choices=MOVEMENT_CHOICES, db_index=True)
    quantity_change = models.DecimalField(max_digits=14, decimal_places=3)
    previous_stock = models.DecimalField(max_digits=14, decimal_places=3)
    new_stock = models.DecimalField(max_digits=14, decimal_places=3)
    reference_type = models.CharField(max_length=40, blank=True, default='')
    reference_id = models.CharField(max_length=40, blank=True, default='', db_index=True)
    reference_number = models.CharField(max_length=60, blank=True, default='', db_index=True)
    note = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='stock_movements',
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'stockora_stock_movements'
        ordering = ['-created_at', '-id']
        indexes = [
            models.Index(fields=['product', '-created_at']),
        ]
