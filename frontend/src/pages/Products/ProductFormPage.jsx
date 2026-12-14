import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Save } from 'lucide-react';
import { ErrorBanner, LoadingState } from '../../components/StateFeedback';
import { useSettings } from '../../hooks/useSettings';
import { useToast } from '../../hooks/useToast';
import { masterService } from '../../services/masterService';
import { productService } from '../../services/productService';
import { extractErrorMessage } from '../../utils/formatters';

export function ProductFormPage() {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const navigate = useNavigate();
  const { settings } = useSettings();
  const { showToast } = useToast();

  const [categories, setCategories] = useState([]);
  const [units, setUnits] = useState([]);
  const [brands, setBrands] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const [form, setForm] = useState({
    name: '',
    product_code: '',
    category_id: '',
    brand_id: '',
    unit_id: '',
    wholesale_rate: '',
    mrp: '',
    retail_price: '',
    purchase_price: '',
    opening_stock: '',
    available_stock: '0',
    min_stock_alert: String(settings?.stock?.default_min_stock_level ?? ''),
    description: '',
    status: 'active',
  });

  useEffect(() => {
    let mounted = true;
    async function loadFormResources() {
      setLoading(true);
      setError('');
      try {
        const [cats, unitList, brandList] = await Promise.all([
          masterService.listCategories({ active_only: true }),
          masterService.listUnits({ active_only: true }),
          masterService.listBrands({ active_only: true }),
        ]);
        if (!mounted) return;
        setCategories(cats);
        setUnits(unitList);
        setBrands(brandList);

        if (isEdit) {
          const prod = await productService.get(id);
          if (!mounted) return;
          setForm({
            name: prod.name || '',
            product_code: prod.product_code || '',
            category_id: prod.category_id || '',
            brand_id: prod.brand_id || '',
            unit_id: prod.unit_id || '',
            wholesale_rate: String(prod.wholesale_rate ?? ''),
            mrp: String(prod.mrp ?? ''),
            retail_price: String(prod.retail_price ?? ''),
            purchase_price: String(prod.purchase_price ?? ''),
            opening_stock: String(prod.opening_stock ?? 0),
            available_stock: String(prod.available_stock ?? 0),
            min_stock_alert: String(prod.min_stock_alert ?? ''),
            description: prod.description || '',
            status: prod.status || 'active',
          });
        } else {
          setForm((prev) => ({
            ...prev,
            min_stock_alert: String(settings?.stock?.default_min_stock_level ?? ''),
          }));
        }
      } catch (err) {
        if (mounted) setError(extractErrorMessage(err));
      } finally {
        if (mounted) setLoading(false);
      }
    }
    loadFormResources();
    return () => {
      mounted = false;
    };
  }, [id, isEdit, settings]);

  const selectedUnit = useMemo(
    () => units.find((u) => u.id === form.unit_id) || null,
    [units, form.unit_id]
  );

  const qtyStep = !selectedUnit
    ? '0.01'
    : selectedUnit.allow_decimal
    ? `0.${'0'.repeat(Math.max(0, (selectedUnit.decimal_places || 2) - 1))}1`
    : '1';

  const updateField = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!form.name.trim()) {
      setError('Product Name is required.');
      return;
    }

    if (form.purchase_price === '' || Number.isNaN(Number(form.purchase_price)) || Number(form.purchase_price) < 0) {
      setError('Purchase Price is required and must be 0 or greater.');
      return;
    }

    for (const [k, label] of [
      ['wholesale_rate', 'Wholesale Rate'],
      ['mrp', 'MRP'],
      ['retail_price', 'Retail Price'],
    ]) {
      if (form[k] !== '' && (Number.isNaN(Number(form[k])) || Number(form[k]) < 0)) {
        setError(`${label} must be 0 or greater.`);
        return;
      }
    }

    if (selectedUnit && !selectedUnit.allow_decimal) {
      const checkVal = isEdit
        ? Number(form.available_stock || 0)
        : Number(form.opening_stock || 0);
      if (!Number.isInteger(checkVal)) {
        setError(`Unit "${selectedUnit.name}" does not allow decimal stock quantities.`);
        return;
      }
    }

    setSaving(true);
    try {
      const payload = {
        name: form.name.trim(),
        product_code: form.product_code.trim().toUpperCase(),
        category_id: form.category_id || '',
        brand_id: form.brand_id || '',
        unit_id: form.unit_id || '',
        wholesale_rate: form.wholesale_rate === '' ? 0 : Number(form.wholesale_rate),
        mrp: form.mrp === '' ? 0 : Number(form.mrp),
        retail_price: form.retail_price === '' ? 0 : Number(form.retail_price),
        purchase_price: Number(form.purchase_price),
        opening_stock: form.opening_stock === '' ? 0 : Number(form.opening_stock),
        min_stock_alert: form.min_stock_alert === '' ? 0 : Number(form.min_stock_alert),
        description: form.description.trim(),
        status: form.status || 'active',
      };
      if (isEdit) {
        payload.available_stock = form.available_stock === '' ? 0 : Number(form.available_stock);
        const updated = await productService.update(id, payload);
        showToast('Product updated successfully.');
        navigate(`/products/${updated.id}`);
      } else {
        const created = await productService.create(payload);
        showToast('Product created successfully.');
        navigate(`/products/${created.id}`);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState message="Loading product form..." />;

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>{isEdit ? 'Edit Product' : 'Add Product'}</h2>
          <p className="page-subtitle">
            Only Product Name and Purchase Price are mandatory; all other fields are optional.
          </p>
        </div>
        <div className="header-actions">
          <Link to={isEdit ? `/products/${id}` : '/products'} className="btn btn-secondary">
            <ArrowLeft size={15} /> Back
          </Link>
        </div>
      </div>

      <ErrorBanner message={error} />

      <form onSubmit={handleSubmit} className="card">
        <div className="card-header">
          <h3 className="card-title">Product Details &amp; Pricing</h3>
        </div>
        <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 22 }}>
          <div className="form-grid">
            <div className="form-group">
              <label className="form-label" htmlFor="prod-name">
                Product Name <span className="req">*</span>
              </label>
              <input
                id="prod-name"
                type="text"
                className="form-control"
                placeholder="e.g., Coconut Oil – 500 ML"
                value={form.name}
                onChange={(e) => updateField('name', e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="prod-sku">
                Product Code / SKU (Optional)
              </label>
              <input
                id="prod-sku"
                type="text"
                className="form-control mono"
                placeholder="e.g., OIL-COCO-500ML"
                value={form.product_code}
                onChange={(e) => updateField('product_code', e.target.value.toUpperCase())}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="prod-cat">
                Category (Optional)
              </label>
              <select
                id="prod-cat"
                className="form-select"
                value={form.category_id}
                onChange={(e) => updateField('category_id', e.target.value)}
              >
                <option value="">No Category</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="prod-brand">
                Brand (Optional)
              </label>
              <select
                id="prod-brand"
                className="form-select"
                value={form.brand_id}
                onChange={(e) => updateField('brand_id', e.target.value)}
              >
                <option value="">No Brand</option>
                {brands.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="prod-unit">
                Measurement Unit (Optional)
              </label>
              <select
                id="prod-unit"
                className="form-select"
                value={form.unit_id}
                onChange={(e) => updateField('unit_id', e.target.value)}
              >
                <option value="">No Unit</option>
                {units.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.name} ({u.symbol}) {u.allow_decimal ? '— Decimal' : '— Whole'}
                  </option>
                ))}
              </select>
              {selectedUnit && (
                <span className="form-hint">
                  {selectedUnit.allow_decimal
                    ? `Supports decimal quantities up to ${selectedUnit.decimal_places} decimal places (e.g., 0.5, 1.25 ${selectedUnit.symbol}).`
                    : `Measured in whole ${selectedUnit.name.toLowerCase()} counts.`}
                </span>
              )}
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="prod-status">
                Product Status (Optional)
              </label>
              <select
                id="prod-status"
                className="form-select"
                value={form.status}
                onChange={(e) => updateField('status', e.target.value)}
              >
                <option value="active">Active</option>
                <option value="inactive">Inactive</option>
                {isEdit && <option value="archived">Archived</option>}
              </select>
            </div>
          </div>

          <div
            style={{
              padding: 16,
              background: 'var(--bg-canvas)',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--border-color)',
            }}
          >
            <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 12 }}>
              Pricing Structure ({settings?.general?.currency_symbol || '₹'} INR)
            </div>
            <div className="form-grid-4">
              <div className="form-group">
                <label className="form-label" htmlFor="prod-wholesale">
                  Wholesale Rate (Optional)
                </label>
                <input
                  id="prod-wholesale"
                  type="number"
                  step="0.01"
                  min="0"
                  className="form-control tabular-nums"
                  placeholder="0.00"
                  value={form.wholesale_rate}
                  onChange={(e) => updateField('wholesale_rate', e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="prod-mrp">
                  MRP (Optional)
                </label>
                <input
                  id="prod-mrp"
                  type="number"
                  step="0.01"
                  min="0"
                  className="form-control tabular-nums"
                  placeholder="0.00"
                  value={form.mrp}
                  onChange={(e) => updateField('mrp', e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="prod-retail">
                  Retail Price (Optional)
                </label>
                <input
                  id="prod-retail"
                  type="number"
                  step="0.01"
                  min="0"
                  className="form-control tabular-nums"
                  placeholder="0.00"
                  value={form.retail_price}
                  onChange={(e) => updateField('retail_price', e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="prod-purchase">
                  Purchase Price <span className="req">*</span>
                </label>
                <input
                  id="prod-purchase"
                  type="number"
                  step="0.01"
                  min="0"
                  className="form-control tabular-nums"
                  placeholder="0.00"
                  value={form.purchase_price}
                  onChange={(e) => updateField('purchase_price', e.target.value)}
                  required
                />
              </div>
            </div>
          </div>

          <div className="form-grid-3">
            <div className="form-group">
              <label className="form-label" htmlFor="prod-opening">
                Opening Stock {selectedUnit ? `(${selectedUnit.symbol})` : '(Optional)'}
              </label>
              <input
                id="prod-opening"
                type="number"
                step={qtyStep}
                min="0"
                className="form-control tabular-nums"
                placeholder="0"
                value={form.opening_stock}
                onChange={(e) => updateField('opening_stock', e.target.value)}
              />
            </div>

            {isEdit && (
              <div className="form-group">
                <label className="form-label" htmlFor="prod-avail">
                  Available Stock {selectedUnit ? `(${selectedUnit.symbol})` : '(Optional)'}
                </label>
                <input
                  id="prod-avail"
                  type="number"
                  step={qtyStep}
                  min="0"
                  className="form-control tabular-nums"
                  value={form.available_stock}
                  onChange={(e) => updateField('available_stock', e.target.value)}
                />
                <span className="form-hint">Changes here automatically record an inventory adjustment log.</span>
              </div>
            )}

            <div className="form-group">
              <label className="form-label" htmlFor="prod-min-alert">
                Minimum Stock Alert {selectedUnit ? `(${selectedUnit.symbol})` : '(Optional)'}
              </label>
              <input
                id="prod-min-alert"
                type="number"
                step={qtyStep}
                min="0"
                className="form-control tabular-nums"
                placeholder="0"
                value={form.min_stock_alert}
                onChange={(e) => updateField('min_stock_alert', e.target.value)}
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="prod-desc">
              Product Description (Optional)
            </label>
            <textarea
              id="prod-desc"
              className="form-textarea"
              placeholder="Packaging details, shelf notes, or specifications..."
              value={form.description}
              onChange={(e) => updateField('description', e.target.value)}
            />
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'flex-end', gap: 10, paddingTop: 6 }}>
            <Link to={isEdit ? `/products/${id}` : '/products'} className="btn btn-secondary">
              Cancel
            </Link>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              <Save size={15} />
              {saving ? 'Saving...' : isEdit ? 'Update Product' : 'Create Product'}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}
