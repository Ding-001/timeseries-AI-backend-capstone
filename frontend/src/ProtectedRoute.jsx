import { Navigate, useLocation } from 'react-router-dom';
import { getToken } from './api';
import { useUser } from './UserContext';
import { useEffect } from 'react';

// 路由保护组件
const ProtectedRoute = ({ children }) => {
  const { currentUser } = useUser();
  const token = getToken();
  const location = useLocation();
  
  // 检查用户是否已认证
  const isAuthenticated = () => {
    // 如果有后端token，说明使用BackendAPI认证
    if (token) {
      return true;
    }
    
    // 如果有本地用户状态，说明使用Frontend Local Account认证
    if (currentUser) {
      return true;
    }
    
    // 都没有，说明未认证
    return false;
  };
  
  // 记录未授权的访问尝试
  useEffect(() => {
    if (!isAuthenticated()) {
      console.warn(`Unauthorized access attempt to: ${location.pathname}`);
    }
  }, [location.pathname]);
  
  // 如果未认证，重定向到登录页面
  if (!isAuthenticated()) {
    return <Navigate to="/" replace state={{ from: location }} />;
  }
  
  // 如果已认证，渲染受保护的组件
  return children;
};

export default ProtectedRoute; 