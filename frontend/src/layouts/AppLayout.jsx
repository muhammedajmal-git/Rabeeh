import { useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { Sidebar } from '../components/Sidebar';
import { TopNav } from '../components/TopNav';

function resolvePageTitle(pathname) {
  if (pathname === '/') return 'Dashboard';
  if (pathname.startsWith('/products/new')) return 'Add Product';
  if (pathname.includes('/edit')) return 'Edit Product';
  if (pathname.startsWith('/products/')) return 'Product Details';
  if (pathname.startsWith('/products')) return 'Product Management';
  if (pathname.startsWith('/billing/invoices/')) return 'Invoice Details';
  if (pathname.startsWith('/billing')) return 'Product View & Billing';
  if (pathname.startsWith('/masters')) return 'Masters';
  if (pathname.startsWith('/reports')) return 'Reports';
  if (pathname.startsWith('/settings')) return 'Settings';
  return 'Rabeeh';
}

export function AppLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { pathname } = useLocation();
  const title = resolvePageTitle(pathname);

  return (
    <div className="app-shell">
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="main-wrapper">
        <TopNav title={title} onMenuOpen={() => setSidebarOpen(true)} />
        <main className="page-container">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
