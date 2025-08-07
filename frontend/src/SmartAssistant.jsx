import React, { useState, useEffect } from "react";
import "./AssistantWidget.css";
import { useUser } from "./UserContext";
import { getWeatherDataAPI, getToken } from "./api";

export default function AssistantWidget() {
  const [showDialog, setShowDialog] = useState(false);
  const [isClicked, setIsClicked] = useState(false);
  const [temperature, setTemperature] = useState(null);
  const [loading, setLoading] = useState(false);
  // 根据屏幕尺寸计算初始位置
  const getElementSize = () => {
    const width = window.innerWidth;
    if (width <= 480) return 96; // 6rem
    if (width <= 640) return 112; // 7rem
    if (width <= 768) return 128; // 8rem
    if (width <= 1024) return 160; // 10rem
    return 192; // 12rem
  };
  
  // 计算默认位置
  const getDefaultPosition = () => {
    const size = getElementSize();
    return { 
      x: window.innerWidth - size - 20, 
      y: window.innerHeight - size - 20 
    };
  };
  
  const [position, setPosition] = useState(getDefaultPosition);
  const [lastWindowSize, setLastWindowSize] = useState({
    width: window.innerWidth,
    height: window.innerHeight
  });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const { isDarkMode } = useUser();
  const theme = isDarkMode ? "dark" : "light";
  
  // 检查是否已登录
  const isLoggedIn = !!getToken();

  // 获取实时天气数据
  useEffect(() => {
    // 只有登录后才获取天气数据
    if (!isLoggedIn) return;
    
    const fetchWeatherData = async () => {
      try {
        setLoading(true);
        const data = await getWeatherDataAPI();
        console.log("Weather API response:", data); // 调试信息
        
        if (data && data.temperature !== undefined) {
          setTemperature(Math.round(data.temperature));
        } else {
          console.warn("Temperature field not found in response");
          // 如果没有温度数据，保持null，显示"--"
          setTemperature(null);
        }
      } catch (error) {
        console.error("Failed to fetch weather data:", error);
        // 如果API失败，保持null，显示"--"
        setTemperature(null);
      } finally {
        setLoading(false);
      }
    };

    fetchWeatherData();
    // 每10分钟更新一次天气数据
    const interval = setInterval(fetchWeatherData, 10 * 60 * 1000);
    
    return () => clearInterval(interval);
  }, [isLoggedIn]);

  const handleClick = () => {
    setIsClicked(true);
    setShowDialog(true);
    setTimeout(() => setIsClicked(false), 200);
  };

  const resetPosition = () => {
    setPosition(getDefaultPosition());
  };

  const handleMouseDown = (e) => {
    e.preventDefault();
    setIsDragging(true);
    setDragStart({
      x: e.clientX - position.x,
      y: e.clientY - position.y
    });
  };

  const handleMouseMove = (e) => {
    if (isDragging) {
      const newX = e.clientX - dragStart.x;
      const newY = e.clientY - dragStart.y;
      
      // 动态获取元素尺寸
      const elementSize = getElementSize();
      
      // 计算边界
      const maxX = window.innerWidth - elementSize;
      const maxY = window.innerHeight - elementSize;
      
      // 限制在屏幕内
      setPosition({
        x: Math.max(0, Math.min(newX, maxX)),
        y: Math.max(0, Math.min(newY, maxY))
      });
    }
  };

  const handleMouseUp = () => {
    setIsDragging(false);
  };

  useEffect(() => {
    if (isDragging) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
      return () => {
        document.removeEventListener('mousemove', handleMouseMove);
        document.removeEventListener('mouseup', handleMouseUp);
      };
    }
  }, [isDragging, dragStart]);

  // 监听窗口大小变化，确保元素保持在屏幕内
  useEffect(() => {
    const handleResize = () => {
      const currentWindowSize = {
        width: window.innerWidth,
        height: window.innerHeight
      };
      
      // 计算窗口大小变化百分比
      const widthChangePercent = Math.abs(currentWindowSize.width - lastWindowSize.width) / lastWindowSize.width;
      const heightChangePercent = Math.abs(currentWindowSize.height - lastWindowSize.height) / lastWindowSize.height;
      
      // 如果窗口大小变化超过20%，重置到默认位置（比如F12开发者工具打开/关闭）
      if (widthChangePercent > 0.2 || heightChangePercent > 0.2) {
        setPosition(getDefaultPosition());
      } else {
        // 小幅度变化时，保持位置但确保在边界内
        setPosition(prev => {
          const elementSize = getElementSize();
          const maxX = window.innerWidth - elementSize;
          const maxY = window.innerHeight - elementSize;
          
          // 如果当前位置超出新的屏幕边界，重置到默认位置
          if (prev.x > maxX || prev.y > maxY) {
            return getDefaultPosition();
          }
          
          // 否则保持在当前位置，但确保不超出边界
          return {
            x: Math.max(0, Math.min(prev.x, maxX)),
            y: Math.max(0, Math.min(prev.y, maxY))
          };
        });
      }
      
      // 更新上次窗口大小
      setLastWindowSize(currentWindowSize);
    };

    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [lastWindowSize]);

  // 如果未登录，不显示助手
  if (!isLoggedIn) {
    return null;
  }

  return (
    <div 
      className="assistant-container" 
      style={{ 
        left: `${position.x}px`, 
        top: `${position.y}px`,
        right: 'auto',
        bottom: 'auto'
      }}
    >
      {showDialog && (
        <div className="assistant-dialog">
          <div className="dialog-content">
            <div className="dialog-header">
              <span>Outside Temperature</span>
            </div>
            <div className="dialog-temp">
              {loading ? "..." : temperature !== null ? `${temperature}°C` : "--"}
            </div>
          </div>
          <div className="dialog-arrow" />
        </div>
      )}

      <div
        className={`assistant-avatar ${isClicked ? "clicked" : ""} ${isDragging ? "dragging" : ""}`}
        style={{ cursor: isDragging ? 'grabbing' : 'grab' }}
        draggable={false}
      >
        <img
          src={theme === "dark" ? "/cyberpunk-bear.png" : "/cyberpunk-bear-light.png"}
          alt="Assistant Bear"
          className="assistant-image"
          draggable={false}
        />
        {/* 点击区域掩码 - 只在中心区域响应点击 */}
        <div
          className="assistant-click-mask"
          onClick={handleClick}
          onDoubleClick={resetPosition}
          onMouseDown={handleMouseDown}
          onMouseEnter={() => !isDragging && setShowDialog(true)}
          onMouseLeave={() => setShowDialog(false)}
          title="Click for weather info, double-click to reset position"
        />
      </div>
    </div>
  );
}

