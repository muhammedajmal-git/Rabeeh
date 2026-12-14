import api from './api';

export const productService = {
  async list(params = {}) {
    const res = await api.get('/products/', { params });
    return { items: res.data.data, meta: res.data.meta };
  },
  async get(id) {
    const res = await api.get(`/products/${id}/`);
    return res.data.data;
  },
  async create(payload) {
    const res = await api.post('/products/', payload);
    return res.data.data;
  },
  async update(id, payload) {
    const res = await api.put(`/products/${id}/`, payload);
    return res.data.data;
  },
  async remove(id) {
    const res = await api.delete(`/products/${id}/`);
    return res.data.data;
  },
  async adjustStock(payload) {
    const res = await api.post('/inventory/adjust/', payload);
    return res.data.data;
  },
  async listMovements(params = {}) {
    const res = await api.get('/inventory/movements/', { params });
    return { items: res.data.data, meta: res.data.meta };
  },
};
