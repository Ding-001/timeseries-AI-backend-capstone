import React, { createContext, useContext, useState, useEffect } from "react";
import { removeToken } from "./api";

const UserContext = createContext();

export const useUser = () => {
  const context = useContext(UserContext);
  if (!context) {
    throw new Error("useUser must be used within a UserProvider");
  }
  return context;
};

export const UserProvider = ({
  children,
  initialUser = null,
  initialDarkMode = true,
}) => {
  const [currentUser, setCurrentUser] = useState(initialUser);
  const [accounts, setAccounts] = useState([]);

  const [isDarkMode, setIsDarkMode] = useState(initialDarkMode);

  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [fileId, setFileId] = useState("");

  const toggleTheme = () => {
    setIsDarkMode((prev) => !prev);
  };

  const toggleSidebar = () => {
    setSidebarOpen((prev) => !prev);
  };

  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add("dark");
      document.body.classList.remove("light-mode");
    } else {
      document.documentElement.classList.remove("dark");
      document.body.classList.add("light-mode");
    }
  }, [isDarkMode]);

  const login = (user) => {
    setCurrentUser(user);
  };

  const logout = () => {
    setCurrentUser(null);
    removeToken(); // Clear saved token
    // Force page reload to ensure all state is cleared
    window.location.href = "/";
  };

  const addAccount = (account) => {
    setAccounts((prev) => [...prev, account]);
  };

  const findAccount = (email) => {
    return accounts.find((account) => account.email === email);
  };

  const removeAccount = (email) => {
    setAccounts((prev) => prev.filter((account) => account.email !== email));
    // If deleted user is current user, logout as well
    if (currentUser && currentUser.email === email) {
      logout();
    }
  };

  return (
    <UserContext.Provider
      value={{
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
        setFileId,
      }}
    >
      {children}
    </UserContext.Provider>
  );
};
