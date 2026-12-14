import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import {
  Ban,
  Eye,
  Minus,
  Pencil,
  Plus,
  Printer,
  ReceiptText,
  Save,
  Search,
  ShoppingCart,
  Trash2,
} from 'lucide-react';
import { ConfirmDialog } from '../../components/ConfirmDialog';
import { InvoicePrintTemplate } from '../../components/InvoicePrintTemplate';
import { Modal } from '../../components/Modal';
import { Pagination } from '../../components/Pagination';
import { EmptyState, ErrorBanner, LoadingState } from '../../components/StateFeedback';
import { StatusBadge } from '../../components/StatusBadge';
import { useSettings } from '../../hooks/useSettings';
import { useToast } from '../../hooks/useToast';
import { billingService } from '../../services/billingService';
import { masterService } from '../../services/masterService';
import { productService } from '../../services/productService';
import {
  extractErrorMessage,
  formatCurrency,
  formatDate,
  formatQuantity,
  toInputDate,
} from '../../utils/formatters';

function roundMoney(num) {
  return Math.round((Number(num || 0) + Number.EPSILON) * 100) / 100;
}

export function BillingPage() {
  const { settings } = useSettings();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const editId = searchParams.get('edit') || '';
  const urlTab = searchParams.get('tab') === 'history' && !editId ? 'history' : 'pos';
  const [activeTab, setActiveTab] = useState(urlTab);

  useEffect(() => {
    setActiveTab(urlTab);
  }, [urlTab]);

  // Catalog & masters
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [paymentModes, setPaymentModes] = useState([]);
  const [catalogLoading, setCatalogLoading] = useState(true);
  const [prodSearch, setProdSearch] = useState('');
  const [catFilter, setCatFilter] = useState('');

  // Invoice builder state
  const [wholesaleRateOn, setWholesaleRateOn] = useState(
    Boolean(settings?.invoice?.default_wholesale_rate)
  );
  const [editingInvoice, setEditingInvoice] = useState(null);
  const [originalQtyMap, setOriginalQtyMap] = useState({});
  const [invoiceDate, setInvoiceDate] = useState(toInputDate());
  const [customerName, setCustomerName] = useState('');
  const [customerPhone, setCustomerPhone] = useState('');
  const [paymentStatus, setPaymentStatus] = useState('paid');
  const [paymentModeId, setPaymentModeId] = useState('');
  const [invoiceDiscount, setInvoiceDiscount] = useState('0');
  const [notes, setNotes] = useState('');
  const [cartItems, setCartItems] = useState([]);
  const [savingInvoice, setSavingInvoice] = useState(false);

  // Saved / Print Modal
  const [printInvoice, setPrintInvoice] = useState(null);
  const [paperSize, setPaperSize] = useState(
    settings?.invoice?.default_paper_size || 'A4'
  );

  // Invoice History tab state
  const [invoices, setInvoices] = useState([]);
  const [invMeta, setInvMeta] = useState(null);
  const [invLoading, setInvLoading] = useState(false);
  const [invSearch, setInvSearch] = useState('');
  const [invStatus, setInvStatus] = useState('');
  const [invPage, setInvPage] = useState(1);
  const [cancelTarget, setCancelTarget] = useState(null);
  const [cancelReason, setCancelReason] = useState('');
  const [cancelling, setCancelling] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    setPaperSize(settings?.invoice?.default_paper_size || 'A4');
    if (!editId) {
      setWholesaleRateOn(Boolean(settings?.invoice?.default_wholesale_rate));
    }
  }, [settings, editId]);

  const loadCatalogAndMasters = useCallback(async () => {
    setCatalogLoading(true);
    setError('');
    try {
      const [prodRes, cats, modes] = await Promise.all([
        productService.list({ status: 'active', limit: 500, sort_by: 'name', sort_dir: 'asc' }),
        masterService.listCategories({ active_only: true }),
        masterService.listPaymentModes({ active_only: true }),
      ]);
      setProducts(prodRes.items || []);
      setCategories(cats || []);
      setPaymentModes(modes || []);
      setPaymentModeId((prev) => prev || modes?.[0]?.id || '');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setCatalogLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCatalogAndMasters();
  }, [loadCatalogAndMasters]);

  // Load invoice into builder when ?edit=<id>
  useEffect(() => {
    if (!editId) {
      setEditingInvoice(null);
      setOriginalQtyMap({});
      return;
    }
    let mounted = true;
    async function loadForEdit() {
      try {
        const inv = await billingService.getInvoice(editId);
        if (!mounted) return;
        if (inv.status === 'cancelled') {
          showToast('Cancelled invoices cannot be edited.', 'error');
          setSearchParams({});
          return;
        }
        setActiveTab('pos');
        setEditingInvoice(inv);
        setWholesaleRateOn(Boolean(inv.wholesale_rate_enabled));
        setInvoiceDate(inv.invoice_date ? inv.invoice_date.slice(0, 10) : toInputDate());
        setCustomerName(inv.customer_name === 'Walk-in Customer' ? '' : inv.customer_name || '');
        setCustomerPhone(inv.customer_phone || '');
        setPaymentStatus(inv.payment_status || 'paid');
        setPaymentModeId(inv.payment_mode_id || '');
        setInvoiceDiscount(String(inv.invoice_discount || 0));
        setNotes(inv.notes || '');

        const qMap = {};
        const mapped = (inv.items || []).map((item) => {
          qMap[item.product_id] = (qMap[item.product_id] || 0) + Number(item.quantity || 0);
          return {
            product_id: item.product_id,
            product_code: item.product_code,
            product_name: item.product_name,
            unit_symbol: item.unit_symbol,
            allow_decimal: item.allow_decimal,
            decimal_places: item.decimal_places ?? 2,
            wholesale_rate: item.wholesale_rate_snapshot ?? item.unit_rate,
            retail_price: item.retail_price_snapshot ?? item.unit_rate,
            mrp: item.mrp_snapshot ?? item.unit_rate,
            quantity: String(item.quantity),
            rate_mode: item.rate_mode || (inv.wholesale_rate_enabled ? 'wholesale' : 'retail'),
            unit_rate: String(item.unit_rate),
            discount: String(item.discount || 0),
          };
        });
        setOriginalQtyMap(qMap);
        setCartItems(mapped);
      } catch (err) {
        if (mounted) showToast(extractErrorMessage(err), 'error');
      }
    }
    loadForEdit();
    return () => {
      mounted = false;
    };
  }, [editId, setSearchParams, showToast]);

  const loadHistory = useCallback(async () => {
    setInvLoading(true);
    try {
      const res = await billingService.listInvoices({
        search: invSearch,
        status: invStatus,
        page: invPage,
        limit: 15,
      });
      setInvoices(res.items || []);
      setInvMeta(res.meta || null);
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setInvLoading(false);
    }
  }, [invSearch, invStatus, invPage, showToast]);

  useEffect(() => {
    if (activeTab === 'history') {
      const t = setTimeout(loadHistory, 180);
      return () => clearTimeout(t);
    }
  }, [activeTab, loadHistory]);

  const productById = useMemo(() => {
    const map = {};
    for (const p of products) map[p.id] = p;
    return map;
  }, [products]);

  const getMaxAllowedStock = useCallback(
    (productId, fallbackAvailable = 0) => {
      const liveProd = productById[productId];
      const liveAvail = liveProd ? Number(liveProd.available_stock || 0) : Number(fallbackAvailable || 0);
      const prevInInvoice = Number(originalQtyMap[productId] || 0);
      return Math.round((liveAvail + prevInInvoice + Number.EPSILON) * 1000) / 1000;
    },
    [productById, originalQtyMap]
  );

  const filteredProducts = useMemo(() => {
    const q = prodSearch.trim().toLowerCase();
    return products.filter((p) => {
      if (catFilter && p.category_id !== catFilter) return false;
      if (!q) return true;
      return (
        p.name.toLowerCase().includes(q) ||
        p.product_code.toLowerCase().includes(q) ||
        p.product_id.toLowerCase().includes(q)
      );
    });
  }, [products, prodSearch, catFilter]);

  const handleToggleWholesaleRate = () => {
    const nextState = !wholesaleRateOn;
    setWholesaleRateOn(nextState);
    setCartItems((prev) =>
      prev.map((item) => {
        if (item.rate_mode === 'custom') return item;
        const nextMode = nextState ? 'wholesale' : 'retail';
        const nextRate = nextState ? item.wholesale_rate : item.retail_price;
        return {
          ...item,
          rate_mode: nextMode,
          unit_rate: String(nextRate),
        };
      })
    );
  };

  const handleAddProduct = (prod) => {
    const maxAvail = getMaxAllowedStock(prod.id, prod.available_stock);
    if (maxAvail <= 0) {
      showToast(`"${prod.name}" is out of stock.`, 'error');
      return;
    }

    setCartItems((prev) => {
      const idx = prev.findIndex((i) => i.product_id === prod.id);
      if (idx >= 0) {
        const existing = prev[idx];
        const nextQty = Number(existing.quantity || 0) + 1;
        if (nextQty > maxAvail) {
          showToast(
            `Cannot exceed available stock (${formatQuantity(maxAvail, prod.unit_symbol, prod.allow_decimal)}).`,
            'error'
          );
          return prev;
        }
        const next = [...prev];
        next[idx] = { ...existing, quantity: String(nextQty) };
        return next;
      }

      const initQty = maxAvail >= 1 ? 1 : maxAvail;
      const defaultRate = wholesaleRateOn ? prod.wholesale_rate : prod.retail_price;
      return [
        ...prev,
        {
          product_id: prod.id,
          product_code: prod.product_code,
          product_name: prod.name,
          unit_symbol: prod.unit_symbol,
          allow_decimal: prod.allow_decimal,
          decimal_places: prod.decimal_places ?? 2,
          wholesale_rate: prod.wholesale_rate,
          retail_price: prod.retail_price,
          mrp: prod.mrp,
          quantity: String(initQty),
          rate_mode: wholesaleRateOn ? 'wholesale' : 'retail',
          unit_rate: String(defaultRate),
          discount: '0',
        },
      ];
    });
  };

  const updateCartItem = (productId, patch) => {
    setCartItems((prev) =>
      prev.map((item) => {
        if (item.product_id !== productId) return item;
        return { ...item, ...patch };
      })
    );
  };

  const stepQuantity = (item, delta) => {
    const current = Number(item.quantity || 0);
    const next = Math.round((current + delta + Number.EPSILON) * 1000) / 1000;
    const maxAvail = getMaxAllowedStock(item.product_id);
    if (next <= 0) return;
    if (next > maxAvail) {
      showToast(
        `Maximum available stock is ${formatQuantity(maxAvail, item.unit_symbol, item.allow_decimal)}.`,
        'error'
      );
      return;
    }
    updateCartItem(item.product_id, { quantity: String(next) });
  };

  const removeCartItem = (productId) => {
    setCartItems((prev) => prev.filter((i) => i.product_id !== productId));
  };

  const resetBuilder = () => {
    setEditingInvoice(null);
    setOriginalQtyMap({});
    setSearchParams({});
    setCartItems([]);
    setCustomerName('');
    setCustomerPhone('');
    setInvoiceDiscount('0');
    setNotes('');
    setInvoiceDate(toInputDate());
    setPaymentStatus('paid');
    setWholesaleRateOn(Boolean(settings?.invoice?.default_wholesale_rate));
  };

  const subtotal = useMemo(() => {
    return roundMoney(
      cartItems.reduce((sum, item) => {
        const qty = Number(item.quantity || 0);
        const rate = Number(item.unit_rate || 0);
        const disc = Number(item.discount || 0);
        return sum + Math.max(0, qty * rate - disc);
      }, 0)
    );
  }, [cartItems]);

  const grandTotal = useMemo(() => {
    const disc = Number(invoiceDiscount || 0);
    return roundMoney(Math.max(0, subtotal - disc));
  }, [subtotal, invoiceDiscount]);

  const handleSaveInvoice = async () => {
    if (cartItems.length === 0) {
      showToast('Add at least one product to the invoice.', 'error');
      return;
    }

    for (const item of cartItems) {
      const qty = Number(item.quantity);
      const rate = Number(item.unit_rate);
      const disc = Number(item.discount || 0);
      const maxAvail = getMaxAllowedStock(item.product_id);

      if (!qty || qty <= 0) {
        showToast(`Enter a valid quantity for ${item.product_name}.`, 'error');
        return;
      }
      if (!item.allow_decimal && !Number.isInteger(qty)) {
        showToast(`${item.product_name} (${item.unit_symbol}) requires a whole number quantity.`, 'error');
        return;
      }
      if (qty > maxAvail) {
        showToast(
          `Insufficient stock for ${item.product_name}. Available: ${maxAvail} ${item.unit_symbol}.`,
          'error'
        );
        return;
      }
      if (Number.isNaN(rate) || rate < 0) {
        showToast(`Enter a valid rate for ${item.product_name}.`, 'error');
        return;
      }
      if (disc < 0 || disc > qty * rate) {
        showToast(`Line discount for ${item.product_name} cannot exceed line amount.`, 'error');
        return;
      }
    }

    const invDisc = Number(invoiceDiscount || 0);
    if (invDisc < 0 || invDisc > subtotal) {
      showToast('Invoice discount cannot exceed subtotal.', 'error');
      return;
    }

    setSavingInvoice(true);
    try {
      const payload = {
        invoice_date: invoiceDate,
        customer_name: customerName.trim(),
        customer_phone: customerPhone.trim(),
        wholesale_rate_enabled: wholesaleRateOn,
        payment_status: paymentStatus,
        payment_mode_id: paymentModeId,
        invoice_discount: invDisc,
        notes: notes.trim(),
        items: cartItems.map((i) => ({
          product_id: i.product_id,
          quantity: Number(i.quantity),
          rate_mode: i.rate_mode,
          unit_rate: Number(i.unit_rate),
          discount: Number(i.discount || 0),
        })),
      };

      const saved = editingInvoice
        ? await billingService.updateInvoice(editingInvoice.id, payload)
        : await billingService.createInvoice(payload);

      showToast(
        editingInvoice
          ? `Invoice ${saved.invoice_number} updated.`
          : `Invoice ${saved.invoice_number} created.`
      );
      setPrintInvoice(saved);
      resetBuilder();
      await loadCatalogAndMasters();
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setSavingInvoice(false);
    }
  };

  const handlePrintNow = async (invoice, size) => {
    setPaperSize(size);
    setPrintInvoice(invoice);
    try {
      await billingService.markReprinted(invoice.id);
    } catch {
      // Non-fatal
    }
    setTimeout(() => window.print(), 120);
  };

  const handleConfirmCancelInvoice = async () => {
    if (!cancelTarget) return;
    setCancelling(true);
    try {
      await billingService.cancelInvoice(cancelTarget.id, cancelReason);
      showToast(`Invoice ${cancelTarget.invoice_number} cancelled and stock restored.`);
      setCancelTarget(null);
      setCancelReason('');
      loadHistory();
      loadCatalogAndMasters();
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setCancelling(false);
    }
  };

  const renderWholesaleToggle = () => (
    <button
      type="button"
      role="switch"
      aria-checked={wholesaleRateOn}
      onClick={handleToggleWholesaleRate}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 10,
        padding: '6px 12px',
        borderRadius: 8,
        border: `1px solid ${wholesaleRateOn ? 'var(--accent-border)' : 'var(--border-color)'}`,
        background: wholesaleRateOn ? 'var(--accent-soft)' : 'var(--bg-subtle)',
        cursor: 'pointer',
        textAlign: 'left',
      }}
    >
      <div className={`switch-track ${wholesaleRateOn ? 'on' : ''}`}>
        <div className="switch-thumb" />
      </div>
      <div style={{ lineHeight: 1.2 }}>
        <div
          style={{
            fontSize: 12.5,
            fontWeight: 700,
            color: wholesaleRateOn ? 'var(--accent-primary)' : 'var(--text-primary)',
          }}
        >
          Wholesale Rate: {wholesaleRateOn ? 'ON' : 'OFF'}
        </div>
        <div style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>
          {wholesaleRateOn ? 'Showing Wholesale Price' : 'Showing Retail Price'}
        </div>
      </div>
    </button>
  );

  return (
    <div>
      <div className="page-header no-print">
        <div>
          <h2>Product View &amp; Billing</h2>
          <p className="page-subtitle">
            Select products, toggle Wholesale Rate ON/OFF, generate invoices, and print A4 or 80mm receipts.
          </p>
        </div>

        <div className="header-actions">
          <div className="segmented-control">
            <button
              type="button"
              className={`btn btn-sm ${activeTab === 'pos' ? 'btn-primary' : 'btn-ghost'}`}
              onClick={() => {
                if (editId) {
                  setActiveTab('pos');
                } else {
                  setSearchParams({});
                }
              }}
            >
              <ShoppingCart size={14} /> {editingInvoice ? `Editing ${editingInvoice.invoice_number}` : 'New Invoice'}
            </button>
            <button
              type="button"
              className={`btn btn-sm ${activeTab === 'history' ? 'btn-primary' : 'btn-ghost'}`}
              onClick={() => {
                if (editId) resetBuilder();
                setSearchParams({ tab: 'history' });
              }}
            >
              <ReceiptText size={14} /> Invoice History
            </button>
          </div>
        </div>
      </div>

      <ErrorBanner message={error} onRetry={loadCatalogAndMasters} />

      {activeTab === 'pos' && (
        <div className="billing-layout no-print">
          {/* Left Pane: Product Selection */}
          <div className="card">
            <div className="card-header" style={{ flexWrap: 'wrap', gap: 10 }}>
              <div>
                <h3 className="card-title">Select Products</h3>
                <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                  Showing {filteredProducts.length} active {filteredProducts.length === 1 ? 'item' : 'items'}
                </div>
              </div>
              {renderWholesaleToggle()}
            </div>
            <div className="toolbar">
              <div className="search-box">
                <Search size={15} />
                <input
                  type="text"
                  className="form-control"
                  placeholder="Search by product name or SKU code..."
                  value={prodSearch}
                  onChange={(e) => setProdSearch(e.target.value)}
                />
              </div>
              <select
                className="form-select toolbar-select"
                value={catFilter}
                onChange={(e) => setCatFilter(e.target.value)}
              >
                <option value="">All Categories</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>

            {catalogLoading ? (
              <LoadingState message="Loading product catalog..." />
            ) : filteredProducts.length === 0 ? (
              <EmptyState
                title="No matching active products"
                description="Add active products in Product Management or adjust your search."
                action={
                  <Link to="/products/new" className="btn btn-primary btn-sm">
                    Add Product
                  </Link>
                }
              />
            ) : (
              <div className="product-picker-grid">
                {filteredProducts.map((prod) => {
                  const maxStock = getMaxAllowedStock(prod.id, prod.available_stock);
                  const out = maxStock <= 0;
                  const activeRate = wholesaleRateOn ? prod.wholesale_rate : prod.retail_price;
                  const inCart = cartItems.find((c) => c.product_id === prod.id);

                  return (
                    <div key={prod.id} className={`picker-card ${out ? 'disabled' : ''}`}>
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
                          <span className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                            {prod.product_code || prod.product_id}
                          </span>
                          {prod.unit_symbol && (
                            <span className="badge badge-neutral" style={{ fontSize: 10.5 }}>
                              {prod.unit_symbol}
                            </span>
                          )}
                        </div>
                        <div style={{ fontWeight: 600, fontSize: 13.5, marginTop: 4, lineHeight: 1.3 }}>
                          {prod.name}
                        </div>
                        <div style={{ fontSize: 11.5, color: 'var(--text-muted)', marginTop: 2 }}>
                          {prod.category_name || 'Uncategorized'}
                        </div>
                      </div>

                      <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: 8 }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', flexWrap: 'wrap', gap: 4 }}>
                          <span style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
                            {wholesaleRateOn ? 'Wholesale Price' : 'Retail Price'}
                          </span>
                          <span className="tabular-nums" style={{ fontWeight: 700, fontSize: 14, color: 'var(--accent-primary)' }}>
                            {formatCurrency(activeRate, settings)}
                          </span>
                        </div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 4, fontSize: 11.5, color: 'var(--text-muted)', marginTop: 2 }}>
                          <span>MRP: {formatCurrency(prod.mrp, settings)}</span>
                          <span
                            className="tabular-nums"
                            style={{
                              fontWeight: 600,
                              color: out
                                ? 'var(--danger)'
                                : prod.stock_state === 'low_stock'
                                ? 'var(--warning)'
                                : 'var(--success)',
                            }}
                          >
                            {out
                              ? 'Out of stock'
                              : `Avail: ${formatQuantity(maxStock, prod.unit_symbol, prod.allow_decimal)}`}
                          </span>
                        </div>

                        <button
                          type="button"
                          className={`btn btn-sm ${inCart ? 'btn-secondary' : 'btn-primary'}`}
                          style={{ width: '100%', marginTop: 8 }}
                          disabled={out}
                          onClick={() => handleAddProduct(prod)}
                        >
                          <Plus size={14} /> {inCart ? `Added (${inCart.quantity})` : 'Add to Invoice'}
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Right Pane: Invoice Builder */}
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">
                  {editingInvoice ? `Edit ${editingInvoice.invoice_number}` : 'Invoice Builder'}
                </h3>
                <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
                  {cartItems.length} item(s) selected
                </div>
              </div>
            </div>

            <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              {/* Customer & Meta Info */}
              <div className="form-grid">
                <div className="form-group">
                  <label className="form-label">Customer Name (Optional)</label>
                  <input
                    type="text"
                    className="form-control"
                    placeholder="Walk-in Customer"
                    value={customerName}
                    onChange={(e) => setCustomerName(e.target.value)}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Customer Phone (Optional)</label>
                  <input
                    type="text"
                    className="form-control"
                    placeholder="Phone number"
                    value={customerPhone}
                    onChange={(e) => setCustomerPhone(e.target.value)}
                  />
                </div>
                <div className="billing-meta-triple col-span-full">
                  <div className="form-group">
                    <label className="form-label">Invoice Date</label>
                    <input
                      type="date"
                      className="form-control"
                      value={invoiceDate}
                      onChange={(e) => setInvoiceDate(e.target.value)}
                    />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Payment Mode</label>
                    <select
                      className="form-select"
                      value={paymentModeId}
                      onChange={(e) => setPaymentModeId(e.target.value)}
                    >
                      {paymentModes.map((m) => (
                        <option key={m.id} value={m.id}>
                          {m.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="form-group">
                    <label className="form-label">Payment Status</label>
                    <select
                      className="form-select"
                      value={paymentStatus}
                      onChange={(e) => setPaymentStatus(e.target.value)}
                    >
                      <option value="paid">Paid</option>
                      <option value="pending">Pending</option>
                      <option value="partial">Partial</option>
                    </select>
                  </div>
                </div>
              </div>

              {/* Cart Items */}
              {cartItems.length === 0 ? (
                <div
                  style={{
                    padding: '28px 16px',
                    textAlign: 'center',
                    border: '1px dashed var(--border-strong)',
                    borderRadius: 8,
                    color: 'var(--text-muted)',
                    fontSize: 13,
                  }}
                >
                  Select products from the left panel to build an invoice.
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  {cartItems.map((item) => {
                    const maxAvail = getMaxAllowedStock(item.product_id);
                    const qty = Number(item.quantity || 0);
                    const rate = Number(item.unit_rate || 0);
                    const disc = Number(item.discount || 0);
                    const lineTotal = roundMoney(Math.max(0, qty * rate - disc));
                    const stepVal = item.allow_decimal ? '0.01' : '1';

                    return (
                      <div
                        key={item.product_id}
                        style={{
                          border: '1px solid var(--border-color)',
                          borderRadius: 8,
                          padding: 12,
                          background: 'var(--bg-canvas)',
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
                          <div style={{ minWidth: 0 }}>
                            <div style={{ fontWeight: 600, fontSize: 13.5, overflowWrap: 'break-word' }}>{item.product_name}</div>
                            <div style={{ fontSize: 11.5, color: 'var(--text-muted)', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 4, marginTop: 2 }}>
                              <span>{item.product_code ? `${item.product_code} • ` : ''}Max: {formatQuantity(maxAvail, item.unit_symbol, item.allow_decimal)}</span>
                              <StatusBadge
                                status={item.rate_mode === 'wholesale' ? 'wholesale' : 'neutral'}
                                label={
                                  item.rate_mode === 'wholesale'
                                    ? 'Wholesale Rate'
                                    : item.rate_mode === 'retail'
                                    ? 'Retail Price'
                                    : 'Custom Rate'
                                }
                              />
                            </div>
                          </div>
                          <button
                            type="button"
                            className="icon-btn danger"
                            onClick={() => removeCartItem(item.product_id)}
                            title="Remove item"
                            style={{ flexShrink: 0 }}
                          >
                            <Trash2 size={15} />
                          </button>
                        </div>

                        <div className="cart-item-grid">
                          <div className="form-group cart-item-qty">
                            <label className="form-label">Qty ({item.unit_symbol})</label>
                            <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                              <button
                                type="button"
                                className="btn btn-secondary btn-sm"
                                style={{ padding: '0 7px' }}
                                onClick={() => stepQuantity(item, -1)}
                              >
                                <Minus size={12} />
                              </button>
                              <input
                                type="number"
                                step={stepVal}
                                min={item.allow_decimal ? '0.001' : '1'}
                                max={maxAvail}
                                className="form-control tabular-nums"
                                style={{ height: 32, padding: '0 6px', textAlign: 'center' }}
                                value={item.quantity}
                                onChange={(e) => updateCartItem(item.product_id, { quantity: e.target.value })}
                              />
                              <button
                                type="button"
                                className="btn btn-secondary btn-sm"
                                style={{ padding: '0 7px' }}
                                onClick={() => stepQuantity(item, 1)}
                              >
                                <Plus size={12} />
                              </button>
                            </div>
                          </div>

                          <div className="form-group">
                            <label className="form-label">Rate (₹)</label>
                            <input
                              type="number"
                              step="0.01"
                              min="0"
                              className="form-control tabular-nums"
                              style={{ height: 32, padding: '0 8px' }}
                              value={item.unit_rate}
                              onChange={(e) => {
                                const val = e.target.value;
                                const num = Number(val);
                                const nextMode =
                                  num === item.wholesale_rate
                                    ? 'wholesale'
                                    : num === item.retail_price
                                    ? 'retail'
                                    : 'custom';
                                updateCartItem(item.product_id, { unit_rate: val, rate_mode: nextMode });
                              }}
                            />
                          </div>

                          <div className="form-group">
                            <label className="form-label">Discount</label>
                            <input
                              type="number"
                              step="0.01"
                              min="0"
                              className="form-control tabular-nums"
                              style={{ height: 32, padding: '0 8px' }}
                              value={item.discount}
                              onChange={(e) => updateCartItem(item.product_id, { discount: e.target.value })}
                            />
                          </div>

                          <div className="cart-item-total">
                            <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Total</div>
                            <div className="tabular-nums" style={{ fontWeight: 700, fontSize: 14 }}>
                              {formatCurrency(lineTotal, settings)}
                            </div>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}

              {/* Totals & Actions */}
              <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: 14, display: 'flex', flexDirection: 'column', gap: 10 }}>
                <div className="form-grid">
                  <div className="form-group">
                    <label className="form-label">Invoice Discount (₹)</label>
                    <input
                      type="number"
                      step="0.01"
                      min="0"
                      className="form-control tabular-nums"
                      value={invoiceDiscount}
                      onChange={(e) => setInvoiceDiscount(e.target.value)}
                    />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Notes (Optional)</label>
                    <input
                      type="text"
                      className="form-control"
                      placeholder="Delivery note or remarks"
                      value={notes}
                      onChange={(e) => setNotes(e.target.value)}
                    />
                  </div>
                </div>

                <div style={{ background: 'var(--bg-subtle)', padding: 14, borderRadius: 8 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13 }}>
                    <span style={{ color: 'var(--text-secondary)' }}>Subtotal</span>
                    <span className="tabular-nums" style={{ fontWeight: 600 }}>
                      {formatCurrency(subtotal, settings)}
                    </span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginTop: 4 }}>
                    <span style={{ color: 'var(--text-secondary)' }}>Invoice Discount</span>
                    <span className="tabular-nums">-{formatCurrency(invoiceDiscount || 0, settings)}</span>
                  </div>
                  <div
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      fontSize: 17,
                      fontWeight: 700,
                      marginTop: 8,
                      paddingTop: 8,
                      borderTop: '1px solid var(--border-strong)',
                    }}
                  >
                    <span>Grand Total</span>
                    <span className="tabular-nums" style={{ color: 'var(--accent-primary)' }}>
                      {formatCurrency(grandTotal, settings)}
                    </span>
                  </div>
                </div>

                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, justifyContent: 'flex-end' }}>
                  {(cartItems.length > 0 || editingInvoice) && (
                    <button type="button" className="btn btn-secondary" onClick={resetBuilder}>
                      {editingInvoice ? 'Cancel Edit' : 'Clear'}
                    </button>
                  )}
                  <button
                    type="button"
                    className="btn btn-primary btn-lg"
                    disabled={savingInvoice || cartItems.length === 0}
                    onClick={handleSaveInvoice}
                  >
                    <Save size={16} />
                    {savingInvoice
                      ? 'Saving Invoice...'
                      : editingInvoice
                      ? 'Update Invoice'
                      : 'Save Invoice'}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'history' && (
        <div className="card no-print">
          <div className="toolbar">
            <div className="search-box">
              <Search size={15} />
              <input
                type="text"
                className="form-control"
                placeholder="Search by invoice number, customer name, phone, or product..."
                value={invSearch}
                onChange={(e) => {
                  setInvSearch(e.target.value);
                  setInvPage(1);
                }}
              />
            </div>
            <select
              className="form-select toolbar-select"
              value={invStatus}
              onChange={(e) => {
                setInvStatus(e.target.value);
                setInvPage(1);
              }}
            >
              <option value="">All Invoices</option>
              <option value="completed">Completed</option>
              <option value="cancelled">Cancelled</option>
            </select>
          </div>

          {invLoading ? (
            <LoadingState message="Loading invoices..." />
          ) : invoices.length === 0 ? (
            <EmptyState
              icon={ReceiptText}
              title="No invoices found"
              description="Invoices created in Billing will appear here."
              action={
                <button type="button" className="btn btn-primary btn-sm" onClick={() => setActiveTab('pos')}>
                  Create Invoice
                </button>
              }
            />
          ) : (
            <div className="table-responsive">
              <table className="data-table data-table-wide">
                <thead>
                  <tr>
                    <th>Invoice No.</th>
                    <th>Date</th>
                    <th>Customer</th>
                    <th className="align-right">Items</th>
                    <th>Rate Mode</th>
                    <th className="align-right">Grand Total</th>
                    <th>Payment</th>
                    <th>Status</th>
                    <th className="align-center">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {invoices.map((inv) => (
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
                      <td className="cell-nowrap">{formatDate(inv.invoice_date, settings, true)}</td>
                      <td className="cell-text">
                        <div style={{ fontWeight: 500 }}>{inv.customer_name}</div>
                        {inv.customer_phone && (
                          <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>{inv.customer_phone}</div>
                        )}
                      </td>
                      <td className="align-right tabular-nums cell-nowrap">{inv.item_count}</td>
                      <td className="cell-nowrap">
                        <StatusBadge
                          status={inv.wholesale_rate_enabled ? 'wholesale' : 'neutral'}
                          label={inv.wholesale_rate_enabled ? 'Wholesale ON' : 'Retail OFF'}
                        />
                      </td>
                      <td className="align-right tabular-nums cell-nowrap" style={{ fontWeight: 700 }}>
                        {formatCurrency(inv.grand_total, settings)}
                      </td>
                      <td className="cell-nowrap">
                        <StatusBadge
                          status={inv.payment_status}
                          label={String(inv.payment_status || 'paid').toUpperCase()}
                        />
                      </td>
                      <td className="cell-nowrap">
                        <StatusBadge
                          status={inv.status}
                          label={inv.status === 'cancelled' ? 'Cancelled' : 'Completed'}
                        />
                      </td>
                      <td className="align-center cell-nowrap">
                        <div className="table-actions">
                          <button
                            type="button"
                            className="icon-btn"
                            title="View Invoice"
                            onClick={() => navigate(`/billing/invoices/${inv.id}`)}
                          >
                            <Eye size={15} />
                          </button>
                          {inv.status !== 'cancelled' && (
                            <button
                              type="button"
                              className="icon-btn"
                              title="Edit Invoice"
                              onClick={() => setSearchParams({ edit: inv.id })}
                            >
                              <Pencil size={15} />
                            </button>
                          )}
                          <button
                            type="button"
                            className="icon-btn"
                            title="Print / Reprint Invoice"
                            onClick={() => {
                              setPaperSize(settings?.invoice?.default_paper_size || 'A4');
                              setPrintInvoice(inv);
                            }}
                          >
                            <Printer size={15} />
                          </button>
                          {inv.status !== 'cancelled' && (
                            <button
                              type="button"
                              className="icon-btn danger"
                              title="Cancel Invoice & Restore Stock"
                              onClick={() => setCancelTarget(inv)}
                            >
                              <Ban size={15} />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <Pagination meta={invMeta} onPageChange={setInvPage} />
        </div>
      )}

      {/* Print Preview Modal */}
      <Modal
        isOpen={Boolean(printInvoice)}
        onClose={() => setPrintInvoice(null)}
        title={`Invoice Preview — ${printInvoice?.invoice_number || ''}`}
        size="lg"
        footer={
          <>
            <button type="button" className="btn btn-secondary" onClick={() => setPrintInvoice(null)}>
              Close
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => handlePrintNow(printInvoice, 'THERMAL_80MM')}
            >
              <Printer size={15} /> Print 80mm Thermal
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => handlePrintNow(printInvoice, 'A4')}
            >
              <Printer size={15} /> Print A4 Invoice
            </button>
          </>
        }
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10, marginBottom: 12 }}>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
            Select template format before printing:
          </div>
          <div style={{ display: 'flex', gap: 6 }}>
            <button
              type="button"
              className={`btn btn-sm ${paperSize === 'A4' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setPaperSize('A4')}
            >
              A4 Format
            </button>
            <button
              type="button"
              className={`btn btn-sm ${paperSize === 'THERMAL_80MM' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setPaperSize('THERMAL_80MM')}
            >
              Thermal 80mm
            </button>
          </div>
        </div>
        <div className="print-preview-shell">
          <InvoicePrintTemplate invoice={printInvoice} settings={settings} paperSize={paperSize} />
        </div>
      </Modal>

      {/* Hidden Print-Only Mount for browser window.print() */}
      {printInvoice && (
        <div className="print-only-root">
          <InvoicePrintTemplate invoice={printInvoice} settings={settings} paperSize={paperSize} />
        </div>
      )}

      {/* Cancel Invoice Confirmation */}
      <ConfirmDialog
        isOpen={Boolean(cancelTarget)}
        onClose={() => {
          setCancelTarget(null);
          setCancelReason('');
        }}
        onConfirm={handleConfirmCancelInvoice}
        loading={cancelling}
        title="Cancel Invoice"
        confirmLabel="Cancel Invoice & Restore Stock"
        message={
          cancelTarget
            ? `Cancel invoice ${cancelTarget.invoice_number} (${formatCurrency(
                cancelTarget.grand_total,
                settings
              )})? All sold quantities will be restored back to product stock.`
            : ''
        }
      />
    </div>
  );
}
