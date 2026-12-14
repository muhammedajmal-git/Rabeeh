"""Business logic for Unit Master, Brand Master, and Payment Mode Master via Django ORM."""
from django.db.models import Count, Q
from config.exceptions import ConflictError, NotFoundError, ValidationError
from config.utils import parse_pk
from masters.models import Brand, PaymentMode, Unit
from products.models import Product
from settings_app.bootstrap import ensure_defaults_seeded


def _serialize_unit(unit, product_count=None):
    return {
        'id': str(unit.id),
        'name': unit.name,
        'symbol': unit.symbol,
        'allow_decimal': bool(unit.allow_decimal),
        'decimal_places': int(unit.decimal_places),
        'description': unit.description,
        'is_active': bool(unit.is_active),
        'product_count': product_count if product_count is not None else getattr(unit, 'product_count', 0),
        'created_at': unit.created_at.isoformat() if unit.created_at else None,
        'updated_at': unit.updated_at.isoformat() if unit.updated_at else None,
    }


def list_units(search='', active_only=False):
    ensure_defaults_seeded()
    qs = Unit.objects.all()
    if search:
        s = search.strip()
        qs = qs.filter(Q(name__icontains=s) | Q(symbol__icontains=s) | Q(description__icontains=s))
    if active_only:
        qs = qs.filter(is_active=True)
    qs = qs.annotate(
        product_count=Count('products', filter=Q(products__is_archived=False))
    ).order_by('name')
    return [_serialize_unit(u) for u in qs]


def get_unit(unit_id):
    pk = parse_pk(unit_id, 'unit id')
    unit = Unit.objects.annotate(
        product_count=Count('products', filter=Q(products__is_archived=False))
    ).filter(id=pk).first()
    if not unit:
        raise NotFoundError('Unit not found.')
    return _serialize_unit(unit)


def create_unit(data):
    name = (data.get('name') or '').strip()
    symbol = (data.get('symbol') or '').strip().upper()
    if not name or not symbol:
        raise ValidationError('Unit name and symbol are required.')

    if Unit.objects.filter(name__iexact=name).exists():
        raise ConflictError(f'Unit "{name}" already exists.')
    if Unit.objects.filter(symbol__iexact=symbol).exists():
        raise ConflictError(f'Unit symbol "{symbol}" already exists.')

    allow_decimal = bool(data.get('allow_decimal', False))
    decimal_places = int(data.get('decimal_places', 2 if allow_decimal else 0))
    if not allow_decimal:
        decimal_places = 0
    elif decimal_places < 1 or decimal_places > 3:
        raise ValidationError('Decimal places for decimal-enabled units must be between 1 and 3.')

    unit = Unit.objects.create(
        name=name,
        symbol=symbol,
        allow_decimal=allow_decimal,
        decimal_places=decimal_places,
        description=(data.get('description') or '').strip(),
        is_active=bool(data.get('is_active', True)),
    )
    return _serialize_unit(unit, product_count=0)


def update_unit(unit_id, data):
    pk = parse_pk(unit_id, 'unit id')
    unit = Unit.objects.filter(id=pk).first()
    if not unit:
        raise NotFoundError('Unit not found.')

    if 'name' in data:
        name = (data.get('name') or '').strip()
        if not name:
            raise ValidationError('Unit name cannot be empty.')
        if Unit.objects.filter(name__iexact=name).exclude(id=unit.id).exists():
            raise ConflictError(f'Unit "{name}" already exists.')
        unit.name = name

    if 'symbol' in data:
        symbol = (data.get('symbol') or '').strip().upper()
        if not symbol:
            raise ValidationError('Unit symbol cannot be empty.')
        if Unit.objects.filter(symbol__iexact=symbol).exclude(id=unit.id).exists():
            raise ConflictError(f'Unit symbol "{symbol}" already exists.')
        unit.symbol = symbol

    allow_decimal = bool(data.get('allow_decimal', unit.allow_decimal))
    if 'allow_decimal' in data or 'decimal_places' in data:
        decimal_places = int(
            data.get('decimal_places', unit.decimal_places if unit.decimal_places else (2 if allow_decimal else 0))
        )
        if not allow_decimal:
            decimal_places = 0
        elif decimal_places < 1 or decimal_places > 3:
            raise ValidationError('Decimal places must be between 1 and 3.')
        unit.allow_decimal = allow_decimal
        unit.decimal_places = decimal_places

    if 'description' in data:
        unit.description = (data.get('description') or '').strip()

    if 'is_active' in data:
        unit.is_active = bool(data['is_active'])

    unit.save()
    return get_unit(unit.id)


def delete_unit(unit_id):
    pk = parse_pk(unit_id, 'unit id')
    unit = Unit.objects.filter(id=pk).first()
    if not unit:
        raise NotFoundError('Unit not found.')

    in_use = Product.objects.filter(unit=unit).count()
    if in_use > 0:
        raise ConflictError(
            f'Cannot delete unit "{unit.name} ({unit.symbol})" because it is used by '
            f'{in_use} product(s).'
        )
    unit.delete()
    return {'deleted': True, 'id': str(pk)}


# -------------------- Shared Simple Master Helpers (Brands & Payment Modes) --------------------

_MODEL_MAP = {
    'brands': (Brand, 'Brand'),
    'payment_modes': (PaymentMode, 'Payment mode'),
}


def _serialize_simple(obj, include_product_count=False):
    out = {
        'id': str(obj.id),
        'name': obj.name,
        'description': obj.description,
        'is_active': bool(obj.is_active),
        'created_at': obj.created_at.isoformat() if obj.created_at else None,
        'updated_at': obj.updated_at.isoformat() if obj.updated_at else None,
    }
    if include_product_count:
        out['product_count'] = getattr(obj, 'product_count', 0)
    return out


def list_simple_master(collection_name, search='', active_only=False, product_ref_field=None):
    ensure_defaults_seeded()
    model_cls, _label = _MODEL_MAP[collection_name]
    qs = model_cls.objects.all()
    if search:
        s = search.strip()
        qs = qs.filter(Q(name__icontains=s) | Q(description__icontains=s))
    if active_only:
        qs = qs.filter(is_active=True)

    include_count = bool(product_ref_field)
    if include_count:
        qs = qs.annotate(product_count=Count('products', filter=Q(products__is_archived=False)))

    return [_serialize_simple(obj, include_product_count=include_count) for obj in qs.order_by('name')]


def create_simple_master(collection_name, label, data):
    model_cls, _label = _MODEL_MAP[collection_name]
    name = (data.get('name') or '').strip()
    if not name:
        raise ValidationError(f'{label} name is required.')
    if model_cls.objects.filter(name__iexact=name).exists():
        raise ConflictError(f'{label} "{name}" already exists.')

    obj = model_cls.objects.create(
        name=name,
        description=(data.get('description') or '').strip(),
        is_active=bool(data.get('is_active', True)),
    )
    return _serialize_simple(obj, include_product_count=(collection_name == 'brands'))


def update_simple_master(collection_name, label, item_id, data, sync_product_field=None):
    model_cls, _label = _MODEL_MAP[collection_name]
    pk = parse_pk(item_id, f'{label.lower()} id')
    obj = model_cls.objects.filter(id=pk).first()
    if not obj:
        raise NotFoundError(f'{label} not found.')

    if 'name' in data:
        name = (data.get('name') or '').strip()
        if not name:
            raise ValidationError(f'{label} name cannot be empty.')
        if model_cls.objects.filter(name__iexact=name).exclude(id=obj.id).exists():
            raise ConflictError(f'{label} "{name}" already exists.')
        obj.name = name

    if 'description' in data:
        obj.description = (data.get('description') or '').strip()

    if 'is_active' in data:
        obj.is_active = bool(data['is_active'])

    obj.save()
    return _serialize_simple(obj, include_product_count=(collection_name == 'brands'))


def delete_simple_master(collection_name, label, item_id, in_use_collection=None, in_use_field=None):
    model_cls, _label = _MODEL_MAP[collection_name]
    pk = parse_pk(item_id, f'{label.lower()} id')
    obj = model_cls.objects.filter(id=pk).first()
    if not obj:
        raise NotFoundError(f'{label} not found.')

    if collection_name == 'brands':
        count = obj.products.count()
    elif collection_name == 'payment_modes':
        count = obj.invoices.count()
    else:
        count = 0

    if count > 0:
        raise ConflictError(
            f'Cannot delete {label.lower()} "{obj.name}" because it is referenced by {count} record(s).'
        )

    obj.delete()
    return {'deleted': True, 'id': str(pk)}
