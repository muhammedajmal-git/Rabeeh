import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Eye, Package, Pencil, Plus, Search, Trash2 } from 'lucide-react';
import { ConfirmDialog } from '../../components/ConfirmDialog';
import { Pagination } from '../../components/Pagination';
import { EmptyState, ErrorBanner, LoadingState } from '../../components/StateFeedback';
import { StatusBadge } from '../../components/StatusBadge';
import { useSettings } from '../../hooks/useSettings';
import { useToast } from '../../hooks/useToast';
import { masterService } from '../../services/masterService';
import { productService } from '../../services/productService';
import { extractErrorMessage, formatCurrency, formatQuantity } from '../../utils/formatters';

export function ProductsListPage() {
  const { settings } = useSettings();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [products, setProducts] = useState([]);
  const [meta, setMeta] = useState(null);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [search, setSearch] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [stockState, setStockState] = useState(searchParams.get('stock_state') || '');
  const [sortBy, setSortBy] = useState('created_at');
  const [sortDir, setSortDir] = useState('desc');
  const [page, setPage] = useState(1);

  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    masterService.listCategories().then(setCategories).catch(() => {});
  }, []);

  const fetchProducts = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await productService.list({
        search,
        category_id: categoryId,
        status: statusFilter,
        stock_state: stockState,
        sort_by: sortBy,
        sort_dir: sortDir,
        page,
        limit: 15,
      });
      setProducts(res.items || []);
      setMeta(res.meta || null);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [search, categoryId, statusFilter, stockState, sortBy, sortDir, page]);

  useEffect(() => {
    const timer = setTimeout(fetchProducts, 200);
    return () => clearTimeout(timer);
  }, [fetchProducts]);

  const handleSortToggle = (col) => {
    if (sortBy === col) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortBy(col);
      setSortDir('asc');
    }
    setPage(1);
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      const res = await productService.remove(deleteTarget.id);
      showToast(res.message || 'Product updated.', res.archived ? 'info' : 'success');
      setDeleteTarget(null);
      fetchProducts();
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Product Management</h2>
          <p className="page-subtitle">
            Manage catalog products, four-tier pricing, measurement units, and stock thresholds.
          </p>
        </div>
        <div className="header-actions">
          <Link to="/products/new" className="btn btn-primary">
            <Plus size={16} /> Add Product
          </Link>
        </div>
      </div>

      <ErrorBanner message={error} onRetry={fetchProducts} />

      <div className="card">
        <div className="toolbar">
          <div className="search-box">
            <Search size={15} />
            <input
              type="text"
              className="form-control"
              placeholder="Search by product name, SKU, ID, or brand..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>

          <select
            className="form-select toolbar-select"
            value={categoryId}
            onChange={(e) => {
              setCategoryId(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by category"
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>

          <select
            className="form-select toolbar-select"
            value={stockState}
            onChange={(e) => {
              setStockState(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by stock state"
          >
            <option value="">All Stock</option>
            <option value="in_stock">In Stock</option>
            <option value="low_stock">Low Stock</option>
            <option value="out_of_stock">Out of Stock</option>
            <option value="low_or_out">Low &amp; Out</option>
          </select>

          <select
            className="form-select toolbar-select"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by status"
          >
            <option value="">Active &amp; Inactive</option>
            <option value="active">Active Only</option>
            <option value="inactive">Inactive Only</option>
            <option value="archived">Archived</option>
            <option value="all">All Statuses</option>
          </select>

          <select
            className="form-select toolbar-select"
            value={`${sortBy}:${sortDir}`}
            onChange={(e) => {
              const [col, dir] = e.target.value.split(':');
              setSortBy(col);
              setSortDir(dir);
              setPage(1);
            }}
            aria-label="Sort products"
          >
            <option value="created_at:desc">Newest First</option>
            <option value="name:asc">Name (A–Z)</option>
            <option value="name:desc">Name (Z–A)</option>
            <option value="available_stock:asc">Stock (Low to High)</option>
            <option value="available_stock:desc">Stock (High to Low)</option>
            <option value="wholesale_rate:asc">Wholesale Rate (Low to High)</option>
            <option value="wholesale_rate:desc">Wholesale Rate (High to Low)</option>
            <option value="retail_price:asc">Retail Price (Low to High)</option>
            <option value="retail_price:desc">Retail Price (High to Low)</option>
          </select>
        </div>

        {loading ? (
          <LoadingState message="Loading products..." />
        ) : products.length === 0 ? (
          <EmptyState
            icon={Package}
            title="No products match your filters"
            description="Add a new product or adjust your search and filter selections."
            action={
              <Link to="/products/new" className="btn btn-primary btn-sm">
                <Plus size={15} /> Add Product
              </Link>
            }
          />
        ) : (
          <div className="table-responsive">
            <table className="data-table data-table-wide">
              <thead>
                <tr>
                  <th style={{ cursor: 'pointer' }} onClick={() => handleSortToggle('product_id')}>
                    Product ID
                  </th>
                  <th style={{ cursor: 'pointer' }} onClick={() => handleSortToggle('name')}>
                    Product Name
                  </th>
                  <th>Category</th>
                  <th>Unit</th>
                  <th className="align-right" style={{ cursor: 'pointer' }} onClick={() => handleSortToggle('wholesale_rate')}>
                    Wholesale Rate
                  </th>
                  <th className="align-right">MRP</th>
                  <th className="align-right" style={{ cursor: 'pointer' }} onClick={() => handleSortToggle('retail_price')}>
                    Retail Price
                  </th>
                  <th className="align-right">Purchase Price</th>
                  <th className="align-right" style={{ cursor: 'pointer' }} onClick={() => handleSortToggle('available_stock')}>
                    Available Stock
                  </th>
                  <th>Status</th>
                  <th className="align-center">Actions</th>
                </tr>
              </thead>
              <tbody>
                {products.map((prod) => (
                  <tr key={prod.id}>
                    <td className="mono cell-nowrap" style={{ fontWeight: 600 }}>
                      {prod.product_id}
                    </td>
                    <td className="cell-text">
                      <Link
                        to={`/products/${prod.id}`}
                        style={{ fontWeight: 600, color: 'var(--accent-primary)' }}
                      >
                        {prod.name}
                      </Link>
                      {(prod.product_code || prod.brand_name) && (
                        <div style={{ fontSize: 11.5, color: 'var(--text-muted)', marginTop: 2 }}>
                          {prod.product_code ? `SKU: ${prod.product_code}` : ''}
                          {prod.product_code && prod.brand_name ? ' • ' : ''}
                          {prod.brand_name || ''}
                        </div>
                      )}
                    </td>
                    <td className="cell-nowrap">{prod.category_name || '—'}</td>
                    <td className="cell-nowrap">
                      {prod.unit_symbol ? (
                        <span className="badge badge-neutral">{prod.unit_symbol}</span>
                      ) : (
                        '—'
                      )}
                    </td>
                    <td className="align-right tabular-nums cell-nowrap">{formatCurrency(prod.wholesale_rate, settings)}</td>
                    <td className="align-right tabular-nums cell-nowrap">{formatCurrency(prod.mrp, settings)}</td>
                    <td className="align-right tabular-nums cell-nowrap" style={{ fontWeight: 600 }}>
                      {formatCurrency(prod.retail_price, settings)}
                    </td>
                    <td className="align-right tabular-nums cell-nowrap">{formatCurrency(prod.purchase_price, settings)}</td>
                    <td className="align-right tabular-nums cell-nowrap">
                      <div className="stock-cell-stack">
                        <span style={{ fontWeight: 600 }}>
                          {formatQuantity(prod.available_stock, prod.unit_symbol, prod.allow_decimal)}
                        </span>
                        {prod.stock_state !== 'in_stock' && (
                          <StatusBadge
                            status={prod.stock_state}
                            label={prod.stock_state === 'out_of_stock' ? 'Out' : 'Low'}
                          />
                        )}
                      </div>
                    </td>
                    <td className="cell-nowrap">
                      <StatusBadge
                        status={prod.status}
                        label={prod.status.charAt(0).toUpperCase() + prod.status.slice(1)}
                      />
                    </td>
                    <td className="align-center cell-nowrap">
                      <div className="table-actions">
                        <button
                          type="button"
                          className="icon-btn"
                          title="View Product"
                          onClick={() => navigate(`/products/${prod.id}`)}
                        >
                          <Eye size={15} />
                        </button>
                        <button
                          type="button"
                          className="icon-btn"
                          title="Edit Product"
                          onClick={() => navigate(`/products/${prod.id}/edit`)}
                        >
                          <Pencil size={15} />
                        </button>
                        <button
                          type="button"
                          className="icon-btn danger"
                          title="Delete Product"
                          onClick={() => setDeleteTarget(prod)}
                        >
                          <Trash2 size={15} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <Pagination meta={meta} onPageChange={setPage} />
      </div>

      <ConfirmDialog
        isOpen={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
        loading={deleting}
        title="Delete or Archive Product"
        confirmLabel="Proceed"
        message={
          deleteTarget
            ? `Are you sure you want to delete "${deleteTarget.name}" (${deleteTarget.product_code})? If this product has been used in any invoice, Rabeeh will safely archive it to preserve billing history.`
            : ''
        }
      />
    </div>
  );
}
