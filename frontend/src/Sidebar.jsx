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
  FiCalendar,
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
    { label: "Room Booking", icon: <FiCalendar />, onClick: () => navigate("/booking") },
    { label: "History", icon: <FiClock />, onClick: () => {} },
  ];

  return (
    <div
      className="transition-all duration-500 ease-in-out min-h-screen flex flex-col overflow-hidden tech-glass-card relative"
      style={{
        width: sidebarOpen ? '200px' : '56px',
        borderRight: '1px solid rgba(6, 182, 212, 0.3)',
        backdropFilter: 'blur(16px)',
        WebkitBackdropFilter: 'blur(16px)',
      }}
    >
      {/* 科技感邊框動畫 */}
      <div className="absolute inset-0 tech-border rounded-none pointer-events-none"></div>
      
      <div
        className={`${
          !sidebarOpen ? "w-[26px]" : ""
        } h-[50px] flex items-center justify-end pr-[3px] relative z-10`}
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
          className="rounded-full w-[50px] h-[30px] flex items-center justify-center tech-button transition-all duration-300 hover:scale-110 tech-glow"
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
      
      <div className="flex-1 mt-[56px] relative z-10">
        {menu.map((item, index) => (
          <div
            key={item.label}
            className={`flex items-center gap-[12px] px-[16px] py-[20px] cursor-pointer transition-all duration-300 text-tech-cyan-400 hover:text-tech-cyan-300 hover:scale-105 relative group`}
            onClick={item.onClick}
            tabIndex={0}
            style={{
              animationDelay: `${index * 0.1}s`,
            }}
          >
            {/* 懸浮效果背景 */}
            <div className="absolute inset-0 bg-tech-cyan-400/10 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity duration-300 tech-glow"></div>
            
            <div className="min-w-[24px] flex justify-center relative z-10 tech-pulse">
              {item.icon}
            </div>
            <span
              className={`text-lg whitespace-nowrap transition-all duration-300 relative z-10 ${
                sidebarOpen 
                  ? 'opacity-100 translate-x-0' 
                  : 'opacity-0 -translate-x-4 pointer-events-none'
              }`}
              style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
            >
              {item.label}
            </span>
          </div>
        ))}
        
        {/* 主题切换按钮 */}
        <div
          className={`flex items-center gap-[12px] px-[16px] py-[20px] cursor-pointer transition-all duration-300 text-tech-cyan-400 hover:text-tech-cyan-300 hover:scale-105 relative group`}
          onClick={toggleTheme}
          tabIndex={0}
        >
          {/* 懸浮效果背景 */}
          <div className="absolute inset-0 bg-tech-cyan-400/10 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity duration-300 tech-glow"></div>
          
          <div className="min-w-[24px] flex justify-center relative z-10 tech-pulse">
            {isDarkMode ? <FiSun /> : <FiMoon />}
          </div>
          <span
            className={`text-lg whitespace-nowrap transition-all duration-300 relative z-10 ${
              sidebarOpen 
                ? 'opacity-100 translate-x-0' 
                : 'opacity-0 -translate-x-4 pointer-events-none'
            }`}
            style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
          >
            {isDarkMode ? "Light Mode" : "Dark Mode"}
          </span>
        </div>
      </div>
      
      <div className="mb-[20px] px-[16px] relative z-10">
        <div
          className="flex items-center gap-[12px] cursor-pointer text-tech-cyan-400 hover:text-red-400 py-[12px] transition-all duration-300 hover:scale-105 relative group"
          onClick={() => {
            logout(); // 清除用户状态和token，并自动跳转到登录页面
          }}
          tabIndex={0}
        >
          {/* 懸浮效果背景 */}
          <div className="absolute inset-0 bg-red-400/10 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity duration-300 tech-glow"></div>
          
          <div className="min-w-[24px] flex justify-center relative z-10 tech-pulse">
            <FiLogOut />
          </div>
          <span
            className={`text-lg whitespace-nowrap transition-all duration-300 relative z-10 ${
              sidebarOpen 
                ? 'opacity-100 translate-x-0' 
                : 'opacity-0 -translate-x-4 pointer-events-none'
            }`}
            style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
          >
            Log out
          </span>
        </div>
      </div>
    </div>
  );
}
