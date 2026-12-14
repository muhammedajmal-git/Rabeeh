"""Business logic for Stockora ApplicationSetting and BusinessSetting via Django ORM."""
from decimal import Decimal
import re
from django.db import transaction
from config.exceptions import ValidationError
from settings_app.bootstrap import ensure_defaults_seeded
from settings_app.models import ApplicationSetting, BusinessSetting, SequenceCounter

_MAX_LOGO_LENGTH = 1_400_000


def _validate_logo(logo_str, label):
    val = (logo_str or '').strip()
    if not val:
        return ''
    if len(val) > _MAX_LOGO_LENGTH:
        raise ValidationError(f'{label} image is too large. Maximum encoded size is 1 MB.')
    if not (
        val.startswith('data:image/png;base64,')
        or val.startswith('data:image/jpeg;base64,')
        or val.startswith('data:image/webp;base64,')
        or val.startswith('data:image/svg+xml')
    ):
        raise ValidationError(f'{label} must be a PNG, JPEG, WebP, or SVG image.')
    return val


def _format_settings(app_cfg, biz_cfg):
    updated = max(
        [dt for dt in (app_cfg.updated_at, biz_cfg.updated_at) if dt is not None],
        default=None,
    )
    return {
        'general': {
            'application_name': app_cfg.application_name,
            'application_logo': app_cfg.application_logo,
            'currency_code': app_cfg.currency_code,
            'currency_symbol': app_cfg.currency_symbol,
            'date_format': app_cfg.date_format,
            'number_format': app_cfg.number_format,
        },
        'business': {
            'business_name': biz_cfg.business_name,
            'business_address': biz_cfg.business_address,
            'phone_number': biz_cfg.phone_number,
            'email': biz_cfg.email,
            'business_logo': biz_cfg.business_logo,
        },
        'invoice': {
            'invoice_prefix': app_cfg.invoice_prefix,
            'auto_numbering': bool(app_cfg.auto_numbering),
            'next_invoice_number': int(app_cfg.next_invoice_number),
            'default_paper_size': app_cfg.default_paper_size,
            'default_wholesale_rate': bool(app_cfg.default_wholesale_rate),
        },
        'stock': {
            'enable_low_stock_alerts': bool(app_cfg.enable_low_stock_alerts),
            'default_min_stock_level': float(app_cfg.default_min_stock_level),
        },
        'updated_at': updated.isoformat() if updated else None,
    }


def get_settings():
    ensure_defaults_seeded()
    app_cfg, _ = ApplicationSetting.objects.get_or_create(key='default')
    biz_cfg, _ = BusinessSetting.objects.get_or_create(key='default')
    return _format_settings(app_cfg, biz_cfg)


def get_public_branding():
    """Return non-sensitive branding info for Login page."""
    ensure_defaults_seeded()
    app_cfg = ApplicationSetting.objects.filter(key='default').first()
    biz_cfg = BusinessSetting.objects.filter(key='default').first()
    app_logo = app_cfg.application_logo if app_cfg else ''
    biz_logo = biz_cfg.business_logo if biz_cfg else ''
    return {
        'application_name': app_cfg.application_name if app_cfg else 'Rabeeh',
        'application_logo': app_logo or biz_logo,
        'business_name': biz_cfg.business_name if biz_cfg else 'Perfumes & Gifts',
    }


def update_settings(data):
    ensure_defaults_seeded()
    with transaction.atomic():
        app_cfg, _ = ApplicationSetting.objects.select_for_update().get_or_create(key='default')
        biz_cfg, _ = BusinessSetting.objects.select_for_update().get_or_create(key='default')

        if 'general' in data and isinstance(data['general'], dict):
            g = data['general']
            if 'application_name' in g:
                name = (g['application_name'] or '').strip()
                if not name:
                    raise ValidationError('Application name cannot be empty.')
                app_cfg.application_name = name
            if 'application_logo' in g:
                app_cfg.application_logo = _validate_logo(g['application_logo'], 'Application logo')
            if 'currency_code' in g:
                app_cfg.currency_code = (g['currency_code'] or 'INR').strip().upper()[:10]
            if 'currency_symbol' in g:
                app_cfg.currency_symbol = (g['currency_symbol'] or '₹').strip()[:5]
            if 'date_format' in g:
                fmt = (g['date_format'] or 'DD/MM/YYYY').strip()
                if fmt not in ('DD/MM/YYYY', 'YYYY-MM-DD', 'MM/DD/YYYY'):
                    raise ValidationError('Unsupported date format.')
                app_cfg.date_format = fmt
            if 'number_format' in g:
                nfmt = (g['number_format'] or 'en-IN').strip()
                if nfmt not in ('en-IN', 'en-US'):
                    raise ValidationError('Unsupported number format.')
                app_cfg.number_format = nfmt

        if 'business' in data and isinstance(data['business'], dict):
            b = data['business']
            if 'business_name' in b:
                biz_cfg.business_name = (b['business_name'] or '').strip()
            if 'business_address' in b:
                biz_cfg.business_address = (b['business_address'] or '').strip()
            if 'phone_number' in b:
                biz_cfg.phone_number = (b['phone_number'] or '').strip()
            if 'email' in b:
                email = (b['email'] or '').strip()
                if email and '@' not in email:
                    raise ValidationError('Business email must be valid.')
                biz_cfg.email = email
            if 'business_logo' in b:
                biz_cfg.business_logo = _validate_logo(b['business_logo'], 'Business logo')

        if 'invoice' in data and isinstance(data['invoice'], dict):
            inv = data['invoice']
            if 'invoice_prefix' in inv:
                prefix = (inv['invoice_prefix'] or 'STK').strip().upper()
                if not re.match(r'^[A-Z0-9_-]{1,12}$', prefix):
                    raise ValidationError(
                        'Invoice prefix must be 1-12 uppercase letters, numbers, dashes, or underscores.'
                    )
                app_cfg.invoice_prefix = prefix
            if 'auto_numbering' in inv:
                app_cfg.auto_numbering = bool(inv['auto_numbering'])
            if 'next_invoice_number' in inv:
                next_num = int(inv['next_invoice_number'])
                if next_num < 1:
                    raise ValidationError('Next invoice number must be at least 1.')
                app_cfg.next_invoice_number = next_num
                seq_key = f'invoice_seq_{app_cfg.invoice_prefix or "STK"}'
                counter, _ = SequenceCounter.objects.select_for_update().get_or_create(
                    key=seq_key,
                    defaults={'seq': 0},
                )
                if next_num - 1 >= counter.seq:
                    counter.seq = next_num - 1
                    counter.save(update_fields=['seq', 'updated_at'])
            if 'default_paper_size' in inv:
                size = (inv['default_paper_size'] or 'A4').strip().upper()
                if size not in ('A4', 'THERMAL_80MM'):
                    raise ValidationError('Default paper size must be A4 or THERMAL_80MM.')
                app_cfg.default_paper_size = size
            if 'default_wholesale_rate' in inv:
                app_cfg.default_wholesale_rate = bool(inv['default_wholesale_rate'])

        if 'stock' in data and isinstance(data['stock'], dict):
            st = data['stock']
            if 'enable_low_stock_alerts' in st:
                app_cfg.enable_low_stock_alerts = bool(st['enable_low_stock_alerts'])
            if 'default_min_stock_level' in st:
                lvl = Decimal(str(st['default_min_stock_level']))
                if lvl < Decimal('0'):
                    raise ValidationError('Default minimum stock level cannot be negative.')
                app_cfg.default_min_stock_level = lvl

        app_cfg.save()
        biz_cfg.save()
        return _format_settings(app_cfg, biz_cfg)
