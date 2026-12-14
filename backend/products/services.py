"""Business logic for Product Management via Django ORM."""
from decimal import Decimal
from django.db import transaction
from django.db.models import F, Q
from billing.models import InvoiceItem
from categories.models import Category
from config.exceptions import ConflictError, NotFoundError, ValidationError
from config.utils import parse_pk, quantize_money_dec, quantize_qty_dec, utcnow
from inventory.models import Inventory, StockMovement
from inventory.services import record_stock_movement, validate_quantity_for_unit
from masters.models import Brand, Unit
from products.models import Product
from settings_app.bootstrap import ensure_defaults_seeded, get_next_sequence


def _stock_state(available, min_alert):
    if available <= 0:
        return 'out_of_stock'
    if available <= min_alert:
        return 'low_stock'
    return 'in_stock'


def serialize_product(product, invoice_count=None):
    avail = float(product.available_stock)
    min_alert = float(product.min_stock_alert)
    out = {
        'id': str(product.id),
        'product_id': product.product_id,
        'product_code': product.product_code or '',
        'name': product.name,
        'category_id': str(product.category_id) if product.category_id else '',
        'category_name': product.category.name if product.category else '',
        'brand_id': str(product.brand_id) if product.brand_id else '',
        'brand_name': product.brand.name if product.brand else '',
        'unit_id': str(product.unit_id) if product.unit_id else '',
        'unit_name': product.unit.name if product.unit else '',
        'unit_symbol': product.unit.symbol if product.unit else '',
        'allow_decimal': bool(product.unit.allow_decimal) if product.unit else True,
        'decimal_places': int(product.unit.decimal_places) if product.unit else 2,
        'wholesale_rate': float(product.wholesale_rate),
        'mrp': float(product.mrp),
        'retail_price': float(product.retail_price),
        'purchase_price': float(product.purchase_price),
        'opening_stock': float(product.opening_stock),
        'available_stock': avail,
        'min_stock_alert': min_alert,
        'description': product.description,
        'status': product.status,
        'is_archived': bool(product.is_archived),
        'stock_state': _stock_state(avail, min_alert),
        'created_by': str(product.created_by_id) if product.created_by_id else '',
        'created_at': product.created_at.isoformat() if product.created_at else None,
        'updated_at': product.updated_at.isoformat() if product.updated_at else None,
    }
    if invoice_count is not None:
        out['invoice_reference_count'] = invoice_count
    return out


def _resolve_refs(data, existing=None):
    category = existing.category if existing else None
    if 'category_id' in data:
        raw_cat = data.get('category_id') or ''
        if raw_cat:
            cat_pk = parse_pk(raw_cat, 'category')
            category = Category.objects.filter(id=cat_pk).first()
            if not category:
                raise ValidationError('Selected category does not exist.')
        else:
            category = None

    unit = existing.unit if existing else None
    if 'unit_id' in data:
        raw_unit = data.get('unit_id') or ''
        if raw_unit:
            unit_pk = parse_pk(raw_unit, 'unit')
            unit = Unit.objects.filter(id=unit_pk).first()
            if not unit:
                raise ValidationError('Selected unit does not exist.')
        else:
            unit = None

    brand = existing.brand if existing else None
    if 'brand_id' in data:
        raw_brand_id = data.get('brand_id') or ''
        if raw_brand_id:
            brand_pk = parse_pk(raw_brand_id, 'brand')
            brand = Brand.objects.filter(id=brand_pk).first()
            if not brand:
                raise ValidationError('Selected brand does not exist.')
        else:
            brand = None

    return category, unit, brand


def _validate_prices(data, existing=None):
    prices = {}

    # Purchase Price is mandatory on create and cannot be blank on edit
    raw_purchase = data.get('purchase_price', existing.purchase_price if existing else None)
    if raw_purchase is None or raw_purchase == '':
        raise ValidationError('Purchase Price is required.')
    purchase_val = quantize_money_dec(raw_purchase)
    if purchase_val < Decimal('0'):
        raise ValidationError('Purchase Price cannot be negative.')
    prices['purchase_price'] = purchase_val

    # Wholesale Rate, MRP, and Retail Price are optional (default 0.00)
    for field, label in (
        ('wholesale_rate', 'Wholesale Rate'),
        ('mrp', 'MRP'),
        ('retail_price', 'Retail Price'),
    ):
        if field in data:
            raw = data.get(field)
            val = Decimal('0.00') if raw is None or raw == '' else quantize_money_dec(raw)
        elif existing is not None:
            val = quantize_money_dec(getattr(existing, field))
        else:
            val = Decimal('0.00')

        if val < Decimal('0'):
            raise ValidationError(f'{label} cannot be negative.')
        prices[field] = val

    return prices


def list_products(
    search='',
    category_id='',
    brand_id='',
    status_filter='',
    stock_state='',
    sort_by='created_at',
    sort_dir='desc',
    skip=0,
    limit=20,
):
    qs = Product.objects.select_related('category', 'brand', 'unit')

    if status_filter == 'all':
        pass
    elif status_filter in ('active', 'inactive', 'archived'):
        qs = qs.filter(status=status_filter)
    else:
        qs = qs.exclude(status='archived')

    if category_id:
        qs = qs.filter(category_id=parse_pk(category_id, 'category_id'))

    if brand_id:
        qs = qs.filter(brand_id=parse_pk(brand_id, 'brand_id'))

    if search:
        s = search.strip()
        qs = qs.filter(
            Q(name__icontains=s)
            | Q(product_code__icontains=s)
            | Q(product_id__icontains=s)
            | Q(brand__name__icontains=s)
            | Q(category__name__icontains=s)
        )

    if stock_state == 'out_of_stock':
        qs = qs.filter(available_stock__lte=0)
    elif stock_state == 'low_stock':
        qs = qs.filter(available_stock__gt=0, available_stock__lte=F('min_stock_alert'))
    elif stock_state == 'low_or_out':
        qs = qs.filter(available_stock__lte=F('min_stock_alert'))
    elif stock_state == 'in_stock':
        qs = qs.filter(available_stock__gt=F('min_stock_alert'))

    allowed_sorts = {
        'name': 'name',
        'product_code': 'product_code',
        'product_id': 'product_id',
        'available_stock': 'available_stock',
        'wholesale_rate': 'wholesale_rate',
        'mrp': 'mrp',
        'retail_price': 'retail_price',
        'purchase_price': 'purchase_price',
        'created_at': 'created_at',
        'updated_at': 'updated_at',
    }
    sort_field = allowed_sorts.get(sort_by, 'created_at')
    prefix = '' if str(sort_dir).lower() == 'asc' else '-'
    qs = qs.order_by(f'{prefix}{sort_field}', f'{prefix}id')

    total = qs.count()
    items = [serialize_product(p) for p in qs[skip:skip + limit]]
    return total, items


def get_product(product_id):
    pk = parse_pk(product_id, 'product id')
    product = Product.objects.select_related('category', 'brand', 'unit').filter(id=pk).first()
    if not product:
        raise NotFoundError('Product not found.')

    invoice_count = InvoiceItem.objects.filter(product=product).values('invoice_id').distinct().count()
    out = serialize_product(product, invoice_count=invoice_count)

    movements = StockMovement.objects.filter(product=product).order_by('-created_at', '-id')[:15]
    out['recent_movements'] = [
        {
            'id': str(m.id),
            'product_id': str(m.product_id),
            'product_code': m.product_code,
            'product_name': m.product_name,
            'unit_symbol': m.unit_symbol,
            'movement_type': m.movement_type,
            'quantity_change': float(m.quantity_change),
            'previous_stock': float(m.previous_stock),
            'new_stock': float(m.new_stock),
            'reference_type': m.reference_type,
            'reference_id': m.reference_id,
            'reference_number': m.reference_number,
            'note': m.note,
            'created_at': m.created_at.isoformat() if m.created_at else None,
        }
        for m in movements
    ]
    return out


def create_product(data, user_id=''):
    ensure_defaults_seeded()
    name = (data.get('name') or '').strip()
    if not name:
        raise ValidationError('Product Name is required.')

    product_code = (data.get('product_code') or '').strip().upper()
    if product_code and Product.objects.filter(product_code__iexact=product_code).exists():
        raise ConflictError(f'Product Code / SKU "{product_code}" already exists.')

    category, unit, brand = _resolve_refs(data)
    prices = _validate_prices(data)

    allow_decimal = bool(unit.allow_decimal) if unit else True
    decimal_places = int(unit.decimal_places) if unit else 2

    raw_opening = data.get('opening_stock')
    opening_stock = validate_quantity_for_unit(
        0 if raw_opening is None or raw_opening == '' else raw_opening,
        allow_decimal,
        decimal_places,
        allow_zero=True,
        label='Opening Stock',
    )

    raw_min = data.get('min_stock_alert')
    min_stock_alert = validate_quantity_for_unit(
        0 if raw_min is None or raw_min == '' else raw_min,
        allow_decimal,
        decimal_places,
        allow_zero=True,
        label='Minimum Stock Alert',
    )

    status_val = (data.get('status') or 'active').strip().lower()
    if status_val not in ('active', 'inactive'):
        raise ValidationError('Initial product status must be active or inactive.')

    created_by_id = parse_pk(user_id, 'user') if user_id else None

    with transaction.atomic():
        seq = get_next_sequence('product_seq')
        product_id_display = f'PRD-{seq:04d}'

        product = Product.objects.create(
            product_id=product_id_display,
            product_code=product_code,
            name=name,
            category=category,
            brand=brand,
            unit=unit,
            wholesale_rate=prices['wholesale_rate'],
            mrp=prices['mrp'],
            retail_price=prices['retail_price'],
            purchase_price=prices['purchase_price'],
            opening_stock=opening_stock,
            available_stock=opening_stock,
            min_stock_alert=min_stock_alert,
            description=(data.get('description') or '').strip(),
            status=status_val,
            is_archived=False,
            created_by_id=created_by_id,
        )

        Inventory.objects.create(
            product=product,
            opening_stock=opening_stock,
            available_stock=opening_stock,
            min_stock_alert=min_stock_alert,
            last_movement_at=utcnow() if opening_stock > 0 else None,
        )

        if opening_stock > Decimal('0'):
            record_stock_movement(
                product=product,
                movement_type='OPENING',
                quantity_change=opening_stock,
                previous_stock=Decimal('0'),
                new_stock=opening_stock,
                reference_type='product_opening',
                reference_id=str(product.id),
                reference_number=product_id_display,
                note='Opening stock on product creation',
                user_id=user_id,
            )

    return serialize_product(product, invoice_count=0)


def update_product(product_id, data, user_id=''):
    pk = parse_pk(product_id, 'product id')

    with transaction.atomic():
        product = Product.objects.select_for_update().filter(id=pk).first()
        if not product:
            raise NotFoundError('Product not found.')

        if 'name' in data:
            name = (data.get('name') or '').strip()
            if not name:
                raise ValidationError('Product Name cannot be empty.')
            product.name = name

        if 'product_code' in data:
            code = (data.get('product_code') or '').strip().upper()
            if code and Product.objects.filter(product_code__iexact=code).exclude(id=product.id).exists():
                raise ConflictError(f'Product Code / SKU "{code}" is already in use.')
            product.product_code = code

        category, unit, brand = _resolve_refs(data, existing=product)
        product.category = category
        product.unit = unit
        product.brand = brand

        allow_decimal = bool(unit.allow_decimal) if unit else True
        decimal_places = int(unit.decimal_places) if unit else 2

        prices = _validate_prices(data, existing=product)
        product.wholesale_rate = prices['wholesale_rate']
        product.mrp = prices['mrp']
        product.retail_price = prices['retail_price']
        product.purchase_price = prices['purchase_price']

        if 'min_stock_alert' in data:
            raw_min = data.get('min_stock_alert')
            product.min_stock_alert = validate_quantity_for_unit(
                0 if raw_min is None or raw_min == '' else raw_min,
                allow_decimal,
                decimal_places,
                allow_zero=True,
                label='Minimum Stock Alert',
            )

        if 'opening_stock' in data:
            raw_open = data.get('opening_stock')
            product.opening_stock = validate_quantity_for_unit(
                0 if raw_open is None or raw_open == '' else raw_open,
                allow_decimal,
                decimal_places,
                allow_zero=True,
                label='Opening Stock',
            )

        if 'description' in data:
            product.description = (data.get('description') or '').strip()

        if 'status' in data:
            status_val = (data.get('status') or '').strip().lower()
            if status_val not in ('active', 'inactive', 'archived'):
                raise ValidationError('Product status must be active, inactive, or archived.')
            product.status = status_val
            product.is_archived = status_val == 'archived'

        if 'available_stock' in data and data['available_stock'] is not None:
            new_avail = validate_quantity_for_unit(
                data['available_stock'],
                allow_decimal,
                decimal_places,
                allow_zero=True,
                label='Available Stock',
            )
            old_avail = product.available_stock
            places = decimal_places if allow_decimal else 0
            delta = quantize_qty_dec(new_avail - old_avail, places)
            if delta != Decimal('0'):
                product.available_stock = new_avail
                record_stock_movement(
                    product=product,
                    movement_type='MANUAL_ADJUSTMENT',
                    quantity_change=delta,
                    previous_stock=old_avail,
                    new_stock=new_avail,
                    reference_type='product_edit',
                    reference_id=str(product.id),
                    reference_number=product.product_id,
                    note='Stock updated during product edit',
                    user_id=user_id,
                )

        product.save()
        Inventory.objects.update_or_create(
            product=product,
            defaults={
                'opening_stock': product.opening_stock,
                'available_stock': product.available_stock,
                'min_stock_alert': product.min_stock_alert,
                'last_movement_at': utcnow(),
            },
        )

    return get_product(product.id)


def delete_or_archive_product(product_id):
    pk = parse_pk(product_id, 'product id')
    with transaction.atomic():
        product = Product.objects.select_for_update().filter(id=pk).first()
        if not product:
            raise NotFoundError('Product not found.')

        invoice_refs = InvoiceItem.objects.filter(product=product).values('invoice_id').distinct().count()
        if invoice_refs > 0:
            product.status = 'archived'
            product.is_archived = True
            product.archived_at = utcnow()
            product.save(update_fields=['status', 'is_archived', 'archived_at', 'updated_at'])
            archived_product = Product.objects.select_related('category', 'brand', 'unit').get(id=product.id)
            return {
                'deleted': False,
                'archived': True,
                'invoice_reference_count': invoice_refs,
                'product': serialize_product(archived_product, invoice_count=invoice_refs),
                'message': (
                    f'Product "{product.name}" is referenced in {invoice_refs} invoice(s). '
                    'It has been safely archived instead of permanently deleted.'
                ),
            }

        name = product.name
        product.delete()
        return {
            'deleted': True,
            'archived': False,
            'id': str(pk),
            'message': f'Product "{name}" deleted permanently.',
        }
