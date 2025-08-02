import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";
import Copyright from "./Copyright";

export default function Booking() {
  const navigate = useNavigate();
  const { isDarkMode } = useUser();
  
  // Room data with enhanced information
  const rooms = [
    { id: "K-C27-106", number: "106", status: "available", floor: 1, capacity: 4, type: "Meeting Room", equipment: ["WiFi", "Projector", "Whiteboard"], temperature: "22°C", humidity: "45%" },
    { id: "K-C27-107", number: "107", status: "occupied", floor: 1, capacity: 6, type: "Laboratory", equipment: ["WiFi", "Lab Equipment", "Ventilation"], temperature: "24°C", humidity: "50%" },
    { id: "K-C27-108", number: "108", status: "available", floor: 1, capacity: 2, type: "Office", equipment: ["WiFi", "Desk", "Storage"], temperature: "21°C", humidity: "43%" },
    { id: "K-C27-109", number: "109", status: "maintenance", floor: 1, capacity: 8, type: "Conference Room", equipment: ["WiFi", "Video Conference", "Sound System"], temperature: "20°C", humidity: "48%" },
    { id: "K-C27-110", number: "110", status: "available", floor: 1, capacity: 4, type: "Research Room", equipment: ["WiFi", "Computers", "Printer"], temperature: "23°C", humidity: "46%" },
    { id: "K-C27-111", number: "111", status: "occupied", floor: 1, capacity: 3, type: "Office", equipment: ["WiFi", "Desk", "Phone"], temperature: "25°C", humidity: "52%" },
    { id: "K-C27-113", number: "113", status: "available", floor: 1, capacity: 6, type: "Laboratory", equipment: ["WiFi", "Lab Equipment", "Safety Equipment"], temperature: "22°C", humidity: "44%" },
    { id: "K-C27-114", number: "114", status: "available", floor: 1, capacity: 2, type: "Study Room", equipment: ["WiFi", "Desk", "Lighting"], temperature: "21°C", humidity: "42%" },
    { id: "K-C27-115", number: "115", status: "occupied", floor: 1, capacity: 4, type: "Meeting Room", equipment: ["WiFi", "Projector", "Chairs"], temperature: "26°C", humidity: "55%" },
    { id: "K-C27-116", number: "116", status: "available", floor: 1, capacity: 5, type: "Research Room", equipment: ["WiFi", "Computers", "Scanner"], temperature: "20°C", humidity: "41%" },
    { id: "K-C27-117", number: "117", status: "available", floor: 1, capacity: 3, type: "Office", equipment: ["WiFi", "Desk", "Cabinet"], temperature: "23°C", humidity: "47%" },
    { id: "K-C27-118", number: "118", status: "maintenance", floor: 1, capacity: 8, type: "Laboratory", equipment: ["WiFi", "Lab Equipment", "Fume Hood"], temperature: "19°C", humidity: "40%" },
    { id: "K-C27-120", number: "120", status: "available", floor: 1, capacity: 6, type: "Training Room", equipment: ["WiFi", "Projector", "Tables"], temperature: "24°C", humidity: "49%" },
    { id: "K-C27-122", number: "122", status: "occupied", floor: 1, capacity: 4, type: "Research Room", equipment: ["WiFi", "Computers", "Printer"], temperature: "22°C", humidity: "46%" }
  ];

  const [selectedRoom, setSelectedRoom] = useState(null);
  const [hoveredRoom, setHoveredRoom] = useState(null);
  const [isDetailsExpanded, setIsDetailsExpanded] = useState(false);

  // Handle animation timing
  useEffect(() => {
    if (selectedRoom) {
      // Small delay to trigger CSS transition
      requestAnimationFrame(() => {
        setIsDetailsExpanded(true);
      });
    } else {
      setIsDetailsExpanded(false);
    }
  }, [selectedRoom]);

  // Get room status color
  const getStatusColor = (status, isSelected) => {
    const baseClasses = isSelected ? "active-glow" : "";
    
    switch (status) {
      case "available":
        return `bg-emerald-500/20 border-emerald-400 text-emerald-600 dark:text-emerald-400 hover:bg-emerald-500/30 hover:shadow-emerald-500/20 ${baseClasses}`;
      case "occupied":
        return `bg-red-500/20 border-red-400 text-red-600 dark:text-red-400 hover:bg-red-500/30 hover:shadow-red-500/20 ${baseClasses}`;
      case "maintenance":
        return `bg-amber-500/20 border-amber-400 text-amber-600 dark:text-amber-400 hover:bg-amber-500/30 hover:shadow-amber-500/20 ${baseClasses}`;
      default:
        return `bg-tech-cyan-500/20 border-tech-cyan-400 text-tech-cyan-600 dark:text-tech-cyan-400 hover:bg-tech-cyan-500/30 hover:shadow-tech-cyan-500/20 ${baseClasses}`;
    }
  };

  // Get room status text
  const getStatusText = (status) => {
    switch (status) {
      case "available":
        return "Available";
      case "occupied":
        return "Occupied";
      case "maintenance":
        return "Maintenance";
      default:
        return "Unknown";
    }
  };

  // Get room type icon
  const getRoomTypeIcon = (type) => {
    switch (type) {
      case "Meeting Room":
      case "Conference Room":
        return "🏢";
      case "Laboratory":
        return "🔬";
      case "Office":
        return "💼";
      case "Research Room":
        return "📚";
      case "Study Room":
        return "📖";
      case "Training Room":
        return "🎓";
      default:
        return "🏠";
    }
  };

  return (
    <div className="flex h-screen w-screen relative app-background overflow-hidden">
      {/* 科技感背景覆蓋層 */}
      <div className="absolute inset-0 tech-bg-blur"></div>
      
      <Sidebar />
      <div className="flex-1 flex flex-col relative z-10">
        {/* 科技感標題欄 - 固定在顶部 */}
        <div className="w-full text-center py-[20px] border-b border-tech-cyan-400/30 shadow-lg tech-glass-card flex-shrink-0">
          <span className="tech-title font-bold tracking-widest text-[22px] tech-float tracking-[0.12em]">
            Building Sensor Data Analysis System
          </span>
        </div>

        {/* 内容区域 - 可滚动 */}
        <div className="flex-1 overflow-y-auto">
          <div className="flex items-center justify-center p-[32px] min-h-full">
            <div className="max-w-[1400px] w-full">
              <div className="tech-glass-card tech-border bg-white dark:bg-gray-800 rounded-3xl shadow-tech-card transition-all duration-500 ease-in-out">
                <div className="p-12">
                {/* Title Section */}
                <div className="mb-8 px-4">
                  <h2 className="text-2xl font-bold text-tech-cyan-400 tech-title mb-2">Building C27 Floor Plan</h2>
                <p className="text-gray-600 dark:text-gray-400">
                  Technology Building C27 Floor Plan
                </p>
              </div>

                {/* Status Legend */}
                <div className="flex gap-6 flex-wrap mb-8 px-6">
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full bg-emerald-400"></div>
                  <span className="text-sm text-gray-600 dark:text-gray-300">Available</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full bg-red-400"></div>
                  <span className="text-sm text-gray-600 dark:text-gray-300">Occupied</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full bg-amber-400"></div>
                  <span className="text-sm text-gray-600 dark:text-gray-300">Maintenance</span>
                </div>
              </div>

                {/* Floor Plan Grid */}
                <div className="bg-gray-50 dark:bg-gray-700 rounded-2xl p-10 mb-8 mx-6">
                <div className="mb-4">
                  <h3 className="text-lg font-semibold text-gray-800 dark:text-gray-200">
                    Floor Plan Layout
                  </h3>
                </div>
                
                <div className="grid grid-cols-7 gap-2 p-4 bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-600">
                  {/* Row 1 */}
                  <div className="col-span-2 h-20 bg-gray-100 dark:bg-gray-700/50 rounded-lg border border-gray-300 dark:border-gray-600 flex items-center justify-center">
                    <span className="text-gray-500 dark:text-gray-400 text-sm">Corridor</span>
                  </div>
              
              {rooms.slice(0, 3).map((room, index) => {
                const i = index;
                const isHovered = hoveredRoom === room.id;
                const isSelected = selectedRoom === room.id;
                
                return (
                  <div
                    key={room.id}
                    className={`
                      relative h-20 cursor-pointer transition-all duration-300 
                      rounded-lg border-2 backdrop-blur-sm flex flex-col items-center justify-center
                      ${getStatusColor(room.status, isSelected)}
                      ${isHovered && !isSelected ? 'scale-105 shadow-lg transform -translate-y-1' : ''}
                      ${isSelected ? 'tech-glow transform -translate-y-1' : ''}
                    `}
                    onClick={() => setSelectedRoom(selectedRoom === room.id ? null : room.id)}
                    onMouseEnter={() => setHoveredRoom(room.id)}
                    onMouseLeave={() => setHoveredRoom(null)}
                  >
                    <span className="font-bold text-xl mb-1">
                      {room.number}
                    </span>
                    <div className="text-xs font-medium px-3 py-1 rounded-full backdrop-blur-sm bg-white/50 dark:bg-gray-900/50">
                      {getStatusText(room.status)}
                    </div>
                    
                    {/* Enhanced Tooltip */}
                    {isHovered && (
                      <div 
                        className="absolute left-1/2 transform -translate-x-1/2 z-50 animate-fade-in"
                        style={{ 
                          bottom: '100%',
                          marginBottom: '8px'
                        }}>
                        <div 
                          className={`relative p-4 shadow-2xl border min-w-[240px] ${
                            isDarkMode 
                              ? 'bg-gray-800 border-gray-600' 
                              : 'bg-white border-gray-200'
                          }`}
                          style={{ 
                            borderRadius: '16px',
                            backdropFilter: 'blur(24px) saturate(200%)',
                            WebkitBackdropFilter: 'blur(24px) saturate(200%)',
                            background: isDarkMode 
                              ? 'rgba(31, 41, 55, 0.98)' 
                              : 'rgba(255, 255, 255, 0.98)'
                          }}>
                        <div className="text-sm font-bold text-tech-cyan-400 mb-2 flex items-center gap-2">
                          <span>{getRoomTypeIcon(room.type)}</span>
                          {room.id}
                        </div>
                        <div className="text-xs space-y-1">
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Type:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.type}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Capacity:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.capacity} people</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Status:</span>
                            <span className={`font-medium ${
                              room.status === 'available' ? 'text-emerald-600 dark:text-emerald-400' : 
                              room.status === 'occupied' ? 'text-red-600 dark:text-red-400' : 'text-amber-600 dark:text-amber-400'
                            }`}>
                              {getStatusText(room.status)}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Temperature:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.temperature}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Humidity:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.humidity}</span>
                          </div>
                          <div className="mt-2 pt-2 border-t border-gray-200/50 dark:border-gray-700/50">
                            <div className="text-xs text-gray-600 dark:text-gray-400 mb-1 font-medium">Equipment:</div>
                            <div className="flex flex-wrap gap-1.5">
                              {room.equipment.map((eq, i) => (
                                <span key={i} className="text-xs bg-gray-100/80 dark:bg-gray-700/50 text-gray-700 dark:text-gray-300 px-2 py-0.5 rounded-lg">
                                  {eq}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
              
              <div className="col-span-2 h-20 bg-gray-100 dark:bg-gray-700/50 rounded-lg border border-gray-300 dark:border-gray-600 flex items-center justify-center">
                <span className="text-gray-500 dark:text-gray-400 text-sm">Elevator</span>
              </div>

              {/* Row 2 */}
              {rooms.slice(3, 7).map((room, index) => {
                const i = index + 3;
                const isHovered = hoveredRoom === room.id;
                const isSelected = selectedRoom === room.id;
                
                return (
                  <div
                    key={room.id}
                    className={`
                      relative h-20 cursor-pointer transition-all duration-300 
                      rounded-lg border-2 backdrop-blur-sm flex flex-col items-center justify-center
                      ${getStatusColor(room.status, isSelected)}
                      ${isHovered && !isSelected ? 'scale-105 shadow-lg transform -translate-y-1' : ''}
                      ${isSelected ? 'tech-glow transform -translate-y-1' : ''}
                    `}
                    onClick={() => setSelectedRoom(selectedRoom === room.id ? null : room.id)}
                    onMouseEnter={() => setHoveredRoom(room.id)}
                    onMouseLeave={() => setHoveredRoom(null)}
                  >
                    <span className="font-bold text-xl mb-1">
                      {room.number}
                    </span>
                    <div className="text-xs font-medium px-3 py-1 rounded-full backdrop-blur-sm bg-white/50 dark:bg-gray-900/50">
                      {getStatusText(room.status)}
                    </div>
                    
                    {/* Enhanced Tooltip */}
                    {isHovered && (
                      <div 
                        className="absolute left-1/2 transform -translate-x-1/2 z-50 animate-fade-in"
                        style={{ 
                          bottom: '100%',
                          marginBottom: '8px'
                        }}>
                        <div 
                          className={`relative p-4 shadow-2xl border min-w-[240px] ${
                            isDarkMode 
                              ? 'bg-gray-800 border-gray-600' 
                              : 'bg-white border-gray-200'
                          }`}
                          style={{ 
                            borderRadius: '16px',
                            backdropFilter: 'blur(24px) saturate(200%)',
                            WebkitBackdropFilter: 'blur(24px) saturate(200%)',
                            background: isDarkMode 
                              ? 'rgba(31, 41, 55, 0.98)' 
                              : 'rgba(255, 255, 255, 0.98)'
                          }}>
                        <div className="text-sm font-bold text-tech-cyan-400 mb-2 flex items-center gap-2">
                          <span>{getRoomTypeIcon(room.type)}</span>
                          {room.id}
                        </div>
                        <div className="text-xs space-y-1">
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Type:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.type}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Capacity:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.capacity} people</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Status:</span>
                            <span className={`font-medium ${
                              room.status === 'available' ? 'text-emerald-600 dark:text-emerald-400' : 
                              room.status === 'occupied' ? 'text-red-600 dark:text-red-400' : 'text-amber-600 dark:text-amber-400'
                            }`}>
                              {getStatusText(room.status)}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Temperature:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.temperature}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Humidity:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.humidity}</span>
                          </div>
                          <div className="mt-2 pt-2 border-t border-gray-200/50 dark:border-gray-700/50">
                            <div className="text-xs text-gray-600 dark:text-gray-400 mb-1 font-medium">Equipment:</div>
                            <div className="flex flex-wrap gap-1.5">
                              {room.equipment.map((eq, i) => (
                                <span key={i} className="text-xs bg-gray-100/80 dark:bg-gray-700/50 text-gray-700 dark:text-gray-300 px-2 py-0.5 rounded-lg">
                                  {eq}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
              
              <div className="col-span-3 h-20 bg-gray-100 dark:bg-gray-700/50 rounded-lg border border-gray-300 dark:border-gray-600 flex items-center justify-center">
                <span className="text-gray-500 dark:text-gray-400 text-sm">Common Area</span>
              </div>

              {/* Row 3 */}
              <div className="col-span-1 h-20 bg-gray-100 dark:bg-gray-700/50 rounded-lg border border-gray-300 dark:border-gray-600 flex items-center justify-center">
                <span className="text-gray-500 dark:text-gray-400 text-sm rotate-90">Stairs</span>
              </div>
              
              {rooms.slice(7, 11).map((room, index) => {
                const i = index + 7;
                const isHovered = hoveredRoom === room.id;
                const isSelected = selectedRoom === room.id;
                
                return (
                  <div
                    key={room.id}
                    className={`
                      relative h-20 cursor-pointer transition-all duration-300 
                      rounded-lg border-2 backdrop-blur-sm flex flex-col items-center justify-center
                      ${getStatusColor(room.status, isSelected)}
                      ${isHovered && !isSelected ? 'scale-105 shadow-lg transform -translate-y-1' : ''}
                      ${isSelected ? 'tech-glow transform -translate-y-1' : ''}
                    `}
                    onClick={() => setSelectedRoom(selectedRoom === room.id ? null : room.id)}
                    onMouseEnter={() => setHoveredRoom(room.id)}
                    onMouseLeave={() => setHoveredRoom(null)}
                  >
                    <span className="font-bold text-xl mb-1">
                      {room.number}
                    </span>
                    <div className="text-xs font-medium px-3 py-1 rounded-full backdrop-blur-sm bg-white/50 dark:bg-gray-900/50">
                      {getStatusText(room.status)}
                    </div>
                    
                    {/* Enhanced Tooltip */}
                    {isHovered && (
                      <div 
                        className="absolute left-1/2 transform -translate-x-1/2 z-50 animate-fade-in"
                        style={{ 
                          bottom: '100%',
                          marginBottom: '8px'
                        }}>
                        <div 
                          className={`relative p-4 shadow-2xl border min-w-[240px] ${
                            isDarkMode 
                              ? 'bg-gray-800 border-gray-600' 
                              : 'bg-white border-gray-200'
                          }`}
                          style={{ 
                            borderRadius: '16px',
                            backdropFilter: 'blur(24px) saturate(200%)',
                            WebkitBackdropFilter: 'blur(24px) saturate(200%)',
                            background: isDarkMode 
                              ? 'rgba(31, 41, 55, 0.98)' 
                              : 'rgba(255, 255, 255, 0.98)'
                          }}>
                        <div className="text-sm font-bold text-tech-cyan-400 mb-2 flex items-center gap-2">
                          <span>{getRoomTypeIcon(room.type)}</span>
                          {room.id}
                        </div>
                        <div className="text-xs space-y-1">
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Type:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.type}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Capacity:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.capacity} people</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Status:</span>
                            <span className={`font-medium ${
                              room.status === 'available' ? 'text-emerald-600 dark:text-emerald-400' : 
                              room.status === 'occupied' ? 'text-red-600 dark:text-red-400' : 'text-amber-600 dark:text-amber-400'
                            }`}>
                              {getStatusText(room.status)}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Temperature:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.temperature}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Humidity:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.humidity}</span>
                          </div>
                          <div className="mt-2 pt-2 border-t border-gray-200/50 dark:border-gray-700/50">
                            <div className="text-xs text-gray-600 dark:text-gray-400 mb-1 font-medium">Equipment:</div>
                            <div className="flex flex-wrap gap-1.5">
                              {room.equipment.map((eq, i) => (
                                <span key={i} className="text-xs bg-gray-100/80 dark:bg-gray-700/50 text-gray-700 dark:text-gray-300 px-2 py-0.5 rounded-lg">
                                  {eq}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
              
              <div className="col-span-2 h-20 bg-gray-100 dark:bg-gray-700/50 rounded-lg border border-gray-300 dark:border-gray-600 flex items-center justify-center">
                <span className="text-gray-500 dark:text-gray-400 text-sm">Break Room</span>
              </div>

              {/* Row 4 */}
              <div className="col-span-3 h-20 bg-gray-100 dark:bg-gray-700/50 rounded-lg border border-gray-300 dark:border-gray-600 flex items-center justify-center">
                <span className="text-gray-500 dark:text-gray-400 text-sm">Reception Lobby</span>
              </div>
              
              {rooms.slice(11, 14).map((room, index) => {
                const i = index + 11;
                const isHovered = hoveredRoom === room.id;
                const isSelected = selectedRoom === room.id;
                
                return (
                  <div
                    key={room.id}
                    className={`
                      relative h-20 cursor-pointer transition-all duration-300 
                      rounded-lg border-2 backdrop-blur-sm flex flex-col items-center justify-center
                      ${getStatusColor(room.status, isSelected)}
                      ${isHovered && !isSelected ? 'scale-105 shadow-lg transform -translate-y-1' : ''}
                      ${isSelected ? 'tech-glow transform -translate-y-1' : ''}
                    `}
                    onClick={() => setSelectedRoom(selectedRoom === room.id ? null : room.id)}
                    onMouseEnter={() => setHoveredRoom(room.id)}
                    onMouseLeave={() => setHoveredRoom(null)}
                  >
                    <span className="font-bold text-xl mb-1">
                      {room.number}
                    </span>
                    <div className="text-xs font-medium px-3 py-1 rounded-full backdrop-blur-sm bg-white/50 dark:bg-gray-900/50">
                      {getStatusText(room.status)}
                    </div>
                    
                    {/* Enhanced Tooltip */}
                    {isHovered && (
                      <div 
                        className="absolute left-1/2 transform -translate-x-1/2 z-50 animate-fade-in"
                        style={{ 
                          bottom: '100%',
                          marginBottom: '8px'
                        }}>
                        <div 
                          className={`relative p-4 shadow-2xl border min-w-[240px] ${
                            isDarkMode 
                              ? 'bg-gray-800 border-gray-600' 
                              : 'bg-white border-gray-200'
                          }`}
                          style={{ 
                            borderRadius: '16px',
                            backdropFilter: 'blur(24px) saturate(200%)',
                            WebkitBackdropFilter: 'blur(24px) saturate(200%)',
                            background: isDarkMode 
                              ? 'rgba(31, 41, 55, 0.98)' 
                              : 'rgba(255, 255, 255, 0.98)'
                          }}>
                        <div className="text-sm font-bold text-tech-cyan-400 mb-2 flex items-center gap-2">
                          <span>{getRoomTypeIcon(room.type)}</span>
                          {room.id}
                        </div>
                        <div className="text-xs space-y-1">
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Type:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.type}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Capacity:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.capacity} people</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Status:</span>
                            <span className={`font-medium ${
                              room.status === 'available' ? 'text-emerald-600 dark:text-emerald-400' : 
                              room.status === 'occupied' ? 'text-red-600 dark:text-red-400' : 'text-amber-600 dark:text-amber-400'
                            }`}>
                              {getStatusText(room.status)}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Temperature:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.temperature}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Humidity:</span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">{room.humidity}</span>
                          </div>
                          <div className="mt-2 pt-2 border-t border-gray-200/50 dark:border-gray-700/50">
                            <div className="text-xs text-gray-600 dark:text-gray-400 mb-1 font-medium">Equipment:</div>
                            <div className="flex flex-wrap gap-1.5">
                              {room.equipment.map((eq, i) => (
                                <span key={i} className="text-xs bg-gray-100/80 dark:bg-gray-700/50 text-gray-700 dark:text-gray-300 px-2 py-0.5 rounded-lg">
                                  {eq}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
              
              <div className="col-span-1 h-20 bg-gray-100 dark:bg-gray-700/50 rounded-lg border border-gray-300 dark:border-gray-600 flex items-center justify-center">
                <span className="text-gray-500 dark:text-gray-400 text-sm">Restroom</span>
              </div>
                </div>
              </div>

                {/* Selected Room Details */}
                <div 
                  className="mx-6 grid transition-all duration-500 ease-in-out"
                  style={{
                    gridTemplateRows: selectedRoom ? '1fr' : '0fr',
                  }}
                >
                  <div className="overflow-hidden">
                    <div className={`bg-gray-50 dark:bg-gray-700 rounded-2xl p-8 mb-8 transform transition-all duration-500 ${
                      isDetailsExpanded ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'
                    }`}>
                  <h3 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-4">Room Details</h3>
                  {(() => {
                const room = rooms.find((r) => r.id === selectedRoom);
                if (!room) return null;

                return (
                  <div className="grid md:grid-cols-2 gap-6">
                    <div className="space-y-3">
                      <div>
                        <h4 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-2 flex items-center gap-2">
                          <span>{getRoomTypeIcon(room.type)}</span>
                          {room.id}
                        </h4>
                        <div className="space-y-2 text-sm">
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-300">Room Type:</span>
                            <span className="text-tech-cyan-400">{room.type}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-300">Capacity:</span>
                            <span className="text-tech-cyan-400">{room.capacity} people</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-300">Status:</span>
                            <span className={`px-2 py-1 rounded text-xs ${
                              room.status === 'available' ? 'bg-emerald-500/20 text-emerald-400' : 
                              room.status === 'occupied' ? 'bg-red-500/20 text-red-400' : 'bg-amber-500/20 text-amber-400'
                            }`}>
                              {getStatusText(room.status)}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-300">Temperature:</span>
                            <span className="text-gray-800 dark:text-gray-200">{room.temperature}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-300">Humidity:</span>
                            <span className="text-gray-800 dark:text-gray-200">{room.humidity}</span>
                          </div>
                        </div>
                      </div>

                      <div>
                        <h5 className="font-medium text-gray-800 dark:text-gray-200 mb-1">Equipment & Features</h5>
                        <div className="flex flex-wrap gap-2">
                          {room.equipment.map((eq, i) => (
                            <span key={i} className="text-xs bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300 px-2 py-1 rounded border border-slate-600">
                              {eq}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>

                    <div className="space-y-4">
                      <div>
                        <h5 className="font-medium text-gray-800 dark:text-gray-200 mb-2">Booking Actions</h5>
                        <div className="space-y-2">
                          {room.status === "available" ? (
                            <button 
                              className="w-full py-3 bg-tech-cyan-400 hover:bg-tech-cyan-500 text-white rounded-xl font-bold hover:scale-105 transition-all duration-300 shadow-lg hover:shadow-tech-cyan-400/30"
                              onClick={() => {
                                alert(`Booking ${room.id}...`);
                              }}
                            >
                              Book Now
                            </button>
                          ) : (
                            <button 
                              disabled 
                              className="w-full py-3 bg-gray-200 dark:bg-gray-700 text-gray-500 dark:text-gray-400 rounded-lg font-bold cursor-not-allowed"
                            >
                              {room.status === "occupied" ? "Currently Occupied" : "Under Maintenance"}
                            </button>
                          )}
                          <button
                            className="w-full py-2 border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 bg-transparent rounded-xl transition-all duration-200"
                            onClick={() => {
                              alert(`Viewing schedule for ${room.id}...`);
                            }}
                          >
                            View Schedule
                          </button>
                        </div>
                      </div>

                      <div>
                        <h5 className="font-medium text-gray-800 dark:text-gray-200 mb-2">Environmental Data</h5>
                        <div className="grid grid-cols-2 gap-4">
                          <div className="tech-glass-card p-3 rounded-lg">
                            <div className="text-xs text-gray-500 dark:text-gray-400 mb-1">Temperature</div>
                            <div className="text-lg font-bold text-tech-cyan-400">{room.temperature}</div>
                          </div>
                          <div className="tech-glass-card p-3 rounded-lg">
                            <div className="text-xs text-gray-500 dark:text-gray-400 mb-1">Humidity</div>
                            <div className="text-lg font-bold text-tech-cyan-400">{room.humidity}</div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })()}
                    </div>
                  </div>
                </div>
              </div>
            </div>
            </div>
          </div>
        </div>
      </div>
      <Copyright />
    </div>
  );
} 