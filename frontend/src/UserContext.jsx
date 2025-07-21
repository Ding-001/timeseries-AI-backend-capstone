import React, { createContext, useContext, useState, useEffect } from 'react';
import { removeToken } from './api';

const UserContext = createContext();

export const useUser = () => {
  const context = useContext(UserContext);
  if (!context) {
    throw new Error('useUser must be used within a UserProvider');
  }
  return context;
};

export const UserProvider = ({ children }) => {
  const [currentUser, setCurrentUser] = useState(null);
  const [accounts, setAccounts] = useState([]);
  
  // 简化的主题状态管理 - 預設為 dark mode
  const [isDarkMode, setIsDarkMode] = useState(true);

  // Sidebar状态管理
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // 文件ID状态管理
  const [fileId, setFileId] = useState("");

  // 简单的深浅色切换
  const toggleTheme = () => {
    setIsDarkMode(prev => !prev);
  };

  // Sidebar切换
  const toggleSidebar = () => {
    setSidebarOpen(prev => !prev);
  };

  // 应用主题到HTML元素
  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
      document.body.classList.remove('light-mode');
    } else {
      document.documentElement.classList.remove('dark');
      document.body.classList.add('light-mode');
    }
  }, [isDarkMode]);

  const login = (user) => {
    setCurrentUser(user);
  };

  const logout = () => {
    setCurrentUser(null);
    removeToken(); // 清除保存的token
    // 强制重新加载页面以确保所有状态都被清理
    window.location.href = '/';
  };

  const addAccount = (account) => {
    setAccounts(prev => [...prev, account]);
  };

  const findAccount = (email) => {
    return accounts.find(account => account.email === email);
  };

  const removeAccount = (email) => {
    setAccounts(prev => prev.filter(account => account.email !== email));
    // 如果删除的是当前用户，同时登出
    if (currentUser && currentUser.email === email) {
      logout();
    }
  };

  return (
    <UserContext.Provider value={{
      currentUser,
      accounts,
      login,
      logout,
      addAccount,
      findAccount,
      removeAccount,
      isDarkMode,
      toggleTheme,
      sidebarOpen,
      toggleSidebar,
      fileId,
      setFileId
    }}>
      {children}
    </UserContext.Provider>
  );
}; 