// API配置和通用方法
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

// 获取存储的token (优先从localStorage获取，如果没有则从sessionStorage获取)
const getToken = () => {
  return localStorage.getItem('access_token') || sessionStorage.getItem('access_token');
};

// 设置token (暂时都存储在sessionStorage中，不再基于rememberMe)
const setToken = (token) => {
  sessionStorage.setItem('access_token', token);
  // 清除localStorage中的token以避免冲突
  localStorage.removeItem('access_token');
};

// 移除token (从两个存储位置都移除)
const removeToken = () => {
  localStorage.removeItem('access_token');
  sessionStorage.removeItem('access_token');
};

// 记住邮箱功能
const getRememberedEmail = () => {
  return localStorage.getItem('remembered_email');
};

const setRememberedEmail = (email) => {
  localStorage.setItem('remembered_email', email);
};

const removeRememberedEmail = () => {
  localStorage.removeItem('remembered_email');
};

// 通用API调用方法
const apiCall = async (endpoint, options = {}) => {
  const url = `${API_BASE_URL}${endpoint}`;
  const token = getToken();
  
  const defaultHeaders = {
    'Content-Type': 'application/json',
  };
  
  // 如果有token，添加Authorization头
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
    
    // 处理认证错误
    if (response.status === 401 || response.status === 403) {
      removeToken();
      throw new Error('Authentication failed, please login again');
    }
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
    }
    
    return await response.json();
  } catch (error) {
    console.error('API call failed:', error);
    throw error;
  }
};

// 登录API (修改为只处理token，邮箱记住功能单独处理)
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

// 注册API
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

// 上传传感器数据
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

// 测试连接
export const testConnection = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/utils/health-check/`);
    return response.ok;
  } catch (error) {
    return false;
  }
};

// 提问API
export const askQuestionAPI = async (question, fileId, model = null) => {
  const token = getToken();
  if (!token) {
    throw new Error('Please login first');
  }
  
  const requestBody = {
    question: question,
    file_id: fileId
  };
  
  // 如果有選擇模型，則加入到請求中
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

// 獲取當前用戶資訊API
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

// 刪除帳戶API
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
  
  // 刪除成功後移除token
  removeToken();
  return await response.json();
};

// 获取天气数据API
export const getWeatherDataAPI = async (date = null) => {
  // 如果没有提供日期，使用今天的日期
  const dateStr = date || new Date().toISOString().split('T')[0];
  const params = `?date_str=${dateStr}`;
  return await apiCall(`/date-info/weather${params}`, {
    method: 'GET',
  });
};

// 获取实时IAQ预测API
export const getRealtimeForecastAPI = async (hoursAhead = 1) => {
  return await apiCall(`/realtime-forecast/hourly?hours_ahead=${hoursAhead}`, {
    method: 'GET',
  });
};

// 获取异常汇总API
export const getAnomalySummaryAPI = async () => {
  return await apiCall('/realtime-forecast/anomalies/summary', {
    method: 'GET',
  });
};

// 获取日期综合信息API
export const getComprehensiveDateInfoAPI = async (date = null) => {
  // 如果没有提供日期，使用今天的日期
  const dateStr = date || new Date().toISOString().split('T')[0];
  const params = `?date_str=${dateStr}`;
  return await apiCall(`/date-info/comprehensive${params}`, {
    method: 'GET',
  });
};

// 密码重置 - 发送重置邮件API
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

// 密码重置 - 重置密码API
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

// 获取传感器数据API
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



// 获取传感器数据统计API
export const getSensorDataStatsAPI = async () => {
  return await apiCall('/data/sensor-data/stats', {
    method: 'GET',
  });
};

// 导出所有功能
export { getToken, setToken, removeToken, getRememberedEmail, setRememberedEmail, removeRememberedEmail }; 