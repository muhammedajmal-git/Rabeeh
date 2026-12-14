import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  Boxes,
  IndianRupee,
  Layers,
  Package,
  ReceiptText,
  TrendingUp,
  Warehouse,
} from 'lucide-react';
import {
  CategoryDistributionList,
  SalesBarChart,
  StockValuationChart,
} from '../../components/Charts';
import { StatCard } from '../../components/StatCard';
import { EmptyState, ErrorBanner, LoadingState } from '../../components/StateFeedback';
import { StatusBadge } from '../../components/StatusBadge';
import { useSettings } from '../../hooks/useSettings';
import { reportService } from '../../services/reportService';
import { DASHBOARD_PRESETS } from '../../utils/constants';
import {
  extractErrorMessage,
  formatCurrency,
  formatDate,
  formatNumber,
  formatQuantity,
  toInputDate,
} from '../../utils/formatters';

export function DashboardPage() {
  const { settings } = useSettings();
  const [preset, setPreset] = useState('month');
  const [startDate, setStartDate] = useState(toInputDate());
  const [endDate, setEndDate] = useState(toInputDate());
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchDashboard = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = { preset };
      if (preset === 'custom') {
        params.start_date = startDate;
        params.end_date = endDate;
      }
      const res = await reportService.getDashboard(params);
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [preset, startDate, endDate]);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard]);

  const summary = data?.summary || {};

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Business Overview</h2>
          <p className="page-subtitle">Real-time inventory valuation, sales performance, and stock alerts.</p>
        </div>

        <div className="header-actions">
          <div className="segmented-control">
            {DASHBOARD_PRESETS.map((p) => (
              <button
                key={p.value}
                type="button"
                className={`btn btn-sm ${preset === p.value ? 'btn-primary' : 'btn-ghost'}`}
                onClick={() => setPreset(p.value)}
              >
                {p.label}
              </button>
            ))}
          </div>

          {preset === 'custom' && (
            <div className="date-range-group">
              <input
                type="date"
                className="form-control date-range-input"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
              />
              <span style={{ color: 'var(--text-muted)' }}>to</span>
              <input
                type="date"
                className="form-control date-range-input"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
              />
            </div>
          )}
        </div>
      </div>

      <ErrorBanner message={error} onRetry={fetchDashboard} />

      {loading && !data ? (
        <LoadingState message="Loading business metrics..." />
      ) : (
        <>
          {/* 8 Summary Cards */}
          <div className="stats-grid">
            <StatCard
              title="Total Products"
              value={formatNumber(summary.total_products || 0, settings, 0)}
              subtitle="Active catalog items"
              icon={Package}
              tone="accent"
            />
            <StatCard
              title="Total Categories"
              value={formatNumber(summary.total_categories || 0, settings, 0)}
              subtitle="Active product categories"
              icon={Layers}
            />
            <StatCard
              title="Total Stock Quantity"
              value={formatNumber(summary.total_stock_quantity || 0, settings, 3)}
              subtitle="Combined units in stock"
              icon={Boxes}
            />
            <StatCard
              title="Total Stock Purchase Value"
              value={formatCurrency(summary.total_stock_purchase_value || 0, settings)}
              subtitle="Current stock at purchase cost"
              icon={Warehouse}
            />
            <StatCard
              title="Total Retail Value"
              value={formatCurrency(summary.total_retail_value || 0, settings)}
              subtitle="Current stock at retail price"
              icon={IndianRupee}
              tone="success"
            />
            <StatCard
              title="Total Sales"
              value={formatCurrency(summary.total_sales || 0, settings)}
              subtitle={`Completed sales (${DASHBOARD_PRESETS.find((x) => x.value === preset)?.label})`}
              icon={TrendingUp}
              tone="accent"
            />
            <StatCard
              title="Total Invoices"
              value={formatNumber(summary.total_invoices || 0, settings, 0)}
              subtitle="Non-cancelled invoices in period"
              icon={ReceiptText}
            />
            <StatCard
              title="Low Stock Products"
              value={formatNumber(summary.low_stock_products || 0, settings, 0)}
              subtitle="At or below minimum alert level"
              icon={AlertTriangle}
              tone={(summary.low_stock_products || 0) > 0 ? 'warning' : 'success'}
            />
          </div>

          {/* Charts Row: Sales Overview & Stock Overview */}
          <div className="grid-2">
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Sales Overview</h3>
                <span className="tabular-nums" style={{ fontSize: 12.5, color: 'var(--text-muted)' }}>
                  Avg Invoice: <strong>{formatCurrency(data?.sales_overview?.average_invoice_value || 0, settings)}</strong>
                </span>
              </div>
              <div className="card-body">
                <SalesBarChart series={data?.sales_overview?.series || []} settings={settings} />
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Stock Overview</h3>
                <Link to="/reports?type=stock_valuation" style={{ fontSize: 12.5, color: 'var(--accent-primary)', fontWeight: 500 }}>
                  Valuation Report
                </Link>
              </div>
              <div className="card-body">
                <StockValuationChart stockOverview={data?.stock_overview} settings={settings} />
              </div>
            </div>
          </div>

          {/* Category Distribution & Low Stock Products */}
          <div className="grid-2">
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Category-wise Product Distribution</h3>
                <Link to="/masters" style={{ fontSize: 12.5, color: 'var(--accent-primary)', fontWeight: 500 }}>
                  Manage Categories
                </Link>
              </div>
              <div className="card-body">
                <CategoryDistributionList categories={data?.category_distribution || []} settings={settings} />
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Low Stock Products</h3>
                <Link to="/products?stock_state=low_or_out" style={{ fontSize: 12.5, color: 'var(--accent-primary)', fontWeight: 500 }}>
                  View All
                </Link>
              </div>
              {(data?.low_stock_products || []).length === 0 ? (
                <EmptyState
                  title="Stock levels look healthy"
                  description="No active products are currently at or below their alert threshold."
                />
              ) : (
                <div className="table-responsive">
                  <table className="data-table data-table-compact">
                    <thead>
                      <tr>
                        <th>Product</th>
                        <th>Category</th>
                        <th className="align-right">Available</th>
                        <th className="align-right">Min Alert</th>
                        <th>State</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.low_stock_products.map((p) => (
                        <tr key={p.id}>
                          <td className="cell-text">
                            <Link to={`/products/${p.id}`} style={{ fontWeight: 500, color: 'var(--accent-primary)' }}>
                              {p.name}
                            </Link>
                            {p.product_code && (
                              <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>{p.product_code}</div>
                            )}
                          </td>
                          <td className="cell-nowrap">{p.category_name || '—'}</td>
                          <td className="align-right tabular-nums cell-nowrap" style={{ fontWeight: 600 }}>
                            {formatQuantity(p.available_stock, p.unit_symbol)}
                          </td>
                          <td className="align-right tabular-nums cell-nowrap">
                            {formatQuantity(p.min_stock_alert, p.unit_symbol)}
                          </td>
                          <td className="cell-nowrap">
                            <StatusBadge
                              status={p.stock_state}
                              label={p.stock_state === 'out_of_stock' ? 'Out of Stock' : 'Low Stock'}
                            />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>

          {/* Recent Invoices & Recently Added Products */}
          <div className="grid-2">
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Recent Invoices</h3>
                <Link to="/billing?tab=history" style={{ fontSize: 12.5, color: 'var(--accent-primary)', fontWeight: 500 }}>
                  All Invoices
                </Link>
              </div>
              {(data?.recent_invoices || []).length === 0 ? (
                <EmptyState
                  title="No invoices in this period"
                  description="Create your first invoice from Product View / Billing."
                  action={
                    <Link to="/billing" className="btn btn-primary btn-sm">
                      Create Invoice
                    </Link>
                  }
                />
              ) : (
                <div className="table-responsive">
                  <table className="data-table data-table-compact">
                    <thead>
                      <tr>
                        <th>Invoice #</th>
                        <th>Date</th>
                        <th>Customer</th>
                        <th className="align-right">Total</th>
                        <th>Payment</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.recent_invoices.map((inv) => (
                        <tr key={inv.id}>
                          <td className="cell-nowrap">
                            <Link
                              to={`/billing/invoices/${inv.id}`}
                              className="mono"
                              style={{ fontWeight: 600, color: 'var(--accent-primary)' }}
                            >
                              {inv.invoice_number}
                            </Link>
                          </td>
                          <td className="cell-nowrap">{formatDate(inv.invoice_date, settings)}</td>
                          <td className="cell-text">{inv.customer_name}</td>
                          <td className="align-right tabular-nums cell-nowrap" style={{ fontWeight: 600 }}>
                            {formatCurrency(inv.grand_total, settings)}
                          </td>
                          <td className="cell-nowrap">
                            <StatusBadge
                              status={inv.payment_status}
                              label={String(inv.payment_status || 'paid').toUpperCase()}
                            />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Recently Added Products</h3>
                <Link to="/products" style={{ fontSize: 12.5, color: 'var(--accent-primary)', fontWeight: 500 }}>
                  Manage Products
                </Link>
              </div>
              {(data?.recently_added_products || []).length === 0 ? (
                <EmptyState
                  title="No products added yet"
                  description="Add products to start tracking stock and billing."
                  action={
                    <Link to="/products/new" className="btn btn-primary btn-sm">
                      Add Product
                    </Link>
                  }
                />
              ) : (
                <div className="table-responsive">
                  <table className="data-table data-table-compact">
                    <thead>
                      <tr>
                        <th>Product</th>
                        <th>Category</th>
                        <th className="align-right">Retail Price</th>
                        <th className="align-right">Stock</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.recently_added_products.map((prod) => (
                        <tr key={prod.id}>
                          <td className="cell-text">
                            <Link to={`/products/${prod.id}`} style={{ fontWeight: 500, color: 'var(--accent-primary)' }}>
                              {prod.name}
                            </Link>
                            <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
                              {prod.product_id}
                              {prod.product_code ? ` • ${prod.product_code}` : ''}
                            </div>
                          </td>
                          <td className="cell-nowrap">{prod.category_name || '—'}</td>
                          <td className="align-right tabular-nums cell-nowrap" style={{ fontWeight: 500 }}>
                            {formatCurrency(prod.retail_price, settings)}
                          </td>
                          <td className="align-right tabular-nums cell-nowrap">
                            {formatQuantity(prod.available_stock, prod.unit_symbol, prod.allow_decimal)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
