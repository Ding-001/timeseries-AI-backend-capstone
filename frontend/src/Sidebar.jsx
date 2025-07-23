import { useNavigate } from "react-router-dom";
import { useState, useRef } from "react";
import {
  FiUser,
  FiUpload,
  FiLogOut,
  FiHelpCircle,
  FiClock,
  FiMenu,
  FiMoon,
  FiSun,
} from "react-icons/fi";
import { useUser } from "./UserContext";

export default function Sidebar() {
  const navigate = useNavigate();
  const { isDarkMode, toggleTheme, sidebarOpen, toggleSidebar, logout } = useUser();
  const menuIconRef = useRef(null);

  // 菜單內容
  const menu = [
    { label: "User setting", icon: <FiUser />, onClick: () => navigate("/user") },
    { label: "Upload data", icon: <FiUpload />, onClick: () => navigate("/upload") },
    {
      label: "Ask Question",
      icon: <FiHelpCircle />,
      onClick: () => navigate("/ask"),
    },
    { label: "History", icon: <FiClock />, onClick: () => {} },
  ];

  return (
    <div
      className="transition-all duration-500 ease-in-out min-h-screen flex flex-col overflow-hidden"
      style={{
        width: sidebarOpen ? '200px' : '56px', // 折叠时更窄
        backgroundColor: isDarkMode ? '#1f2937' : '#e8ebfc'
      }}
    >
      <div
        className={`${
          !sidebarOpen ? "w-[26px]" : ""
        } h-[50px] flex items-center justify-end pr-[3px]`}
      >
        <button
          onClick={() => {
            toggleSidebar();
            // 强制触发动画
            if (menuIconRef.current) {
              const currentRotation = sidebarOpen ? 0 : 90;
              menuIconRef.current.style.transform = `rotate(${currentRotation}deg)`;
            }
          }}
          className="rounded-full w-[50px] h-[30px] flex items-center justify-center shadow text-black dark:text-gray-100 transition-all duration-300 hover:scale-110"
          style={{ 
            zIndex: 2,
            backgroundColor: isDarkMode ? '#374151' : '#aab4f8',
            borderColor: isDarkMode ? '#4b5563' : '#aab4f8',
            border: '1px solid'
          }}
          tabIndex={0}
        >
          <FiMenu 
            ref={menuIconRef}
            size={22} 
            style={{
              transformOrigin: 'center',
              transition: 'transform 500ms ease-in-out'
            }}
          />
        </button>
      </div>
      <div className="flex-1 mt-[56px]">
        {menu.map((item) => (
          <div
            key={item.label}
            className={`flex items-center gap-[12px] px-[16px] py-[20px] cursor-pointer transition-all duration-300 text-black dark:text-gray-100 hover:scale-105`}
            style={{
              ':hover': {
                backgroundColor: isDarkMode ? '#374151' : '#d6dafb'
              }
            }}
            onMouseEnter={(e) => {
              e.target.style.backgroundColor = isDarkMode ? '#374151' : '#d6dafb';
            }}
            onMouseLeave={(e) => {
              e.target.style.backgroundColor = 'transparent';
            }}
            onClick={item.onClick}
            tabIndex={0}
          >
            <div className="min-w-[24px] flex justify-center">
              {item.icon}
            </div>
            <span
              className={`text-lg whitespace-nowrap transition-all duration-300 ${
                sidebarOpen 
                  ? 'opacity-100 translate-x-0' 
                  : 'opacity-0 -translate-x-4 pointer-events-none'
              }`}
              style={{ fontFamily: "'Comic Sans MS', cursive" }}
            >
              {item.label}
            </span>
          </div>
        ))}
        
        {/* 主题切换按钮 */}
        <div
          className={`flex items-center gap-[12px] px-[16px] py-[20px] cursor-pointer transition-all duration-300 text-black dark:text-gray-100 hover:scale-105`}
          onMouseEnter={(e) => {
            e.target.style.backgroundColor = isDarkMode ? '#374151' : '#d6dafb';
          }}
          onMouseLeave={(e) => {
            e.target.style.backgroundColor = 'transparent';
          }}
          onClick={toggleTheme}
          tabIndex={0}
        >
          <div className="min-w-[24px] flex justify-center">
            {isDarkMode ? <FiSun /> : <FiMoon />}
          </div>
          <span
            className={`text-lg whitespace-nowrap transition-all duration-300 ${
              sidebarOpen 
                ? 'opacity-100 translate-x-0' 
                : 'opacity-0 -translate-x-4 pointer-events-none'
            }`}
            style={{ fontFamily: "'Comic Sans MS', cursive" }}
          >
            {isDarkMode ? "Light Mode" : "Dark Mode"}
          </span>
        </div>
      </div>
      <div className="mb-[20px] px-[16px]">
        <div
          className="flex items-center gap-[12px] cursor-pointer text-black dark:text-gray-100 hover:text-red-500 dark:hover:text-red-400 py-[12px] transition-all duration-300 hover:scale-105"
          onClick={() => {
            logout(); // 清除用户状态和token，并自动跳转到登录页面
          }}
          tabIndex={0}
        >
          <div className="min-w-[24px] flex justify-center">
            <FiLogOut />
          </div>
          <span
            className={`text-lg whitespace-nowrap transition-all duration-300 ${
              sidebarOpen 
                ? 'opacity-100 translate-x-0' 
                : 'opacity-0 -translate-x-4 pointer-events-none'
            }`}
            style={{ fontFamily: "'Comic Sans MS', cursive" }}
          >
            Log out
          </span>
        </div>
      </div>
    </div>
  );
}
