import { useCallback, useEffect, useState } from 'react';
import { Pencil, Plus, Search, Trash2 } from 'lucide-react';
import { ConfirmDialog } from '../../components/ConfirmDialog';
import { Modal } from '../../components/Modal';
import { EmptyState, ErrorBanner, LoadingState } from '../../components/StateFeedback';
import { StatusBadge } from '../../components/StatusBadge';
import { useToast } from '../../hooks/useToast';
import { masterService } from '../../services/masterService';
import { extractErrorMessage } from '../../utils/formatters';

const MASTER_TABS = [
  { key: 'categories', label: 'Category Master' },
  { key: 'units', label: 'Unit Master' },
  { key: 'brands', label: 'Brand Master' },
  { key: 'payment_modes', label: 'Payment Mode Master' },
];

export function MastersPage() {
  const { showToast } = useToast();
  const [activeTab, setActiveTab] = useState('categories');
  const [items, setItems] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState(null);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    name: '',
    symbol: '',
    allow_decimal: false,
    decimal_places: 2,
    description: '',
    is_active: true,
  });

  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadMasterData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = search ? { search } : {};
      let res = [];
      if (activeTab === 'categories') res = await masterService.listCategories(params);
      else if (activeTab === 'units') res = await masterService.listUnits(params);
      else if (activeTab === 'brands') res = await masterService.listBrands(params);
      else res = await masterService.listPaymentModes(params);
      setItems(res || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [activeTab, search]);

  useEffect(() => {
    const t = setTimeout(loadMasterData, 180);
    return () => clearTimeout(t);
  }, [loadMasterData]);

  const openCreateModal = () => {
    setEditingItem(null);
    setForm({
      name: '',
      symbol: '',
      allow_decimal: false,
      decimal_places: 2,
      description: '',
      is_active: true,
    });
    setModalOpen(true);
  };

  const openEditModal = (item) => {
    setEditingItem(item);
    setForm({
      name: item.name || '',
      symbol: item.symbol || '',
      allow_decimal: Boolean(item.allow_decimal),
      decimal_places: item.decimal_places ?? 2,
      description: item.description || '',
      is_active: item.is_active !== false,
    });
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!form.name.trim()) {
      showToast('Name is required.', 'error');
      return;
    }
    if (activeTab === 'units' && !form.symbol.trim()) {
      showToast('Unit symbol is required (e.g., ML, L, PCS).', 'error');
      return;
    }

    setSaving(true);
    try {
      const payload =
        activeTab === 'units'
          ? {
              name: form.name.trim(),
              symbol: form.symbol.trim().toUpperCase(),
              allow_decimal: Boolean(form.allow_decimal),
              decimal_places: form.allow_decimal ? Number(form.decimal_places || 2) : 0,
              description: form.description.trim(),
              is_active: Boolean(form.is_active),
            }
          : {
              name: form.name.trim(),
              description: form.description.trim(),
              is_active: Boolean(form.is_active),
            };

      if (editingItem) {
        if (activeTab === 'categories') await masterService.updateCategory(editingItem.id, payload);
        else if (activeTab === 'units') await masterService.updateUnit(editingItem.id, payload);
        else if (activeTab === 'brands') await masterService.updateBrand(editingItem.id, payload);
        else await masterService.updatePaymentMode(editingItem.id, payload);
        showToast('Record updated successfully.');
      } else {
        if (activeTab === 'categories') await masterService.createCategory(payload);
        else if (activeTab === 'units') await masterService.createUnit(payload);
        else if (activeTab === 'brands') await masterService.createBrand(payload);
        else await masterService.createPaymentMode(payload);
        showToast('Record created successfully.');
      }
      setModalOpen(false);
      loadMasterData();
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      if (activeTab === 'categories') await masterService.deleteCategory(deleteTarget.id);
      else if (activeTab === 'units') await masterService.deleteUnit(deleteTarget.id);
      else if (activeTab === 'brands') await masterService.deleteBrand(deleteTarget.id);
      else await masterService.deletePaymentMode(deleteTarget.id);
      showToast('Record deleted successfully.');
      setDeleteTarget(null);
      loadMasterData();
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setDeleting(false);
    }
  };

  const singularLabel =
    activeTab === 'categories'
      ? 'Category'
      : activeTab === 'units'
      ? 'Unit'
      : activeTab === 'brands'
      ? 'Brand'
      : 'Payment Mode';

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Masters Configuration</h2>
          <p className="page-subtitle">
            Manage categories, measurement units (including liquid ML/L decimals), brands, and payment modes.
          </p>
        </div>
        <div className="header-actions">
          <button type="button" className="btn btn-primary" onClick={openCreateModal}>
            <Plus size={16} /> Add {singularLabel}
          </button>
        </div>
      </div>

      <div className="tabs">
        {MASTER_TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            className={`tab-btn ${activeTab === t.key ? 'active' : ''}`}
            onClick={() => {
              setActiveTab(t.key);
              setSearch('');
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      <ErrorBanner message={error} onRetry={loadMasterData} />

      <div className="card">
        <div className="toolbar">
          <div className="search-box">
            <Search size={15} />
            <input
              type="text"
              className="form-control"
              placeholder={`Search ${singularLabel.toLowerCase()}s...`}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>

        {loading ? (
          <LoadingState message={`Loading ${singularLabel.toLowerCase()}s...`} />
        ) : items.length === 0 ? (
          <EmptyState
            title={`No ${singularLabel.toLowerCase()}s found`}
            description={`Create a new ${singularLabel.toLowerCase()} to use across Rabeeh.`}
            action={
              <button type="button" className="btn btn-primary btn-sm" onClick={openCreateModal}>
                <Plus size={15} /> Add {singularLabel}
              </button>
            }
          />
        ) : (
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Name</th>
                  {activeTab === 'units' && <th>Symbol</th>}
                  {activeTab === 'units' && <th>Quantity Mode</th>}
                  <th>Description</th>
                  {activeTab !== 'payment_modes' && <th className="align-right">Products</th>}
                  <th>Status</th>
                  <th className="align-center">Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.id}>
                    <td className="cell-text" style={{ fontWeight: 600 }}>{item.name}</td>
                    {activeTab === 'units' && (
                      <td className="cell-nowrap">
                        <span className="badge badge-accent">{item.symbol}</span>
                      </td>
                    )}
                    {activeTab === 'units' && (
                      <td className="cell-nowrap">
                        {item.allow_decimal
                          ? `Decimal (${item.decimal_places} places)`
                          : 'Whole numbers only'}
                      </td>
                    )}
                    <td className="cell-desc" style={{ color: 'var(--text-secondary)' }}>{item.description || '—'}</td>
                    {activeTab !== 'payment_modes' && (
                      <td className="align-right tabular-nums cell-nowrap">{item.product_count ?? 0}</td>
                    )}
                    <td className="cell-nowrap">
                      <StatusBadge
                        status={item.is_active !== false ? 'active' : 'inactive'}
                        label={item.is_active !== false ? 'Active' : 'Inactive'}
                      />
                    </td>
                    <td className="align-center cell-nowrap">
                      <div className="table-actions">
                        <button
                          type="button"
                          className="icon-btn"
                          title={`Edit ${singularLabel}`}
                          onClick={() => openEditModal(item)}
                        >
                          <Pencil size={15} />
                        </button>
                        <button
                          type="button"
                          className="icon-btn danger"
                          title={`Delete ${singularLabel}`}
                          onClick={() => setDeleteTarget(item)}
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
      </div>

      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={`${editingItem ? 'Edit' : 'Add'} ${singularLabel}`}
        footer={
          <>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </button>
            <button type="submit" form="master-form" className="btn btn-primary" disabled={saving}>
              {saving ? 'Saving...' : editingItem ? 'Update' : 'Create'}
            </button>
          </>
        }
      >
        <form id="master-form" onSubmit={handleSave} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div className="form-group">
            <label className="form-label">
              {singularLabel} Name <span className="req">*</span>
            </label>
            <input
              type="text"
              className="form-control"
              placeholder={activeTab === 'units' ? 'e.g., Millilitre' : `Enter ${singularLabel.toLowerCase()} name`}
              value={form.name}
              onChange={(e) => setForm((p) => ({ ...p, name: e.target.value }))}
              required
            />
          </div>

          {activeTab === 'units' && (
            <>
              <div className="form-group">
                <label className="form-label">
                  Symbol <span className="req">*</span>
                </label>
                <input
                  type="text"
                  className="form-control mono"
                  placeholder="e.g., ML, L, KG, PCS"
                  value={form.symbol}
                  onChange={(e) => setForm((p) => ({ ...p, symbol: e.target.value.toUpperCase() }))}
                  required
                />
              </div>

              <div className="form-grid">
                <label className="switch-wrap" style={{ paddingTop: 6 }}>
                  <div
                    className={`switch-track ${form.allow_decimal ? 'on' : ''}`}
                    onClick={() => setForm((p) => ({ ...p, allow_decimal: !p.allow_decimal }))}
                  >
                    <div className="switch-thumb" />
                  </div>
                  <span style={{ fontSize: 13, fontWeight: 500 }}>Allow Decimal Quantities (e.g., 1.5 L)</span>
                </label>

                {form.allow_decimal && (
                  <div className="form-group">
                    <label className="form-label">Decimal Places</label>
                    <select
                      className="form-select"
                      value={form.decimal_places}
                      onChange={(e) => setForm((p) => ({ ...p, decimal_places: Number(e.target.value) }))}
                    >
                      <option value={1}>1 (0.1)</option>
                      <option value={2}>2 (0.01)</option>
                      <option value={3}>3 (0.001)</option>
                    </select>
                  </div>
                )}
              </div>
            </>
          )}

          <div className="form-group">
            <label className="form-label">Description (Optional)</label>
            <textarea
              className="form-textarea"
              value={form.description}
              onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))}
            />
          </div>

          <label className="switch-wrap">
            <div
              className={`switch-track ${form.is_active ? 'on' : ''}`}
              onClick={() => setForm((p) => ({ ...p, is_active: !p.is_active }))}
            >
              <div className="switch-thumb" />
            </div>
            <span style={{ fontSize: 13, fontWeight: 500 }}>Active</span>
          </label>
        </form>
      </Modal>

      <ConfirmDialog
        isOpen={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleDelete}
        loading={deleting}
        title={`Delete ${singularLabel}`}
        confirmLabel="Delete"
        message={
          deleteTarget
            ? `Delete "${deleteTarget.name}"? Records currently referenced by products or invoices cannot be deleted.`
            : ''
        }
      />
    </div>
  );
}
