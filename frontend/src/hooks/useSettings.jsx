import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { settingsService } from '../services/settingsService';
import { useAuth } from './useAuth';

const DEFAULT_SETTINGS = {
  general: {
    application_name: 'Rabeeh',
    application_logo: '',
    currency_code: 'INR',
    currency_symbol: '₹',
    date_format: 'DD/MM/YYYY',
    number_format: 'en-IN',
  },
  business: {
    business_name: 'Perfumes & Gifts',
    business_address: '',
    phone_number: '',
    email: '',
    business_logo: '',
  },
  invoice: {
    invoice_prefix: 'STK',
    auto_numbering: true,
    next_invoice_number: 1,
    default_paper_size: 'A4',
    default_wholesale_rate: false,
  },
  stock: {
    enable_low_stock_alerts: true,
    default_min_stock_level: 5,
  },
};

const SettingsContext = createContext(null);

export function SettingsProvider({ children }) {
  const { user } = useAuth();
  const [settings, setSettings] = useState(DEFAULT_SETTINGS);
  const [publicBranding, setPublicBranding] = useState({
    application_name: 'Rabeeh',
    application_logo: '',
    business_name: 'Perfumes & Gifts',
  });
  const [loading, setLoading] = useState(false);

  const loadPublicBranding = useCallback(async () => {
    try {
      const data = await settingsService.getPublicBranding();
      if (data) setPublicBranding(data);
    } catch {
      // Keep defaults when backend or DB isn't configured yet
    }
  }, []);

  const refreshSettings = useCallback(async () => {
    if (!user) return;
    setLoading(true);
    try {
      const data = await settingsService.getSettings();
      if (data) {
        setSettings(data);
        setPublicBranding({
          application_name: data.general?.application_name || 'Rabeeh',
          application_logo: data.general?.application_logo || data.business?.business_logo || '',
          business_name: data.business?.business_name || 'Perfumes & Gifts',
        });
      }
    } catch {
      // Keep fallback settings
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    loadPublicBranding();
  }, [loadPublicBranding]);

  useEffect(() => {
    if (user) refreshSettings();
  }, [user, refreshSettings]);

  useEffect(() => {
    const appName = settings?.general?.application_name || publicBranding.application_name || 'Rabeeh';
    const bizName = settings?.business?.business_name || publicBranding.business_name || 'Perfumes & Gifts';
    const subtitle = bizName && bizName.toLowerCase() !== appName.toLowerCase() ? bizName : 'Perfumes & Gifts';
    document.title = `${appName} — ${subtitle}`;

    const activeLogo =
      settings?.general?.application_logo ||
      settings?.business?.business_logo ||
      publicBranding.application_logo ||
      '';
    const iconLink = document.querySelector("link[rel~='icon']");
    if (iconLink) {
      iconLink.href = activeLogo || '/favicon.svg';
    }
  }, [settings, publicBranding]);

  const saveSettings = async (payload) => {
    const updated = await settingsService.updateSettings(payload);
    setSettings(updated);
    setPublicBranding({
      application_name: updated.general?.application_name || 'Rabeeh',
      application_logo: updated.general?.application_logo || updated.business?.business_logo || '',
      business_name: updated.business?.business_name || 'Perfumes & Gifts',
    });
    return updated;
  };

  return (
    <SettingsContext.Provider
      value={{ settings, publicBranding, loading, refreshSettings, saveSettings }}
    >
      {children}
    </SettingsContext.Provider>
  );
}

export function useSettings() {
  const ctx = useContext(SettingsContext);
  if (!ctx) throw new Error('useSettings must be used inside SettingsProvider');
  return ctx;
}
