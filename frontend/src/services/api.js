export const contactsAPI = {
  syncMicrosoftContacts: () => api.post('/api/auth/contacts/sync-microsoft'),
};
import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || '';
const API_TIMEOUT_MS = Number(import.meta.env.VITE_API_TIMEOUT_MS || 30000);
const LLM_REQUEST_TIMEOUT_MS = Number(import.meta.env.VITE_LLM_REQUEST_TIMEOUT_MS || 180000);

const api = axios.create({
  baseURL: API_URL,
  timeout: Number.isFinite(API_TIMEOUT_MS) ? API_TIMEOUT_MS : 30000,
  headers: {
    'Content-Type': 'application/json',
  }
});

let refreshPromise = null;

const clearSessionAndRedirect = () => {
  localStorage.removeItem('access_token');
  localStorage.removeItem('microsoft_access_token');
  localStorage.removeItem('microsoft_refresh_token');
  localStorage.removeItem('user');
  window.location.href = '/';
};

const refreshMicrosoftToken = async () => {
  const refreshToken = localStorage.getItem('microsoft_refresh_token');
  if (!refreshToken) {
    throw new Error('No refresh token available');
  }

  const response = await axios.post(`${API_URL}/api/auth/refresh-token`, {
    microsoft_refresh_token: refreshToken,
  });

  if (!response.data?.success || !response.data?.access_token) {
    throw new Error('Refresh token response was invalid');
  }

  localStorage.setItem('microsoft_access_token', response.data.access_token);
  localStorage.setItem(
    'microsoft_refresh_token',
    response.data.refresh_token || refreshToken,
  );
};

// Add token to requests if available
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  const microsoftToken = localStorage.getItem('microsoft_access_token');
  
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  
  if (microsoftToken) {
    config.headers['X-Microsoft-Token'] = microsoftToken;
  }
  
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const status = error.response?.status;

    // Avoid retry loops and skip auth endpoints.
    if (!originalRequest || originalRequest._retry || status !== 401) {
      return Promise.reject(error);
    }
    if ((originalRequest.url || '').includes('/api/auth/refresh-token')) {
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    try {
      if (!refreshPromise) {
        refreshPromise = refreshMicrosoftToken().finally(() => {
          refreshPromise = null;
        });
      }

      await refreshPromise;
      return api(originalRequest);
    } catch (refreshError) {
      clearSessionAndRedirect();
      return Promise.reject(refreshError);
    }
  },
);

// Email endpoints
export const emailAPI = {
  listEmails: (params = {}) => api.get('/emails/', { params }),
  getCounts: () => api.get('/emails/stats/count'),
  getEmail: (id) => api.get(`/emails/${id}`),
  deleteEmail: (id) => api.delete(`/emails/${id}`),
  syncEmails: () => api.post('/emails/sync'),
  markAsRead: (id) => api.post(`/emails/${id}/mark-read`),
  sendReply: (id, content) => api.post(`/emails/${id}/send-reply`, { reply_content: content }),
};

// LLM endpoints
export const llmAPI = {
  generateReply: (payload) => api.post('/llm/generate-reply', payload, {
    timeout: Number.isFinite(LLM_REQUEST_TIMEOUT_MS) ? LLM_REQUEST_TIMEOUT_MS : 180000,
  }),
  checkStatus: () => api.get('/llm/status'),
  getModels: () => api.get('/llm/models'),
  getSettings: () => api.get('/llm/settings'),
  updateSettings: (payload) => api.put('/llm/settings', payload),
  resetPromptTemplate: () => api.post('/llm/settings/reset-prompt'),
};

// Smartsheet endpoints
export const smartsheetAPI = {
  getSettings: () => api.get('/smartsheet/settings'),
  updateSettings: (payload) => api.put('/smartsheet/settings', payload),
  disconnect: () => api.post('/smartsheet/disconnect'),
  syncContact: (email) => api.post('/smartsheet/sync-contact', { email }),
  getContacts: () => api.get('/smartsheet/contacts'),
  updateWorkflow: (emailId, status) => api.post('/smartsheet/update-workflow', { email_id: emailId, status }),
};

export const dashboardAPI = {
  getStats: (params = {}) => api.get('/dashboard/stats', { params }),
  getActivity: (offset = 0, limit = 20) => api.get('/dashboard/activity', { params: { offset, limit } }),
};

// Auth endpoints
export const authAPI = {
  getMicrosoft365LoginUrl: () => api.get('/api/auth/microsoft365/login'),
  pollAuth: (state) => api.get(`/api/auth/poll/${state}`),
  getCurrentUser: () => api.get('/api/auth/me'),
  getSystemInfo: () => api.get('/api/auth/system-info'),
  getSystemSettings: () => api.get('/api/auth/system-settings'),
  updateSystemSettings: (payload) => api.put('/api/auth/system-settings', payload),
  resetDefaults: () => api.post('/api/auth/settings/reset-defaults'),
  getProfile: () => api.get('/api/auth/profile'),
  updateProfile: (payload) => api.put('/api/auth/profile', payload),
  getEmailIntegration: () => api.get('/api/auth/email-integration'),
  updateEmailIntegration: (payload) => api.put('/api/auth/email-integration', payload),
  syncEmailIntegrationNow: () => api.post('/api/auth/email-integration/sync-now'),
  disconnectEmailIntegration: () => api.post('/api/auth/email-integration/disconnect'),
  logout: () => api.post('/api/auth/logout'),
  refreshToken: (refreshToken) => api.post('/api/auth/refresh-token', { microsoft_refresh_token: refreshToken }),
};

export default api;
