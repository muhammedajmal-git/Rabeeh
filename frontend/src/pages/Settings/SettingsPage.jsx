import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { KeyRound, LogOut, Save, Trash2, Upload } from 'lucide-react';
import { BrandMark } from '../../components/Logo';
import { ErrorBanner } from '../../components/StateFeedback';
import { useAuth } from '../../hooks/useAuth';
import { useSettings } from '../../hooks/useSettings';
import { useToast } from '../../hooks/useToast';
import { authService } from '../../services/authService';
import { extractErrorMessage } from '../../utils/formatters';

const SETTINGS_TABS = [
  { key: 'general', label: 'General Settings' },
  { key: 'business', label: 'Business Information' },
  { key: 'invoice', label: 'Invoice Settings' },
  { key: 'stock', label: 'Stock Settings' },
  { key: 'account', label: 'Account Settings' },
];

export function SettingsPage() {
  const { settings, saveSettings } = useSettings();
  const { user, setUser, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const [activeTab, setActiveTab] = useState(searchParams.get('tab') || 'general');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  // Settings form copies
  const [general, setGeneral] = useState(settings.general);
  const [business, setBusiness] = useState(settings.business);
  const [invoice, setInvoice] = useState(settings.invoice);
  const [stock, setStock] = useState(settings.stock);

  // Account forms
  const [profile, setProfile] = useState({
    username: user?.username || '',
    full_name: user?.full_name || '',
    email: user?.email || '',
    phone: user?.phone || '',
  });
  const [profileStatus, setProfileStatus] = useState({ type: '', text: '' });
  const [passwordStatus, setPasswordStatus] = useState({ type: '', text: '' });
  const [brandStatus, setBrandStatus] = useState({ type: '', text: '' });
  const [passwords, setPasswords] = useState({
    current_password: '',
    new_password: '',
    confirm_password: '',
  });

  useEffect(() => {
    setGeneral(settings.general);
    setBusiness(settings.business);
    setInvoice(settings.invoice);
    setStock(settings.stock);
  }, [settings]);

  useEffect(() => {
    if (user) {
      setProfile({
        username: user.username || '',
        full_name: user.full_name || '',
        email: user.email || '',
        phone: user.phone || '',
      });
    }
  }, [user]);

  useEffect(() => {
    const t = searchParams.get('tab');
    if (t && SETTINGS_TABS.some((x) => x.key === t)) {
      setActiveTab(t);
    }
  }, [searchParams]);

  const handleTabChange = (tab) => {
    setActiveTab(tab);
    setSearchParams({ tab });
    setError('');
    setProfileStatus({ type: '', text: '' });
    setPasswordStatus({ type: '', text: '' });
    setBrandStatus({ type: '', text: '' });
  };

  const handleImageUpload = (file, onLoaded) => {
    if (!file) return;

    const readRaw = () => {
      if (file.size > 900 * 1024) {
        showToast('SVG logo must be smaller than 900 KB.', 'error');
        return;
      }
      const reader = new FileReader();
      reader.onload = () => onLoaded(String(reader.result || ''));
      reader.readAsDataURL(file);
    };

    if (file.type === 'image/svg+xml') {
      readRaw();
      return;
    }

    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = String(reader.result || '');
      if (!file.type.startsWith('image/') || (file.size <= 350 * 1024 && dataUrl.length <= 500000)) {
        onLoaded(dataUrl);
        return;
      }

      const img = new Image();
      img.onload = () => {
        const maxDim = 512;
        const scale = Math.min(1, maxDim / Math.max(img.width || maxDim, img.height || maxDim));
        const width = Math.max(1, Math.round((img.width || maxDim) * scale));
        const height = Math.max(1, Math.round((img.height || maxDim) * scale));

        const canvas = document.createElement('canvas');
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        if (!ctx) {
          onLoaded(dataUrl);
          return;
        }
        ctx.drawImage(img, 0, 0, width, height);

        let compressed = canvas.toDataURL('image/png');
        if (compressed.length > 900000) {
          compressed = canvas.toDataURL('image/jpeg', 0.88);
        }
        onLoaded(compressed);
      };
      img.onerror = () => onLoaded(dataUrl);
      img.src = dataUrl;
    };
    reader.readAsDataURL(file);
  };

  const handleSaveSection = async (sectionKey, sectionData) => {
    setSaving(true);
    setError('');
    try {
      await saveSettings({ [sectionKey]: sectionData });
      showToast('Settings saved successfully.');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleBrandProfileSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    setBrandStatus({ type: '', text: '' });
    try {
      await saveSettings({
        general: {
          application_name: (general.application_name || '').trim() || 'Rabeeh',
          application_logo: general.application_logo || '',
        },
        business: {
          business_name: (business.business_name || '').trim() || 'Perfumes & Gifts',
          business_logo: business.business_logo || general.application_logo || '',
        },
      });
      setBrandStatus({ type: 'success', text: 'Brand name and logo updated successfully.' });
      showToast('Brand name and logo updated.');
    } catch (err) {
      const msg = extractErrorMessage(err);
      setBrandStatus({ type: 'error', text: msg });
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  const handleProfileSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    setProfileStatus({ type: '', text: '' });
    try {
      const updated = await authService.updateProfile(profile);
      setUser(updated);
      setProfileStatus({ type: 'success', text: 'Profile updated successfully.' });
      showToast('Profile updated successfully.');
    } catch (err) {
      const msg = extractErrorMessage(err);
      setProfileStatus({ type: 'error', text: msg });
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setPasswordStatus({ type: '', text: '' });
    if (passwords.new_password !== passwords.confirm_password) {
      const msg = 'New password and confirmation do not match.';
      setPasswordStatus({ type: 'error', text: msg });
      setError(msg);
      return;
    }
    setSaving(true);
    setError('');
    try {
      await authService.changePassword(passwords);
      setPasswords({ current_password: '', new_password: '', confirm_password: '' });
      setPasswordStatus({ type: 'success', text: 'Password updated successfully.' });
      showToast('Password updated successfully.');
    } catch (err) {
      const msg = extractErrorMessage(err);
      setPasswordStatus({ type: 'error', text: msg });
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Settings</h2>
          <p className="page-subtitle">
            Configure application branding, business invoice details, numbering, stock alerts, and account security.
          </p>
        </div>
      </div>

      <div className="tabs">
        {SETTINGS_TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            className={`tab-btn ${activeTab === t.key ? 'active' : ''}`}
            onClick={() => handleTabChange(t.key)}
          >
            {t.label}
          </button>
        ))}
      </div>

      <ErrorBanner message={error} />

      {activeTab === 'general' && (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">General Application Settings</h3>
          </div>
          <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            <div className="form-grid">
              <div className="form-group">
                <label className="form-label">Application Name</label>
                <input
                  type="text"
                  className="form-control"
                  value={general.application_name || ''}
                  onChange={(e) => setGeneral((p) => ({ ...p, application_name: e.target.value }))}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Currency</label>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                  <input
                    type="text"
                    className="form-control"
                    style={{ width: 100 }}
                    value={general.currency_code || 'INR'}
                    onChange={(e) => setGeneral((p) => ({ ...p, currency_code: e.target.value.toUpperCase() }))}
                  />
                  <input
                    type="text"
                    className="form-control"
                    style={{ width: 70 }}
                    value={general.currency_symbol || '₹'}
                    onChange={(e) => setGeneral((p) => ({ ...p, currency_symbol: e.target.value }))}
                  />
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Date Format</label>
                <select
                  className="form-select"
                  value={general.date_format || 'DD/MM/YYYY'}
                  onChange={(e) => setGeneral((p) => ({ ...p, date_format: e.target.value }))}
                >
                  <option value="DD/MM/YYYY">DD/MM/YYYY (e.g., 14/12/2026)</option>
                  <option value="YYYY-MM-DD">YYYY-MM-DD (e.g., 2026-12-14)</option>
                  <option value="MM/DD/YYYY">MM/DD/YYYY (e.g., 12/14/2026)</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">Number Format</label>
                <select
                  className="form-select"
                  value={general.number_format || 'en-IN'}
                  onChange={(e) => setGeneral((p) => ({ ...p, number_format: e.target.value }))}
                >
                  <option value="en-IN">Indian Numbering (1,00,000.00)</option>
                  <option value="en-US">International (100,000.00)</option>
                </select>
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Application Logo</label>
              <div style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap' }}>
                <BrandMark size={44} logoSrc={general.application_logo || ''} />
                <label className="btn btn-secondary btn-sm" style={{ cursor: 'pointer' }}>
                  <Upload size={14} /> {general.application_logo ? 'Change Logo' : 'Upload Logo'}
                  <input
                    type="file"
                    accept="image/png,image/jpeg,image/webp,image/svg+xml"
                    style={{ display: 'none' }}
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      handleImageUpload(file, (src) =>
                        setGeneral((p) => ({ ...p, application_logo: src }))
                      );
                      e.target.value = '';
                    }}
                  />
                </label>
                {general.application_logo && (
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={() => setGeneral((p) => ({ ...p, application_logo: '' }))}
                  >
                    <Trash2 size={14} /> Use Default Rabeeh Mark
                  </button>
                )}
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
              <button
                type="button"
                className="btn btn-primary"
                disabled={saving}
                onClick={() => handleSaveSection('general', general)}
              >
                <Save size={15} /> {saving ? 'Saving...' : 'Save General Settings'}
              </button>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'business' && (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Business Information (Printed on Invoices)</h3>
          </div>
          <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            <div className="form-grid">
              <div className="form-group">
                <label className="form-label">Business Name</label>
                <input
                  type="text"
                  className="form-control"
                  value={business.business_name || ''}
                  onChange={(e) => setBusiness((p) => ({ ...p, business_name: e.target.value }))}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Phone Number</label>
                <input
                  type="text"
                  className="form-control"
                  value={business.phone_number || ''}
                  onChange={(e) => setBusiness((p) => ({ ...p, phone_number: e.target.value }))}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Email</label>
                <input
                  type="email"
                  className="form-control"
                  value={business.email || ''}
                  onChange={(e) => setBusiness((p) => ({ ...p, email: e.target.value }))}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Business Logo</label>
                <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
                  <BrandMark size={40} logoSrc={business.business_logo || general.application_logo || ''} />
                  <label className="btn btn-secondary btn-sm" style={{ cursor: 'pointer' }}>
                    <Upload size={14} /> {business.business_logo ? 'Change Business Logo' : 'Upload Business Logo'}
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp,image/svg+xml"
                      style={{ display: 'none' }}
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        handleImageUpload(file, (src) =>
                          setBusiness((p) => ({ ...p, business_logo: src }))
                        );
                        e.target.value = '';
                      }}
                    />
                  </label>
                  {business.business_logo && (
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() => setBusiness((p) => ({ ...p, business_logo: '' }))}
                    >
                      Clear
                    </button>
                  )}
                </div>
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Business Address</label>
              <textarea
                className="form-textarea"
                placeholder="Street, City, State, PIN Code"
                value={business.business_address || ''}
                onChange={(e) => setBusiness((p) => ({ ...p, business_address: e.target.value }))}
              />
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
              <button
                type="button"
                className="btn btn-primary"
                disabled={saving}
                onClick={() => handleSaveSection('business', business)}
              >
                <Save size={15} /> {saving ? 'Saving...' : 'Save Business Information'}
              </button>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'invoice' && (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Invoice Configuration</h3>
          </div>
          <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            <div className="form-grid">
              <div className="form-group">
                <label className="form-label">Invoice Prefix</label>
                <input
                  type="text"
                  className="form-control mono"
                  value={invoice.invoice_prefix || 'STK'}
                  onChange={(e) =>
                    setInvoice((p) => ({ ...p, invoice_prefix: e.target.value.toUpperCase() }))
                  }
                />
              </div>

              <div className="form-group">
                <label className="form-label">Next Invoice Sequence Number</label>
                <input
                  type="number"
                  min="1"
                  className="form-control tabular-nums"
                  value={invoice.next_invoice_number ?? 1}
                  onChange={(e) =>
                    setInvoice((p) => ({ ...p, next_invoice_number: Number(e.target.value || 1) }))
                  }
                />
              </div>

              <div className="form-group">
                <label className="form-label">Default Invoice Paper Size</label>
                <select
                  className="form-select"
                  value={invoice.default_paper_size || 'A4'}
                  onChange={(e) => setInvoice((p) => ({ ...p, default_paper_size: e.target.value }))}
                >
                  <option value="A4">A4 Invoice</option>
                  <option value="THERMAL_80MM">Thermal Receipt (80mm)</option>
                </select>
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <label className="switch-wrap">
                <div
                  className={`switch-track ${invoice.auto_numbering ? 'on' : ''}`}
                  onClick={() => setInvoice((p) => ({ ...p, auto_numbering: !p.auto_numbering }))}
                >
                  <div className="switch-thumb" />
                </div>
                <span style={{ fontSize: 13.5, fontWeight: 500 }}>
                  Enable Automatic Invoice Numbering
                </span>
              </label>

              <label className="switch-wrap">
                <div
                  className={`switch-track ${invoice.default_wholesale_rate ? 'on' : ''}`}
                  onClick={() =>
                    setInvoice((p) => ({ ...p, default_wholesale_rate: !p.default_wholesale_rate }))
                  }
                >
                  <div className="switch-thumb" />
                </div>
                <span style={{ fontSize: 13.5, fontWeight: 500 }}>
                  Default Wholesale Rate ON for New Invoices
                </span>
              </label>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
              <button
                type="button"
                className="btn btn-primary"
                disabled={saving}
                onClick={() => handleSaveSection('invoice', invoice)}
              >
                <Save size={15} /> {saving ? 'Saving...' : 'Save Invoice Settings'}
              </button>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'stock' && (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Stock Settings</h3>
          </div>
          <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            <label className="switch-wrap">
              <div
                className={`switch-track ${stock.enable_low_stock_alerts ? 'on' : ''}`}
                onClick={() =>
                  setStock((p) => ({ ...p, enable_low_stock_alerts: !p.enable_low_stock_alerts }))
                }
              >
                <div className="switch-thumb" />
              </div>
              <span style={{ fontSize: 13.5, fontWeight: 500 }}>Enable Low Stock Alerts</span>
            </label>

            <div className="form-group" style={{ maxWidth: 280 }}>
              <label className="form-label">Default Minimum Stock Level</label>
              <input
                type="number"
                min="0"
                step="0.01"
                className="form-control tabular-nums"
                value={stock.default_min_stock_level ?? 5}
                onChange={(e) =>
                  setStock((p) => ({ ...p, default_min_stock_level: Number(e.target.value || 0) }))
                }
              />
              <span className="form-hint">Pre-filled when creating new products.</span>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
              <button
                type="button"
                className="btn btn-primary"
                disabled={saving}
                onClick={() => handleSaveSection('stock', stock)}
              >
                <Save size={15} /> {saving ? 'Saving...' : 'Save Stock Settings'}
              </button>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'account' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div className="grid-2" style={{ marginBottom: 0 }}>
            <form className="card" onSubmit={handleProfileSave}>
              <div className="card-header">
                <h3 className="card-title">User Profile</h3>
              </div>
              <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                {profileStatus.text && (
                  <div className={`alert ${profileStatus.type === 'error' ? 'alert-error' : 'alert-info'}`}>
                    <span>{profileStatus.text}</span>
                  </div>
                )}
                <div className="form-group">
                  <label className="form-label">Username</label>
                  <input
                    type="text"
                    className="form-control"
                    minLength={3}
                    value={profile.username}
                    onChange={(e) => setProfile((p) => ({ ...p, username: e.target.value }))}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Full Name (Optional)</label>
                  <input
                    type="text"
                    className="form-control"
                    placeholder="e.g., Rabeeh Administrator"
                    value={profile.full_name}
                    onChange={(e) => setProfile((p) => ({ ...p, full_name: e.target.value }))}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Email</label>
                  <input
                    type="email"
                    className="form-control"
                    value={profile.email}
                    onChange={(e) => setProfile((p) => ({ ...p, email: e.target.value }))}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Phone</label>
                  <input
                    type="text"
                    className="form-control"
                    placeholder="Phone number"
                    value={profile.phone}
                    onChange={(e) => setProfile((p) => ({ ...p, phone: e.target.value }))}
                  />
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: 10, marginTop: 6 }}>
                  <button type="button" className="btn btn-danger-outline" onClick={handleLogout}>
                    <LogOut size={15} /> Logout
                  </button>
                  <button type="submit" className="btn btn-primary" disabled={saving}>
                    <Save size={15} /> {saving ? 'Updating...' : 'Update Profile'}
                  </button>
                </div>
              </div>
            </form>

            <form className="card" onSubmit={handlePasswordChange}>
              <div className="card-header">
                <h3 className="card-title">Change Password</h3>
              </div>
              <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                {passwordStatus.text && (
                  <div className={`alert ${passwordStatus.type === 'error' ? 'alert-error' : 'alert-info'}`}>
                    <span>{passwordStatus.text}</span>
                  </div>
                )}
                <div className="form-group">
                  <label className="form-label">Current Password</label>
                  <input
                    type="password"
                    className="form-control"
                    value={passwords.current_password}
                    onChange={(e) =>
                      setPasswords((p) => ({ ...p, current_password: e.target.value }))
                    }
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">New Password (min 8 characters)</label>
                  <input
                    type="password"
                    minLength={8}
                    className="form-control"
                    value={passwords.new_password}
                    onChange={(e) => setPasswords((p) => ({ ...p, new_password: e.target.value }))}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Confirm New Password</label>
                  <input
                    type="password"
                    minLength={8}
                    className="form-control"
                    value={passwords.confirm_password}
                    onChange={(e) =>
                      setPasswords((p) => ({ ...p, confirm_password: e.target.value }))
                    }
                    required
                  />
                </div>
                <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 6 }}>
                  <button type="submit" className="btn btn-primary" disabled={saving}>
                    <KeyRound size={15} /> {saving ? 'Updating...' : 'Change Password'}
                  </button>
                </div>
              </div>
            </form>
          </div>

          <form className="card" onSubmit={handleBrandProfileSave}>
            <div className="card-header">
              <h3 className="card-title">Store Branding &amp; Logo</h3>
            </div>
            <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              {brandStatus.text && (
                <div className={`alert ${brandStatus.type === 'error' ? 'alert-error' : 'alert-info'}`}>
                  <span>{brandStatus.text}</span>
                </div>
              )}
              <div className="form-grid">
                <div className="form-group">
                  <label className="form-label">Brand / Site Name</label>
                  <input
                    type="text"
                    className="form-control"
                    placeholder="Rabeeh"
                    value={general.application_name || ''}
                    onChange={(e) => setGeneral((p) => ({ ...p, application_name: e.target.value }))}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Business Subtitle / Store Name</label>
                  <input
                    type="text"
                    className="form-control"
                    placeholder="Perfumes & Gifts"
                    value={business.business_name || ''}
                    onChange={(e) => setBusiness((p) => ({ ...p, business_name: e.target.value }))}
                  />
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Brand &amp; Invoice Logo</label>
                <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: 14 }}>
                  <BrandMark
                    size={48}
                    logoSrc={business.business_logo || general.application_logo || ''}
                  />
                  <label className="btn btn-secondary btn-sm" style={{ cursor: 'pointer' }}>
                    <Upload size={14} />{' '}
                    {business.business_logo || general.application_logo ? 'Change Logo' : 'Upload Logo'}
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp,image/svg+xml"
                      style={{ display: 'none' }}
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        handleImageUpload(file, (src) => {
                          setGeneral((p) => ({ ...p, application_logo: src }));
                          setBusiness((p) => ({ ...p, business_logo: src }));
                        });
                        e.target.value = '';
                      }}
                    />
                  </label>
                  {(business.business_logo || general.application_logo) && (
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() => {
                        setGeneral((p) => ({ ...p, application_logo: '' }));
                        setBusiness((p) => ({ ...p, business_logo: '' }));
                      }}
                    >
                      <Trash2 size={14} /> Use Default Rabeeh Mark
                    </button>
                  )}
                </div>
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'flex-end', gap: 10 }}>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  <Save size={15} /> {saving ? 'Updating...' : 'Update Brand & Logo'}
                </button>
              </div>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
