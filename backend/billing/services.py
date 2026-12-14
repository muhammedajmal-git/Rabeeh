"""Business logic for Billing, Invoices, Wholesale Rate ON/OFF, and Transactional Stock Sync."""
from datetime import datetime, timezone
from decimal import Decimal
from django.db import transaction
from django.db.models import Q
from billing.models import Customer, Invoice, InvoiceItem
from config.exceptions import ConflictError, NotFoundError, ValidationError
from config.utils import (
    get_app_timezone,
    parse_iso_date,
    parse_pk,
    quantize_money_dec,
    quantize_qty_dec,
    resolve_date_range,
    utcnow,
)
from inventory.services import apply_stock_deltas, validate_quantity_for_unit
from masters.models import PaymentMode
from products.models import Product
from settings_app.bootstrap import ensure_defaults_seeded, get_next_sequence
from settings_app.models import ApplicationSetting


def _serialize_invoice_item(item):
    return {
        'id': str(item.id),
        'product_id': str(item.product_id),
        'product_id_display': item.product_id_display,
        'product_code': item.product_code,
        'product_name': item.product_name,
        'category_id': item.category_id_snapshot,
        'category_name': item.category_name,
        'unit_id': item.unit_id_snapshot,
        'unit_name': item.unit_name,
        'unit_symbol': item.unit_symbol,
        'allow_decimal': bool(item.allow_decimal),
        'decimal_places': int(item.decimal_places),
        'quantity': float(item.quantity),
        'rate_mode': item.rate_mode,
        'unit_rate': float(item.unit_rate),
        'discount': float(item.discount),
        'line_subtotal': float(item.line_subtotal),
        'line_total': float(item.line_total),
        'wholesale_rate_snapshot': float(item.wholesale_rate_snapshot),
        'retail_price_snapshot': float(item.retail_price_snapshot),
        'mrp_snapshot': float(item.mrp_snapshot),
        'purchase_price_snapshot': float(item.purchase_price_snapshot),
    }


def serialize_invoice(invoice):
    items = [_serialize_invoice_item(i) for i in invoice.items.all()]
    return {
        'id': str(invoice.id),
        'invoice_number': invoice.invoice_number,
        'invoice_date': invoice.invoice_date.isoformat() if invoice.invoice_date else None,
        'customer_id': str(invoice.customer_id) if invoice.customer_id else '',
        'customer_name': invoice.customer_name,
        'customer_phone': invoice.customer_phone,
        'wholesale_rate_enabled': bool(invoice.wholesale_rate_enabled),
        'items': items,
        'item_count': invoice.item_count,
        'total_quantity': float(invoice.total_quantity),
        'subtotal': float(invoice.subtotal),
        'invoice_discount': float(invoice.invoice_discount),
        'grand_total': float(invoice.grand_total),
        'payment_status': invoice.payment_status,
        'payment_mode_id': str(invoice.payment_mode_id) if invoice.payment_mode_id else '',
        'payment_mode_name': invoice.payment_mode_name,
        'status': invoice.status,
        'notes': invoice.notes,
        'print_count': invoice.print_count,
        'last_printed_at': invoice.last_printed_at.isoformat() if invoice.last_printed_at else None,
        'cancel_reason': invoice.cancel_reason,
        'cancelled_at': invoice.cancelled_at.isoformat() if invoice.cancelled_at else None,
        'created_by': str(invoice.created_by_id) if invoice.created_by_id else '',
        'created_at': invoice.created_at.isoformat() if invoice.created_at else None,
        'updated_at': invoice.updated_at.isoformat() if invoice.updated_at else None,
    }


def _parse_invoice_date(raw_date):
    if not raw_date:
        return utcnow()
    if isinstance(raw_date, datetime):
        return raw_date if raw_date.tzinfo else raw_date.replace(tzinfo=timezone.utc)
    text = str(raw_date).strip()
    if len(text) == 10:
        tz = get_app_timezone()
        now_local = datetime.now(tz)
        try:
            chosen = datetime.strptime(text, '%Y-%m-%d').date()
        except ValueError:
            raise ValidationError(f'Invalid invoice date "{text}". Expected YYYY-MM-DD.')
        combined = datetime.combine(chosen, now_local.time(), tzinfo=tz)
        return combined.astimezone(timezone.utc)
    try:
        dt = datetime.fromisoformat(text.replace('Z', '+00:00'))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return parse_iso_date(text[:10], end_of_day=False)


def _prepare_invoice_items(raw_items, wholesale_rate_enabled, allow_inactive_ids=None):
    """Validate products, units, quantities, rates, discounts, and snapshot prices."""
    if not raw_items:
        raise ValidationError('At least one product is required to create an invoice.')

    allow_inactive_ids = allow_inactive_ids or set()
    prepared = []
    subtotal_dec = Decimal('0')

    for idx, entry in enumerate(raw_items, start=1):
        pid = parse_pk(entry.get('product_id'), f'item #{idx} product_id')
        product = Product.objects.select_related('category', 'unit').filter(id=pid).first()
        if not product:
            raise NotFoundError(f'Product on line #{idx} was not found.')

        if product.status != 'active' and product.id not in allow_inactive_ids:
            raise ValidationError(
                f'Product "{product.name}" is {product.status} and cannot be billed.'
            )

        allow_decimal = bool(product.unit.allow_decimal) if product.unit else True
        decimal_places = int(product.unit.decimal_places) if product.unit else 2

        qty = validate_quantity_for_unit(
            entry.get('quantity'),
            allow_decimal,
            decimal_places,
            allow_zero=False,
            label=f'Quantity for "{product.name}"',
        )

        default_mode = 'wholesale' if wholesale_rate_enabled else 'retail'
        requested_mode = (entry.get('rate_mode') or default_mode).strip().lower()
        if requested_mode not in ('wholesale', 'retail', 'custom'):
            requested_mode = default_mode

        wholesale_snap = quantize_money_dec(product.wholesale_rate)
        retail_snap = quantize_money_dec(product.retail_price)
        mrp_snap = quantize_money_dec(product.mrp)
        purchase_snap = quantize_money_dec(product.purchase_price)

        if entry.get('unit_rate') is not None and entry.get('unit_rate') != '':
            unit_rate = quantize_money_dec(entry['unit_rate'])
            if unit_rate < Decimal('0'):
                raise ValidationError(f'Rate for "{product.name}" cannot be negative.')
            if requested_mode == 'wholesale' and unit_rate == wholesale_snap:
                rate_mode = 'wholesale'
            elif requested_mode == 'retail' and unit_rate == retail_snap:
                rate_mode = 'retail'
            else:
                rate_mode = 'custom'
        else:
            rate_mode = 'wholesale' if requested_mode == 'wholesale' else 'retail'
            unit_rate = wholesale_snap if rate_mode == 'wholesale' else retail_snap

        line_subtotal = quantize_money_dec(qty * unit_rate)
        discount = quantize_money_dec(entry.get('discount', 0) or 0)
        if discount < Decimal('0'):
            raise ValidationError(f'Line discount for "{product.name}" cannot be negative.')
        if discount > line_subtotal:
            raise ValidationError(
                f'Line discount for "{product.name}" cannot exceed line amount.'
            )

        line_total = quantize_money_dec(line_subtotal - discount)
        subtotal_dec += line_total

        prepared.append({
            'product': product,
            'product_id_display': product.product_id,
            'product_code': product.product_code or '',
            'product_name': product.name,
            'category_id_snapshot': str(product.category_id) if product.category_id else '',
            'category_name': product.category.name if product.category else '',
            'unit_id_snapshot': str(product.unit_id) if product.unit_id else '',
            'unit_name': product.unit.name if product.unit else '',
            'unit_symbol': product.unit.symbol if product.unit else '',
            'allow_decimal': allow_decimal,
            'decimal_places': decimal_places,
            'quantity': qty,
            'rate_mode': rate_mode,
            'unit_rate': unit_rate,
            'discount': discount,
            'line_subtotal': line_subtotal,
            'line_total': line_total,
            'wholesale_rate_snapshot': wholesale_snap,
            'retail_price_snapshot': retail_snap,
            'mrp_snapshot': mrp_snap,
            'purchase_price_snapshot': purchase_snap,
        })

    return prepared, quantize_money_dec(subtotal_dec)


def _resolve_payment_mode(payment_mode_id, payment_mode_name=''):
    if payment_mode_id:
        pk = parse_pk(payment_mode_id, 'payment mode')
        mode = PaymentMode.objects.filter(id=pk).first()
        if not mode:
            raise ValidationError('Selected payment mode does not exist.')
        return mode, mode.name
    return None, (payment_mode_name or 'Cash').strip()


def _resolve_or_create_customer(name, phone):
    clean_name = (name or '').strip() or 'Walk-in Customer'
    clean_phone = (phone or '').strip()
    if clean_name == 'Walk-in Customer' and not clean_phone:
        customer, _ = Customer.objects.get_or_create(
            name='Walk-in Customer',
            phone='',
        )
        return customer, clean_name, clean_phone

    if clean_phone:
        existing = Customer.objects.filter(phone=clean_phone).first()
        if existing:
            return existing, clean_name, clean_phone
    existing = Customer.objects.filter(name__iexact=clean_name, phone=clean_phone).first()
    if existing:
        return existing, clean_name, clean_phone
    customer = Customer.objects.create(name=clean_name, phone=clean_phone)
    return customer, clean_name, clean_phone


def _generate_invoice_number(custom_number=''):
    app_cfg, _ = ApplicationSetting.objects.select_for_update().get_or_create(key='default')
    prefix = (app_cfg.invoice_prefix or 'STK').strip().upper()
    auto_numbering = bool(app_cfg.auto_numbering)
    next_num = int(app_cfg.next_invoice_number or 1)

    if not auto_numbering and custom_number:
        number = custom_number.strip().upper()
        if Invoice.objects.filter(invoice_number=number).exists():
            raise ConflictError(f'Invoice number "{number}" already exists.')
        return number

    year = datetime.now(get_app_timezone()).year
    seq_key = f'invoice_seq_{prefix}'
    while True:
        seq = get_next_sequence(seq_key, start_at=next_num)
        candidate = f'{prefix}-{year}-{seq:04d}'
        if not Invoice.objects.filter(invoice_number=candidate).exists():
            app_cfg.next_invoice_number = seq + 1
            app_cfg.save(update_fields=['next_invoice_number', 'updated_at'])
            return candidate


def create_invoice(data, user_id=''):
    """Create invoice inside a PostgreSQL transaction, snapshot rates, and deduct stock."""
    ensure_defaults_seeded()
    wholesale_rate_enabled = bool(data.get('wholesale_rate_enabled', False))

    with transaction.atomic():
        items, subtotal = _prepare_invoice_items(data.get('items', []), wholesale_rate_enabled)
        invoice_discount = quantize_money_dec(data.get('invoice_discount', 0) or 0)
        if invoice_discount < Decimal('0'):
            raise ValidationError('Invoice discount cannot be negative.')
        if invoice_discount > subtotal:
            raise ValidationError('Invoice discount cannot exceed subtotal.')

        grand_total = quantize_money_dec(subtotal - invoice_discount)
        payment_status = (data.get('payment_status') or 'paid').strip().lower()
        if payment_status not in ('paid', 'pending', 'partial'):
            raise ValidationError('Payment status must be paid, pending, or partial.')

        payment_mode, payment_mode_name = _resolve_payment_mode(
            data.get('payment_mode_id', ''),
            data.get('payment_mode_name', ''),
        )
        customer, cust_name, cust_phone = _resolve_or_create_customer(
            data.get('customer_name', ''),
            data.get('customer_phone', ''),
        )
        invoice_date = _parse_invoice_date(data.get('invoice_date'))
        invoice_number = _generate_invoice_number(data.get('invoice_number', ''))
        created_by_id = parse_pk(user_id, 'user') if user_id else None

        invoice = Invoice.objects.create(
            invoice_number=invoice_number,
            invoice_date=invoice_date,
            customer=customer,
            customer_name=cust_name,
            customer_phone=cust_phone,
            wholesale_rate_enabled=wholesale_rate_enabled,
            item_count=len(items),
            total_quantity=quantize_qty_dec(sum(i['quantity'] for i in items), 3),
            subtotal=subtotal,
            invoice_discount=invoice_discount,
            grand_total=grand_total,
            payment_status=payment_status,
            payment_mode=payment_mode,
            payment_mode_name=payment_mode_name,
            status='completed',
            notes=(data.get('notes') or '').strip(),
            created_by_id=created_by_id,
        )

        InvoiceItem.objects.bulk_create([
            InvoiceItem(
                invoice=invoice,
                product=item['product'],
                product_id_display=item['product_id_display'],
                product_code=item['product_code'],
                product_name=item['product_name'],
                category_id_snapshot=item['category_id_snapshot'],
                category_name=item['category_name'],
                unit_id_snapshot=item['unit_id_snapshot'],
                unit_name=item['unit_name'],
                unit_symbol=item['unit_symbol'],
                allow_decimal=item['allow_decimal'],
                decimal_places=item['decimal_places'],
                quantity=item['quantity'],
                rate_mode=item['rate_mode'],
                unit_rate=item['unit_rate'],
                discount=item['discount'],
                line_subtotal=item['line_subtotal'],
                line_total=item['line_total'],
                wholesale_rate_snapshot=item['wholesale_rate_snapshot'],
                retail_price_snapshot=item['retail_price_snapshot'],
                mrp_snapshot=item['mrp_snapshot'],
                purchase_price_snapshot=item['purchase_price_snapshot'],
            )
            for item in items
        ])

        deltas = [{'product_id': item['product'].id, 'delta': -item['quantity']} for item in items]
        apply_stock_deltas(
            deltas=deltas,
            movement_type='INVOICE_SALE',
            reference_type='invoice',
            reference_id=str(invoice.id),
            reference_number=invoice_number,
            note=f'Invoice {invoice_number} created',
            user_id=user_id,
            require_active=True,
        )

    return get_invoice(invoice.id)


def list_invoices(
    search='',
    status_filter='',
    payment_status='',
    preset='all',
    start_date=None,
    end_date=None,
    skip=0,
    limit=20,
):
    qs = Invoice.objects.prefetch_related('items').all()

    if status_filter in ('completed', 'cancelled'):
        qs = qs.filter(status=status_filter)
    if payment_status in ('paid', 'pending', 'partial'):
        qs = qs.filter(payment_status=payment_status)

    if search:
        s = search.strip()
        qs = qs.filter(
            Q(invoice_number__icontains=s)
            | Q(customer_name__icontains=s)
            | Q(customer_phone__icontains=s)
            | Q(items__product_name__icontains=s)
        ).distinct()

    start_dt, end_dt = resolve_date_range(preset, start_date, end_date)
    if start_dt:
        qs = qs.filter(invoice_date__gte=start_dt)
    if end_dt:
        qs = qs.filter(invoice_date__lte=end_dt)

    total = qs.count()
    docs = qs.order_by('-invoice_date', '-created_at')[skip:skip + limit]
    return total, [serialize_invoice(inv) for inv in docs]


def get_invoice(invoice_id):
    pk = parse_pk(invoice_id, 'invoice id')
    invoice = Invoice.objects.prefetch_related('items').filter(id=pk).first()
    if not invoice:
        raise NotFoundError('Invoice not found.')
    return serialize_invoice(invoice)


def update_invoice(invoice_id, data, user_id=''):
    """Edit a non-cancelled invoice inside a transaction while adjusting stock deltas safely."""
    pk = parse_pk(invoice_id, 'invoice id')

    with transaction.atomic():
        invoice = Invoice.objects.select_for_update().prefetch_related('items').filter(id=pk).first()
        if not invoice:
            raise NotFoundError('Invoice not found.')
        if invoice.status == 'cancelled':
            raise ConflictError('Cancelled invoices cannot be edited.')

        wholesale_rate_enabled = bool(
            data.get('wholesale_rate_enabled', invoice.wholesale_rate_enabled)
        )
        old_items = list(invoice.items.all())
        existing_product_ids = {item.product_id for item in old_items}

        new_items, subtotal = _prepare_invoice_items(
            data.get('items', []),
            wholesale_rate_enabled,
            allow_inactive_ids=existing_product_ids,
        )

        invoice_discount = quantize_money_dec(
            data.get('invoice_discount', invoice.invoice_discount) or 0
        )
        if invoice_discount < Decimal('0'):
            raise ValidationError('Invoice discount cannot be negative.')
        if invoice_discount > subtotal:
            raise ValidationError('Invoice discount cannot exceed subtotal.')

        grand_total = quantize_money_dec(subtotal - invoice_discount)
        payment_status = (
            data.get('payment_status', invoice.payment_status) or 'paid'
        ).strip().lower()
        if payment_status not in ('paid', 'pending', 'partial'):
            raise ValidationError('Payment status must be paid, pending, or partial.')

        payment_mode, payment_mode_name = _resolve_payment_mode(
            data.get('payment_mode_id', invoice.payment_mode_id or ''),
            data.get('payment_mode_name', invoice.payment_mode_name),
        )
        customer, cust_name, cust_phone = _resolve_or_create_customer(
            data.get('customer_name', invoice.customer_name),
            data.get('customer_phone', invoice.customer_phone),
        )

        old_qty_map = {}
        for item in old_items:
            old_qty_map[item.product_id] = old_qty_map.get(item.product_id, Decimal('0')) + item.quantity

        new_qty_map = {}
        for item in new_items:
            pid = item['product'].id
            new_qty_map[pid] = new_qty_map.get(pid, Decimal('0')) + item['quantity']

        deltas = []
        for pid in set(old_qty_map.keys()) | set(new_qty_map.keys()):
            diff = old_qty_map.get(pid, Decimal('0')) - new_qty_map.get(pid, Decimal('0'))
            if diff != Decimal('0'):
                deltas.append({'product_id': pid, 'delta': diff})

        if deltas:
            apply_stock_deltas(
                deltas=deltas,
                movement_type='INVOICE_EDIT',
                reference_type='invoice',
                reference_id=str(invoice.id),
                reference_number=invoice.invoice_number,
                note=f'Invoice {invoice.invoice_number} updated',
                user_id=user_id,
                require_active=False,
            )

        invoice.invoice_date = _parse_invoice_date(data.get('invoice_date', invoice.invoice_date))
        invoice.customer = customer
        invoice.customer_name = cust_name
        invoice.customer_phone = cust_phone
        invoice.wholesale_rate_enabled = wholesale_rate_enabled
        invoice.item_count = len(new_items)
        invoice.total_quantity = quantize_qty_dec(sum(i['quantity'] for i in new_items), 3)
        invoice.subtotal = subtotal
        invoice.invoice_discount = invoice_discount
        invoice.grand_total = grand_total
        invoice.payment_status = payment_status
        invoice.payment_mode = payment_mode
        invoice.payment_mode_name = payment_mode_name
        invoice.notes = (data.get('notes', invoice.notes) or '').strip()
        invoice.save()

        invoice.items.all().delete()
        InvoiceItem.objects.bulk_create([
            InvoiceItem(
                invoice=invoice,
                product=item['product'],
                product_id_display=item['product_id_display'],
                product_code=item['product_code'],
                product_name=item['product_name'],
                category_id_snapshot=item['category_id_snapshot'],
                category_name=item['category_name'],
                unit_id_snapshot=item['unit_id_snapshot'],
                unit_name=item['unit_name'],
                unit_symbol=item['unit_symbol'],
                allow_decimal=item['allow_decimal'],
                decimal_places=item['decimal_places'],
                quantity=item['quantity'],
                rate_mode=item['rate_mode'],
                unit_rate=item['unit_rate'],
                discount=item['discount'],
                line_subtotal=item['line_subtotal'],
                line_total=item['line_total'],
                wholesale_rate_snapshot=item['wholesale_rate_snapshot'],
                retail_price_snapshot=item['retail_price_snapshot'],
                mrp_snapshot=item['mrp_snapshot'],
                purchase_price_snapshot=item['purchase_price_snapshot'],
            )
            for item in new_items
        ])

    return get_invoice(invoice.id)


def cancel_invoice(invoice_id, reason='', user_id=''):
    """Cancel an invoice transactionally and restore all sold quantities to stock."""
    pk = parse_pk(invoice_id, 'invoice id')
    cancelled_by_id = parse_pk(user_id, 'user') if user_id else None

    with transaction.atomic():
        invoice = Invoice.objects.select_for_update().prefetch_related('items').filter(id=pk).first()
        if not invoice:
            raise NotFoundError('Invoice not found.')
        if invoice.status == 'cancelled':
            raise ConflictError('Invoice is already cancelled.')

        deltas = [
            {'product_id': item.product_id, 'delta': item.quantity}
            for item in invoice.items.all()
        ]
        if deltas:
            apply_stock_deltas(
                deltas=deltas,
                movement_type='INVOICE_CANCEL',
                reference_type='invoice',
                reference_id=str(invoice.id),
                reference_number=invoice.invoice_number,
                note=reason or f'Invoice {invoice.invoice_number} cancelled',
                user_id=user_id,
                require_active=False,
            )

        invoice.status = 'cancelled'
        invoice.cancel_reason = (reason or '').strip()
        invoice.cancelled_at = utcnow()
        invoice.cancelled_by_id = cancelled_by_id
        invoice.save(update_fields=['status', 'cancel_reason', 'cancelled_at', 'cancelled_by_id', 'updated_at'])

    return get_invoice(invoice.id)


def mark_invoice_printed(invoice_id):
    """Increment print counter for reprint tracking."""
    pk = parse_pk(invoice_id, 'invoice id')
    with transaction.atomic():
        invoice = Invoice.objects.select_for_update().filter(id=pk).first()
        if not invoice:
            raise NotFoundError('Invoice not found.')
        invoice.print_count += 1
        invoice.last_printed_at = utcnow()
        invoice.save(update_fields=['print_count', 'last_printed_at', 'updated_at'])
    return get_invoice(invoice.id)
