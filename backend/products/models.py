"""Django ORM model for Products with four independent pricing tiers."""
from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower


class Product(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('archived', 'Archived'),
    )

    product_id = models.CharField(max_length=32, unique=True)
    product_code = models.CharField(max_length=60, blank=True, default='')
    name = models.CharField(max_length=180, db_index=True)
    category = models.ForeignKey(
        'categories.Category',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='products',
    )
    brand = models.ForeignKey(
        'masters.Brand',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='products',
    )
    unit = models.ForeignKey(
        'masters.Unit',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='products',
    )
    wholesale_rate = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    mrp = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    retail_price = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    purchase_price = models.DecimalField(max_digits=14, decimal_places=2)
    opening_stock = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    available_stock = models.DecimalField(max_digits=14, decimal_places=3, default=0, db_index=True)
    min_stock_alert = models.DecimalField(max_digits=14, decimal_places=3, default=5)
    description = models.TextField(blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', db_index=True)
    is_archived = models.BooleanField(default=False, db_index=True)
    archived_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_products',
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stockora_products'
        ordering = ['-created_at', '-id']
        constraints = [
            models.UniqueConstraint(
                Lower('product_code'),
                condition=~Q(product_code=''),
                name='uniq_product_code_ci',
            ),
        ]
        indexes = [
            models.Index(fields=['status', 'category']),
            models.Index(fields=['available_stock', 'min_stock_alert']),
        ]

    def __str__(self):
        return f'{self.product_code} - {self.name}' if self.product_code else self.name
