import { NavLink } from 'react-router-dom';
import {
  BarChart3,
  Boxes,
  LayoutDashboard,
  Package,
  ReceiptText,
  Settings,
  X,
} from 'lucide-react';
import { useSettings } from '../hooks/useSettings';
import { BrandLogo } from './Logo';

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/products', label: 'Product Management', icon: Package },
  { to: '/billing', label: 'Product View / Billing', icon: ReceiptText },
  { to: '/masters', label: 'Masters', icon: Boxes },
  { to: '/reports', label: 'Reports', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export function Sidebar({ open, onClose }) {
  const { settings } = useSettings();

  return (
    <>
      <div className={`sidebar-backdrop no-print ${open ? 'open' : ''}`} onClick={onClose} />
      <aside className={`sidebar no-print ${open ? 'open' : ''}`}>
        <div className="sidebar-brand">
          <BrandLogo
            appName={settings?.general?.application_name || 'Rabeeh'}
            subtitle={settings?.business?.business_name || 'Perfumes & Gifts'}
            logoSrc={settings?.general?.application_logo || settings?.business?.business_logo || ''}
          />
          <button
            type="button"
            className="mobile-menu-btn"
            onClick={onClose}
            aria-label="Close navigation"
          >
            <X size={18} />
          </button>
        </div>

        <nav className="sidebar-nav" aria-label="Main navigation">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={onClose}
              className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
            >
              <Icon size={17} strokeWidth={1.85} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div style={{ fontWeight: 500, color: 'var(--text-secondary)' }}>
            {settings?.business?.business_name || 'Perfumes & Gifts'}
          </div>
          <div style={{ marginTop: 2 }}>
            Currency: {settings?.general?.currency_code || 'INR'} ({settings?.general?.currency_symbol || '₹'})
          </div>
        </div>
      </aside>
    </>
  );
}
