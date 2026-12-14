"""End-to-end tests for Stockora Django ORM + REST APIs."""
import json
from django.test import TestCase
from rest_framework.test import APIClient
from billing.models import Customer, Invoice
from inventory.models import Inventory, StockMovement
from products.models import Product


class StockoraAPITestSuite(TestCase):
    """Comprehensive verification of auth, masters, products, inventory, billing, reports, and settings."""

    def setUp(self):
        self.client = APIClient()
        res = self.client.post(
            '/api/v1/auth/login/',
            data=json.dumps({'username': 'admin', 'password': 'Stockora@123'}),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 200, res.content)
        payload = res.json()['data']
        self.access_token = payload['access']
        self.refresh_token = payload['refresh']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.access_token}')

    def _get_master_ids(self):
        cats = self.client.get('/api/v1/categories/').json()['data']
        units = self.client.get('/api/v1/masters/units/').json()['data']
        modes = self.client.get('/api/v1/masters/payment-modes/').json()['data']
        cat_map = {c['name']: c['id'] for c in cats}
        unit_map = {u['symbol']: u['id'] for u in units}
        mode_map = {m['name']: m['id'] for m in modes}
        return cat_map, unit_map, mode_map

    def test_health_public_branding_and_auth_lifecycle(self):
        anon = APIClient()
        unauth = anon.get('/api/v1/products/')
        self.assertEqual(unauth.status_code, 401)

        branding = anon.get('/api/v1/settings/public-branding/')
        self.assertEqual(branding.status_code, 200)
        self.assertEqual(branding.json()['data']['application_name'], 'Rabeeh')

        health = anon.get('/api/v1/health/')
        self.assertIn(health.status_code, (200, 503))
        self.assertEqual(health.json()['data']['engine'], 'postgresql')

        prof = self.client.patch(
            '/api/v1/auth/me/',
            data=json.dumps({'username': 'admin', 'full_name': 'Ajmal Store Admin', 'phone': '9876543210'}),
            content_type='application/json',
        )
        self.assertEqual(prof.status_code, 200)
        self.assertEqual(prof.json()['data']['full_name'], 'Ajmal Store Admin')

        blank_name_prof = self.client.patch(
            '/api/v1/auth/me/',
            data=json.dumps({'full_name': '', 'phone': '9876543211'}),
            content_type='application/json',
        )
        self.assertEqual(blank_name_prof.status_code, 200)
        self.assertEqual(blank_name_prof.json()['data']['phone'], '9876543211')

        ref = anon.post(
            '/api/v1/auth/refresh/',
            data=json.dumps({'refresh': self.refresh_token}),
            content_type='application/json',
        )
        self.assertEqual(ref.status_code, 200)
        self.assertIn('access', ref.json()['data'])

        logout_res = self.client.post(
            '/api/v1/auth/logout/',
            data=json.dumps({'refresh': self.refresh_token}),
            content_type='application/json',
        )
        self.assertEqual(logout_res.status_code, 200)
        reused = anon.post(
            '/api/v1/auth/refresh/',
            data=json.dumps({'refresh': self.refresh_token}),
            content_type='application/json',
        )
        self.assertEqual(reused.status_code, 401)

    def test_minimal_product_creation_and_optional_fields(self):
        # Creating a product with ONLY Product Name and Purchase Price succeeds
        minimal_1 = self.client.post(
            '/api/v1/products/',
            data=json.dumps({'name': 'Minimal Item Alpha', 'purchase_price': 125.50}),
            content_type='application/json',
        )
        self.assertEqual(minimal_1.status_code, 201, minimal_1.content)
        d1 = minimal_1.json()['data']
        self.assertEqual(d1['name'], 'Minimal Item Alpha')
        self.assertEqual(d1['purchase_price'], 125.50)
        self.assertEqual(d1['wholesale_rate'], 0.0)
        self.assertEqual(d1['retail_price'], 0.0)
        self.assertEqual(d1['mrp'], 0.0)
        self.assertEqual(d1['product_code'], '')
        self.assertEqual(d1['category_id'], '')
        self.assertEqual(d1['unit_id'], '')
        self.assertEqual(d1['available_stock'], 0.0)

        # Second product with blank SKU also succeeds (partial unique constraint ignores empty SKU)
        minimal_2 = self.client.post(
            '/api/v1/products/',
            data=json.dumps({'name': 'Minimal Item Beta', 'purchase_price': 80}),
            content_type='application/json',
        )
        self.assertEqual(minimal_2.status_code, 201, minimal_2.content)

        # Missing Product Name or Purchase Price fails with 400
        missing_price = self.client.post(
            '/api/v1/products/',
            data=json.dumps({'name': 'No Price Product'}),
            content_type='application/json',
        )
        self.assertEqual(missing_price.status_code, 400)

        missing_name = self.client.post(
            '/api/v1/products/',
            data=json.dumps({'purchase_price': 50}),
            content_type='application/json',
        )
        self.assertEqual(missing_name.status_code, 400)

    def test_masters_products_and_liquid_units(self):
        cat_map, unit_map, mode_map = self._get_master_ids()
        for expected_cat in ('Grocery', 'Cosmetics', 'Electronics', 'Food Products', 'Oil Products', 'General Items'):
            self.assertIn(expected_cat, cat_map)
        for expected_unit in ('PCS', 'BOX', 'PKT', 'KG', 'G', 'L', 'ML', 'BTL', 'DZ'):
            self.assertIn(expected_unit, unit_map)
        self.assertIn('Cash', mode_map)

        cat_res = self.client.post(
            '/api/v1/categories/',
            data=json.dumps({'name': 'Organic Oils', 'description': 'Cold-pressed oils'}),
            content_type='application/json',
        )
        self.assertEqual(cat_res.status_code, 201)

        brand_res = self.client.post(
            '/api/v1/masters/brands/',
            data=json.dumps({'name': 'KeraPure', 'description': 'Pure coconut oils'}),
            content_type='application/json',
        )
        self.assertEqual(brand_res.status_code, 201)

        pcs_bad = self.client.post(
            '/api/v1/products/',
            data=json.dumps({
                'name': 'USB Cable',
                'product_code': 'ELEC-001',
                'category_id': cat_map['Electronics'],
                'unit_id': unit_map['PCS'],
                'wholesale_rate': 120,
                'mrp': 199,
                'retail_price': 150,
                'purchase_price': 85,
                'opening_stock': 2.5,
            }),
            content_type='application/json',
        )
        self.assertEqual(pcs_bad.status_code, 400)

        oil_ok = self.client.post(
            '/api/v1/products/',
            data=json.dumps({
                'name': 'Coconut Oil Bulk',
                'product_code': 'OIL-L-001',
                'category_id': cat_map['Oil Products'],
                'brand_id': brand_res.json()['data']['id'],
                'unit_id': unit_map['L'],
                'wholesale_rate': 210.50,
                'mrp': 260.00,
                'retail_price': 240.00,
                'purchase_price': 175.00,
                'opening_stock': 12.5,
                'min_stock_alert': 2.5,
            }),
            content_type='application/json',
        )
        self.assertEqual(oil_ok.status_code, 201, oil_ok.content)
        oil_data = oil_ok.json()['data']
        self.assertEqual(oil_data['wholesale_rate'], 210.50)
        self.assertEqual(oil_data['mrp'], 260.00)
        self.assertEqual(oil_data['retail_price'], 240.00)
        self.assertEqual(oil_data['purchase_price'], 175.00)
        self.assertEqual(oil_data['available_stock'], 12.5)
        inv_row = Inventory.objects.get(product_id=int(oil_data['id']))
        self.assertEqual(float(inv_row.available_stock), 12.5)

        dup = self.client.post(
            '/api/v1/products/',
            data=json.dumps({
                'name': 'Duplicate Code Oil',
                'product_code': 'oil-l-001',
                'category_id': cat_map['Oil Products'],
                'unit_id': unit_map['ML'],
                'wholesale_rate': 100,
                'mrp': 120,
                'retail_price': 110,
                'purchase_price': 80,
                'opening_stock': 500,
            }),
            content_type='application/json',
        )
        self.assertEqual(dup.status_code, 409)

        del_cat = self.client.delete(f"/api/v1/categories/{cat_map['Oil Products']}/")
        self.assertEqual(del_cat.status_code, 409)

    def test_billing_wholesale_rate_transactional_stock_and_safe_archive(self):
        cat_map, unit_map, mode_map = self._get_master_ids()

        p1 = self.client.post(
            '/api/v1/products/',
            data=json.dumps({
                'name': 'Coconut Oil - 1 Litre',
                'product_code': 'OIL-1L',
                'category_id': cat_map['Oil Products'],
                'unit_id': unit_map['L'],
                'wholesale_rate': 190,
                'mrp': 240,
                'retail_price': 220,
                'purchase_price': 160,
                'opening_stock': 10.0,
                'min_stock_alert': 2.0,
            }),
            content_type='application/json',
        ).json()['data']

        p2 = self.client.post(
            '/api/v1/products/',
            data=json.dumps({
                'name': 'Hair Oil - 100 ML',
                'product_code': 'HAIR-100ML',
                'category_id': cat_map['Cosmetics'],
                'unit_id': unit_map['ML'],
                'wholesale_rate': 95,
                'mrp': 125,
                'retail_price': 110,
                'purchase_price': 70,
                'opening_stock': 500,
                'min_stock_alert': 100,
            }),
            content_type='application/json',
        ).json()['data']

        # 1. Invoice with Wholesale Rate ON
        inv_on = self.client.post(
            '/api/v1/billing/invoices/',
            data=json.dumps({
                'customer_name': 'Ravi Traders',
                'customer_phone': '9895001122',
                'wholesale_rate_enabled': True,
                'payment_mode_id': mode_map['UPI'],
                'items': [
                    {'product_id': p1['id'], 'quantity': 2.5, 'rate_mode': 'wholesale'},
                ],
            }),
            content_type='application/json',
        )
        self.assertEqual(inv_on.status_code, 201, inv_on.content)
        inv_data = inv_on.json()['data']
        self.assertTrue(inv_data['wholesale_rate_enabled'])
        self.assertEqual(inv_data['items'][0]['unit_rate'], 190.0)
        self.assertEqual(inv_data['grand_total'], 475.0)
        self.assertTrue(Customer.objects.filter(name='Ravi Traders', phone='9895001122').exists())

        p1_after = self.client.get(f"/api/v1/products/{p1['id']}/").json()['data']
        self.assertEqual(p1_after['available_stock'], 7.5)

        # 2. Updating product prices later never modifies historical invoice
        self.client.patch(
            f"/api/v1/products/{p1['id']}/",
            data=json.dumps({'wholesale_rate': 250, 'retail_price': 280}),
            content_type='application/json',
        )
        inv_fetched = self.client.get(f"/api/v1/billing/invoices/{inv_data['id']}/").json()['data']
        self.assertEqual(inv_fetched['items'][0]['unit_rate'], 190.0)
        self.assertEqual(inv_fetched['grand_total'], 475.0)

        # 3. Transactional rollback on insufficient stock
        over_sell = self.client.post(
            '/api/v1/billing/invoices/',
            data=json.dumps({
                'wholesale_rate_enabled': False,
                'items': [
                    {'product_id': p2['id'], 'quantity': 50, 'rate_mode': 'retail'},
                    {'product_id': p1['id'], 'quantity': 9.0, 'rate_mode': 'retail'},
                ],
            }),
            content_type='application/json',
        )
        self.assertEqual(over_sell.status_code, 409)
        p2_check = self.client.get(f"/api/v1/products/{p2['id']}/").json()['data']
        self.assertEqual(p2_check['available_stock'], 500.0)
        self.assertEqual(Invoice.objects.count(), 1)

        # 4. Edit invoice safely adjusts delta
        edit_res = self.client.put(
            f"/api/v1/billing/invoices/{inv_data['id']}/",
            data=json.dumps({
                'customer_name': 'Ravi Traders',
                'wholesale_rate_enabled': True,
                'items': [
                    {'product_id': p1['id'], 'quantity': 4.0, 'rate_mode': 'wholesale', 'unit_rate': 190},
                ],
            }),
            content_type='application/json',
        )
        self.assertEqual(edit_res.status_code, 200, edit_res.content)
        p1_edited = self.client.get(f"/api/v1/products/{p1['id']}/").json()['data']
        self.assertEqual(p1_edited['available_stock'], 6.0)

        # 5. Safe archive when referenced by invoice; delete when unreferenced
        arch_res = self.client.delete(f"/api/v1/products/{p1['id']}/")
        self.assertEqual(arch_res.status_code, 200)
        self.assertTrue(arch_res.json()['data']['archived'])
        self.assertFalse(arch_res.json()['data']['deleted'])
        self.assertTrue(Product.objects.filter(id=int(p1['id']), is_archived=True).exists())

        del_res = self.client.delete(f"/api/v1/products/{p2['id']}/")
        self.assertEqual(del_res.status_code, 200)
        self.assertTrue(del_res.json()['data']['deleted'])

        # 6. Cancel invoice restores stock
        cancel_res = self.client.post(
            f"/api/v1/billing/invoices/{inv_data['id']}/cancel/",
            data=json.dumps({'reason': 'Customer cancelled order'}),
            content_type='application/json',
        )
        self.assertEqual(cancel_res.status_code, 200)
        p1_restored = self.client.get(f"/api/v1/products/{p1['id']}/").json()['data']
        self.assertEqual(p1_restored['available_stock'], 10.0)
        self.assertTrue(StockMovement.objects.filter(movement_type='INVOICE_CANCEL').exists())

    def test_dashboard_reports_exports_and_settings(self):
        cat_map, unit_map, _ = self._get_master_ids()
        prod = self.client.post(
            '/api/v1/products/',
            data=json.dumps({
                'name': 'Cooking Oil - 2 Litre',
                'product_code': 'COOK-2L',
                'category_id': cat_map['Oil Products'],
                'unit_id': unit_map['L'],
                'wholesale_rate': 310,
                'mrp': 360,
                'retail_price': 340,
                'purchase_price': 260,
                'opening_stock': 4.0,
                'min_stock_alert': 5.0,
            }),
            content_type='application/json',
        ).json()['data']

        self.client.post(
            '/api/v1/billing/invoices/',
            data=json.dumps({
                'wholesale_rate_enabled': False,
                'items': [{'product_id': prod['id'], 'quantity': 1.5, 'rate_mode': 'retail'}],
            }),
            content_type='application/json',
        )

        dash = self.client.get('/api/v1/reports/dashboard/?preset=month').json()['data']
        self.assertEqual(dash['summary']['total_products'], 1)
        self.assertEqual(dash['summary']['total_invoices'], 1)
        self.assertEqual(dash['summary']['total_sales'], 510.0)
        self.assertEqual(dash['summary']['low_stock_products'], 1)

        low_filter = self.client.get('/api/v1/products/?stock_state=low_stock')
        self.assertEqual(low_filter.status_code, 200)
        self.assertEqual(len(low_filter.json()['data']), 1)

        for rtype in (
            'product_list', 'category_products', 'product_prices', 'low_stock',
            'current_stock', 'stock_valuation', 'stock_movement',
            'daily_sales', 'weekly_sales', 'monthly_sales', 'yearly_sales',
            'invoice_sales', 'category_sales', 'purchase_valuation',
        ):
            r = self.client.get(f'/api/v1/reports/generate/?type={rtype}')
            self.assertEqual(r.status_code, 200, f'Report {rtype} failed: {r.content}')

        pdf_res = self.client.get('/api/v1/reports/export/?type=stock_valuation&format=pdf')
        self.assertEqual(pdf_res.status_code, 200)
        self.assertTrue(pdf_res.content.startswith(b'%PDF'))

        xlsx_res = self.client.get('/api/v1/reports/export/?type=stock_valuation&format=xlsx')
        self.assertEqual(xlsx_res.status_code, 200)
        self.assertTrue(xlsx_res.content.startswith(b'PK'))

        set_res = self.client.put(
            '/api/v1/settings/',
            data=json.dumps({
                'business': {'business_name': 'Rabeeh Flagship Store', 'phone_number': '9998887776'},
                'invoice': {'invoice_prefix': 'INV', 'default_paper_size': 'THERMAL_80MM', 'default_wholesale_rate': True},
            }),
            content_type='application/json',
        )
        self.assertEqual(set_res.status_code, 200)
        set_json = set_res.json()['data']
        self.assertEqual(set_json['business']['business_name'], 'Rabeeh Flagship Store')
        self.assertNotIn('DB_PASSWORD', set_res.content.decode())
