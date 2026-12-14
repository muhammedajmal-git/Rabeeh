import api from './api';

export const reportService = {
  async getDashboard(params = {}) {
    const res = await api.get('/reports/dashboard/', { params });
    return res.data.data;
  },
  async generateReport(params = {}) {
    const res = await api.get('/reports/generate/', { params });
    return res.data.data;
  },
  async exportReport(params = {}, format = 'pdf') {
    const res = await api.get('/reports/export/', {
      params: { ...params, format },
      responseType: 'blob',
    });
    const ext = format === 'xlsx' ? 'xlsx' : 'pdf';
    const filename = `rabeeh_${params.type || 'report'}.${ext}`;
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};
