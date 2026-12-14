import api from './api';

export const settingsService = {
  async getPublicBranding() {
    const res = await api.get('/settings/public-branding/');
    return res.data.data;
  },
  async getSettings() {
    const res = await api.get('/settings/');
    return res.data.data;
  },
  async updateSettings(payload) {
    const res = await api.put('/settings/', payload);
    return res.data.data;
  },
};
