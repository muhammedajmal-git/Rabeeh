"""Idempotent initial data seeding for Stockora on PostgreSQL."""
from django.contrib.auth import get_user_model
from django.db import DatabaseError, transaction
from categories.models import Category
from masters.models import PaymentMode, Unit
from settings_app.models import ApplicationSetting, BusinessSetting, SequenceCounter


def get_next_sequence(seq_key, start_at=1):
    """Atomically increment and return integer sequence counter using SELECT FOR UPDATE."""
    with transaction.atomic():
        counter, _created = SequenceCounter.objects.select_for_update().get_or_create(
            key=seq_key,
            defaults={'seq': max(0, start_at - 1)},
        )
        next_val = counter.seq + 1
        if next_val < start_at:
            next_val = start_at
        counter.seq = next_val
        counter.save(update_fields=['seq', 'updated_at'])
        return next_val


def seed_defaults():
    """Populate default categories, units, payment modes, settings, and admin user if empty."""
    User = get_user_model()

    with transaction.atomic():
        if not Category.objects.exists():
            default_categories = [
                ('Grocery', 'Daily grocery essentials and staples'),
                ('Cosmetics', 'Personal care and cosmetic items'),
                ('Electronics', 'Electronic accessories and appliances'),
                ('Food Products', 'Packaged and processed food items'),
                ('Oil Products', 'Edible oils, hair oils, and liquid oil products'),
                ('General Items', 'General merchandise and miscellaneous items'),
            ]
            Category.objects.bulk_create([
                Category(name=name, description=desc, is_active=True)
                for name, desc in default_categories
            ])

        if not Unit.objects.exists():
            default_units = [
                ('Piece', 'PCS', False, 0, 'Counted in individual units'),
                ('Box', 'BOX', False, 0, 'Box packaging unit'),
                ('Packet', 'PKT', False, 0, 'Packet packaging unit'),
                ('Kilogram', 'KG', True, 3, 'Weight measurement in kilograms'),
                ('Gram', 'G', True, 2, 'Weight measurement in grams'),
                ('Litre', 'L', True, 3, 'Liquid volume measurement in litres'),
                ('Millilitre', 'ML', True, 2, 'Liquid volume measurement in millilitres'),
                ('Bottle', 'BTL', False, 0, 'Bottled liquid or item unit'),
                ('Dozen', 'DZ', False, 0, 'Group of twelve items'),
            ]
            Unit.objects.bulk_create([
                Unit(
                    name=name,
                    symbol=symbol,
                    allow_decimal=allow_decimal,
                    decimal_places=decimal_places,
                    description=desc,
                    is_active=True,
                )
                for name, symbol, allow_decimal, decimal_places, desc in default_units
            ])

        if not PaymentMode.objects.exists():
            default_modes = [
                ('Cash', 'Cash payment at billing counter'),
                ('UPI', 'Instant UPI / QR payment'),
                ('Card', 'Debit or credit card payment'),
                ('Bank Transfer', 'NEFT / RTGS / IMPS bank transfer'),
                ('Credit', 'Customer credit / pay later'),
            ]
            PaymentMode.objects.bulk_create([
                PaymentMode(name=name, description=desc, is_active=True)
                for name, desc in default_modes
            ])

        ApplicationSetting.objects.get_or_create(key='default')
        BusinessSetting.objects.get_or_create(key='default')

        if not User.objects.exists():
            admin_user = User(
                username='admin',
                email='admin@stockora.local',
                full_name='Rabeeh Administrator',
                phone='',
                role='admin',
                is_active=True,
                is_staff=True,
                is_superuser=True,
            )
            admin_user.set_password('Stockora@123')
            admin_user.save()


def ensure_defaults_seeded():
    """Safely ensure initial defaults exist when database tables are migrated."""
    try:
        User = get_user_model()
        if not User.objects.exists() or not ApplicationSetting.objects.filter(key='default').exists():
            seed_defaults()
    except DatabaseError:
        # Let caller's DB error handler surface setup/migration instructions cleanly
        raise
