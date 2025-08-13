import React, { useState, useEffect, useRef } from "react";
import "./AssistantWidget.css";
import { useUser } from "./UserContext";
import { getWeatherDataAPI, getToken } from "./api";

const getComprehensiveData = async (dateStr) => {
  try {
    const response = await fetch(
      `http://localhost:8000/api/v1/date-info/comprehensive?date_str=${dateStr}`
    );
    if (!response.ok) {
      throw new Error("Failed to fetch comprehensive data");
    }
    return await response.json();
  } catch (error) {
    console.error("Error fetching comprehensive data:", error);
    return null;
  }
};

const getWeatherData = async (dateStr) => {
  try {
    const response = await fetch(
      `http://localhost:8000/api/v1/date-info/weather?date_str=${dateStr}`
    );
    if (!response.ok) {
      throw new Error("Failed to fetch weather data");
    }
    return await response.json();
  } catch (error) {
    console.error("Error fetching weather data:", error);
    return null;
  }
};

const getHolidayData = async (dateStr) => {
  try {
    const response = await fetch(
      `http://localhost:8000/api/v1/date-info/holiday?date_str=${dateStr}`
    );
    if (!response.ok) {
      throw new Error("Failed to fetch holiday data");
    }
    return await response.json();
  } catch (error) {
    console.error("Error fetching holiday data:", error);
    return null;
  }
};

const getAcademicData = async (dateStr) => {
  try {
    const response = await fetch(
      `http://localhost:8000/api/v1/date-info/academic?date_str=${dateStr}`
    );
    if (!response.ok) {
      throw new Error("Failed to fetch academic data");
    }
    return await response.json();
  } catch (error) {
    console.error("Error fetching academic data:", error);
    return null;
  }
};

export default function AssistantWidget() {
  const [showDialog, setShowDialog] = useState(false);
  const [isClicked, setIsClicked] = useState(false);
  const [temperature, setTemperature] = useState(null);
  const [weatherData, setWeatherData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showChat, setShowChat] = useState(false);
  const [isMinimized, setIsMinimized] = useState(false);
  const [dialogPinned, setDialogPinned] = useState(false);
  const [dialogExpanded, setDialogExpanded] = useState(false);
  const [messages, setMessages] = useState([
    {
      id: 1,
      type: "bot",
      content:
        "Hello! I can help you with weather, holidays, and academic calendar information. Try asking me about the weather today or any specific date!",
    },
  ]);
  const [inputValue, setInputValue] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef(null);

  const getTimeGreeting = () => {
    const hour = new Date().getHours();
    if (hour >= 5 && hour < 12) return "Good morning";
    if (hour >= 12 && hour < 17) return "Good afternoon";
    if (hour >= 17 && hour < 21) return "Good evening";
    return "Good night";
  };

  const getElementSize = () => {
    const width = window.innerWidth;
    const sizes = { 480: 96, 640: 112, 768: 128, 1024: 160 };
    for (let [breakpoint, size] of Object.entries(sizes)) {
      if (width <= breakpoint) return size;
    }
    return 192;
  };

  const getDefaultPosition = () => {
    const size = getElementSize();
    return {
      x: window.innerWidth - size - 20,
      y: window.innerHeight - size - 20,
    };
  };

  const [greeting, setGreeting] = useState(getTimeGreeting());

  const [position, setPosition] = useState(getDefaultPosition);
  const [lastWindowSize, setLastWindowSize] = useState({
    width: window.innerWidth,
    height: window.innerHeight,
  });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const { isDarkMode } = useUser();
  const theme = isDarkMode ? "dark" : "light";

  const isLoggedIn = !!getToken();

  const getWeatherIcon = (condition) => {
    if (!condition) return "Partly Cloudy";
    const conditionLower = condition.toLowerCase();
    if (conditionLower.includes("sunny") || conditionLower.includes("clear"))
      return "Sunny";
    if (conditionLower.includes("cloud")) return "Cloudy";
    if (conditionLower.includes("rain")) return "Rainy";
    if (conditionLower.includes("snow")) return "Snowy";
    if (conditionLower.includes("storm")) return "Stormy";
    if (conditionLower.includes("fog")) return "Foggy";
    if (conditionLower.includes("wind")) return "Windy";
    return "Partly Cloudy";
  };

  const formatWeatherCondition = (condition) => {
    if (!condition) return "Unknown";
    return condition
      .replace(/_/g, " ")
      .replace(/\b\w/g, (l) => l.toUpperCase());
  };

  useEffect(() => {
    if (!isLoggedIn) return;

    const fetchWeatherData = async () => {
      setLoading(true);
      try {
        const data = await getWeatherDataAPI();
        if (data) {
          setWeatherData(data);
          setTemperature(
            data.temperature !== undefined ? Math.round(data.temperature) : null
          );
        } else {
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
    const interval = setInterval(fetchWeatherData, 10 * 60 * 1000);
    return () => clearInterval(interval);
  }, [isLoggedIn]);

  useEffect(() => {
    const updateGreeting = () => setGreeting(getTimeGreeting());
    const interval = setInterval(updateGreeting, 60 * 1000);
    return () => clearInterval(interval);
  }, []);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const formatDateForAPI = (date) => {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    return `${year}-${month}-${day}`;
  };

  const formatDateForDisplay = (dateStr) => {
    // If dateStr is already in DD/MM/YYYY format, return as is
    if (/^\d{1,2}\/\d{1,2}\/\d{4}$/.test(dateStr)) {
      return dateStr;
    }
    // Convert from YYYY-MM-DD to DD/MM/YYYY
    const [year, month, day] = dateStr.split("-");
    return `${day}/${month}/${year}`;
  };

  const parseDate = (input) => {
    const today = new Date();
    const lowerInput = input.toLowerCase();

    // Handle "today", "now", "tdy", "2day"
    if (
      lowerInput.includes("today") ||
      lowerInput.includes("now") ||
      lowerInput.includes("tdy") ||
      lowerInput.includes("2day")
    ) {
      return formatDateForAPI(today);
    }

    // Handle "tomorrow", "tmr", "tmrw", "2morrow", "2moro", "2mrw"
    if (
      lowerInput.includes("tomorrow") ||
      lowerInput.includes("tmr") ||
      lowerInput.includes("tmrw") ||
      lowerInput.includes("2morrow") ||
      lowerInput.includes("2moro") ||
      lowerInput.includes("2mrw")
    ) {
      const tomorrow = new Date(today);
      tomorrow.setDate(tomorrow.getDate() + 1);
      return formatDateForAPI(tomorrow);
    }

    // Handle "yesterday", "ytd", "yday", "yest", "ysterday"
    if (
      lowerInput.includes("yesterday") ||
      lowerInput.includes("ytd") ||
      lowerInput.includes("yday") ||
      lowerInput.includes("yest") ||
      lowerInput.includes("ysterday")
    ) {
      const yesterday = new Date(today);
      yesterday.setDate(yesterday.getDate() - 1);
      return formatDateForAPI(yesterday);
    }

    // Handle "day after tomorrow", "day after tmr", "after tomorrow"
    if (
      lowerInput.includes("day after tomorrow") ||
      lowerInput.includes("day after tmr") ||
      lowerInput.includes("after tomorrow")
    ) {
      const dayAfterTomorrow = new Date(today);
      dayAfterTomorrow.setDate(dayAfterTomorrow.getDate() + 2);
      return formatDateForAPI(dayAfterTomorrow);
    }

    // Handle "next week", "nxt week", "nxt wk"
    if (
      lowerInput.includes("next week") ||
      lowerInput.includes("nxt week") ||
      lowerInput.includes("nxt wk")
    ) {
      const nextWeek = new Date(today);
      nextWeek.setDate(nextWeek.getDate() + 7);
      return formatDateForAPI(nextWeek);
    }

    // Handle "weekend", "this weekend", "wknd"
    if (
      lowerInput.includes("weekend") ||
      lowerInput.includes("this weekend") ||
      lowerInput.includes("wknd")
    ) {
      const currentDay = today.getDay(); // 0 = Sunday, 6 = Saturday
      const daysUntilSaturday = currentDay === 0 ? 6 : 6 - currentDay;
      const weekend = new Date(today);
      if (daysUntilSaturday === 0) {
        // It's already Saturday, return today
        return formatDateForAPI(weekend);
      } else {
        weekend.setDate(weekend.getDate() + daysUntilSaturday);
        return formatDateForAPI(weekend);
      }
    }

    // Handle "monday", "mon", "next monday"
    if (
      lowerInput.includes("monday") ||
      lowerInput.includes("mon") ||
      lowerInput.includes("next monday")
    ) {
      const currentDay = today.getDay(); // 0 = Sunday, 1 = Monday
      const daysUntilMonday = currentDay <= 1 ? 1 - currentDay : 8 - currentDay;
      const monday = new Date(today);
      if (daysUntilMonday === 0) {
        // It's already Monday, check if they want next Monday
        if (lowerInput.includes("next monday")) {
          monday.setDate(monday.getDate() + 7);
        }
      } else {
        monday.setDate(monday.getDate() + daysUntilMonday);
      }
      return formatDateForAPI(monday);
    }

    // Handle "friday", "fri", "next friday"
    if (
      lowerInput.includes("friday") ||
      lowerInput.includes("fri") ||
      lowerInput.includes("next friday")
    ) {
      const currentDay = today.getDay(); // 0 = Sunday, 5 = Friday
      const daysUntilFriday =
        currentDay <= 5 ? 5 - currentDay : 12 - currentDay;
      const friday = new Date(today);
      if (daysUntilFriday === 0) {
        // It's already Friday, check if they want next Friday
        if (lowerInput.includes("next friday")) {
          friday.setDate(friday.getDate() + 7);
        }
      } else {
        friday.setDate(friday.getDate() + daysUntilFriday);
      }
      return formatDateForAPI(friday);
    }

    // Parse date formats
    const ymdPattern = /(\d{4})[-\/](\d{1,2})[-\/](\d{1,2})/;
    const ymdMatch = input.match(ymdPattern);
    if (ymdMatch) {
      return `${ymdMatch[1]}-${ymdMatch[2].padStart(
        2,
        "0"
      )}-${ymdMatch[3].padStart(2, "0")}`;
    }

    const dmyPattern = /(\d{1,2})[-\/](\d{1,2})[-\/](\d{4})/;
    const dmyMatch = input.match(dmyPattern);
    if (dmyMatch) {
      const day = dmyMatch[1].padStart(2, "0");
      const month = dmyMatch[2].padStart(2, "0");
      const year = dmyMatch[3];

      // Assume DD/MM/YYYY format
      if (parseInt(day) > 12 || parseInt(month) <= 12) {
        return `${year}-${month}-${day}`;
      } else if (parseInt(month) > 12) {
        return `${year}-${day}-${month}`;
      } else {
        return `${year}-${month}-${day}`;
      }
    }

    return formatDateForAPI(today);
  };

  const processMessage = async (message) => {
    const lowerMessage = message.toLowerCase();
    const dateStr = parseDate(lowerMessage);

    // Determine what type of information the user is asking for
    let isWeatherQuery = false;
    let isHolidayQuery = false;
    let isAcademicQuery = false;
    let isGeneralQuery = false;

    // Check for weather-related keywords
    const weatherKeywords = [
      "weather",
      "temperature",
      "rain",
      "humid",
      "wind",
      "uv",
      "pressure",
      "cloud",
    ];
    isWeatherQuery = weatherKeywords.some((keyword) =>
      lowerMessage.includes(keyword)
    );

    // Check for holiday-related keywords
    const holidayKeywords = ["holiday", "vacation", "break", "public holiday"];
    isHolidayQuery = holidayKeywords.some((keyword) =>
      lowerMessage.includes(keyword)
    );

    // Check for academic-related keywords
    const academicKeywords = [
      "academic",
      "term",
      "semester",
      "teaching",
      "week",
      "school",
    ];
    isAcademicQuery = academicKeywords.some((keyword) =>
      lowerMessage.includes(keyword)
    );

    // Check for general information keywords
    const generalKeywords = ["what", "tell me", "information", "date"];
    isGeneralQuery = generalKeywords.some((keyword) =>
      lowerMessage.includes(keyword)
    );

    setIsTyping(true);
    try {
      if (isWeatherQuery) {
        const weatherData = await getWeatherData(dateStr);
        if (weatherData) {
          return formatWeatherResponse(weatherData, dateStr);
        } else {
          return "Sorry, I could not fetch weather information for that date.";
        }
      } else if (isHolidayQuery) {
        const holidayData = await getHolidayData(dateStr);
        if (holidayData) {
          return formatHolidayResponse(holidayData, dateStr);
        } else {
          return "No holiday information available for that date.";
        }
      } else if (isAcademicQuery) {
        const academicData = await getAcademicData(dateStr);
        if (academicData) {
          return formatAcademicResponse(academicData, dateStr);
        } else {
          return "No academic calendar information available for that date.";
        }
      } else {
        // For general queries or when no specific type is detected, get comprehensive data
        const comprehensiveData = await getComprehensiveData(dateStr);
        if (comprehensiveData) {
          return formatComprehensiveResponse(comprehensiveData, dateStr);
        } else {
          return "Sorry, I could not fetch information for that date.";
        }
      }
    } catch (error) {
      console.error("Error processing message:", error);
      return "Sorry, I encountered an error while processing your request. Please try again.";
    } finally {
      setIsTyping(false);
    }
  };

  const formatWeatherResponse = (data, dateStr) => {
    const dateDisplay =
      dateStr === formatDateForAPI(new Date())
        ? "today"
        : `on ${formatDateForDisplay(dateStr)}`;
    let response = `Weather ${dateDisplay}:\n\n`;
    response += `Temperature: ${data.temperature}°C\n`;
    response += `Humidity: ${data.humidity}%\n`;
    response += `Precipitation: ${data.precipitation}mm\n`;
    response += `Wind Speed: ${data.wind_speed} km/h\n`;
    response += `Condition: ${data.weather_condition?.replace(/_/g, " ")}\n`;
    response += `UV Index: ${data.uv_index}\n`;
    response += `Cloud Cover: ${data.cloud_cover}%\n`;
    response += `Pressure: ${data.surface_pressure} hPa\n`;
    response += `Outdoor CO2: ${data.outdoor_co2} ppm`;
    return response;
  };

  const formatHolidayResponse = (data, dateStr) => {
    const dateDisplay =
      dateStr === formatDateForAPI(new Date())
        ? "Today"
        : formatDateForDisplay(dateStr);
    let response = `Holiday Information for ${dateDisplay}:\n\n`;

    if (data.is_public_holiday) {
      response += `It's a public holiday!\n`;
      if (data.holiday_name) response += `Holiday: ${data.holiday_name}\n`;
      if (data.holiday_type) response += `Type: ${data.holiday_type}\n`;
    } else {
      response += `Not a public holiday\n`;
    }

    if (data.is_school_holiday) {
      response += `School Holiday: Yes`;
    } else {
      response += `School Holiday: No`;
    }

    return response;
  };

  const formatAcademicResponse = (data, dateStr) => {
    const dateDisplay =
      dateStr === formatDateForAPI(new Date())
        ? "Today"
        : formatDateForDisplay(dateStr);
    let response = `Academic Calendar for ${dateDisplay}:\n\n`;

    if (data.is_teaching_period) {
      response += `Teaching Period\n`;
      // Handle term_info - could be string, object, or null
      if (data.term_info) {
        if (typeof data.term_info === "object") {
          // Extract term name from object
          const termName = data.term_info.term_name
            ? data.term_info.term_name
                .replace(/_/g, " ")
                .replace(/\b\w/g, (l) => l.toUpperCase())
            : "Current Term";
          response += `Term: ${termName}\n`;
          if (data.term_info.teaching_start && data.term_info.teaching_end) {
            response += `Teaching Period: ${formatDateForDisplay(
              data.term_info.teaching_start
            )} to ${formatDateForDisplay(data.term_info.teaching_end)}\n`;
          }
        } else {
          response += `Term: ${data.term_info}\n`;
        }
      }
      if (data.academic_week) response += `Week: ${data.academic_week}\n`;
    } else {
      response += `Not a teaching period\n`;
      response += `Period Type: ${data.period_type || "Vacation"}`;
    }

    return response;
  };

  const formatComprehensiveResponse = (data, dateStr) => {
    const dateDisplay =
      dateStr === formatDateForAPI(new Date())
        ? "Today"
        : formatDateForDisplay(dateStr);
    let response = `Information for ${dateDisplay}:\n\n`;

    if (data.weather) {
      response += `Weather:\n`;
      response += `  ${
        data.weather.temperature
      }°C, ${data.weather.weather_condition?.replace(/_/g, " ")}\n`;
      response += `  ${data.weather.humidity}% humidity\n`;
      response += `  ${data.weather.precipitation}mm rain\n\n`;
    }

    if (data.holiday) {
      response += `Holidays:\n`;
      response += `  ${
        data.holiday.is_public_holiday ? "Yes" : "No"
      } Public Holiday\n`;
      response += `  ${
        data.holiday.is_school_holiday ? "Yes" : "No"
      } School Holiday\n`;
      if (data.holiday.holiday_name) {
        response += `  ${data.holiday.holiday_name}\n`;
      }
      response += "\n";
    }

    if (data.academic) {
      response += `Academic:\n`;

      if (data.academic.is_teaching_period) {
        response += `  Teaching Period\n`;
      } else {
        response += `  ${
          data.academic.period_type
            ? data.academic.period_type.replace(/\b\w/g, (l) => l.toUpperCase())
            : "Vacation"
        }\n`;
      }

      if (data.academic.term_info) {
        if (typeof data.academic.term_info === "object") {
          const termName = data.academic.term_info.term_name
            ? data.academic.term_info.term_name
                .replace(/_/g, " ")
                .replace(/\b\w/g, (l) => l.toUpperCase())
            : "Current Term";
          response += `  ${termName}\n`;
        } else if (typeof data.academic.term_info === "string") {
          response += `  ${data.academic.term_info}\n`;
        }
      }

      if (data.academic.academic_week) {
        response += `  Week ${data.academic.academic_week}`;
      }
    }

    return response;
  };

  const handleSendMessage = async () => {
    if (!inputValue.trim()) return;

    const userMessage = {
      id: Date.now(),
      type: "user",
      content: inputValue,
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputValue("");

    const response = await processMessage(inputValue);

    const botMessage = {
      id: Date.now() + 1,
      type: "bot",
      content: response,
    };

    setMessages((prev) => [...prev, botMessage]);
  };

  const handleClick = () => {
    setIsClicked(true);
    setDialogPinned(!dialogPinned);
    setShowDialog(!dialogPinned);
    setTimeout(() => setIsClicked(false), 200);
  };

  const handleOpenChat = () => {
    setShowChat(true);
    setShowDialog(false);
    setDialogPinned(false);
    setDialogExpanded(false);
  };

  const handleDialogClick = (e) => {
    e.stopPropagation();
    console.log("Dialog clicked, current expanded state:", dialogExpanded);
    setDialogExpanded(!dialogExpanded);
  };

  const resetPosition = () => {
    setPosition(getDefaultPosition());
  };

  const handleMouseDown = (e) => {
    e.preventDefault();
    setIsDragging(true);
    setDragStart({
      x: e.clientX - position.x,
      y: e.clientY - position.y,
    });
  };

  const handleMouseMove = (e) => {
    if (isDragging) {
      const newX = e.clientX - dragStart.x;
      const newY = e.clientY - dragStart.y;

      const elementSize = getElementSize();

      const maxX = window.innerWidth - elementSize;
      const maxY = window.innerHeight - elementSize;

      setPosition({
        x: Math.max(0, Math.min(newX, maxX)),
        y: Math.max(0, Math.min(newY, maxY)),
      });
    }
  };

  const handleMouseUp = () => {
    setIsDragging(false);
  };

  useEffect(() => {
    if (isDragging) {
      document.addEventListener("mousemove", handleMouseMove);
      document.addEventListener("mouseup", handleMouseUp);
      return () => {
        document.removeEventListener("mousemove", handleMouseMove);
        document.removeEventListener("mouseup", handleMouseUp);
      };
    }
  }, [isDragging, dragStart]);

  useEffect(() => {
    const handleResize = () => {
      const currentWindowSize = {
        width: window.innerWidth,
        height: window.innerHeight,
      };

      const widthChangePercent =
        Math.abs(currentWindowSize.width - lastWindowSize.width) /
        lastWindowSize.width;
      const heightChangePercent =
        Math.abs(currentWindowSize.height - lastWindowSize.height) /
        lastWindowSize.height;

      // Reset position if window size changes significantly
      if (widthChangePercent > 0.2 || heightChangePercent > 0.2) {
        setPosition(getDefaultPosition());
      } else {
        setPosition((prev) => {
          const elementSize = getElementSize();
          const maxX = window.innerWidth - elementSize;
          const maxY = window.innerHeight - elementSize;

          if (prev.x > maxX || prev.y > maxY) {
            return getDefaultPosition();
          }

          return {
            x: Math.max(0, Math.min(prev.x, maxX)),
            y: Math.max(0, Math.min(prev.y, maxY)),
          };
        });
      }

      setLastWindowSize(currentWindowSize);
    };

    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, [lastWindowSize]);

  if (!isLoggedIn) {
    return null;
  }

  return (
    <>
      {showChat && (
        <div
          className={`assistant-chat-window ${isMinimized ? "minimized" : ""}`}
        >
          <div className="chat-header">
            <div className="chat-header-left">
              <span>Smart Bear</span>
            </div>
            <div className="chat-header-controls">
              <button
                onClick={() => setIsMinimized(!isMinimized)}
                className="chat-control-btn"
              >
                {isMinimized ? "⬜" : "➖"}
              </button>
              <button
                onClick={() => setShowChat(false)}
                className="chat-control-btn"
              >
                ✕
              </button>
            </div>
          </div>

          {!isMinimized && (
            <>
              <div className="chat-messages">
                {messages.map((message) => (
                  <div
                    key={message.id}
                    className={`chat-message ${message.type}`}
                  >
                    <div className="message-content">
                      {message.content.split("\n").map((line, i) => (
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
                  onKeyPress={(e) => e.key === "Enter" && handleSendMessage()}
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

      <div
        className="assistant-container"
        style={{
          left: `${position.x}px`,
          top: `${position.y}px`,
          right: "auto",
          bottom: "auto",
        }}
      >
        {(showDialog || dialogPinned) && !showChat && (
          <div
            className="assistant-dialog"
            style={{ cursor: "pointer", pointerEvents: "auto" }}
          >
            <div
              className="dialog-content"
              style={{
                minWidth: dialogExpanded ? "280px" : "auto",
                pointerEvents: "auto",
              }}
              onClick={handleDialogClick}
            >
              <div className="dialog-header">
                <span>{greeting}!</span>
                <div style={{ display: "flex", gap: "4px", marginLeft: "8px" }}>
                  {dialogPinned && (
                    <span style={{ fontSize: "12px" }}>PIN</span>
                  )}
                  <span style={{ fontSize: "12px" }}>
                    {dialogExpanded ? "v" : ">"}
                  </span>
                </div>
              </div>

              {/* basic information - always displayed */}
              <div className="dialog-subheader">
                <span>Today's Weather</span>
              </div>
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  gap: "8px",
                  marginTop: "8px",
                }}
              >
                <span style={{ fontSize: "16px", fontWeight: "bold" }}>
                  {weatherData
                    ? getWeatherIcon(weatherData.weather_condition)
                    : "Partly Cloudy"}
                </span>
                <div style={{ textAlign: "left" }}>
                  <div className="dialog-temp" style={{ margin: 0 }}>
                    {loading
                      ? "..."
                      : temperature !== null
                      ? `${temperature}°C`
                      : "--"}
                  </div>
                  <div
                    style={{
                      fontSize: "12px",
                      color: "rgba(255,255,255,0.9)",
                      marginTop: "2px",
                    }}
                  >
                    {weatherData
                      ? formatWeatherCondition(weatherData.weather_condition)
                      : "Loading..."}
                  </div>
                </div>
              </div>

              {/* expanded detailed information */}
              {dialogExpanded && weatherData && (
                <div
                  style={{
                    marginTop: "12px",
                    paddingTop: "12px",
                    borderTop: "1px solid rgba(255,255,255,0.2)",
                    fontSize: "12px",
                    color: "rgba(255,255,255,0.9)",
                  }}
                >
                  <div
                    style={{
                      display: "grid",
                      gridTemplateColumns: "1fr 1fr",
                      gap: "8px",
                    }}
                  >
                    <div>Humidity: {weatherData.humidity}%</div>
                    <div>Wind: {weatherData.wind_speed} km/h</div>
                    <div>Rain: {weatherData.precipitation}mm</div>
                    <div>Clouds: {weatherData.cloud_cover}%</div>
                    <div>UV Index: {weatherData.uv_index}</div>
                    <div>
                      Pressure: {Math.round(weatherData.surface_pressure)} hPa
                    </div>
                    <div style={{ gridColumn: "span 2" }}>
                      Outdoor CO2: {weatherData.outdoor_co2} ppm
                    </div>
                  </div>
                </div>
              )}

              <button
                className="chat-open-btn"
                onClick={(e) => {
                  e.stopPropagation(); // avoid triggering dialog click event
                  handleOpenChat();
                }}
                style={{ marginTop: "12px" }}
              >
                Ask me about dates
              </button>

              <div
                style={{
                  fontSize: "10px",
                  color: "rgba(255,255,255,0.7)",
                  marginTop: "4px",
                  textAlign: "center",
                }}
              >
                {dialogExpanded
                  ? "Click to collapse"
                  : "Click to see more details"}{" "}
                • {dialogPinned ? "Click bear to unpin" : "Click bear to pin"}
              </div>
            </div>
            <div className="dialog-arrow" />
          </div>
        )}

        <div
          className={`assistant-avatar ${isClicked ? "clicked" : ""} ${
            isDragging ? "dragging" : ""
          }`}
          style={{ cursor: isDragging ? "grabbing" : "grab" }}
          draggable={false}
        >
          <img
            src={
              theme === "dark"
                ? "/cyberpunk-bear.png"
                : "/cyberpunk-bear-light.png"
            }
            alt="Assistant Bear"
            className="assistant-image"
            draggable={false}
          />

          <div
            className="assistant-click-mask"
            onClick={handleClick}
            onDoubleClick={resetPosition}
            onMouseDown={handleMouseDown}
            onMouseEnter={() =>
              !isDragging && !dialogPinned && setShowDialog(true)
            }
            onMouseLeave={() => !dialogPinned && setShowDialog(false)}
            title="Click to pin/unpin dialog, double-click to reset position"
          />
        </div>
      </div>
    </>
  );
}
