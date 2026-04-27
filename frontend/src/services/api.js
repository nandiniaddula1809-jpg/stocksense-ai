import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000',
});

// Add Interceptor to attach token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authService = {
  login: (data) => api.post('/auth/login', data),
  signup: (data) => api.post('/auth/signup', data),
};

export const chatService = {
  sendMessage: (query) => api.post('/chat/query', { query }),
  getHistory: () => api.get('/chat/history'),
};

export const stockService = {
  getInfo: (symbol) => api.get(`/stocks/info/${symbol}`),
  getHistory: (symbol, period = '1y') => api.get(`/stocks/history/${symbol}?period=${period}`),
  getTrending: () => api.get('/stocks/trending'),
};

export default api;
