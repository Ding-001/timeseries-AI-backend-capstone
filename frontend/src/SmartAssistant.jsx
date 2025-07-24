import React, { useState, useEffect } from "react";
import "./AssistantWidget.css";
import { useUser } from "./UserContext";
import { getWeatherDataAPI, getToken } from "./api";

export default function AssistantWidget() {
  const [showDialog, setShowDialog] = useState(false);
  const [isClicked, setIsClicked] = useState(false);
  const [temperature, setTemperature] = useState(null);
  const [loading, setLoading] = useState(false);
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

  // 如果未登录，不显示助手
  if (!isLoggedIn) {
    return null;
  }

  return (
    <div className="assistant-container">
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
        className={`assistant-avatar ${isClicked ? "clicked" : ""}`}
        onClick={handleClick}
        onMouseEnter={() => setShowDialog(true)}
        onMouseLeave={() => setShowDialog(false)}
      >
        <img
          src={theme === "dark" ? "/cyberpunk-bear.png" : "/cyberpunk-bear-light.png"}
          alt="Assistant Bear"
          className="assistant-image"
        />
        {/* 其餘 ping/glow 同前 */}
      </div>
    </div>
  );
}

