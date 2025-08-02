"use client"

import { useState, useEffect } from "react"
import { useNavigate } from "react-router-dom"
import Sidebar from "./Sidebar"
import { useUser } from "./UserContext"
import { getSensorDataAPI, getRealtimeForecastAPI, getSensorDataStatsAPI } from "./api"
import Copyright from "./Copyright"

export default function Booking() {
  const navigate = useNavigate()
  const { isDarkMode } = useUser()

  const [selectedBuilding, setSelectedBuilding] = useState("C27")
  const [selectedRoomCount, setSelectedRoomCount] = useState("4")
  const [showRooms, setShowRooms] = useState(false)
  const [selectedRoom, setSelectedRoom] = useState(null)
  const [hoveredRoom, setHoveredRoom] = useState(null)
  const [roomData, setRoomData] = useState({})
  const [animatedRooms, setAnimatedRooms] = useState(new Set())
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")

  const buildings = ["K17", "C27"]
  const roomCounts = [1, 2, 3, 4, 5, 6, 7]

  // 从传感器数据生成房间数据
  const generateRoomDataFromSensor = async () => {
    if (!showRooms) return;
    
    setLoading(true);
    setError("");
    
    try {
      // 获取原始传感器数据
      const sensorResponse = await getSensorDataAPI({ limit: 500 });
      const sensorData = sensorResponse.data || [];
      
      // 检查是否有有效的传感器数据
      if (sensorData.length === 0) {
        // 获取统计信息来诊断问题
        try {
          const statsResponse = await getSensorDataStatsAPI();
          console.log("传感器数据统计:", statsResponse);
          
          if (statsResponse.total_records === 0) {
            setError("No sensor data in database. Please upload sensor data files through the Upload Data page first.");
          } else {
            setError(`Database has ${statsResponse.total_records} sensor records, but no data returned. Check API filters or data format.`);
          }
        } catch (statsError) {
          console.error("Failed to get stats:", statsError);
          setError("No sensor data available. Please upload sensor data first or check if the system is collecting data.");
        }
        setRoomData({});
        setAnimatedRooms(new Set());
        return;
      }

      // 按空间分组传感器数据
      const spaceData = {};
      sensorData.forEach(item => {
        if (item.space && item.building) {
          const spaceKey = item.space;
          if (!spaceData[spaceKey]) {
            spaceData[spaceKey] = {
              space: item.space,
              building: item.building,
              level: item.level,
              metrics: {}
            };
          }
          spaceData[spaceKey].metrics[item.metric] = {
            value: item.value,
            timestamp: item.ts
          };
        }
      });
      
      console.log("转换后的空间数据:", spaceData); // 调试日志

      const availableSpaces = Object.keys(spaceData);
      
      // 检查是否有可用的空间数据
      if (availableSpaces.length === 0) {
        setError("No valid space data found in sensor readings. Please check the data format.");
        setRoomData({});
        setAnimatedRooms(new Set());
        return;
      }

      // 优先使用有数据的房间，按特定顺序排列
      const preferredRooms = [
        "K-C27-G02", "K-C27-G03", "K-C27-G07", "K-C27-G18",
        "K-C27-106", "K-C27-107", "K-C27-108", "K-C27-109", "K-C27-110"
      ];
      
      // 过滤出实际可用的房间，按优先顺序排列
      const orderedAvailableSpaces = preferredRooms.filter(room => availableSpaces.includes(room))
        .concat(availableSpaces.filter(room => !preferredRooms.includes(room)));
      
      // 生成房间数据 - 只使用真实数据
      const mockData = {};
      
      for (let i = 1; i <= Number.parseInt(selectedRoomCount); i++) {
        const spaceKey = orderedAvailableSpaces[i - 1];
        
        // 如果没有足够的真实空间数据，就不创建这个房间
        if (!spaceKey) {
          break;
        }
        
        const space = spaceData[spaceKey];
        
        // 获取传感器数据，分别获取Temp1和Temp2
        const temp1 = space?.metrics?.Temp1?.value;
        const temp2 = space?.metrics?.Temp2?.value;
        const co2 = space?.metrics?.CO2?.value || space?.metrics?.co2?.value;
        const humidity = space?.metrics?.Humidity?.value || space?.metrics?.humidity?.value;
        const occupancy = space?.metrics?.Occupancy?.value || space?.metrics?.occupancy?.value;
        

        
        // 根据可用数据判断房间状态
        let status = "unknown";
        if (typeof temp1 === 'number' || typeof temp2 === 'number') {
          // 如果有温度数据，认为房间可用
          status = "available";
        } else if (typeof co2 === 'number') {
          if (co2 <= 800) {
            status = "available";
          } else if (co2 <= 1000) {
            status = "occupied";
          } else {
            status = "maintenance";
          }
        }
        
        // 从房间ID中提取显示编号
        const displayNumber = spaceKey.replace("K-C27-", "");
        
        mockData[i] = {
          id: spaceKey,
          number: displayNumber,
          temp1: typeof temp1 === 'number' ? temp1.toFixed(1) + "°C" : "No Sensor",
          temp2: typeof temp2 === 'number' ? temp2.toFixed(1) + "°C" : "No Sensor",
          co2: typeof co2 === 'number' ? Math.floor(co2) + " ppm" : "No Sensor",
          occupancy: typeof occupancy === 'number' ? Math.floor(occupancy) : "No Sensor",
          maxCapacity: 8,
          humidity: typeof humidity === 'number' ? Math.floor(humidity) + "%" : "No Sensor",
          status: status,
          type: "Room", // 简化类型，因为我们没有这个真实数据
          equipment: ["WiFi", "Air Conditioning"], // 基础设备
          lastUpdated: space?.metrics?.Temp2?.timestamp || space?.metrics?.Temp1?.timestamp || space?.metrics?.Temperature?.timestamp || space?.metrics?.CO2?.timestamp || space?.metrics?.temperature?.timestamp || space?.metrics?.co2?.timestamp,
          building: space?.building || selectedBuilding,
          level: space?.level || selectedBuilding
        };
      }
      
      // 如果没有可用空间但用户想要显示房间，创建占位房间
      if (Object.keys(mockData).length === 0 && Number.parseInt(selectedRoomCount) > 0) {
        // 创建占位房间来显示"无数据"状态
        for (let i = 1; i <= Number.parseInt(selectedRoomCount); i++) {
          mockData[i] = {
            id: `${selectedBuilding}-${i.toString().padStart(3, "0")}`,
            number: i.toString().padStart(3, "0"),
            temp1: "N/A",
            temp2: "N/A",
            co2: "N/A",
            occupancy: "N/A",
            maxCapacity: 8,
            humidity: "N/A",
            status: "no-data",
            type: "Room",
            equipment: [],
            lastUpdated: null,
            building: selectedBuilding,
            level: selectedBuilding
          };
        }
      }
      
      console.log('Generated room data:', mockData); // 调试日志
      setRoomData(mockData);

      // 简化房间动画效果
      setAnimatedRooms(new Set());
      const roomCount = Object.keys(mockData).length;
      for (let i = 1; i <= roomCount; i++) {
        setAnimatedRooms((prev) => new Set([...prev, i]));
      }
      
    } catch (err) {
      console.error("Failed to fetch sensor data:", err);
      setError(`Failed to load sensor data: ${err.message}`);
      
      // 不使用假数据作为后备，直接显示错误状态
      setRoomData({});
      setAnimatedRooms(new Set());
    } finally {
      setLoading(false);
    }
  };

  // 生成房間數據
  useEffect(() => {
    generateRoomDataFromSensor();
  }, [showRooms, selectedBuilding, selectedRoomCount])

  const handleShowRooms = () => {
    setShowRooms(true)
  }

  const handleBack = () => {
    setShowRooms(false)
    setSelectedRoom(null)
    setHoveredRoom(null)
    setAnimatedRooms(new Set())
    setError("")
  }

  const getRoomColor = (roomNumber) => {
    const data = roomData[roomNumber]
    if (!data) return "bg-tech-cyan-400/40 border-tech-cyan-400 backdrop-blur-md"

    switch (data.status) {
      case "available":
        return "bg-emerald-500/40 border-emerald-400 text-white backdrop-blur-md hover:bg-emerald-500/50"
      case "occupied":
        return "bg-red-500/40 border-red-400 text-white backdrop-blur-md hover:bg-red-500/50"
      case "maintenance":
        return "bg-amber-500/40 border-amber-400 text-white backdrop-blur-md hover:bg-amber-500/50"
      case "unknown":
        return "bg-gray-500/40 border-gray-400 text-white backdrop-blur-md hover:bg-gray-500/50"
      case "no-data":
        return "bg-slate-600/40 border-slate-500 text-white backdrop-blur-md hover:bg-slate-600/50"
      default:
        return "bg-tech-cyan-500/40 border-tech-cyan-400 text-white backdrop-blur-md hover:bg-tech-cyan-500/50"
    }
  }

  const getStatusText = (status) => {
    switch (status) {
      case "available":
        return "Available"
      case "occupied":
        return "Occupied"
      case "maintenance":
        return "Maintenance"
      case "unknown":
        return "Unknown"
      case "no-data":
        return "No Data"
      default:
        return "Unknown"
    }
  }

  if (!showRooms) {
    // 選擇介面
    return (
      <div className="flex h-screen w-screen relative app-background overflow-hidden">
        <div className="absolute inset-0 tech-bg-blur"></div>
        <Sidebar />

        <div className="flex-1 flex flex-col relative z-10">
          {/* Header */}
          <div className="w-full text-center py-[20px] border-b border-tech-cyan-400/30 shadow-lg tech-glass-card flex-shrink-0">
            <span className="tech-title font-bold tracking-widest text-[22px] tech-float tracking-[0.12em]">
              Building Sensor Data Analysis System
            </span>
          </div>

          {/* 選擇介面 */}
          <div className="flex-1 flex items-center justify-center p-8">
            <div className="w-full max-w-[900px] mx-auto px-16 py-20 tech-glass-card tech-border rounded-3xl shadow-tech-card">
              <h2 className="text-3xl font-semibold mb-16 text-center text-tech-cyan-400 tech-title">
                Select Building and Room Configuration
              </h2>

              <div className="space-y-12">
                {/* 建筑選擇 */}
                <div className="space-y-6">
                  <label className="block text-xl font-semibold text-tech-cyan-400 mb-6">Building:</label>
                  <div className="flex gap-8 justify-center">
                    {buildings.map((building) => (
                      <button
                        key={building}
                        onClick={() => setSelectedBuilding(building)}
                        className={`px-12 py-6 rounded-xl text-lg font-semibold transition-all duration-300 min-w-[120px] ${
                          selectedBuilding === building
                            ? "tech-button tech-glow"
                            : "tech-glass-card hover:bg-tech-cyan-400/20 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                        }`}
                      >
                        {building}
                      </button>
                    ))}
                  </div>
                </div>

                {/* 房間數量選擇 */}
                <div className="space-y-6">
                  <label className="block text-xl font-semibold text-tech-cyan-400 mb-6">Number of Rooms:</label>
                  <div className="grid grid-cols-4 gap-4 max-w-lg mx-auto">
                    {roomCounts.map((count) => (
                      <button
                        key={count}
                        onClick={() => setSelectedRoomCount(count.toString())}
                        className={`px-6 py-4 rounded-xl text-lg font-semibold transition-all duration-300 min-w-[80px] ${
                          selectedRoomCount === count.toString()
                            ? "tech-button tech-glow"
                            : "tech-glass-card hover:bg-tech-cyan-400/20 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                        }`}
                      >
                        {count}
                      </button>
                    ))}
                  </div>
                </div>

                {/* 顯示房間按鈕 */}
                <div className="flex justify-center mt-16">
                  <button
                    onClick={handleShowRooms}
                    className="px-16 py-6 rounded-xl text-lg font-semibold tech-button min-w-[200px]"
                    style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
                  >
                    Show the Room
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
        <Copyright />
      </div>
    )
  }

  // 房間網格介面
  return (
    <div className="flex h-screen w-screen relative app-background overflow-hidden">
      <div className="absolute inset-0 tech-bg-blur"></div>
      <Sidebar />

      <div className="flex-1 flex flex-col relative z-10">
        {/* Header */}
        <div className="w-full text-center py-[20px] border-b border-tech-cyan-400/30 shadow-lg tech-glass-card flex-shrink-0">
          <span className="tech-title font-bold tracking-widest text-[22px] tech-float tracking-[0.12em]">
            Building Sensor Data Analysis System
          </span>
        </div>

        {/* 建筑標題和刷新按钮 */}
        <div className="px-8 pt-6 pb-2">
          <div className="max-w-4xl mx-auto flex items-center justify-between">
            <h2 className="text-2xl font-bold text-tech-cyan-400 text-center drop-shadow-lg">
              Building {selectedBuilding} - Room Configuration
            </h2>
            <div className="flex items-center gap-4">
              <div className="text-sm text-white/70">
                Rooms: {Object.keys(roomData).length} | 
                Data Status: {Object.keys(roomData).length > 0 ? 
                  Object.values(roomData).map(r => r.status).join(', ') : 'No Data'}
              </div>
              {error && (
                <div className="text-yellow-400 text-sm">
                  {error}
                </div>
              )}
              <button
                onClick={generateRoomDataFromSensor}
                disabled={loading}
                className="px-4 py-2 bg-tech-cyan-400 hover:bg-tech-cyan-500 disabled:bg-gray-400 disabled:cursor-not-allowed rounded-lg text-sm font-medium text-black transition tech-glow hover:shadow-tech-cyan-400/50"
              >
                {loading ? "Loading..." : "Refresh Data"}
              </button>
              <button
                onClick={handleBack}
                className="px-4 py-2 tech-glass-card hover:bg-tech-cyan-400/20 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30 rounded-lg text-sm font-medium transition"
              >
                Back
              </button>
            </div>
          </div>
        </div>

        {/* 房間網格 */}
        <div className="flex-1 overflow-y-auto">
          <div className="flex items-center justify-center p-8 min-h-full">
            <div className="max-w-4xl mx-auto">
              {/* 房间网格容器 - 添加圆角框和模糊背景 */}
              <div className="bg-white/10 backdrop-blur-md rounded-3xl p-8 border border-white/20 shadow-2xl"
                   style={{
                     backdropFilter: "blur(20px) saturate(180%)",
                     WebkitBackdropFilter: "blur(20px) saturate(180%)",
                     background: "rgba(255, 255, 255, 0.08)"
                   }}>
                {loading ? (
                  <div className="flex items-center justify-center py-20">
                    <div className="text-tech-cyan-400 text-lg">Loading sensor data...</div>
                  </div>
                ) : Object.keys(roomData).length === 0 ? (
                  <div className="flex flex-col items-center justify-center py-20">
                    <div className="text-red-400 text-lg mb-4">No Room Data Available</div>
                    <div className="text-white/70 text-center max-w-md">
                      {error || "No sensor data found. Please ensure sensor data has been uploaded and the system is collecting data properly."}
                    </div>
                    <button
                      onClick={generateRoomDataFromSensor}
                      className="mt-6 px-6 py-3 bg-tech-cyan-400 hover:bg-tech-cyan-500 rounded-lg text-black font-medium transition tech-glow hover:shadow-tech-cyan-400/50"
                    >
                      Retry Loading Data
                    </button>
                  </div>
                ) : (
                  <div
                    className={`grid gap-6 ${
                      Object.keys(roomData).length <= 4
                        ? "grid-cols-2"
                        : Object.keys(roomData).length <= 6
                          ? "grid-cols-3"
                          : "grid-cols-4"
                    }`}
                  >
                  {Object.keys(roomData).map((roomNumber) => {
                    const room = roomData[roomNumber]
                    const isHovered = hoveredRoom === roomNumber
                    const isSelected = selectedRoom === roomNumber
                    const isAnimated = animatedRooms.has(roomNumber)

                    return (
                      <div
                        key={roomNumber}
                        onClick={() => setSelectedRoom(selectedRoom === roomNumber ? null : roomNumber)}
                        onMouseEnter={() => setHoveredRoom(roomNumber)}
                        onMouseLeave={() => setHoveredRoom(null)}
                        className={`
                          relative w-48 h-48 cursor-pointer transition-all duration-300 
                          rounded-2xl border-2 backdrop-blur-sm flex flex-col items-center justify-center
                          ${getRoomColor(roomNumber)}
                          ${isHovered && !isSelected ? "scale-105 shadow-lg transform -translate-y-1" : ""}
                          ${isSelected ? "tech-glow transform -translate-y-1 scale-105" : ""}
                          opacity-100
                        `}
                      >
                        <div className="text-center">
                          <div className="text-2xl font-bold mb-2 text-white px-4 py-2 rounded-xl backdrop-blur-md bg-black/30 border border-white/20 shadow-lg"
                               style={{
                                 backdropFilter: "blur(12px) saturate(150%)",
                                 WebkitBackdropFilter: "blur(12px) saturate(150%)",
                                 textShadow: "0 2px 4px rgba(0,0,0,0.5)"
                               }}>
                            {room?.number || roomNumber.toString().padStart(2, "0")}
                          </div>
                          {room && (
                            <div className="text-sm font-medium px-3 py-1 rounded-full backdrop-blur-md bg-white/30 text-white border border-white/20 shadow-md"
                                 style={{
                                   backdropFilter: "blur(8px) saturate(120%)",
                                   WebkitBackdropFilter: "blur(8px) saturate(120%)"
                                 }}>
                              {getStatusText(room.status)}
                            </div>
                          )}
                          {/* 调试信息 */}
                          <div className="text-xs text-white/50 mt-1">
                            {room?.id || 'No ID'}
                          </div>
                        </div>

                        {/* 懸停提示框 */}
                        {isHovered && room && (
                          <div
                            className="absolute left-1/2 transform -translate-x-1/2 z-50 animate-fade-in"
                            style={{
                              bottom: "100%",
                              marginBottom: "12px",
                            }}
                          >
                            <div
                              className={`relative p-4 shadow-2xl border min-w-[240px] rounded-2xl ${
                                isDarkMode ? "bg-gray-800 border-gray-600" : "bg-white border-gray-200"
                              }`}
                              style={{
                                backdropFilter: "blur(24px) saturate(200%)",
                                WebkitBackdropFilter: "blur(24px) saturate(200%)",
                                background: isDarkMode ? "rgba(31, 41, 55, 0.98)" : "rgba(255, 255, 255, 0.98)",
                              }}
                            >
                              <div className="text-sm font-bold text-tech-cyan-400 mb-2">Room {room.id}</div>
                              <div className="text-xs space-y-1">
                                <div className="flex justify-between">
                                  <span className="text-gray-600 dark:text-gray-400">Type:</span>
                                  <span className="text-gray-800 dark:text-gray-200 font-medium">{room.type}</span>
                                </div>
                                <div className="flex justify-between">
                                  <span className="text-gray-600 dark:text-gray-400">Temp 1:</span>
                                  <span className="text-gray-800 dark:text-gray-200 font-medium">{room.temp1}</span>
                                </div>
                                <div className="flex justify-between">
                                  <span className="text-gray-600 dark:text-gray-400">Temp 2:</span>
                                  <span className="text-gray-800 dark:text-gray-200 font-medium">{room.temp2}</span>
                                </div>
                                <div className="flex justify-between">
                                  <span className="text-gray-600 dark:text-gray-400">CO2:</span>
                                  <span className="text-gray-800 dark:text-gray-200 font-medium">{room.co2}</span>
                                </div>
                                <div className="flex justify-between">
                                  <span className="text-gray-600 dark:text-gray-400">Occupancy:</span>
                                  <span className="text-gray-800 dark:text-gray-200 font-medium">
                                    {room.occupancy}/{room.maxCapacity}
                                  </span>
                                </div>
                                <div className="flex justify-between">
                                  <span className="text-gray-600 dark:text-gray-400">Building:</span>
                                  <span className="text-gray-800 dark:text-gray-200 font-medium">{room.building}</span>
                                </div>
                              </div>
                            </div>
                          </div>
                        )}
                      </div>
                    )
                  })}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* 選中房間的詳細資訊 - 加邊界 */}
        {selectedRoom && roomData[selectedRoom] && (
          <div className="border-t-2 border-tech-cyan-400/50 p-4 tech-glass-card shadow-lg">
            <div className="max-w-4xl mx-auto border border-tech-cyan-400/30 rounded-2xl p-4 bg-tech-cyan-400/5">
              <h3 className="text-lg font-semibold text-tech-cyan-400 mb-4 text-center">
                Room Details - {roomData[selectedRoom].id}
              </h3>
              <div className="grid md:grid-cols-3 gap-4">
                <div className="space-y-3">
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">Temp 1:</span>
                    <span className="text-tech-cyan-400 font-semibold">{roomData[selectedRoom].temp1}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">Temp 2:</span>
                    <span className="text-tech-cyan-400 font-semibold">{roomData[selectedRoom].temp2}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">CO2 Level:</span>
                    <span className="text-tech-cyan-400 font-semibold">{roomData[selectedRoom].co2}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">Occupancy:</span>
                    <span className="text-tech-cyan-400 font-semibold">
                      {roomData[selectedRoom].occupancy}/{roomData[selectedRoom].maxCapacity}
                    </span>
                  </div>
                </div>
                <div className="space-y-3">
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">Humidity:</span>
                    <span className="text-white/90">{roomData[selectedRoom].humidity}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">Status:</span>
                    <span className="text-white/90">{getStatusText(roomData[selectedRoom].status)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">Type:</span>
                    <span className="text-white/90">{roomData[selectedRoom].type}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">Building:</span>
                    <span className="text-white/90">{roomData[selectedRoom].building}</span>
                  </div>
                </div>
                <div>
                  <div className="text-gray-600 dark:text-gray-400 mb-3">Equipment:</div>
                  <div className="flex flex-wrap gap-2">
                    {roomData[selectedRoom].equipment.map((eq, i) => (
                      <span key={i} className="text-sm bg-tech-cyan-400/20 text-tech-cyan-400 px-3 py-1 rounded-lg">
                        {eq}
                      </span>
                    ))}
                  </div>
                  {roomData[selectedRoom].lastUpdated && (
                    <div className="mt-3 text-xs text-gray-500 dark:text-gray-400">
                      Last updated: {new Date(roomData[selectedRoom].lastUpdated).toLocaleString()}
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      <style jsx>{`
        @keyframes fade-in-up {
          from {
            opacity: 0;
            transform: translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        .animate-fade-in-up {
          animation: fade-in-up 0.6s ease-out;
        }
      `}</style>
      <Copyright />
    </div>
  )
}
