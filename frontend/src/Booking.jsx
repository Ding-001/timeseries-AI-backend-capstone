"use client"

import { useState, useEffect, useRef } from "react"
import { createPortal } from "react-dom"
import { useNavigate } from "react-router-dom"
import Sidebar from "./Sidebar"
import { useUser } from "./UserContext"
import { getSensorDataAPI, getRealtimeForecastAPI, getSensorDataStatsAPI } from "./api"
import Copyright from "./Copyright"

export default function Booking() {
  const navigate = useNavigate()
  const { isDarkMode } = useUser()

  const [selectedBuilding, setSelectedBuilding] = useState("")
  const [selectedFloor, setSelectedFloor] = useState("")
  const [showRooms, setShowRooms] = useState(false)
  const [selectedRoom, setSelectedRoom] = useState(null)
  const [hoveredRoom, setHoveredRoom] = useState(null)
  const [roomData, setRoomData] = useState({})
  const [animatedRooms, setAnimatedRooms] = useState(new Set())
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")
  const [availableBuildings, setAvailableBuildings] = useState([])
  const [availableFloors, setAvailableFloors] = useState([])
  const [dataInitialized, setDataInitialized] = useState(false)
  const [tooltipPosition, setTooltipPosition] = useState({ x: 0, y: 0 })
  const hoveredRoomRef = useRef(null)

  // 初始化可用建筑物和楼层数据
  const initializeBuildingAndFloorData = async () => {
    try {
      setLoading(true);
      setError("");
      
      // 获取传感器数据统计信息
      const statsResponse = await getSensorDataStatsAPI();
      console.log("传感器数据统计:", statsResponse);
      
      if (statsResponse.total_records === 0) {
        setError("No sensor data available. Please upload sensor data first.");
        return;
      }

      // 获取传感器数据以分析可用的建筑物和楼层
      const sensorResponse = await getSensorDataAPI({ limit: 1000 });
      const sensorData = sensorResponse.data || [];
      
      if (sensorData.length === 0) {
        setError("No sensor data returned from API.");
        return;
      }

      // 提取唯一的建筑物和楼层
      const buildingSet = new Set();
      const floorSet = new Set();
      
      sensorData.forEach(item => {
        if (item.building) {
          buildingSet.add(item.building);
        }
        if (item.level) {
          // 过滤掉明显是房间号的level（如LG02, LG03等）
          const level = item.level;
          // 只保留标准楼层格式：LG, G, L1, L2等，排除带数字后缀的房间号
          if (level && /^(LG|G|L\d+)$/.test(level)) {
            floorSet.add(level);
          }
        }
      });

      const buildings = Array.from(buildingSet).sort();
      
      // 自定义楼层排序：LG -> G -> L1 -> L2 -> ...
      const floors = Array.from(floorSet).sort((a, b) => {
        // LG (Lower Ground) 应该在最前面
        if (a === 'LG' && b !== 'LG') return -1;
        if (b === 'LG' && a !== 'LG') return 1;
        
        // G (Ground) 在LG之后
        if (a === 'G' && b !== 'G' && b !== 'LG') return -1;
        if (b === 'G' && a !== 'G' && a !== 'LG') return 1;
        
        // L开头的楼层按数字排序
        if (a.startsWith('L') && b.startsWith('L')) {
          const numA = parseInt(a.substring(1));
          const numB = parseInt(b.substring(1));
          return numA - numB;
        }
        
        // 其他情况按字母排序
        return a.localeCompare(b);
      });
      
      console.log("可用建筑物:", buildings);
      console.log("可用楼层:", floors);
      
      setAvailableBuildings(buildings);
      setAvailableFloors(floors);
      
      // 设置默认选中第一个建筑物和楼层
      if (buildings.length > 0 && !selectedBuilding) {
        setSelectedBuilding(buildings[0]);
      }
      if (floors.length > 0 && !selectedFloor) {
        setSelectedFloor(floors[0]);
      }
      
      setDataInitialized(true);
      
    } catch (err) {
      console.error("Failed to initialize building and floor data:", err);
      setError(`Failed to load building and floor data: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  // 从传感器数据生成房间数据
  const generateRoomDataFromSensor = async () => {
    if (!showRooms || !selectedBuilding || !selectedFloor) return;
    
    setLoading(true);
    setError("");
    
    try {
      // 获取原始传感器数据
      const sensorResponse = await getSensorDataAPI({ limit: 1000 });
      const sensorData = sensorResponse.data || [];
      
      // 检查是否有有效的传感器数据
      if (sensorData.length === 0) {
        setError("No sensor data available for the selected building and floor.");
        setRoomData({});
        setAnimatedRooms(new Set());
        return;
      }

      // 过滤数据：只显示选中建筑物和楼层的数据
      const filteredData = sensorData.filter(item => 
        item.building === selectedBuilding && item.level === selectedFloor
      );

      console.log(`过滤后的数据 (建筑: ${selectedBuilding}, 楼层: ${selectedFloor}):`, filteredData);

      if (filteredData.length === 0) {
        setError(`No sensor data found for building "${selectedBuilding}" on floor "${selectedFloor}".`);
        setRoomData({});
        setAnimatedRooms(new Set());
        return;
      }

      // 按空间分组传感器数据
      const spaceData = {};
      filteredData.forEach(item => {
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
        setError(`No valid space data found for building "${selectedBuilding}" on floor "${selectedFloor}".`);
        setRoomData({});
        setAnimatedRooms(new Set());
        return;
      }

      // 按空间标识符排序，确保显示顺序一致
      const orderedAvailableSpaces = availableSpaces.sort();
      
      console.log(`找到 ${orderedAvailableSpaces.length} 个房间:`, orderedAvailableSpaces);
      
      // 生成房间数据 - 为每个可用空间创建房间
      const mockData = {};
      
      orderedAvailableSpaces.forEach((spaceKey, index) => {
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
        const displayNumber = spaceKey.replace(/^.*-/, ""); // 提取最后一部分作为房间号
        
        mockData[spaceKey] = {
          id: spaceKey,
          number: displayNumber,
          temp1: typeof temp1 === 'number' ? temp1.toFixed(1) + "°C" : "No Sensor",
          temp2: typeof temp2 === 'number' ? temp2.toFixed(1) + "°C" : "No Sensor",
          co2: typeof co2 === 'number' ? Math.floor(co2) + " ppm" : "No Sensor",
          occupancy: typeof occupancy === 'number' ? Math.floor(occupancy) : "No Sensor",
          maxCapacity: 8,
          humidity: typeof humidity === 'number' ? Math.floor(humidity) + "%" : "No Sensor",
          status: status,
          type: "Room",
          equipment: ["WiFi", "Air Conditioning"],
          lastUpdated: space?.metrics?.Temp2?.timestamp || space?.metrics?.Temp1?.timestamp || space?.metrics?.Temperature?.timestamp || space?.metrics?.CO2?.timestamp || space?.metrics?.temperature?.timestamp || space?.metrics?.co2?.timestamp,
          building: space?.building || selectedBuilding,
          level: space?.level || selectedFloor
        };
      });
      
      console.log('Generated room data:', mockData); // 调试日志
      setRoomData(mockData);

      // 简化房间动画效果
      setAnimatedRooms(new Set());
      const roomKeys = Object.keys(mockData);
      roomKeys.forEach(roomKey => {
        setAnimatedRooms((prev) => new Set([...prev, roomKey]));
      });
      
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

  // 初始化数据
  useEffect(() => {
    initializeBuildingAndFloorData();
  }, []);

  // 生成房間數據
  useEffect(() => {
    if (dataInitialized) {
      generateRoomDataFromSensor();
    }
  }, [showRooms, selectedBuilding, selectedFloor, dataInitialized])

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

  const getRoomColor = (roomKey) => {
    const data = roomData[roomKey]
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
                Select Building and Floor
              </h2>

              <div className="space-y-12">
                {loading && !dataInitialized && (
                  <div className="text-center text-tech-cyan-400">
                    Loading available buildings and floors...
                  </div>
                )}
                
                {error && !dataInitialized && (
                  <div className="text-center text-red-400 mb-4">
                    {error}
                  </div>
                )}

                {dataInitialized && (
                  <>
                    {/* 建筑選擇 */}
                    <div className="space-y-6">
                      <label className="block text-xl font-semibold text-tech-cyan-400 mb-6">Building:</label>
                      <div className="flex gap-8 justify-center flex-wrap">
                        {availableBuildings.map((building) => (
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

                    {/* 楼层選擇 */}
                    <div className="space-y-6">
                      <label className="block text-xl font-semibold text-tech-cyan-400 mb-6">Floor:</label>
                      <div className="flex gap-4 justify-center flex-wrap max-w-2xl mx-auto">
                        {availableFloors.map((floor) => (
                          <button
                            key={floor}
                            onClick={() => setSelectedFloor(floor)}
                            className={`px-8 py-4 rounded-xl text-lg font-semibold transition-all duration-300 min-w-[100px] ${
                              selectedFloor === floor
                                ? "tech-button tech-glow"
                                : "tech-glass-card hover:bg-tech-cyan-400/20 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                            }`}
                          >
                            {floor}
                          </button>
                        ))}
                      </div>
                    </div>
                  </>
                )}

                {/* 顯示房間按鈕 */}
                {dataInitialized && selectedBuilding && selectedFloor && (
                  <div className="flex justify-center mt-16">
                    <button
                      onClick={handleShowRooms}
                      className="px-16 py-6 rounded-xl text-lg font-semibold tech-button min-w-[200px]"
                      style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
                    >
                      Show Rooms on {selectedFloor}
                    </button>
                  </div>
                )}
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
        <div className="px-8 pt-6 pb-2 tech-glass-card border-b border-tech-cyan-400/30">
          <div className="max-w-4xl mx-auto flex items-center justify-between" style={{ paddingLeft: '24px', paddingRight: '24px' }}>
            <h2 className="text-2xl font-bold text-tech-cyan-400 text-center drop-shadow-lg">
              Building {selectedBuilding} - Floor {selectedFloor}
            </h2>
            <div className="flex items-center justify-end">
              <div className="text-sm text-white/70" style={{ marginRight: '32px' }}>
                Rooms: {Object.keys(roomData).length} | 
                Building: {selectedBuilding} | Floor: {selectedFloor}
              </div>
              {error && (
                <div className="text-yellow-400 text-sm" style={{ marginRight: '32px' }}>
                  {error}
                </div>
              )}
              <button
                onClick={generateRoomDataFromSensor}
                disabled={loading}
                className="px-4 py-2 bg-tech-cyan-400 hover:bg-tech-cyan-500 disabled:bg-gray-400 disabled:cursor-not-allowed rounded-lg text-sm font-medium text-black transition tech-glow hover:shadow-tech-cyan-400/50"
                style={{ marginRight: '16px' }}
              >
                {loading ? "Loading..." : "Refresh Data"}
              </button>
              <button
                onClick={handleBack}
                className="px-4 py-2 bg-tech-cyan-400/20 hover:bg-tech-cyan-400/30 text-white hover:text-tech-cyan-400 border border-tech-cyan-400/30 rounded-lg text-sm font-medium transition backdrop-blur-sm"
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
              {/* 房间网格容器 - 使用统一的tech-glass-card样式 */}
              <div className="tech-glass-card rounded-3xl p-8 shadow-2xl">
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
                  {Object.keys(roomData).map((roomKey, index) => {
                    const room = roomData[roomKey]
                    const isHovered = hoveredRoom === roomKey
                    const isSelected = selectedRoom === roomKey
                    const isAnimated = animatedRooms.has(roomKey)
                    
                    // 计算网格布局参数
                    const totalRooms = Object.keys(roomData).length
                    const cols = totalRooms <= 4 ? 2 : totalRooms <= 6 ? 3 : 4
                    const currentRow = Math.floor(index / cols)
                    const isFirstRow = currentRow === 0

                    return (
                      <div
                        key={roomKey}
                        ref={isHovered ? hoveredRoomRef : null}
                        onClick={() => setSelectedRoom(selectedRoom === roomKey ? null : roomKey)}
                        onMouseEnter={(e) => {
                          setHoveredRoom(roomKey)
                          const rect = e.currentTarget.getBoundingClientRect()
                          const viewportHeight = window.innerHeight
                          const spaceAbove = rect.top
                          const spaceBelow = viewportHeight - rect.bottom
                          
                          // 智能定位：选择空间更大的一侧
                          const showBelow = spaceAbove < 300 || spaceAbove < spaceBelow
                          
                          setTooltipPosition({
                            x: rect.left + rect.width / 2,
                            y: showBelow ? rect.bottom + 12 : rect.top - 12,
                            showBelow
                          })
                        }}
                        onMouseLeave={() => {
                          setHoveredRoom(null)
                        }}
                        className={`
                          relative w-48 h-48 cursor-pointer transition-all duration-300 
                          rounded-2xl border-2 backdrop-blur-sm flex flex-col items-center justify-center
                          ${getRoomColor(roomKey)}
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
                            {room?.number || roomKey}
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


                      </div>
                    )
                  })}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* 選中房間的詳細資訊 - 完整动画支持 */}
        <div className={`border-t-2 border-tech-cyan-400/50 tech-glass-card shadow-lg transition-all duration-500 ease-in-out overflow-hidden ${
          selectedRoom && roomData[selectedRoom] 
            ? 'max-h-[600px] opacity-100' 
            : 'max-h-0 opacity-0'
        }`}>
          <div className={`transition-all duration-500 ease-in-out ${
            selectedRoom && roomData[selectedRoom] 
              ? 'transform translate-y-0 opacity-100' 
              : 'transform -translate-y-8 opacity-0'
          }`}>
            {selectedRoom && roomData[selectedRoom] ? (
              <div className="p-4">
                <div className="max-w-4xl mx-auto rounded-2xl p-4" style={{ paddingLeft: '24px', paddingRight: '24px' }}>
                  <h3 className="text-lg font-semibold text-tech-cyan-400 mb-4 text-center transition-all duration-300">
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
                          {roomData[selectedRoom].occupancy === "No Sensor" ? "No Sensor" : `${roomData[selectedRoom].occupancy}/${roomData[selectedRoom].maxCapacity}`}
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
            ) : (
              <div className="p-4">
                <div className="max-w-4xl mx-auto rounded-2xl p-4" style={{ paddingLeft: '24px', paddingRight: '24px' }}>
                  {/* 占位内容，确保消失动画正常 */}
                </div>
              </div>
            )}
          </div>
        </div>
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
      
      {/* Portal渲染的悬停提示框 - 统一样式 + 动画 */}
      {typeof document !== 'undefined' && createPortal(
        <div
          className={`fixed pointer-events-none transition-all duration-300 ease-out ${
            hoveredRoom && roomData[hoveredRoom] ? 'opacity-100 scale-100' : 'opacity-0 scale-95'
          }`}
          style={{
            left: tooltipPosition.x,
            top: tooltipPosition.y,
            transform: tooltipPosition.showBelow ? 'translateX(-50%)' : 'translate(-50%, -100%)',
            zIndex: 999999,
          }}
        >
          {hoveredRoom && roomData[hoveredRoom] && (
            <div className="tech-glass-card p-4 min-w-[240px] shadow-2xl" style={{ borderRadius: '0.75rem' }}>
              <div className="text-sm font-bold text-tech-cyan-400 mb-3 drop-shadow-sm">Room {roomData[hoveredRoom].id}</div>
              <div className="text-xs space-y-2">
                <div className="flex justify-between items-center">
                  <span className="text-gray-600 dark:text-gray-400">Type:</span>
                  <span className="text-gray-800 dark:text-gray-200 font-medium">{roomData[hoveredRoom].type}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-600 dark:text-gray-400">Temp 1:</span>
                  <span className="text-gray-800 dark:text-gray-200 font-medium">{roomData[hoveredRoom].temp1}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-600 dark:text-gray-400">Temp 2:</span>
                  <span className="text-gray-800 dark:text-gray-200 font-medium">{roomData[hoveredRoom].temp2}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-600 dark:text-gray-400">CO2:</span>
                  <span className="text-gray-800 dark:text-gray-200 font-medium">{roomData[hoveredRoom].co2}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-600 dark:text-gray-400">Occupancy:</span>
                  <span className="text-gray-800 dark:text-gray-200 font-medium">
                    {roomData[hoveredRoom].occupancy === "No Sensor" ? "No Sensor" : `${roomData[hoveredRoom].occupancy}/${roomData[hoveredRoom].maxCapacity}`}
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-600 dark:text-gray-400">Building:</span>
                  <span className="text-gray-800 dark:text-gray-200 font-medium">{roomData[hoveredRoom].building}</span>
                </div>
              </div>
            </div>
          )}
        </div>,
        document.body
      )}
    </div>
  )
}
