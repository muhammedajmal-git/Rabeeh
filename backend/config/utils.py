"""Shared utility functions for decimal arithmetic, IDs, dates, and formatting."""
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from zoneinfo import ZoneInfo
from django.conf import settings
from config.exceptions import ValidationError


def utcnow():
    """Return current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def get_app_timezone():
    """Return configured application ZoneInfo."""
    try:
        return ZoneInfo(getattr(settings, 'TIME_ZONE', 'Asia/Kolkata'))
    except Exception:
        return timezone.utc


def parse_pk(value, field_name='id'):
    """Parse integer primary key cleanly or raise ValidationError."""
    if isinstance(value, int) and value > 0:
        return value
    if value is None:
        raise ValidationError(f'Invalid {field_name}.')
    try:
        pk = int(str(value).strip())
        if pk <= 0:
            raise ValueError
        return pk
    except (ValueError, TypeError):
        raise ValidationError(f'Invalid {field_name}: "{value}".')


def to_decimal(value, field_name='value'):
    """Parse numeric value into Decimal safely."""
    if value is None or value == '':
        raise ValidationError(f'{field_name} is required.')
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError(f'{field_name} must be a valid number.')


def quantize_money_dec(value):
    """Round currency value to Decimal with 2 decimal places."""
    d = value if isinstance(value, Decimal) else to_decimal(value, 'amount')
    return d.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def quantize_money(value):
    """Round currency value to float with 2 decimal places for JSON serialization."""
    return float(quantize_money_dec(value))


def quantize_qty_dec(value, decimal_places=3):
    """Round quantity to Decimal with specified decimal places."""
    d = value if isinstance(value, Decimal) else to_decimal(value, 'quantity')
    if decimal_places <= 0:
        return d.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    fmt = '0.' + ('0' * decimal_places)
    return d.quantize(Decimal(fmt), rounding=ROUND_HALF_UP)


def quantize_qty(value, decimal_places=3):
    """Round quantity to float with specified decimal places."""
    return float(quantize_qty_dec(value, decimal_places))


def parse_iso_date(date_str, end_of_day=False):
    """Parse YYYY-MM-DD string into UTC datetime covering local app timezone."""
    if not date_str:
        return None
    try:
        parsed_date = datetime.strptime(date_str.strip()[:10], '%Y-%m-%d').date()
    except ValueError:
        raise ValidationError(f'Invalid date format "{date_str}". Expected YYYY-MM-DD.')
    tz = get_app_timezone()
    boundary_time = time.max if end_of_day else time.min
    local_dt = datetime.combine(parsed_date, boundary_time, tzinfo=tz)
    return local_dt.astimezone(timezone.utc)


def resolve_date_range(preset='month', start_date=None, end_date=None):
    """Return (start_utc, end_utc) for dashboard/report presets or custom dates."""
    tz = get_app_timezone()
    now_local = datetime.now(tz)
    today = now_local.date()

    preset_norm = (preset or 'month').strip().lower()
    if preset_norm == 'all':
        return None, None

    if preset_norm == 'custom' or (start_date or end_date):
        start_utc = parse_iso_date(start_date, end_of_day=False) if start_date else None
        end_utc = parse_iso_date(end_date, end_of_day=True) if end_date else None
        if start_utc and end_utc and start_utc > end_utc:
            raise ValidationError('Start date cannot be later than end date.')
        return start_utc, end_utc

    if preset_norm == 'today':
        start_local = datetime.combine(today, time.min, tzinfo=tz)
    elif preset_norm == 'week':
        monday = today - timedelta(days=today.weekday())
        start_local = datetime.combine(monday, time.min, tzinfo=tz)
    elif preset_norm == 'month':
        first_day = today.replace(day=1)
        start_local = datetime.combine(first_day, time.min, tzinfo=tz)
    elif preset_norm == 'year':
        jan_first = today.replace(month=1, day=1)
        start_local = datetime.combine(jan_first, time.min, tzinfo=tz)
    else:
        raise ValidationError(
            'Invalid date range preset. Use today, week, month, year, custom, or all.'
        )

    end_local = datetime.combine(today, time.max, tzinfo=tz)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)


def format_inr(value):
    """Format a number in Indian Rupee grouping (e.g., ₹1,23,456.00) for server exports."""
    val = quantize_money(Decimal(str(value or 0)))
    negative = val < 0
    val = abs(val)
    whole_str, frac_str = f'{val:.2f}'.split('.')
    if len(whole_str) <= 3:
        formatted = whole_str
    else:
        last_three = whole_str[-3:]
        rest = whole_str[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ','.join(groups) + ',' + last_three
    prefix = '-₹' if negative else '₹'
    return f'{prefix}{formatted}.{frac_str}'
