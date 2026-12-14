import api, { clearStoredTokens, getStoredTokens, setStoredTokens } from './api';

export const authService = {
  async login(username, password) {
    const res = await api.post('/auth/login/', { username, password });
    const data = res.data.data;
    setStoredTokens(data.access, data.refresh);
    return data;
  },

  async logout() {
    const { refresh } = getStoredTokens();
    try {
      await api.post('/auth/logout/', { refresh });
    } catch {
      // Clear local session even if server unreachable
    } finally {
      clearStoredTokens();
    }
  },

  async getProfile() {
    const res = await api.get('/auth/me/');
    return res.data.data;
  },

  async updateProfile(payload) {
    const res = await api.patch('/auth/me/', payload);
    return res.data.data;
  },

  async changePassword(payload) {
    const res = await api.post('/auth/change-password/', payload);
    return res.data;
  },

  async checkHealth() {
    const res = await api.get('/health/');
    return res.data.data;
  },
};
