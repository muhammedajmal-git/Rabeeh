import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Pencil, SlidersHorizontal, Trash2 } from 'lucide-react';
import { ConfirmDialog } from '../../components/ConfirmDialog';
import { Modal } from '../../components/Modal';
import { ErrorBanner, LoadingState } from '../../components/StateFeedback';
import { StatusBadge } from '../../components/StatusBadge';
import { useSettings } from '../../hooks/useSettings';
import { useToast } from '../../hooks/useToast';
import { productService } from '../../services/productService';
import {
  extractErrorMessage,
  formatCurrency,
  formatDate,
  formatQuantity,
} from '../../utils/formatters';

export function ProductDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { settings } = useSettings();
  const { showToast } = useToast();

  const [product, setProduct] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const [adjustOpen, setAdjustOpen] = useState(false);
  const [adjType, setAdjType] = useState('add');
  const [adjQty, setAdjQty] = useState('');
  const [adjNote, setAdjNote] = useState('');
  const [adjusting, setAdjusting] = useState(false);

  const loadProduct = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await productService.get(id);
      setProduct(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadProduct();
  }, [loadProduct]);

  const handleDelete = async () => {
    setDeleting(true);
    try {
      const res = await productService.remove(id);
      showToast(res.message || 'Done.', res.archived ? 'info' : 'success');
      setDeleteOpen(false);
      if (res.deleted) {
        navigate('/products');
      } else {
        loadProduct();
      }
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setDeleting(false);
    }
  };

  const handleAdjustStock = async (e) => {
    e.preventDefault();
    if (!adjQty || Number(adjQty) <= 0) {
      showToast('Enter a valid quantity greater than zero.', 'error');
      return;
    }
    setAdjusting(true);
    try {
      await productService.adjustStock({
        product_id: id,
        adjustment_type: adjType,
        quantity: Number(adjQty),
        note: adjNote,
      });
      showToast('Stock level adjusted.');
      setAdjustOpen(false);
      setAdjQty('');
      setAdjNote('');
      loadProduct();
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setAdjusting(false);
    }
  };

  if (loading) return <LoadingState message="Loading product details..." />;
  if (error) return <ErrorBanner message={error} onRetry={loadProduct} />;
  if (!product) return null;

  return (
    <div>
      <div className="page-header">
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <h2>{product.name}</h2>
            <StatusBadge
              status={product.status}
              label={product.status.charAt(0).toUpperCase() + product.status.slice(1)}
            />
          </div>
          <p className="page-subtitle">
            {product.product_id}
            {product.product_code && (
              <>
                {' '}• SKU: <span className="mono">{product.product_code}</span>
              </>
            )}
          </p>
        </div>

        <div className="header-actions">
          <Link to="/products" className="btn btn-secondary">
            <ArrowLeft size={15} /> Back to List
          </Link>
          <button type="button" className="btn btn-secondary" onClick={() => setAdjustOpen(true)}>
            <SlidersHorizontal size={15} /> Adjust Stock
          </button>
          <Link to={`/products/${id}/edit`} className="btn btn-primary">
            <Pencil size={15} /> Edit Product
          </Link>
          <button
            type="button"
            className="btn btn-danger-outline"
            onClick={() => setDeleteOpen(true)}
          >
            <Trash2 size={15} /> {product.invoice_reference_count > 0 ? 'Archive' : 'Delete'}
          </button>
        </div>
      </div>

      {/* Four Independent Price Cards */}
      <div className="stats-grid">
        <div className="card" style={{ padding: 18 }}>
          <div style={{ fontSize: 12, color: 'var(--text-muted)', fontWeight: 500 }}>Wholesale Rate</div>
          <div className="tabular-nums" style={{ fontSize: 22, fontWeight: 700, marginTop: 6, color: 'var(--accent-primary)' }}>
            {formatCurrency(product.wholesale_rate, settings)}
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--text-muted)', marginTop: 4 }}>
            Used when Wholesale Rate is ON
          </div>
        </div>

        <div className="card" style={{ padding: 18 }}>
          <div style={{ fontSize: 12, color: 'var(--text-muted)', fontWeight: 500 }}>Retail Price</div>
          <div className="tabular-nums" style={{ fontSize: 22, fontWeight: 700, marginTop: 6 }}>
            {formatCurrency(product.retail_price, settings)}
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--text-muted)', marginTop: 4 }}>
            Used when Wholesale Rate is OFF
          </div>
        </div>

        <div className="card" style={{ padding: 18 }}>
          <div style={{ fontSize: 12, color: 'var(--text-muted)', fontWeight: 500 }}>MRP</div>
          <div className="tabular-nums" style={{ fontSize: 22, fontWeight: 700, marginTop: 6 }}>
            {formatCurrency(product.mrp, settings)}
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--text-muted)', marginTop: 4 }}>
            Maximum Retail Price
          </div>
        </div>

        <div className="card" style={{ padding: 18 }}>
          <div style={{ fontSize: 12, color: 'var(--text-muted)', fontWeight: 500 }}>Purchase Price</div>
          <div className="tabular-nums" style={{ fontSize: 22, fontWeight: 700, marginTop: 6 }}>
            {formatCurrency(product.purchase_price, settings)}
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--text-muted)', marginTop: 4 }}>
            Inventory cost valuation rate
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Catalog &amp; Inventory Information</h3>
            <StatusBadge
              status={product.stock_state}
              label={
                product.stock_state === 'out_of_stock'
                  ? 'Out of Stock'
                  : product.stock_state === 'low_stock'
                  ? 'Low Stock'
                  : 'In Stock'
              }
            />
          </div>
          <div className="card-body">
            <div className="detail-kv-grid">
              <div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Category</div>
                <div style={{ fontWeight: 600 }}>{product.category_name || '—'}</div>
              </div>
              <div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Brand</div>
                <div style={{ fontWeight: 600 }}>{product.brand_name || '—'}</div>
              </div>
              <div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Unit</div>
                <div style={{ fontWeight: 600 }}>
                  {product.unit_name ? `${product.unit_name} (${product.unit_symbol})` : '—'}
                </div>
              </div>
              <div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Current Available Stock</div>
                <div className="tabular-nums" style={{ fontWeight: 700, fontSize: 15 }}>
                  {formatQuantity(product.available_stock, product.unit_symbol, product.allow_decimal)}
                </div>
              </div>
              <div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Opening Stock</div>
                <div className="tabular-nums">
                  {formatQuantity(product.opening_stock, product.unit_symbol, product.allow_decimal)}
                </div>
              </div>
              <div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Minimum Alert Level</div>
                <div className="tabular-nums">
                  {formatQuantity(product.min_stock_alert, product.unit_symbol, product.allow_decimal)}
                </div>
              </div>
              <div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Created At</div>
                <div>{formatDate(product.created_at, settings, true)}</div>
              </div>
              <div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Last Updated</div>
                <div>{formatDate(product.updated_at, settings, true)}</div>
              </div>
            </div>

            {product.description && (
              <div style={{ marginTop: 18, paddingTop: 14, borderTop: '1px solid var(--border-color)' }}>
                <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 4 }}>Description</div>
                <div style={{ fontSize: 13.5, color: 'var(--text-secondary)' }}>{product.description}</div>
              </div>
            )}

            {product.invoice_reference_count > 0 && (
              <div className="alert alert-info" style={{ marginTop: 16 }}>
                <span>
                  Referenced in <strong>{product.invoice_reference_count}</strong> invoice(s). Deleting this
                  product will safely archive it instead of removing historical records.
                </span>
              </div>
            )}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Recent Stock Movements</h3>
          </div>
          {(product.recent_movements || []).length === 0 ? (
            <div className="card-body" style={{ color: 'var(--text-muted)', fontSize: 13 }}>
              No stock movements recorded yet.
            </div>
          ) : (
            <div className="table-responsive">
              <table className="data-table data-table-compact">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Type</th>
                    <th className="align-right">Change</th>
                    <th className="align-right">Balance</th>
                    <th>Ref</th>
                  </tr>
                </thead>
                <tbody>
                  {product.recent_movements.map((m) => (
                    <tr key={m.id}>
                      <td className="cell-nowrap">{formatDate(m.created_at, settings, true)}</td>
                      <td className="cell-nowrap">{m.movement_type.replace(/_/g, ' ')}</td>
                      <td
                        className="align-right tabular-nums cell-nowrap"
                        style={{
                          fontWeight: 600,
                          color: m.quantity_change >= 0 ? 'var(--success)' : 'var(--danger)',
                        }}
                      >
                        {m.quantity_change > 0 ? `+${m.quantity_change}` : m.quantity_change}{' '}
                        {m.unit_symbol}
                      </td>
                      <td className="align-right tabular-nums cell-nowrap">
                        {formatQuantity(m.new_stock, m.unit_symbol, product.allow_decimal)}
                      </td>
                      <td className="mono cell-nowrap">{m.reference_number || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      <Modal
        isOpen={adjustOpen}
        onClose={() => setAdjustOpen(false)}
        title={`Adjust Stock — ${product.name}`}
        footer={
          <>
            <button type="button" className="btn btn-secondary" onClick={() => setAdjustOpen(false)}>
              Cancel
            </button>
            <button type="submit" form="stock-adjust-form" className="btn btn-primary" disabled={adjusting}>
              {adjusting ? 'Applying...' : 'Apply Adjustment'}
            </button>
          </>
        }
      >
        <form id="stock-adjust-form" onSubmit={handleAdjustStock} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div className="form-group">
            <label className="form-label">Adjustment Type</label>
            <select className="form-select" value={adjType} onChange={(e) => setAdjType(e.target.value)}>
              <option value="add">Add Stock (+)</option>
              <option value="subtract">Remove / Damage Stock (−)</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">
              Quantity ({product.unit_symbol}) <span className="req">*</span>
            </label>
            <input
              type="number"
              step={product.allow_decimal ? '0.001' : '1'}
              min="0.001"
              className="form-control tabular-nums"
              value={adjQty}
              onChange={(e) => setAdjQty(e.target.value)}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Reason / Note</label>
            <input
              type="text"
              className="form-control"
              placeholder="e.g., New purchase stock received"
              value={adjNote}
              onChange={(e) => setAdjNote(e.target.value)}
            />
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        isOpen={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        onConfirm={handleDelete}
        loading={deleting}
        title={product.invoice_reference_count > 0 ? 'Archive Product' : 'Delete Product'}
        confirmLabel={product.invoice_reference_count > 0 ? 'Archive Product' : 'Delete Permanently'}
        message={
          product.invoice_reference_count > 0
            ? `"${product.name}" is referenced in ${product.invoice_reference_count} invoice(s). Proceeding will archive this product to preserve historical invoices.`
            : `Permanently delete "${product.name}"? This action cannot be undone.`
        }
      />
    </div>
  );
}
