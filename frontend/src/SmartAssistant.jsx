import React, { useState, useEffect, useRef } from "react";
import "./AssistantWidget.css";
import { useUser } from "./UserContext";
import { getWeatherDataAPI, getToken } from "./api";

// Date-info API functions
const getComprehensiveData = async (dateStr) => {
  try {
    const response = await fetch(`http://localhost:8000/api/v1/date-info/comprehensive?date_str=${dateStr}`);
    if (!response.ok) throw new Error('Failed to fetch comprehensive data');
    return await response.json();
  } catch (error) {
    console.error('Error fetching comprehensive data:', error);
    return null;
  }
};

const getWeatherData = async (dateStr) => {
  try {
    const response = await fetch(`http://localhost:8000/api/v1/date-info/weather?date_str=${dateStr}`);
    if (!response.ok) throw new Error('Failed to fetch weather data');
    return await response.json();
  } catch (error) {
    console.error('Error fetching weather data:', error);
    return null;
  }
};

const getHolidayData = async (dateStr) => {
  try {
    const response = await fetch(`http://localhost:8000/api/v1/date-info/holiday?date_str=${dateStr}`);
    if (!response.ok) throw new Error('Failed to fetch holiday data');
    return await response.json();
  } catch (error) {
    console.error('Error fetching holiday data:', error);
    return null;
  }
};

const getAcademicData = async (dateStr) => {
  try {
    const response = await fetch(`http://localhost:8000/api/v1/date-info/academic?date_str=${dateStr}`);
    if (!response.ok) throw new Error('Failed to fetch academic data');
    return await response.json();
  } catch (error) {
    console.error('Error fetching academic data:', error);
    return null;
  }
};

export default function AssistantWidget() {
  const [showDialog, setShowDialog] = useState(false);
  const [isClicked, setIsClicked] = useState(false);
  const [temperature, setTemperature] = useState(null);
  const [weatherData, setWeatherData] = useState(null); // 存储完整的天气数据
  const [loading, setLoading] = useState(false);
  const [showChat, setShowChat] = useState(false);
  const [isMinimized, setIsMinimized] = useState(false);
  const [dialogPinned, setDialogPinned] = useState(false); // 控制提示框是否固定显示
  const [dialogExpanded, setDialogExpanded] = useState(false); // 控制提示框是否展开显示所有信息
  const [messages, setMessages] = useState([
    { id: 1, type: 'bot', content: 'Hello! I can help you with weather, holidays, and academic calendar information. Try asking me about the weather today or any specific date!' }
  ]);
  const [inputValue, setInputValue] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef(null);
  
  // 获取时间段的问候语
  const getTimeGreeting = () => {
    const hour = new Date().getHours();
    if (hour >= 5 && hour < 12) return "Good morning";
    if (hour >= 12 && hour < 17) return "Good afternoon";
    if (hour >= 17 && hour < 21) return "Good evening";
    return "Good night";
  };
  
  const [greeting, setGreeting] = useState(getTimeGreeting());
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

  // 获取天气状况的图标
  const getWeatherIcon = (condition) => {
    if (!condition) return '🌤️';
    const conditionLower = condition.toLowerCase();
    if (conditionLower.includes('sunny') || conditionLower.includes('clear')) return '☀️';
    if (conditionLower.includes('cloud')) return '☁️';
    if (conditionLower.includes('rain')) return '🌧️';
    if (conditionLower.includes('snow')) return '❄️';
    if (conditionLower.includes('storm')) return '⛈️';
    if (conditionLower.includes('fog')) return '🌫️';
    if (conditionLower.includes('wind')) return '💨';
    return '🌤️';
  };

  // 格式化天气状况文字
  const formatWeatherCondition = (condition) => {
    if (!condition) return 'Unknown';
    return condition.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
  };

  // 获取实时天气数据
  useEffect(() => {
    // 只有登录后才获取天气数据
    if (!isLoggedIn) return;
    
    const fetchWeatherData = async () => {
      try {
        setLoading(true);
        const data = await getWeatherDataAPI();
        console.log("Weather API response:", data); // 调试信息
        
        if (data) {
          setWeatherData(data); // 存储完整的天气数据
          if (data.temperature !== undefined) {
            setTemperature(Math.round(data.temperature));
          } else {
            setTemperature(null);
          }
        } else {
          console.warn("No weather data received");
          setWeatherData(null);
          setTemperature(null);
        }
      } catch (error) {
        console.error("Failed to fetch weather data:", error);
        setWeatherData(null);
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

  // 更新问候语
  useEffect(() => {
    const updateGreeting = () => {
      setGreeting(getTimeGreeting());
    };
    
    // 每分钟检查一次是否需要更新问候语
    const interval = setInterval(updateGreeting, 60 * 1000);
    
    return () => clearInterval(interval);
  }, []);

  // Scroll to bottom of messages
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Format date to YYYY-MM-DD for API
  const formatDateForAPI = (date) => {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  };

  // Format date to DD/MM/YYYY for display (Australian format)
  const formatDateForDisplay = (dateStr) => {
    // If dateStr is already in DD/MM/YYYY format, return as is
    if (/^\d{1,2}\/\d{1,2}\/\d{4}$/.test(dateStr)) {
      return dateStr;
    }
    // Convert from YYYY-MM-DD to DD/MM/YYYY
    const [year, month, day] = dateStr.split('-');
    return `${day}/${month}/${year}`;
  };

  // Parse date from user input
  const parseDate = (input) => {
    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);
    
    // Convert to lowercase for matching
    const lowerInput = input.toLowerCase();

    // Check for relative dates (including abbreviations)
    // Today variations
    if (lowerInput.includes('today') || 
        lowerInput.includes('now') || 
        lowerInput.includes('tdy') ||
        lowerInput.includes('2day')) {
      return formatDateForAPI(today);
    }
    
    // Tomorrow variations
    if (lowerInput.includes('tomorrow') || 
        lowerInput.includes('tmr') || 
        lowerInput.includes('tmrw') ||
        lowerInput.includes('2morrow') ||
        lowerInput.includes('2moro') ||
        lowerInput.includes('2mrw')) {
      return formatDateForAPI(tomorrow);
    }
    
    // Yesterday variations
    if (lowerInput.includes('yesterday') || 
        lowerInput.includes('ytd') || 
        lowerInput.includes('yday') ||
        lowerInput.includes('yest') ||
        lowerInput.includes('ysterday')) {
      return formatDateForAPI(yesterday);
    }
    
    // Day after tomorrow
    if (lowerInput.includes('day after tomorrow') || 
        lowerInput.includes('day after tmr') ||
        lowerInput.includes('after tomorrow')) {
      const dayAfter = new Date(today);
      dayAfter.setDate(dayAfter.getDate() + 2);
      return formatDateForAPI(dayAfter);
    }
    
    // Next week
    if (lowerInput.includes('next week') || 
        lowerInput.includes('nxt week') ||
        lowerInput.includes('nxt wk')) {
      const nextWeek = new Date(today);
      nextWeek.setDate(nextWeek.getDate() + 7);
      return formatDateForAPI(nextWeek);
    }
    
    // This weekend (Saturday)
    if (lowerInput.includes('weekend') || 
        lowerInput.includes('this weekend') ||
        lowerInput.includes('wknd')) {
      const daysUntilSaturday = (6 - today.getDay() + 7) % 7 || 7;
      const weekend = new Date(today);
      weekend.setDate(weekend.getDate() + daysUntilSaturday);
      return formatDateForAPI(weekend);
    }
    
    // Next Monday
    if (lowerInput.includes('monday') || 
        lowerInput.includes('mon') ||
        lowerInput.includes('next monday')) {
      const daysUntilMonday = (1 - today.getDay() + 7) % 7 || 7;
      const monday = new Date(today);
      monday.setDate(monday.getDate() + daysUntilMonday);
      return formatDateForAPI(monday);
    }
    
    // Next Friday
    if (lowerInput.includes('friday') || 
        lowerInput.includes('fri') ||
        lowerInput.includes('next friday')) {
      const daysUntilFriday = (5 - today.getDay() + 7) % 7 || 7;
      const friday = new Date(today);
      friday.setDate(friday.getDate() + daysUntilFriday);
      return formatDateForAPI(friday);
    }

    // Try to parse date formats
    // Pattern 1: YYYY-MM-DD or YYYY/MM/DD
    const ymdPattern = /(\d{4})[-\/](\d{1,2})[-\/](\d{1,2})/;
    const ymdMatch = input.match(ymdPattern);
    if (ymdMatch) {
      return `${ymdMatch[1]}-${ymdMatch[2].padStart(2, '0')}-${ymdMatch[3].padStart(2, '0')}`;
    }

    // Pattern 2: DD/MM/YYYY or DD-MM-YYYY (Australian format)
    const dmyPattern = /(\d{1,2})[-\/](\d{1,2})[-\/](\d{4})/;
    const dmyMatch = input.match(dmyPattern);
    if (dmyMatch) {
      const day = dmyMatch[1].padStart(2, '0');
      const month = dmyMatch[2].padStart(2, '0');
      const year = dmyMatch[3];
      
      // Check if it could be MM/DD/YYYY (American) or DD/MM/YYYY (Australian)
      // If day > 12, it must be DD/MM/YYYY
      // If month > 12, it must be MM/DD/YYYY
      // Otherwise, assume Australian format (DD/MM/YYYY)
      if (parseInt(day) > 12 || parseInt(month) <= 12) {
        // Australian format: DD/MM/YYYY
        return `${year}-${month}-${day}`;
      } else if (parseInt(month) > 12) {
        // American format: MM/DD/YYYY (swap day and month)
        return `${year}-${day}-${month}`;
      } else {
        // Default to Australian format
        return `${year}-${month}-${day}`;
      }
    }

    // Default to today if no date found
    return formatDateForAPI(today);
  };

  // Process user message and generate response
  const processMessage = async (message) => {
    const lowerMessage = message.toLowerCase();
    const dateStr = parseDate(lowerMessage);

    // Determine what information user is asking for
    const isWeatherQuery = lowerMessage.includes('weather') || lowerMessage.includes('temperature') || 
                          lowerMessage.includes('rain') || lowerMessage.includes('humid') || 
                          lowerMessage.includes('wind') || lowerMessage.includes('uv') ||
                          lowerMessage.includes('pressure') || lowerMessage.includes('cloud');
    
    const isHolidayQuery = lowerMessage.includes('holiday') || lowerMessage.includes('vacation') || 
                          lowerMessage.includes('break') || lowerMessage.includes('public holiday');
    
    const isAcademicQuery = lowerMessage.includes('academic') || lowerMessage.includes('term') || 
                           lowerMessage.includes('semester') || lowerMessage.includes('teaching') || 
                           lowerMessage.includes('week') || lowerMessage.includes('school');

    const isGeneralQuery = lowerMessage.includes('what') || lowerMessage.includes('tell me') || 
                          lowerMessage.includes('information') || lowerMessage.includes('date');

    try {
      setIsTyping(true);

      // If asking for specific information
      if (isWeatherQuery) {
        const weatherData = await getWeatherData(dateStr);
        if (weatherData) {
          return formatWeatherResponse(weatherData, dateStr);
        }
        return "Sorry, I couldn't fetch weather data for that date.";
      }

      if (isHolidayQuery) {
        const holidayData = await getHolidayData(dateStr);
        if (holidayData) {
          return formatHolidayResponse(holidayData, dateStr);
        }
        return "Sorry, I couldn't fetch holiday information for that date.";
      }

      if (isAcademicQuery) {
        const academicData = await getAcademicData(dateStr);
        if (academicData) {
          return formatAcademicResponse(academicData, dateStr);
        }
        return "Sorry, I couldn't fetch academic calendar information for that date.";
      }

      // General query - get all information
      if (isGeneralQuery || dateStr) {
        const comprehensiveData = await getComprehensiveData(dateStr);
        if (comprehensiveData) {
          return formatComprehensiveResponse(comprehensiveData, dateStr);
        }
        return "Sorry, I couldn't fetch information for that date.";
      }

      // Default response for other queries
      return "I can help you with weather, holiday, and academic calendar information. Try asking about 'weather today' or 'is tomorrow a holiday?' or 'academic calendar for next week'.";

    } catch (error) {
      console.error('Error processing message:', error);
      return "Sorry, I encountered an error while fetching the information. Please try again.";
    } finally {
      setIsTyping(false);
    }
  };

  // Format weather response
  const formatWeatherResponse = (data, dateStr) => {
    const dateDisplay = dateStr === formatDateForAPI(new Date()) ? 'today' : `on ${formatDateForDisplay(dateStr)}`;
    let response = `☁️ Weather ${dateDisplay}:\n\n`;
    response += `🌡️ Temperature: ${data.temperature}°C\n`;
    response += `💧 Humidity: ${data.humidity}%\n`;
    response += `🌧️ Precipitation: ${data.precipitation}mm\n`;
    response += `💨 Wind Speed: ${data.wind_speed} km/h\n`;
    response += `🌤️ Condition: ${data.weather_condition?.replace(/_/g, ' ')}\n`;
    response += `☀️ UV Index: ${data.uv_index}\n`;
    response += `☁️ Cloud Cover: ${data.cloud_cover}%\n`;
    response += `📊 Pressure: ${data.surface_pressure} hPa\n`;
    response += `🏭 Outdoor CO2: ${data.outdoor_co2} ppm`;
    return response;
  };

  // Format holiday response
  const formatHolidayResponse = (data, dateStr) => {
    const dateDisplay = dateStr === formatDateForAPI(new Date()) ? 'Today' : formatDateForDisplay(dateStr);
    let response = `🎉 Holiday Information for ${dateDisplay}:\n\n`;
    
    if (data.is_public_holiday) {
      response += `✅ It's a public holiday!\n`;
      if (data.holiday_name) response += `📅 Holiday: ${data.holiday_name}\n`;
      if (data.holiday_type) response += `Type: ${data.holiday_type}\n`;
    } else {
      response += `❌ Not a public holiday\n`;
    }
    
    if (data.is_school_holiday) {
      response += `🏫 School Holiday: Yes`;
    } else {
      response += `🏫 School Holiday: No`;
    }
    
    return response;
  };

  // Format academic response
  const formatAcademicResponse = (data, dateStr) => {
    const dateDisplay = dateStr === formatDateForAPI(new Date()) ? 'Today' : formatDateForDisplay(dateStr);
    let response = `📚 Academic Calendar for ${dateDisplay}:\n\n`;
    
    if (data.is_teaching_period) {
      response += `✅ Teaching Period\n`;
      // Handle term_info - could be string, object, or null
      if (data.term_info) {
        if (typeof data.term_info === 'object') {
          // Extract term name from object
          const termName = data.term_info.term_name ? 
            data.term_info.term_name.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()) : 
            'Current Term';
          response += `📖 Term: ${termName}\n`;
          if (data.term_info.teaching_start && data.term_info.teaching_end) {
            response += `📅 Teaching Period: ${formatDateForDisplay(data.term_info.teaching_start)} to ${formatDateForDisplay(data.term_info.teaching_end)}\n`;
          }
        } else {
          response += `📖 Term: ${data.term_info}\n`;
        }
      }
      if (data.academic_week) response += `📅 Week: ${data.academic_week}\n`;
    } else {
      response += `❌ Not a teaching period\n`;
      response += `📅 Period Type: ${data.period_type || 'Vacation'}`;
    }
    
    return response;
  };

  // Format comprehensive response
  const formatComprehensiveResponse = (data, dateStr) => {
    const dateDisplay = dateStr === formatDateForAPI(new Date()) ? 'Today' : formatDateForDisplay(dateStr);
    let response = `📅 Information for ${dateDisplay}:\n\n`;
    
    // Weather section
    if (data.weather) {
      response += `☁️ Weather:\n`;
      response += `  🌡️ ${data.weather.temperature}°C, ${data.weather.weather_condition?.replace(/_/g, ' ')}\n`;
      response += `  💧 ${data.weather.humidity}% humidity\n`;
      response += `  🌧️ ${data.weather.precipitation}mm rain\n\n`;
    }
    
    // Holiday section
    if (data.holiday) {
      response += `🎉 Holidays:\n`;
      response += `  ${data.holiday.is_public_holiday ? '✅' : '❌'} Public Holiday\n`;
      response += `  ${data.holiday.is_school_holiday ? '✅' : '❌'} School Holiday\n`;
      if (data.holiday.holiday_name) {
        response += `  📅 ${data.holiday.holiday_name}\n`;
      }
      response += '\n';
    }
    
    // Academic section
    if (data.academic) {
      response += `📚 Academic:\n`;
      
      if (data.academic.is_teaching_period) {
        response += `  ✅ Teaching Period\n`;
      } else {
        response += `  ❌ ${data.academic.period_type ? 
          data.academic.period_type.replace(/\b\w/g, l => l.toUpperCase()) : 
          'Vacation'}\n`;
      }
      
      if (data.academic.term_info) {
        // Handle term_info - could be string, object, or null
        if (typeof data.academic.term_info === 'object') {
          const termName = data.academic.term_info.term_name ? 
            data.academic.term_info.term_name.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()) : 
            'Current Term';
          response += `  📖 ${termName}\n`;
        } else if (typeof data.academic.term_info === 'string') {
          response += `  📖 ${data.academic.term_info}\n`;
        }
      }
      
      if (data.academic.academic_week) {
        response += `  📅 Week ${data.academic.academic_week}`;
      }
    }
    
    return response;
  };

  // Handle sending message
  const handleSendMessage = async () => {
    if (!inputValue.trim()) return;

    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: inputValue
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');

    // Process message and get response
    const response = await processMessage(inputValue);
    
    const botMessage = {
      id: Date.now() + 1,
      type: 'bot',
      content: response
    };

    setMessages(prev => [...prev, botMessage]);
  };

  const handleClick = () => {
    setIsClicked(true);
    setDialogPinned(!dialogPinned); // 切换固定状态
    setShowDialog(!dialogPinned); // 如果当前未固定，则显示；如果已固定，则隐藏
    setTimeout(() => setIsClicked(false), 200);
  };

  const handleOpenChat = () => {
    setShowChat(true);
    setShowDialog(false);
    setDialogPinned(false); // 打开聊天窗口时，取消提示框固定
    setDialogExpanded(false); // 重置展开状态
  };

  const handleDialogClick = (e) => {
    e.stopPropagation(); // 防止事件冒泡
    console.log('Dialog clicked, current expanded state:', dialogExpanded);
    setDialogExpanded(!dialogExpanded); // 切换展开/收起状态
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
    <>
      {/* Chat Window */}
      {showChat && (
        <div className={`assistant-chat-window ${isMinimized ? 'minimized' : ''}`}>
          <div className="chat-header">
            <div className="chat-header-left">
              <span>Smart Bear</span>
            </div>
            <div className="chat-header-controls">
              <button onClick={() => setIsMinimized(!isMinimized)} className="chat-control-btn">
                {isMinimized ? '⬜' : '➖'}
              </button>
              <button onClick={() => setShowChat(false)} className="chat-control-btn">
                ✕
              </button>
            </div>
          </div>
          
          {!isMinimized && (
            <>
              <div className="chat-messages">
                {messages.map(message => (
                  <div key={message.id} className={`chat-message ${message.type}`}>
                    <div className="message-content">
                      {message.content.split('\n').map((line, i) => (
                        <div key={i}>{line || <br />}</div>
                      ))}
                    </div>
                  </div>
                ))}
                {isTyping && (
                  <div className="chat-message bot">
                    <div className="typing-indicator">
                      <span></span>
                      <span></span>
                      <span></span>
                    </div>
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>
              
              <div className="chat-input-container">
                <input
                  type="text"
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
                  placeholder="Ask about weather, holidays, or academic calendar..."
                  className="chat-input"
                  disabled={isTyping}
                />
                <button 
                  onClick={handleSendMessage} 
                  className="chat-send-btn"
                  disabled={isTyping || !inputValue.trim()}
                >
                  ➤
                </button>
              </div>
            </>
          )}
        </div>
      )}

      {/* Assistant Avatar */}
      <div 
        className="assistant-container" 
        style={{ 
          left: `${position.x}px`, 
          top: `${position.y}px`,
          right: 'auto',
          bottom: 'auto'
        }}
      >
        {(showDialog || dialogPinned) && !showChat && (
          <div 
            className="assistant-dialog" 
            style={{ cursor: 'pointer', pointerEvents: 'auto' }}
          >
            <div 
              className="dialog-content" 
              style={{ minWidth: dialogExpanded ? '280px' : 'auto', pointerEvents: 'auto' }}
              onClick={handleDialogClick}
            >
              <div className="dialog-header">
                <span>{greeting}!</span>
                <div style={{ display: 'flex', gap: '4px', marginLeft: '8px' }}>
                  {dialogPinned && <span style={{ fontSize: '12px' }}>📌</span>}
                  <span style={{ fontSize: '12px' }}>{dialogExpanded ? '▼' : '▶'}</span>
                </div>
              </div>
              
              {/* 基础信息 - 始终显示 */}
              <div className="dialog-subheader">
                <span>Today's Weather</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px', marginTop: '8px' }}>
                <span style={{ fontSize: '24px' }}>
                  {weatherData ? getWeatherIcon(weatherData.weather_condition) : '🌤️'}
                </span>
                <div style={{ textAlign: 'left' }}>
                  <div className="dialog-temp" style={{ margin: 0 }}>
                    {loading ? "..." : temperature !== null ? `${temperature}°C` : "--"}
                  </div>
                  <div style={{ fontSize: '12px', color: 'rgba(255,255,255,0.9)', marginTop: '2px' }}>
                    {weatherData ? formatWeatherCondition(weatherData.weather_condition) : 'Loading...'}
                  </div>
                </div>
              </div>

              {/* 展开的详细信息 */}
              {dialogExpanded && weatherData && (
                <div style={{ 
                  marginTop: '12px', 
                  paddingTop: '12px', 
                  borderTop: '1px solid rgba(255,255,255,0.2)',
                  fontSize: '12px',
                  color: 'rgba(255,255,255,0.9)'
                }}>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                    <div>💧 Humidity: {weatherData.humidity}%</div>
                    <div>💨 Wind: {weatherData.wind_speed} km/h</div>
                    <div>🌧️ Rain: {weatherData.precipitation}mm</div>
                    <div>☁️ Clouds: {weatherData.cloud_cover}%</div>
                    <div>☀️ UV Index: {weatherData.uv_index}</div>
                    <div>📊 Pressure: {Math.round(weatherData.surface_pressure)} hPa</div>
                    <div style={{ gridColumn: 'span 2' }}>
                      🏭 Outdoor CO2: {weatherData.outdoor_co2} ppm
                    </div>
                  </div>
                </div>
              )}

              <button 
                className="chat-open-btn"
                onClick={(e) => {
                  e.stopPropagation(); // 防止触发dialog的点击事件
                  handleOpenChat();
                }}
                style={{ marginTop: '12px' }}
              >
                💬 Ask me about dates
              </button>
              
              <div style={{fontSize: '10px', color: 'rgba(255,255,255,0.7)', marginTop: '4px', textAlign: 'center'}}>
                {dialogExpanded ? 'Click to collapse' : 'Click to see more details'} • {dialogPinned ? 'Click bear to unpin' : 'Click bear to pin'}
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
          onMouseEnter={() => !isDragging && !dialogPinned && setShowDialog(true)}
          onMouseLeave={() => !dialogPinned && setShowDialog(false)}
          title="Click to pin/unpin dialog, double-click to reset position"
        />
        </div>
      </div>
    </>
  );
}

