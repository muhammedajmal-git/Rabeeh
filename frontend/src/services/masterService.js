import api from './api';

export const masterService = {
  // Categories
  async listCategories(params = {}) {
    const res = await api.get('/categories/', { params });
    return res.data.data;
  },
  async createCategory(payload) {
    const res = await api.post('/categories/', payload);
    return res.data.data;
  },
  async updateCategory(id, payload) {
    const res = await api.put(`/categories/${id}/`, payload);
    return res.data.data;
  },
  async deleteCategory(id) {
    const res = await api.delete(`/categories/${id}/`);
    return res.data;
  },

  // Units
  async listUnits(params = {}) {
    const res = await api.get('/masters/units/', { params });
    return res.data.data;
  },
  async createUnit(payload) {
    const res = await api.post('/masters/units/', payload);
    return res.data.data;
  },
  async updateUnit(id, payload) {
    const res = await api.put(`/masters/units/${id}/`, payload);
    return res.data.data;
  },
  async deleteUnit(id) {
    const res = await api.delete(`/masters/units/${id}/`);
    return res.data;
  },

  // Brands
  async listBrands(params = {}) {
    const res = await api.get('/masters/brands/', { params });
    return res.data.data;
  },
  async createBrand(payload) {
    const res = await api.post('/masters/brands/', payload);
    return res.data.data;
  },
  async updateBrand(id, payload) {
    const res = await api.put(`/masters/brands/${id}/`, payload);
    return res.data.data;
  },
  async deleteBrand(id) {
    const res = await api.delete(`/masters/brands/${id}/`);
    return res.data;
  },

  // Payment Modes
  async listPaymentModes(params = {}) {
    const res = await api.get('/masters/payment-modes/', { params });
    return res.data.data;
  },
  async createPaymentMode(payload) {
    const res = await api.post('/masters/payment-modes/', payload);
    return res.data.data;
  },
  async updatePaymentMode(id, payload) {
    const res = await api.put(`/masters/payment-modes/${id}/`, payload);
    return res.data.data;
  },
  async deletePaymentMode(id) {
    const res = await api.delete(`/masters/payment-modes/${id}/`);
    return res.data;
  },
};
