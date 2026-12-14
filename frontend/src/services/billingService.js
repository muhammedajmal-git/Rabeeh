import api from './api';

export const billingService = {
  async listInvoices(params = {}) {
    const res = await api.get('/billing/invoices/', { params });
    return { items: res.data.data, meta: res.data.meta };
  },
  async getInvoice(id) {
    const res = await api.get(`/billing/invoices/${id}/`);
    return res.data.data;
  },
  async createInvoice(payload) {
    const res = await api.post('/billing/invoices/', payload);
    return res.data.data;
  },
  async updateInvoice(id, payload) {
    const res = await api.put(`/billing/invoices/${id}/`, payload);
    return res.data.data;
  },
  async cancelInvoice(id, reason = '') {
    const res = await api.post(`/billing/invoices/${id}/cancel/`, { reason });
    return res.data.data;
  },
  async markReprinted(id) {
    const res = await api.post(`/billing/invoices/${id}/reprint/`);
    return res.data.data;
  },
};
