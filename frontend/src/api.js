// API配置和通用方法
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

// 获取存储的token
const getToken = () => {
  return localStorage.getItem('access_token');
};

// 设置token
const setToken = (token) => {
  localStorage.setItem('access_token', token);
};

// 移除token
const removeToken = () => {
  localStorage.removeItem('access_token');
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

// 登录API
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

// 导出token管理方法
export { getToken, setToken, removeToken }; 