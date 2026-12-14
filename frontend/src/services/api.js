import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export const TOKEN_KEYS = {
  ACCESS: 'stockora_access_token',
  REFRESH: 'stockora_refresh_token',
};

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 20000,
});

let refreshPromise = null;

export function getStoredTokens() {
  return {
    access: localStorage.getItem(TOKEN_KEYS.ACCESS) || '',
    refresh: localStorage.getItem(TOKEN_KEYS.REFRESH) || '',
  };
}

export function setStoredTokens(access, refresh) {
  if (access) localStorage.setItem(TOKEN_KEYS.ACCESS, access);
  if (refresh) localStorage.setItem(TOKEN_KEYS.REFRESH, refresh);
}

export function clearStoredTokens() {
  localStorage.removeItem(TOKEN_KEYS.ACCESS);
  localStorage.removeItem(TOKEN_KEYS.REFRESH);
}

api.interceptors.request.use((config) => {
  const { access } = getStoredTokens();
  if (access) {
    config.headers.Authorization = `Bearer ${access}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const status = error.response?.status;
    const isAuthRoute =
      originalRequest?.url?.includes('/auth/login/') ||
      originalRequest?.url?.includes('/auth/refresh/');

    if (status === 401 && !originalRequest?._retry && !isAuthRoute) {
      const { refresh } = getStoredTokens();
      if (!refresh) {
        clearStoredTokens();
        window.dispatchEvent(new Event('stockora:auth-expired'));
        return Promise.reject(error);
      }

      originalRequest._retry = true;
      try {
        if (!refreshPromise) {
          refreshPromise = axios
            .post(`${API_BASE_URL}/auth/refresh/`, { refresh })
            .then((res) => {
              const newAccess = res.data?.data?.access;
              if (newAccess) {
                setStoredTokens(newAccess, null);
              }
              return newAccess;
            })
            .finally(() => {
              refreshPromise = null;
            });
        }
        const newAccess = await refreshPromise;
        if (newAccess) {
          originalRequest.headers.Authorization = `Bearer ${newAccess}`;
          return api(originalRequest);
        }
      } catch (_refreshErr) {
        clearStoredTokens();
        window.dispatchEvent(new Event('stockora:auth-expired'));
        return Promise.reject(_refreshErr);
      }
    }

    return Promise.reject(error);
  }
);

export default api;
