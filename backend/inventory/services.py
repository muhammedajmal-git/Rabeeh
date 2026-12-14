"""Inventory management, transactional stock adjustments, and stock movement audit trail."""
from decimal import Decimal
from django.db import transaction
from django.db.models import Q
from config.exceptions import ConflictError, NotFoundError, ValidationError
from config.utils import parse_pk, quantize_qty_dec, resolve_date_range, to_decimal, utcnow
from inventory.models import Inventory, StockMovement
from products.models import Product


def validate_quantity_for_unit(value, allow_decimal, decimal_places=2, allow_zero=False, label='Quantity'):
    """Validate and quantize quantity as Decimal respecting unit decimal configuration."""
    dec_val = to_decimal(value, label)
    if allow_zero:
        if dec_val < Decimal('0'):
            raise ValidationError(f'{label} cannot be negative.')
    else:
        if dec_val <= Decimal('0'):
            raise ValidationError(f'{label} must be greater than zero.')

    if not allow_decimal and dec_val % Decimal('1') != Decimal('0'):
        raise ValidationError(
            f'{label} must be a whole number for units that do not support decimals.'
        )

    places = decimal_places if allow_decimal else 0
    return quantize_qty_dec(dec_val, places)


def serialize_movement(m):
    return {
        'id': str(m.id),
        'product_id': str(m.product_id),
        'product_code': m.product_code,
        'product_code_display': m.product_code_display,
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
        'created_by': str(m.created_by_id) if m.created_by_id else '',
        'created_at': m.created_at.isoformat() if m.created_at else None,
    }


def record_stock_movement(
    product,
    movement_type,
    quantity_change,
    previous_stock,
    new_stock,
    reference_type='',
    reference_id='',
    reference_number='',
    note='',
    user_id='',
):
    """Persist an immutable stock movement audit entry in PostgreSQL."""
    created_by_id = parse_pk(user_id, 'user') if user_id else None
    unit_symbol = product.unit.symbol if product.unit else ''
    movement = StockMovement.objects.create(
        product=product,
        product_code=product.product_code or '',
        product_code_display=product.product_id,
        product_name=product.name,
        unit_symbol=unit_symbol,
        movement_type=movement_type,
        quantity_change=quantity_change,
        previous_stock=previous_stock,
        new_stock=new_stock,
        reference_type=reference_type,
        reference_id=str(reference_id) if reference_id else '',
        reference_number=reference_number or '',
        note=(note or '').strip(),
        created_by_id=created_by_id,
    )
    return serialize_movement(movement)


def apply_stock_deltas(
    deltas,
    movement_type,
    reference_type='',
    reference_id='',
    reference_number='',
    note='',
    user_id='',
    require_active=True,
):
    """
    Transactionally apply stock deltas ({product_id, delta}) using PostgreSQL row locks.
    Negative delta deducts stock with strict non-negative validation; positive delta restores stock.
    """
    grouped = {}
    for entry in deltas:
        pid = parse_pk(entry['product_id'], 'product_id')
        grouped[pid] = grouped.get(pid, Decimal('0')) + Decimal(str(entry['delta']))

    if not grouped:
        return []

    now = utcnow()
    movements = []

    with transaction.atomic():
        ordered_pids = sorted(grouped.keys())
        locked_products = {
            p.id: p
            for p in Product.objects.select_for_update()
            .filter(id__in=ordered_pids)
            .order_by('id')
        }

        for pid in ordered_pids:
            net_dec = grouped[pid]
            if net_dec == Decimal('0'):
                continue

            product = locked_products.get(pid)
            if not product:
                raise NotFoundError('Referenced product no longer exists.')

            allow_decimal = bool(product.unit.allow_decimal) if product.unit else True
            places = int(product.unit.decimal_places) if (product.unit and allow_decimal) else (2 if allow_decimal else 0)
            unit_symbol = product.unit.symbol if product.unit else ''
            net_delta = quantize_qty_dec(net_dec, places)
            prev_stock = product.available_stock

            if net_delta < Decimal('0'):
                needed = abs(net_delta)
                if require_active and product.status != 'active':
                    raise ConflictError(
                        f'Product "{product.name}" is not active and cannot be billed.'
                    )
                if prev_stock < needed:
                    unit_suffix = f' {unit_symbol}' if unit_symbol else ''
                    raise ConflictError(
                        f'Insufficient stock for "{product.name}". '
                        f'Available: {float(prev_stock)}{unit_suffix}, '
                        f'Requested: {float(needed)}{unit_suffix}.'
                    )
                new_stock = quantize_qty_dec(prev_stock - needed, places)
            else:
                new_stock = quantize_qty_dec(prev_stock + net_delta, places)

            product.available_stock = new_stock
            product.save(update_fields=['available_stock', 'updated_at'])

            Inventory.objects.update_or_create(
                product=product,
                defaults={
                    'opening_stock': product.opening_stock,
                    'available_stock': new_stock,
                    'min_stock_alert': product.min_stock_alert,
                    'last_movement_at': now,
                },
            )

            movements.append(
                record_stock_movement(
                    product=product,
                    movement_type=movement_type,
                    quantity_change=net_delta,
                    previous_stock=prev_stock,
                    new_stock=new_stock,
                    reference_type=reference_type,
                    reference_id=reference_id,
                    reference_number=reference_number,
                    note=note,
                    user_id=user_id,
                )
            )

    return movements


def adjust_stock_manual(product_id, adjustment_type, quantity, note='', user_id=''):
    """Manually add or remove stock inside a PostgreSQL transaction."""
    pk = parse_pk(product_id, 'product id')
    product = Product.objects.select_related('unit').filter(id=pk).first()
    if not product:
        raise NotFoundError('Product not found.')

    allow_decimal = bool(product.unit.allow_decimal) if product.unit else True
    decimal_places = int(product.unit.decimal_places) if product.unit else 2

    qty = validate_quantity_for_unit(
        quantity,
        allow_decimal,
        decimal_places,
        allow_zero=False,
        label='Adjustment quantity',
    )
    delta = qty if adjustment_type == 'add' else -qty

    movements = apply_stock_deltas(
        deltas=[{'product_id': pk, 'delta': delta}],
        movement_type='MANUAL_ADJUSTMENT',
        reference_type='manual',
        reference_id=str(pk),
        reference_number=product.product_id,
        note=note or f'Manual stock {adjustment_type}',
        user_id=user_id,
        require_active=False,
    )
    product.refresh_from_db()
    return {
        'product_id': str(pk),
        'available_stock': float(product.available_stock),
        'movement': movements[0] if movements else None,
    }


def list_movements(
    product_id='',
    movement_type='',
    search='',
    start_date=None,
    end_date=None,
    skip=0,
    limit=50,
):
    """List stock movements with filters and pagination."""
    qs = StockMovement.objects.all()
    if product_id:
        qs = qs.filter(product_id=parse_pk(product_id, 'product_id'))
    if movement_type:
        qs = qs.filter(movement_type=movement_type.strip().upper())
    if search:
        s = search.strip()
        qs = qs.filter(
            Q(product_name__icontains=s)
            | Q(product_code__icontains=s)
            | Q(reference_number__icontains=s)
            | Q(note__icontains=s)
        )

    if start_date or end_date:
        start_dt, end_dt = resolve_date_range('custom', start_date, end_date)
        if start_dt:
            qs = qs.filter(created_at__gte=start_dt)
        if end_dt:
            qs = qs.filter(created_at__lte=end_dt)

    total = qs.count()
    docs = qs.order_by('-created_at', '-id')[skip:skip + limit]
    return total, [serialize_movement(d) for d in docs]
