"""Business logic for Dashboard analytics and dynamic Business Reports via Django ORM."""
from collections import defaultdict
from datetime import timezone
from decimal import Decimal
from billing.models import Invoice
from categories.models import Category
from config.exceptions import ValidationError
from config.utils import (
    get_app_timezone,
    parse_pk,
    quantize_money,
    quantize_qty,
    resolve_date_range,
    utcnow,
)
from inventory.models import StockMovement
from products.models import Product
from products.services import serialize_product
from settings_app.bootstrap import ensure_defaults_seeded

REPORT_DEFINITIONS = {
    'product_list': 'Complete Product List',
    'category_products': 'Category-wise Product Report',
    'product_prices': 'Product Price Report',
    'low_stock': 'Low Stock Report',
    'current_stock': 'Current Stock Report',
    'stock_valuation': 'Stock Valuation Report',
    'stock_movement': 'Stock Movement Report',
    'daily_sales': 'Daily Sales Report',
    'weekly_sales': 'Weekly Sales Report',
    'monthly_sales': 'Monthly Sales Report',
    'yearly_sales': 'Yearly Sales Report',
    'invoice_sales': 'Invoice-wise Sales Report',
    'category_sales': 'Category-wise Sales Report',
    'purchase_valuation': 'Purchase / Stock Value Report',
}


def _to_local_dt(dt):
    if dt is None:
        return utcnow().astimezone(get_app_timezone())
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(get_app_timezone())


def get_dashboard_data(preset='month', start_date=None, end_date=None):
    """Compute real-time Dashboard summary cards, charts, and tables from PostgreSQL."""
    ensure_defaults_seeded()
    start_dt, end_dt = resolve_date_range(preset, start_date, end_date)

    active_products = list(
        Product.objects.select_related('category', 'brand', 'unit')
        .exclude(status='archived')
        .order_by('-created_at', '-id')
    )
    total_products = len(active_products)
    total_categories = Category.objects.filter(is_active=True).count()

    total_stock_qty = Decimal('0')
    total_purchase_val = Decimal('0')
    total_retail_val = Decimal('0')
    total_mrp_val = Decimal('0')

    in_stock_count = 0
    low_stock_count = 0
    out_of_stock_count = 0
    low_stock_list = []
    cat_buckets = defaultdict(lambda: {
        'category_id': '',
        'category_name': 'Uncategorized',
        'product_count': 0,
        'stock_quantity': Decimal('0'),
        'stock_purchase_value': Decimal('0'),
        'stock_retail_value': Decimal('0'),
    })

    for prod in active_products:
        avail = prod.available_stock
        min_alert = prod.min_stock_alert
        p_val = avail * prod.purchase_price
        r_val = avail * prod.retail_price
        m_val = avail * prod.mrp

        total_stock_qty += avail
        total_purchase_val += p_val
        total_retail_val += r_val
        total_mrp_val += m_val

        if avail <= Decimal('0'):
            out_of_stock_count += 1
            low_stock_list.append(prod)
        elif avail <= min_alert:
            low_stock_count += 1
            low_stock_list.append(prod)
        else:
            in_stock_count += 1

        cid = str(prod.category_id) if prod.category_id else 'uncategorized'
        bucket = cat_buckets[cid]
        bucket['category_id'] = cid
        bucket['category_name'] = prod.category.name if prod.category else 'Uncategorized'
        bucket['product_count'] += 1
        bucket['stock_quantity'] += avail
        bucket['stock_purchase_value'] += p_val
        bucket['stock_retail_value'] += r_val

    low_stock_list.sort(key=lambda p: (float(p.available_stock), p.name))

    inv_qs = Invoice.objects.exclude(status='cancelled')
    if start_dt:
        inv_qs = inv_qs.filter(invoice_date__gte=start_dt)
    if end_dt:
        inv_qs = inv_qs.filter(invoice_date__lte=end_dt)

    invoices = list(inv_qs.order_by('-invoice_date', '-created_at'))
    total_invoices = len(invoices)
    total_sales = sum((inv.grand_total for inv in invoices), Decimal('0'))
    total_discount = sum((inv.invoice_discount for inv in invoices), Decimal('0'))
    avg_invoice = (total_sales / total_invoices) if total_invoices > 0 else Decimal('0')

    preset_norm = (preset or 'month').strip().lower()
    series_map = defaultdict(lambda: {'sales': Decimal('0'), 'invoices': 0})

    for inv in invoices:
        local_dt = _to_local_dt(inv.invoice_date)
        if preset_norm == 'today':
            key = local_dt.strftime('%H:00')
            sort_key = local_dt.strftime('%H')
        elif preset_norm == 'year':
            key = local_dt.strftime('%b %Y')
            sort_key = local_dt.strftime('%Y-%m')
        else:
            key = local_dt.strftime('%d %b')
            sort_key = local_dt.strftime('%Y-%m-%d')
        series_map[(sort_key, key)]['sales'] += inv.grand_total
        series_map[(sort_key, key)]['invoices'] += 1

    sales_series = [
        {
            'label': label,
            'sales': quantize_money(vals['sales']),
            'invoices': vals['invoices'],
        }
        for (_sk, label), vals in sorted(series_map.items(), key=lambda x: x[0][0])
    ]

    cat_dist = []
    for bucket in sorted(cat_buckets.values(), key=lambda c: c['product_count'], reverse=True):
        share = (
            round((bucket['product_count'] / total_products) * 100, 1)
            if total_products > 0
            else 0.0
        )
        cat_dist.append({
            'category_id': bucket['category_id'],
            'category_name': bucket['category_name'],
            'product_count': bucket['product_count'],
            'stock_quantity': quantize_qty(bucket['stock_quantity'], 3),
            'stock_purchase_value': quantize_money(bucket['stock_purchase_value']),
            'stock_retail_value': quantize_money(bucket['stock_retail_value']),
            'share_percent': share,
        })

    return {
        'filter': {
            'preset': preset_norm,
            'start_date': start_dt.isoformat() if start_dt else None,
            'end_date': end_dt.isoformat() if end_dt else None,
        },
        'summary': {
            'total_products': total_products,
            'total_categories': total_categories,
            'total_stock_quantity': quantize_qty(total_stock_qty, 3),
            'total_stock_purchase_value': quantize_money(total_purchase_val),
            'total_retail_value': quantize_money(total_retail_val),
            'total_mrp_value': quantize_money(total_mrp_val),
            'total_sales': quantize_money(total_sales),
            'total_invoices': total_invoices,
            'low_stock_products': low_stock_count + out_of_stock_count,
        },
        'recent_invoices': [
            {
                'id': str(inv.id),
                'invoice_number': inv.invoice_number,
                'invoice_date': inv.invoice_date.isoformat() if inv.invoice_date else None,
                'customer_name': inv.customer_name,
                'item_count': inv.item_count,
                'grand_total': float(inv.grand_total),
                'payment_status': inv.payment_status,
                'status': inv.status,
                'wholesale_rate_enabled': bool(inv.wholesale_rate_enabled),
            }
            for inv in invoices[:6]
        ],
        'recently_added_products': [serialize_product(p) for p in active_products[:6]],
        'low_stock_products': [
            {
                'id': str(p.id),
                'product_id': p.product_id,
                'product_code': p.product_code or '',
                'name': p.name,
                'category_name': p.category.name if p.category else 'Uncategorized',
                'unit_symbol': p.unit.symbol if p.unit else '',
                'available_stock': float(p.available_stock),
                'min_stock_alert': float(p.min_stock_alert),
                'stock_state': 'out_of_stock' if p.available_stock <= 0 else 'low_stock',
            }
            for p in low_stock_list[:8]
        ],
        'sales_overview': {
            'total_sales': quantize_money(total_sales),
            'total_invoices': total_invoices,
            'average_invoice_value': quantize_money(avg_invoice),
            'total_discount': quantize_money(total_discount),
            'series': sales_series,
        },
        'stock_overview': {
            'purchase_value': quantize_money(total_purchase_val),
            'retail_value': quantize_money(total_retail_val),
            'mrp_value': quantize_money(total_mrp_val),
            'in_stock_count': in_stock_count,
            'low_stock_count': low_stock_count,
            'out_of_stock_count': out_of_stock_count,
        },
        'category_distribution': cat_dist,
    }


def _fetch_filtered_products(category_id='', product_id='', include_archived=False):
    qs = Product.objects.select_related('category', 'brand', 'unit')
    if not include_archived:
        qs = qs.exclude(status='archived')
    if category_id:
        qs = qs.filter(category_id=parse_pk(category_id, 'category_id'))
    if product_id:
        qs = qs.filter(id=parse_pk(product_id, 'product_id'))
    return list(qs.order_by('category__name', 'name'))


def _fetch_filtered_invoices(start_date=None, end_date=None, invoice_number='', category_id='', product_id=''):
    qs = Invoice.objects.prefetch_related('items').exclude(status='cancelled')
    if start_date or end_date:
        start_dt, end_dt = resolve_date_range('custom', start_date, end_date)
        if start_dt:
            qs = qs.filter(invoice_date__gte=start_dt)
        if end_dt:
            qs = qs.filter(invoice_date__lte=end_dt)
    if invoice_number:
        qs = qs.filter(invoice_number__icontains=invoice_number.strip())
    if product_id:
        qs = qs.filter(items__product_id=parse_pk(product_id, 'product_id')).distinct()
    if category_id:
        qs = qs.filter(items__category_id_snapshot=str(parse_pk(category_id, 'category_id'))).distinct()

    return list(qs.order_by('-invoice_date', '-created_at'))


def generate_report(
    report_type='product_list',
    start_date=None,
    end_date=None,
    category_id='',
    product_id='',
    invoice_number='',
):
    """Build structured report dataset from PostgreSQL records."""
    rtype = (report_type or 'product_list').strip().lower()
    if rtype not in REPORT_DEFINITIONS:
        raise ValidationError(f'Unknown report type "{report_type}".')

    title = REPORT_DEFINITIONS[rtype]
    filters_meta = {
        'start_date': start_date or '',
        'end_date': end_date or '',
        'category_id': category_id or '',
        'product_id': product_id or '',
        'invoice_number': invoice_number or '',
    }

    columns = []
    rows = []
    summary = []

    if rtype == 'product_list':
        products = _fetch_filtered_products(category_id, product_id)
        columns = [
            {'key': 'product_id', 'label': 'Product ID', 'align': 'left', 'format': 'text'},
            {'key': 'product_code', 'label': 'SKU / Code', 'align': 'left', 'format': 'text'},
            {'key': 'name', 'label': 'Product Name', 'align': 'left', 'format': 'text'},
            {'key': 'category_name', 'label': 'Category', 'align': 'left', 'format': 'text'},
            {'key': 'brand_name', 'label': 'Brand', 'align': 'left', 'format': 'text'},
            {'key': 'unit_symbol', 'label': 'Unit', 'align': 'left', 'format': 'text'},
            {'key': 'retail_price', 'label': 'Retail Price', 'align': 'right', 'format': 'currency'},
            {'key': 'available_stock', 'label': 'Stock', 'align': 'right', 'format': 'number'},
            {'key': 'status', 'label': 'Status', 'align': 'left', 'format': 'text'},
        ]
        for p in products:
            rows.append({
                'product_id': p.product_id,
                'product_code': p.product_code or '—',
                'name': p.name,
                'category_name': p.category.name if p.category else 'Uncategorized',
                'brand_name': p.brand.name if p.brand else '—',
                'unit_symbol': p.unit.symbol if p.unit else '—',
                'retail_price': float(p.retail_price),
                'available_stock': float(p.available_stock),
                'status': p.status.title(),
            })
        summary = [
            {'label': 'Total Products', 'value': len(rows), 'format': 'integer'},
            {
                'label': 'Total Stock Qty',
                'value': quantize_qty(sum(Decimal(str(r['available_stock'])) for r in rows), 3),
                'format': 'number',
            },
        ]

    elif rtype == 'category_products':
        products = _fetch_filtered_products(category_id, product_id)
        buckets = defaultdict(lambda: {
            'category_name': 'Uncategorized',
            'product_count': 0,
            'total_stock': Decimal('0'),
            'purchase_value': Decimal('0'),
            'retail_value': Decimal('0'),
        })
        for p in products:
            key = p.category_id or 'uncategorized'
            b = buckets[key]
            b['category_name'] = p.category.name if p.category else 'Uncategorized'
            b['product_count'] += 1
            b['total_stock'] += p.available_stock
            b['purchase_value'] += p.available_stock * p.purchase_price
            b['retail_value'] += p.available_stock * p.retail_price

        columns = [
            {'key': 'category_name', 'label': 'Category', 'align': 'left', 'format': 'text'},
            {'key': 'product_count', 'label': 'Products', 'align': 'right', 'format': 'integer'},
            {'key': 'total_stock', 'label': 'Total Stock Qty', 'align': 'right', 'format': 'number'},
            {'key': 'purchase_value', 'label': 'Purchase Value', 'align': 'right', 'format': 'currency'},
            {'key': 'retail_value', 'label': 'Retail Value', 'align': 'right', 'format': 'currency'},
        ]
        for b in sorted(buckets.values(), key=lambda x: x['category_name']):
            rows.append({
                'category_name': b['category_name'],
                'product_count': b['product_count'],
                'total_stock': quantize_qty(b['total_stock'], 3),
                'purchase_value': quantize_money(b['purchase_value']),
                'retail_value': quantize_money(b['retail_value']),
            })
        summary = [
            {'label': 'Categories', 'value': len(rows), 'format': 'integer'},
            {'label': 'Total Products', 'value': sum(r['product_count'] for r in rows), 'format': 'integer'},
            {
                'label': 'Total Retail Value',
                'value': quantize_money(sum(Decimal(str(r['retail_value'])) for r in rows)),
                'format': 'currency',
            },
        ]

    elif rtype == 'product_prices':
        products = _fetch_filtered_products(category_id, product_id)
        columns = [
            {'key': 'product_code', 'label': 'SKU / Code', 'align': 'left', 'format': 'text'},
            {'key': 'name', 'label': 'Product Name', 'align': 'left', 'format': 'text'},
            {'key': 'unit_symbol', 'label': 'Unit', 'align': 'left', 'format': 'text'},
            {'key': 'purchase_price', 'label': 'Purchase Price', 'align': 'right', 'format': 'currency'},
            {'key': 'wholesale_rate', 'label': 'Wholesale Rate', 'align': 'right', 'format': 'currency'},
            {'key': 'retail_price', 'label': 'Retail Price', 'align': 'right', 'format': 'currency'},
            {'key': 'mrp', 'label': 'MRP', 'align': 'right', 'format': 'currency'},
            {'key': 'retail_margin', 'label': 'Retail Margin', 'align': 'right', 'format': 'currency'},
        ]
        for p in products:
            rows.append({
                'product_code': p.product_code or '—',
                'name': p.name,
                'unit_symbol': p.unit.symbol if p.unit else '—',
                'purchase_price': float(p.purchase_price),
                'wholesale_rate': float(p.wholesale_rate),
                'retail_price': float(p.retail_price),
                'mrp': float(p.mrp),
                'retail_margin': quantize_money(p.retail_price - p.purchase_price),
            })
        summary = [{'label': 'Products Listed', 'value': len(rows), 'format': 'integer'}]

    elif rtype == 'low_stock':
        products = _fetch_filtered_products(category_id, product_id)
        columns = [
            {'key': 'product_code', 'label': 'SKU / Code', 'align': 'left', 'format': 'text'},
            {'key': 'name', 'label': 'Product Name', 'align': 'left', 'format': 'text'},
            {'key': 'category_name', 'label': 'Category', 'align': 'left', 'format': 'text'},
            {'key': 'unit_symbol', 'label': 'Unit', 'align': 'left', 'format': 'text'},
            {'key': 'available_stock', 'label': 'Available Stock', 'align': 'right', 'format': 'number'},
            {'key': 'min_stock_alert', 'label': 'Min Alert Level', 'align': 'right', 'format': 'number'},
            {'key': 'shortfall', 'label': 'Shortfall', 'align': 'right', 'format': 'number'},
            {'key': 'stock_state', 'label': 'Alert Status', 'align': 'left', 'format': 'text'},
        ]
        for p in products:
            if p.available_stock <= p.min_stock_alert:
                rows.append({
                    'product_code': p.product_code or '—',
                    'name': p.name,
                    'category_name': p.category.name if p.category else 'Uncategorized',
                    'unit_symbol': p.unit.symbol if p.unit else '—',
                    'available_stock': float(p.available_stock),
                    'min_stock_alert': float(p.min_stock_alert),
                    'shortfall': quantize_qty(max(Decimal('0'), p.min_stock_alert - p.available_stock), 3),
                    'stock_state': 'Out of Stock' if p.available_stock <= 0 else 'Low Stock',
                })
        summary = [
            {'label': 'Alerted Products', 'value': len(rows), 'format': 'integer'},
            {
                'label': 'Out of Stock',
                'value': sum(1 for r in rows if r['stock_state'] == 'Out of Stock'),
                'format': 'integer',
            },
        ]

    elif rtype == 'current_stock':
        products = _fetch_filtered_products(category_id, product_id)
        columns = [
            {'key': 'product_id', 'label': 'Product ID', 'align': 'left', 'format': 'text'},
            {'key': 'product_code', 'label': 'SKU / Code', 'align': 'left', 'format': 'text'},
            {'key': 'name', 'label': 'Product Name', 'align': 'left', 'format': 'text'},
            {'key': 'category_name', 'label': 'Category', 'align': 'left', 'format': 'text'},
            {'key': 'unit_symbol', 'label': 'Unit', 'align': 'left', 'format': 'text'},
            {'key': 'opening_stock', 'label': 'Opening Stock', 'align': 'right', 'format': 'number'},
            {'key': 'available_stock', 'label': 'Available Stock', 'align': 'right', 'format': 'number'},
            {'key': 'min_stock_alert', 'label': 'Min Alert', 'align': 'right', 'format': 'number'},
        ]
        for p in products:
            rows.append({
                'product_id': p.product_id,
                'product_code': p.product_code or '—',
                'name': p.name,
                'category_name': p.category.name if p.category else 'Uncategorized',
                'unit_symbol': p.unit.symbol if p.unit else '—',
                'opening_stock': float(p.opening_stock),
                'available_stock': float(p.available_stock),
                'min_stock_alert': float(p.min_stock_alert),
            })
        summary = [
            {'label': 'Total Products', 'value': len(rows), 'format': 'integer'},
            {
                'label': 'Total Available Qty',
                'value': quantize_qty(sum(Decimal(str(r['available_stock'])) for r in rows), 3),
                'format': 'number',
            },
        ]

    elif rtype in ('stock_valuation', 'purchase_valuation'):
        products = _fetch_filtered_products(category_id, product_id)
        columns = [
            {'key': 'product_code', 'label': 'SKU / Code', 'align': 'left', 'format': 'text'},
            {'key': 'name', 'label': 'Product Name', 'align': 'left', 'format': 'text'},
            {'key': 'category_name', 'label': 'Category', 'align': 'left', 'format': 'text'},
            {'key': 'unit_symbol', 'label': 'Unit', 'align': 'left', 'format': 'text'},
            {'key': 'available_stock', 'label': 'Stock', 'align': 'right', 'format': 'number'},
            {'key': 'purchase_price', 'label': 'Purchase Price', 'align': 'right', 'format': 'currency'},
            {'key': 'purchase_value', 'label': 'Purchase Valuation', 'align': 'right', 'format': 'currency'},
            {'key': 'retail_price', 'label': 'Retail Price', 'align': 'right', 'format': 'currency'},
            {'key': 'retail_value', 'label': 'Retail Valuation', 'align': 'right', 'format': 'currency'},
            {'key': 'mrp_value', 'label': 'MRP Valuation', 'align': 'right', 'format': 'currency'},
        ]
        tot_p = Decimal('0')
        tot_r = Decimal('0')
        tot_m = Decimal('0')
        for p in products:
            pv = p.available_stock * p.purchase_price
            rv = p.available_stock * p.retail_price
            mv = p.available_stock * p.mrp
            tot_p += pv
            tot_r += rv
            tot_m += mv
            rows.append({
                'product_code': p.product_code or '—',
                'name': p.name,
                'category_name': p.category.name if p.category else 'Uncategorized',
                'unit_symbol': p.unit.symbol if p.unit else '—',
                'available_stock': float(p.available_stock),
                'purchase_price': float(p.purchase_price),
                'purchase_value': quantize_money(pv),
                'retail_price': float(p.retail_price),
                'retail_value': quantize_money(rv),
                'mrp_value': quantize_money(mv),
            })
        summary = [
            {'label': 'Total Purchase Valuation', 'value': quantize_money(tot_p), 'format': 'currency'},
            {'label': 'Total Retail Valuation', 'value': quantize_money(tot_r), 'format': 'currency'},
            {'label': 'Total MRP Valuation', 'value': quantize_money(tot_m), 'format': 'currency'},
            {
                'label': 'Potential Gross Margin',
                'value': quantize_money(tot_r - tot_p),
                'format': 'currency',
            },
        ]

    elif rtype == 'stock_movement':
        qs = StockMovement.objects.all()
        if product_id:
            qs = qs.filter(product_id=parse_pk(product_id, 'product_id'))
        if start_date or end_date:
            s_dt, e_dt = resolve_date_range('custom', start_date, end_date)
            if s_dt:
                qs = qs.filter(created_at__gte=s_dt)
            if e_dt:
                qs = qs.filter(created_at__lte=e_dt)
        if invoice_number:
            qs = qs.filter(reference_number__icontains=invoice_number.strip())

        movements = list(qs.order_by('-created_at', '-id')[:500])
        columns = [
            {'key': 'created_at', 'label': 'Date & Time', 'align': 'left', 'format': 'datetime'},
            {'key': 'product_code', 'label': 'SKU / Code', 'align': 'left', 'format': 'text'},
            {'key': 'product_name', 'label': 'Product', 'align': 'left', 'format': 'text'},
            {'key': 'movement_type', 'label': 'Movement Type', 'align': 'left', 'format': 'text'},
            {'key': 'quantity_change', 'label': 'Change', 'align': 'right', 'format': 'number'},
            {'key': 'previous_stock', 'label': 'Prev Stock', 'align': 'right', 'format': 'number'},
            {'key': 'new_stock', 'label': 'New Stock', 'align': 'right', 'format': 'number'},
            {'key': 'reference_number', 'label': 'Reference', 'align': 'left', 'format': 'text'},
            {'key': 'note', 'label': 'Note', 'align': 'left', 'format': 'text'},
        ]
        for m in movements:
            rows.append({
                'created_at': m.created_at.isoformat() if m.created_at else '',
                'product_code': m.product_code or '—',
                'product_name': m.product_name,
                'movement_type': m.movement_type.replace('_', ' ').title(),
                'quantity_change': float(m.quantity_change),
                'previous_stock': float(m.previous_stock),
                'new_stock': float(m.new_stock),
                'reference_number': m.reference_number or '—',
                'note': m.note or '—',
            })
        summary = [{'label': 'Movements Recorded', 'value': len(rows), 'format': 'integer'}]

    elif rtype in ('daily_sales', 'weekly_sales', 'monthly_sales', 'yearly_sales'):
        invoices = _fetch_filtered_invoices(start_date, end_date, invoice_number, category_id, product_id)
        buckets = defaultdict(lambda: {
            'period': '',
            'invoice_count': 0,
            'item_qty': Decimal('0'),
            'subtotal': Decimal('0'),
            'discount': Decimal('0'),
            'grand_total': Decimal('0'),
        })
        for inv in invoices:
            dt = _to_local_dt(inv.invoice_date)
            if rtype == 'daily_sales':
                sort_k = dt.strftime('%Y-%m-%d')
                label = dt.strftime('%d %b %Y')
            elif rtype == 'weekly_sales':
                iso_year, iso_week, _ = dt.isocalendar()
                sort_k = f'{iso_year}-W{iso_week:02d}'
                label = f'Week {iso_week:02d}, {iso_year}'
            elif rtype == 'monthly_sales':
                sort_k = dt.strftime('%Y-%m')
                label = dt.strftime('%B %Y')
            else:
                sort_k = dt.strftime('%Y')
                label = dt.strftime('%Y')

            b = buckets[sort_k]
            b['period'] = label
            b['invoice_count'] += 1
            b['item_qty'] += inv.total_quantity
            b['subtotal'] += inv.subtotal
            b['discount'] += inv.invoice_discount
            b['grand_total'] += inv.grand_total

        columns = [
            {'key': 'period', 'label': 'Period', 'align': 'left', 'format': 'text'},
            {'key': 'invoice_count', 'label': 'Invoices', 'align': 'right', 'format': 'integer'},
            {'key': 'item_qty', 'label': 'Units Sold', 'align': 'right', 'format': 'number'},
            {'key': 'subtotal', 'label': 'Subtotal', 'align': 'right', 'format': 'currency'},
            {'key': 'discount', 'label': 'Discount', 'align': 'right', 'format': 'currency'},
            {'key': 'grand_total', 'label': 'Total Sales', 'align': 'right', 'format': 'currency'},
        ]
        for _sk, b in sorted(buckets.items(), key=lambda x: x[0], reverse=True):
            rows.append({
                'period': b['period'],
                'invoice_count': b['invoice_count'],
                'item_qty': quantize_qty(b['item_qty'], 3),
                'subtotal': quantize_money(b['subtotal']),
                'discount': quantize_money(b['discount']),
                'grand_total': quantize_money(b['grand_total']),
            })
        summary = [
            {'label': 'Total Invoices', 'value': sum(r['invoice_count'] for r in rows), 'format': 'integer'},
            {
                'label': 'Total Sales',
                'value': quantize_money(sum(Decimal(str(r['grand_total'])) for r in rows)),
                'format': 'currency',
            },
            {
                'label': 'Total Discounts',
                'value': quantize_money(sum(Decimal(str(r['discount'])) for r in rows)),
                'format': 'currency',
            },
        ]

    elif rtype == 'invoice_sales':
        invoices = _fetch_filtered_invoices(start_date, end_date, invoice_number, category_id, product_id)
        columns = [
            {'key': 'invoice_number', 'label': 'Invoice No.', 'align': 'left', 'format': 'text'},
            {'key': 'invoice_date', 'label': 'Date', 'align': 'left', 'format': 'datetime'},
            {'key': 'customer_name', 'label': 'Customer', 'align': 'left', 'format': 'text'},
            {'key': 'item_count', 'label': 'Items', 'align': 'right', 'format': 'integer'},
            {'key': 'rate_type', 'label': 'Wholesale Rate', 'align': 'left', 'format': 'text'},
            {'key': 'subtotal', 'label': 'Subtotal', 'align': 'right', 'format': 'currency'},
            {'key': 'invoice_discount', 'label': 'Discount', 'align': 'right', 'format': 'currency'},
            {'key': 'grand_total', 'label': 'Grand Total', 'align': 'right', 'format': 'currency'},
            {'key': 'payment_status', 'label': 'Payment', 'align': 'left', 'format': 'text'},
        ]
        for inv in invoices:
            rows.append({
                'invoice_number': inv.invoice_number,
                'invoice_date': inv.invoice_date.isoformat() if inv.invoice_date else '',
                'customer_name': inv.customer_name,
                'item_count': inv.item_count,
                'rate_type': 'ON' if inv.wholesale_rate_enabled else 'OFF',
                'subtotal': float(inv.subtotal),
                'invoice_discount': float(inv.invoice_discount),
                'grand_total': float(inv.grand_total),
                'payment_status': inv.payment_status.title(),
            })
        summary = [
            {'label': 'Invoices', 'value': len(rows), 'format': 'integer'},
            {
                'label': 'Net Sales',
                'value': quantize_money(sum(Decimal(str(r['grand_total'])) for r in rows)),
                'format': 'currency',
            },
        ]

    elif rtype == 'category_sales':
        invoices = _fetch_filtered_invoices(start_date, end_date, invoice_number, category_id, product_id)
        cat_sales = defaultdict(lambda: {
            'category_name': 'Uncategorized',
            'line_items': 0,
            'qty_sold': Decimal('0'),
            'gross_sales': Decimal('0'),
        })
        for inv in invoices:
            for item in inv.items.all():
                if category_id and item.category_id_snapshot != str(category_id):
                    continue
                if product_id and str(item.product_id) != str(product_id):
                    continue
                cid = item.category_id_snapshot or 'uncat'
                b = cat_sales[cid]
                b['category_name'] = item.category_name or 'Uncategorized'
                b['line_items'] += 1
                b['qty_sold'] += item.quantity
                b['gross_sales'] += item.line_total

        columns = [
            {'key': 'category_name', 'label': 'Category', 'align': 'left', 'format': 'text'},
            {'key': 'line_items', 'label': 'Lines Sold', 'align': 'right', 'format': 'integer'},
            {'key': 'qty_sold', 'label': 'Total Quantity', 'align': 'right', 'format': 'number'},
            {'key': 'gross_sales', 'label': 'Sales Revenue', 'align': 'right', 'format': 'currency'},
        ]
        for b in sorted(cat_sales.values(), key=lambda x: x['gross_sales'], reverse=True):
            rows.append({
                'category_name': b['category_name'],
                'line_items': b['line_items'],
                'qty_sold': quantize_qty(b['qty_sold'], 3),
                'gross_sales': quantize_money(b['gross_sales']),
            })
        summary = [
            {'label': 'Categories', 'value': len(rows), 'format': 'integer'},
            {
                'label': 'Total Revenue',
                'value': quantize_money(sum(Decimal(str(r['gross_sales'])) for r in rows)),
                'format': 'currency',
            },
        ]

    return {
        'report_type': rtype,
        'title': title,
        'generated_at': utcnow().isoformat(),
        'filters': filters_meta,
        'columns': columns,
        'rows': rows,
        'summary': summary,
    }
