/**
 * Policy Info Website for Banking Clients
 * API Client & Network Service Layer (api.js)
 */

const API_BASE_URL = (typeof window !== 'undefined' && window.location && (window.location.port === '5000' || (window.location.origin && window.location.origin.includes(':5000'))))
  ? ''
  : 'http://127.0.0.1:5000';

/**
 * Base API Request Handler
 * @param {string} endpoint - API path (e.g. '/api/auth/login')
 * @param {object} options - Fetch options (method, headers, body)
 * @returns {Promise<object>} Standard API response envelope { success, message, data, error }
 */
async function apiRequest(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint.startsWith('/') ? endpoint : '/' + endpoint}`;
  
  const headers = {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
    ...(options.headers || {})
  };

  // Attach Bearer Token if present
  const token = localStorage.getItem('auth_token');
  if (token && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const config = {
    ...options,
    headers
  };

  if (config.body && typeof config.body === 'object' && !(config.body instanceof FormData)) {
    config.body = JSON.stringify(config.body);
  }

  try {
    const response = await fetch(url, config);
    let data;
    try {
      data = await response.json();
    } catch (parseErr) {
      data = {
        success: response.ok,
        message: response.statusText || 'Operation completed with no response body.',
        data: null,
        error: response.ok ? null : 'PARSE_ERROR'
      };
    }

    // Auto-handle 401 Unauthorized
    if (response.status === 401) {
      // Don't auto-redirect if checking health or on login/register/index page
      const currentPath = window.location.pathname.toLowerCase();
      const isPublicPage = currentPath.endsWith('index.html') || 
                           currentPath.endsWith('login.html') || 
                           currentPath.endsWith('register.html') ||
                           currentPath === '/' ||
                           currentPath.endsWith('/');

      if (!isPublicPage && !endpoint.includes('/login')) {
        localStorage.removeItem('auth_token');
        localStorage.removeItem('user_info');
        console.warn('Session expired or unauthorized. Redirecting to login.');
        // Redirect to login based on portal
        let redirectTarget = '/login.html';
        if (currentPath.includes('/employee/')) redirectTarget = '/employee/login.html';
        else if (currentPath.includes('/admin/')) redirectTarget = '/admin/login.html';
        window.location.href = redirectTarget;
      }
    }

    return data;
  } catch (networkError) {
    console.error(`Network Error calling ${endpoint}:`, networkError);
    return {
      success: false,
      message: 'Unable to connect to the banking backend server. Please verify the Flask server is running at ' + API_BASE_URL,
      data: null,
      error: 'NETWORK_ERROR'
    };
  }
}

/**
 * High-level API Service Object
 */
const api = {
  // Base request
  request: apiRequest,

  // Health
  checkHealth: () => apiRequest('/api/health'),

  // Authentication
  auth: {
    register: (userData) => apiRequest('/api/auth/register', { method: 'POST', body: userData }),
    login: (credentials) => apiRequest('/api/auth/login', { method: 'POST', body: credentials }),
    logout: () => apiRequest('/api/auth/logout', { method: 'POST' }),
    me: () => apiRequest('/api/auth/me', { method: 'GET' })
  },

  // Policies
  policies: {
    getAll: (params = {}) => {
      const query = new URLSearchParams(params).toString();
      return apiRequest(`/api/policies${query ? '?' + query : ''}`, { method: 'GET' });
    },
    getBanks: () => apiRequest('/api/policies/banks', { method: 'GET' }),
    search: (params = {}) => {
      const query = new URLSearchParams(params).toString();
      return apiRequest(`/api/policies/search${query ? '?' + query : ''}`, { method: 'GET' });
    },
    getById: (id) => apiRequest(`/api/policies/${id}`, { method: 'GET' }),
    select: (id, notes = '') => apiRequest(`/api/policies/${id}/select`, { method: 'POST', body: { client_notes: notes } })
  },

  // Client Portal
  client: {
    getDashboard: () => apiRequest('/api/client/dashboard', { method: 'GET' }),
    getProfile: () => apiRequest('/api/client/profile', { method: 'GET' }),
    updateProfile: (profileData) => apiRequest('/api/client/profile', { method: 'PUT', body: profileData }),
    getMyPolicies: () => apiRequest('/api/client/my-policies', { method: 'GET' }),
    getActivities: () => apiRequest('/api/client/activities', { method: 'GET' })
  },

  // Policy Selections & Comparisons
  selections: {
    select: (policyId, notes = '') => apiRequest('/api/selections', { method: 'POST', body: { policy_id: policyId, client_notes: notes } }),
    getMySelections: () => apiRequest('/api/selections/my-policies', { method: 'GET' }),
    unselect: (selectionId) => apiRequest(`/api/selections/${selectionId}`, { method: 'DELETE' }),
    compare: (policyIds) => apiRequest('/api/selections/compare', { method: 'POST', body: { policy_ids: policyIds } }),
    getRecommendations: () => apiRequest('/api/selections/recommendations', { method: 'GET' })
  },

  // Ratings & Reviews
  ratings: {
    submit: (policyId, score) => apiRequest('/api/ratings', { method: 'POST', body: { policy_id: policyId, score: score, rating_score: score } }),
    getByPolicy: (policyId) => apiRequest(`/api/ratings/${policyId}`, { method: 'GET' })
  },
  reviews: {
    submit: (reviewData) => {
      const text = reviewData.review_text || reviewData.comments || '';
      const payload = {
        ...reviewData,
        score: reviewData.score || reviewData.rating_score,
        rating_score: reviewData.rating_score || reviewData.score,
        review_title: reviewData.review_title || (text.length > 40 ? text.substring(0, 40) + '...' : text) || 'Client Feedback'
      };
      return apiRequest('/api/reviews', { method: 'POST', body: payload });
    },
    getByPolicy: (policyId) => apiRequest(`/api/reviews/policy/${policyId}`, { method: 'GET' }),
    getMyReviews: () => apiRequest('/api/reviews/my', { method: 'GET' }),
    getAdminQueue: () => apiRequest('/api/reviews/admin', { method: 'GET' }),
    updateStatus: (reviewId, status) => apiRequest(`/api/reviews/${reviewId}/status`, { method: 'PUT', body: { status } })
  },

  // Employee Portal
  employee: {
    login: (credentials) => apiRequest('/api/employee/login', { method: 'POST', body: credentials }),
    getProfile: () => apiRequest('/api/employee/profile', { method: 'GET' }),
    getDashboard: () => apiRequest('/api/employee/dashboard', { method: 'GET' }),
    getPolicies: () => apiRequest('/api/employee/policies', { method: 'GET' }),
    createPolicy: (policyData) => apiRequest('/api/employee/policies', { method: 'POST', body: policyData }),
    updatePolicy: (id, policyData) => apiRequest(`/api/employee/policies/${id}`, { method: 'PUT', body: policyData }),
    deletePolicy: (id) => apiRequest(`/api/employee/policies/${id}`, { method: 'DELETE' }),
    getActivity: () => apiRequest('/api/employee/activity', { method: 'GET' }),
    getAnalytics: () => apiRequest('/api/employee/analytics/policies', { method: 'GET' }),
    logout: () => apiRequest('/api/employee/logout', { method: 'POST' })
  },

  // Administrator Portal
  admin: {
    getDashboard: () => apiRequest('/api/admin/dashboard', { method: 'GET' }),
    getStatistics: () => apiRequest('/api/admin/statistics', { method: 'GET' }),
    getClients: () => apiRequest('/api/admin/clients', { method: 'GET' }),
    updateClientStatus: (clientId, status) => apiRequest(`/api/admin/clients/${clientId}/status`, { method: 'PUT', body: { status } }),
    getEmployees: () => apiRequest('/api/admin/employees', { method: 'GET' }),
    createEmployee: (empData) => apiRequest('/api/admin/employees', { method: 'POST', body: empData }),
    updateEmployeeStatus: (empId, status) => apiRequest(`/api/admin/employees/${empId}/status`, { method: 'PUT', body: { status } }),
    getBanks: () => apiRequest('/api/admin/banks', { method: 'GET' }),
    getReports: () => apiRequest('/api/admin/reports', { method: 'GET' }),
    getAnalytics: () => apiRequest('/api/admin/analytics/policies', { method: 'GET' })
  },

  // System Activity
  activity: {
    getLogs: (params = {}) => {
      const query = new URLSearchParams(params).toString();
      return apiRequest(`/api/activity${query ? '?' + query : ''}`, { method: 'GET' });
    }
  },

  // AI Chatbot
  chatbot: {
    sendMessage: (query, policyId = null) => apiRequest('/api/chatbot/message', { method: 'POST', body: { query, policy_id: policyId } }),
    getHistory: () => apiRequest('/api/chatbot/history', { method: 'GET' })
  }
};

window.api = api;
