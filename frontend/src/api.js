// API configuration and common methods
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

// Get stored token (prioritize localStorage, fallback to sessionStorage)
const getToken = () => {
  return localStorage.getItem('access_token') || sessionStorage.getItem('access_token');
};

// Set token
const setToken = (token) => {
  sessionStorage.setItem('access_token', token);
  // Clear token from localStorage to avoid conflicts
  localStorage.removeItem('access_token');
};

// Remove token (remove from both storage locations)
const removeToken = () => {
  localStorage.removeItem('access_token');
  sessionStorage.removeItem('access_token');
};

// Remember email functionality
const getRememberedEmail = () => {
  return localStorage.getItem('remembered_email');
};

const setRememberedEmail = (email) => {
  localStorage.setItem('remembered_email', email);
};

const removeRememberedEmail = () => {
  localStorage.removeItem('remembered_email');
};

// Common API call method
const apiCall = async (endpoint, options = {}) => {
  const url = `${API_BASE_URL}${endpoint}`;
  const token = getToken();
  
  console.log('API Call:', {
    url,
    method: options.method || 'GET',
    hasToken: !!token,
    endpoint
  });
  
  const defaultHeaders = {
    'Content-Type': 'application/json',
  };
  
  // If there is a token, add Authorization header
  if (token) {
    defaultHeaders.Authorization = `Bearer ${token}`;
  }
  
  const config = {
    ...options,
    headers: {
      ...defaultHeaders,
      ...options.headers,
    },
  };
  
  try {
    const response = await fetch(url, config);
    
    console.log('API Response:', {
      status: response.status,
      statusText: response.statusText,
      url: response.url
    });
    
    // Handle authentication errors
    if (response.status === 401 || response.status === 403) {
      removeToken();
      throw new Error('Authentication failed, please login again');
    }
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      
      // For 404 errors, if the API is related to history, use a more friendly error message
      if (response.status === 404 && endpoint.includes('/history')) {
        console.log('History API not implemented yet');
        throw new Error('Not Found');
      }
      
      console.error('API Error:', errorData);
      
      // Better handle error messages
      let errorMessage = '';
      if (errorData.detail) {
        if (Array.isArray(errorData.detail)) {
          // Handle validation error arrays
          errorMessage = errorData.detail.map(err => `${err.loc?.join('.')} ${err.msg}`).join('; ');
        } else if (typeof errorData.detail === 'string') {
          errorMessage = errorData.detail;
        } else {
          errorMessage = JSON.stringify(errorData.detail);
        }
      } else {
        errorMessage = `HTTP error! status: ${response.status}`;
      }
      
      throw new Error(errorMessage);
    }
    
    const data = await response.json();
    console.log('API Success:', data);
    return data;
  } catch (error) {
    // Only show detailed logs for non-404 history errors
    if (!(error.message === 'Not Found' && endpoint.includes('/history'))) {
      console.error('API call failed:', {
        url,
        error: error.message,
        stack: error.stack
      });
    }
    throw error;
  }
};

// Login API    
export const loginAPI = async (email, password) => {
  const formData = new FormData();
  formData.append('username', email);
  formData.append('password', password);
  
  const response = await fetch(`${API_BASE_URL}/login/access-token`, {
    method: 'POST',
    body: formData,
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Login failed');
  }
  
  const data = await response.json();
  setToken(data.access_token);
  return data;
};

// Register API
export const registerAPI = async (email, password, fullName) => {
  const response = await fetch(`${API_BASE_URL}/users/signup`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      email: email,
      password: password,
      full_name: fullName
    }),
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Registration failed');
  }
  
  return await response.json();
};

// Upload sensor data
export const uploadSensorData = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  
  const token = getToken();
  if (!token) {
    throw new Error('Please login first');
  }
  
  const response = await fetch(`${API_BASE_URL}/data/upload/sensor-data`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
    },
    body: formData,
  });
  
  if (!response.ok) {
    if (response.status === 401 || response.status === 403) {
      removeToken();
      throw new Error('Authentication failed, please login again');
    }
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Upload failed');
  }
  
  return await response.json();
};

// Test connection
export const testConnection = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/utils/health-check/`);
    return response.ok;
  } catch (error) {
    return false;
  }
};

// Ask question API
export const askQuestionAPI = async (question, fileId, model = null) => {
  const token = getToken();
  if (!token) {
    throw new Error('Please login first');
  }
  
  const requestBody = {
    question: question,
    file_id: fileId
  };
  
  if (model) {
    requestBody.model = model;
  }
  
  const response = await fetch(`${API_BASE_URL}/question/ask`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(requestBody),
  });
  
  if (!response.ok) {
    if (response.status === 401 || response.status === 403) {
      removeToken();
      throw new Error('Authentication failed, please login again');
    }
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Question failed');
  }
  
  return await response.json();
};

// Get current user info API
export const getCurrentUserAPI = async () => {
  const token = getToken();
  if (!token) {
    throw new Error('Please login first');
  }
  
  const response = await fetch(`${API_BASE_URL}/users/me`, {
    method: 'GET',
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });
  
  if (!response.ok) {
    if (response.status === 401 || response.status === 403) {
      removeToken();
      throw new Error('Authentication failed, please login again');
    }
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to get user info');
  }
  
  return await response.json();
};

// Delete account API
export const deleteAccountAPI = async () => {
  const token = getToken();
  if (!token) {
    throw new Error('Please login first');
  }
  
  const response = await fetch(`${API_BASE_URL}/users/me`, {
    method: 'DELETE',
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });
  
  if (!response.ok) {
    if (response.status === 401 || response.status === 403) {
      removeToken();
      throw new Error('Authentication failed, please login again');
    }
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Delete account failed');
  }
  
  // Remove token after successful deletion
  removeToken();
  return await response.json();
};

// Update user info API
export const updateUserInfoAPI = async (userData) => {
  const token = getToken();
  if (!token) {
    throw new Error('Please login first');
  }
  
  const response = await fetch(`${API_BASE_URL}/users/me`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(userData),
  });
  
  if (!response.ok) {
    if (response.status === 401 || response.status === 403) {
      removeToken();
      throw new Error('Authentication failed, please login again');
    }
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to update user info');
  }
  
  return await response.json();
};

// Update password API
export const updatePasswordAPI = async (currentPassword, newPassword) => {
  const token = getToken();
  if (!token) {
    throw new Error('Please login first');
  }
  
  const response = await fetch(`${API_BASE_URL}/users/me/password`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  });
  
  if (!response.ok) {
    if (response.status === 401 || response.status === 403) {
      removeToken();
      throw new Error('Authentication failed, please login again');
    }
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to update password');
  }
  
  return await response.json();
};

// Get weather data API
export const getWeatherDataAPI = async (date = null) => {
  // If no date is provided, use today's date
  const dateStr = date || new Date().toISOString().split('T')[0];
  const params = `?date_str=${dateStr}`;
  return await apiCall(`/date-info/weather${params}`, {
    method: 'GET',
  });
};

// Get real-time IAQ prediction API
export const getRealtimeForecastAPI = async (hoursAhead = 1) => {
  return await apiCall(`/realtime-forecast/hourly?hours_ahead=${hoursAhead}`, {
    method: 'GET',
  });
};

// Get anomaly summary API
export const getAnomalySummaryAPI = async () => {
  return await apiCall('/realtime-forecast/anomalies/summary', {
    method: 'GET',
  });
};

// Get comprehensive date info API
export const getComprehensiveDateInfoAPI = async (date = null) => {
  // If no date is provided, use today's date
  const dateStr = date || new Date().toISOString().split('T')[0];
  const params = `?date_str=${dateStr}`;
  return await apiCall(`/date-info/comprehensive${params}`, {
    method: 'GET',
  });
};

// Password reset - send reset email API
export const passwordRecoveryAPI = async (email) => {
  const response = await fetch(`${API_BASE_URL}/password-recovery/${encodeURIComponent(email)}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to send password recovery email');
  }
  
  return await response.json();
};

// Password reset - reset password API
export const resetPasswordAPI = async (token, newPassword) => {
  const response = await fetch(`${API_BASE_URL}/reset-password/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      token: token,
      new_password: newPassword
    }),
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to reset password');
  }
  
  return await response.json();
};

    // Get sensor data API
export const getSensorDataAPI = async (params = {}) => {
  const { space, metric, start_time, end_time, limit = 100 } = params;
  
  const queryParams = new URLSearchParams();
  if (space) queryParams.append('space', space);
  if (metric) queryParams.append('metric', metric);
  if (start_time) queryParams.append('start_time', start_time);
  if (end_time) queryParams.append('end_time', end_time);
  queryParams.append('limit', limit.toString());
  
  const queryString = queryParams.toString();
  const endpoint = `/data/sensor-data${queryString ? `?${queryString}` : ''}`;
  
  return await apiCall(endpoint, {
    method: 'GET',
  });
};



// Get sensor data stats API
export const getSensorDataStatsAPI = async () => {
  return await apiCall('/data/sensor-data/stats', {
    method: 'GET',
  });
};

export const getChatHistoryAPI = async (page = 1, size = 20, search = null) => {
  const params = new URLSearchParams({
    page: page.toString(),
    size: size.toString()
  });
  
  if (search) {
    params.append('search', search);
  }
  
  const endpoint = `/history/?${params.toString()}`;
  console.log('Calling history API:', {
    endpoint,
    fullUrl: `${API_BASE_URL}${endpoint}`,
    hasToken: !!getToken()
  });
  
  return await apiCall(endpoint, {
    method: 'GET',
  });
};

export const createChatHistoryAPI = async (question, answer) => {
  const params = new URLSearchParams({
    question: question,
    answer: answer
  });
  
  const endpoint = `/history/?${params.toString()}`;
  
  return await apiCall(endpoint, {
    method: 'POST',
  });
};


export const deleteChatHistoryAPI = async (historyId) => {
  return await apiCall(`/history/${historyId}`, {
    method: 'DELETE',
  });
};

// Batch delete chat history
export const batchDeleteChatHistoryAPI = async (historyIds) => {
  return await apiCall('/history/batch', {
    method: 'DELETE',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ history_ids: historyIds }),
  });
};

// Clear all chat history
export const clearAllChatHistoryAPI = async () => {
  console.log('Calling clear all chat history API...');
  
  const token = getToken();
  console.log('Token for clear all:', !!token);
  
  if (!token) {
    throw new Error('Please login first');
  }
  
  const endpoint = '/history/clear-all?confirm=true';
  console.log('Clear all endpoint:', endpoint);
  
  return await apiCall(endpoint, {
    method: 'DELETE',
  });
};

// Export all functions
export { getToken, setToken, removeToken, getRememberedEmail, setRememberedEmail, removeRememberedEmail }; 