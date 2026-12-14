"""Django ORM models for Application Settings, Business Settings, and Atomic Sequence Counters."""
from django.db import models


class ApplicationSetting(models.Model):
    PAPER_CHOICES = (
        ('A4', 'A4'),
        ('THERMAL_80MM', 'Thermal 80mm'),
    )

    key = models.CharField(max_length=32, unique=True, default='default')
    application_name = models.CharField(max_length=120, default='Rabeeh')
    application_logo = models.TextField(blank=True, default='')
    currency_code = models.CharField(max_length=10, default='INR')
    currency_symbol = models.CharField(max_length=5, default='₹')
    date_format = models.CharField(max_length=20, default='DD/MM/YYYY')
    number_format = models.CharField(max_length=16, default='en-IN')

    invoice_prefix = models.CharField(max_length=12, default='STK')
    auto_numbering = models.BooleanField(default=True)
    next_invoice_number = models.PositiveIntegerField(default=1)
    default_paper_size = models.CharField(max_length=20, choices=PAPER_CHOICES, default='A4')
    default_wholesale_rate = models.BooleanField(default=False)

    enable_low_stock_alerts = models.BooleanField(default=True)
    default_min_stock_level = models.DecimalField(max_digits=14, decimal_places=3, default=5)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stockora_application_settings'


class BusinessSetting(models.Model):
    key = models.CharField(max_length=32, unique=True, default='default')
    business_name = models.CharField(max_length=160, default='Perfumes & Gifts')
    business_address = models.TextField(blank=True, default='')
    phone_number = models.CharField(max_length=40, blank=True, default='')
    email = models.EmailField(blank=True, default='')
    business_logo = models.TextField(blank=True, default='')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stockora_business_settings'


class SequenceCounter(models.Model):
    """Atomic sequence generator for product IDs and invoice numbers."""

    key = models.CharField(max_length=64, primary_key=True)
    seq = models.PositiveBigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stockora_sequence_counters'
