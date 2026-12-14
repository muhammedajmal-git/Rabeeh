"""Django ORM models for Customers, Invoices, and Invoice Line Items."""
from django.conf import settings
from django.db import models


class Customer(models.Model):
    name = models.CharField(max_length=140, db_index=True)
    phone = models.CharField(max_length=30, blank=True, default='', db_index=True)
    email = models.EmailField(blank=True, default='')
    address = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stockora_customers'
        ordering = ['name']

    def __str__(self):
        return self.name


class Invoice(models.Model):
    STATUS_CHOICES = (
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )
    PAYMENT_STATUS_CHOICES = (
        ('paid', 'Paid'),
        ('pending', 'Pending'),
        ('partial', 'Partial'),
    )

    invoice_number = models.CharField(max_length=40, unique=True)
    invoice_date = models.DateTimeField(db_index=True)
    customer = models.ForeignKey(
        Customer,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='invoices',
    )
    customer_name = models.CharField(max_length=140, default='Walk-in Customer')
    customer_phone = models.CharField(max_length=30, blank=True, default='')
    wholesale_rate_enabled = models.BooleanField(default=False)
    item_count = models.PositiveIntegerField(default=0)
    total_quantity = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    invoice_discount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    grand_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='paid')
    payment_mode = models.ForeignKey(
        'masters.PaymentMode',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='invoices',
    )
    payment_mode_name = models.CharField(max_length=80, blank=True, default='Cash')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='completed', db_index=True)
    notes = models.TextField(blank=True, default='')
    print_count = models.PositiveIntegerField(default=0)
    last_printed_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True, default='')
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='cancelled_invoices',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_invoices',
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stockora_invoices'
        ordering = ['-invoice_date', '-created_at']
        indexes = [
            models.Index(fields=['status', '-invoice_date']),
        ]

    def __str__(self):
        return self.invoice_number


class InvoiceItem(models.Model):
    RATE_MODE_CHOICES = (
        ('wholesale', 'Wholesale'),
        ('retail', 'Retail'),
        ('custom', 'Custom'),
    )

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='items',
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,
        related_name='invoice_items',
    )
    product_id_display = models.CharField(max_length=32, blank=True, default='')
    product_code = models.CharField(max_length=60, blank=True, default='')
    product_name = models.CharField(max_length=180)
    category_id_snapshot = models.CharField(max_length=32, blank=True, default='')
    category_name = models.CharField(max_length=100, blank=True, default='')
    unit_id_snapshot = models.CharField(max_length=32, blank=True, default='')
    unit_name = models.CharField(max_length=80, blank=True, default='')
    unit_symbol = models.CharField(max_length=20, blank=True, default='')
    allow_decimal = models.BooleanField(default=False)
    decimal_places = models.PositiveSmallIntegerField(default=0)
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    rate_mode = models.CharField(max_length=20, choices=RATE_MODE_CHOICES, default='retail')
    unit_rate = models.DecimalField(max_digits=14, decimal_places=2)
    discount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    line_subtotal = models.DecimalField(max_digits=14, decimal_places=2)
    line_total = models.DecimalField(max_digits=14, decimal_places=2)
    wholesale_rate_snapshot = models.DecimalField(max_digits=14, decimal_places=2)
    retail_price_snapshot = models.DecimalField(max_digits=14, decimal_places=2)
    mrp_snapshot = models.DecimalField(max_digits=14, decimal_places=2)
    purchase_price_snapshot = models.DecimalField(max_digits=14, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'stockora_invoice_items'
        ordering = ['id']
