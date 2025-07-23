import { useState } from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";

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

  // Get room status color
  const getStatusColor = (status) => {
    switch (status) {
      case "available":
        return "bg-emerald-500/20 border-emerald-400 text-emerald-400 hover:bg-emerald-500/30";
      case "occupied":
        return "bg-red-500/20 border-red-400 text-red-400 hover:bg-red-500/30";
      case "maintenance":
        return "bg-amber-500/20 border-amber-400 text-amber-400 hover:bg-amber-500/30";
      default:
        return "bg-tech-cyan-500/20 border-tech-cyan-400 text-tech-cyan-400 hover:bg-tech-cyan-500/30";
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
    <div className="flex min-h-screen w-screen relative app-background">
      {/* 科技感背景覆蓋層 */}
      <div className="absolute inset-0 tech-bg-blur"></div>
      
      <Sidebar />
      <div className="min-h-screen flex-1 flex flex-col relative z-10">
        {/* Tech Header */}
        <div className="w-full text-center py-[20px] border-b border-tech-cyan-400/30 shadow-lg relative tech-glass-card">
          <span
            className="tech-title font-bold tracking-widest text-[22px] tech-float"
            style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif", letterSpacing: "0.12em" }}
          >
            CODE DANCE
          </span>
        </div>

        {/* Main Content */}
        <div className="flex-1 flex flex-col p-4 relative overflow-hidden">
          {/* Building Information */}
          <div className="mb-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 rounded-lg bg-tech-cyan-500/20 border border-tech-cyan-400/30">
                <span className="text-xl">🏢</span>
              </div>
              <div>
                <h1 className="text-3xl font-bold text-white tech-title">Building C27 Booking System</h1>
                <p className="text-tech-cyan-300/80 flex items-center gap-2 mt-1">
                  <span className="text-sm">📍</span>
                  Technology Building C27 Floor Plan
                </p>
              </div>
            </div>

            {/* Status Legend */}
            <div className="flex gap-6 flex-wrap mb-6">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-emerald-400"></div>
                <span className="text-sm text-slate-300">Available</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-red-400"></div>
                <span className="text-sm text-slate-300">Occupied</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-amber-400"></div>
                <span className="text-sm text-slate-300">Maintenance</span>
              </div>
            </div>
          </div>

          {/* Floor Plan Grid */}
          <div className="tech-glass-card rounded-xl p-6 shadow-2xl w-full mx-auto">
            <div className="mb-4">
              <h2 className="text-xl font-bold text-white flex items-center gap-2">
                <span className="text-tech-cyan-400">📊</span>
                Room Booking System - Floor Plan Layout
              </h2>
            </div>
            
            <div className="grid grid-cols-7 gap-2 p-4 bg-slate-800/30 rounded-lg border border-slate-600/30">
              {/* Row 1 */}
              <div className="col-span-2 h-20 bg-slate-700/30 rounded border border-slate-600/50 flex items-center justify-center">
                <span className="text-slate-400 text-sm">Corridor</span>
              </div>
              
              {rooms.slice(0, 3).map((room) => {
                const isHovered = hoveredRoom === room.id;
                const isSelected = selectedRoom === room.id;
                
                return (
                  <div
                    key={room.id}
                    className={`
                      relative h-20 cursor-pointer transition-all duration-300 
                      rounded-lg border-2 backdrop-blur-sm flex flex-col items-center justify-center
                      ${getStatusColor(room.status)}
                      ${isHovered ? 'scale-105 shadow-lg tech-glow' : ''}
                      ${isSelected ? 'ring-2 ring-tech-cyan-400' : ''}
                    `}
                    onClick={() => setSelectedRoom(selectedRoom === room.id ? null : room.id)}
                    onMouseEnter={() => setHoveredRoom(room.id)}
                    onMouseLeave={() => setHoveredRoom(null)}
                  >
                    <span className="font-bold text-lg">{room.number}</span>
                    <div className="text-xs opacity-75 px-2 py-1 bg-slate-700/50 rounded mt-1">
                      {getStatusText(room.status)}
                    </div>
                    
                    {/* Enhanced Tooltip */}
                    {isHovered && (
                      <div className="absolute top-full left-1/2 transform -translate-x-1/2 mt-2 z-50 tech-glass-card p-3 rounded-lg shadow-lg border border-tech-cyan-400/30 min-w-[220px]">
                        <div className="text-sm font-bold text-tech-cyan-400 mb-2 flex items-center gap-2">
                          <span>{getRoomTypeIcon(room.type)}</span>
                          {room.id}
                        </div>
                        <div className="text-xs space-y-1">
                          <div className="flex justify-between">
                            <span>Type:</span>
                            <span className="text-tech-cyan-300">{room.type}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Capacity:</span>
                            <span className="text-tech-cyan-300">{room.capacity} people</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Status:</span>
                            <span className={room.status === 'available' ? 'text-emerald-400' : 
                                           room.status === 'occupied' ? 'text-red-400' : 'text-amber-400'}>
                              {getStatusText(room.status)}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span>Temperature:</span>
                            <span className="text-tech-cyan-300">{room.temperature}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Humidity:</span>
                            <span className="text-tech-cyan-300">{room.humidity}</span>
                          </div>
                          <div className="mt-2 pt-2 border-t border-slate-600/50">
                            <div className="text-xs text-slate-400 mb-1">Equipment:</div>
                            <div className="flex flex-wrap gap-2">
                              {room.equipment.map((eq, i) => (
                                <span key={i} className="text-xs bg-slate-700/50 px-2 py-1 rounded">
                                  {eq}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
              
              <div className="col-span-2 h-20 bg-slate-700/30 rounded border border-slate-600/50 flex items-center justify-center">
                <span className="text-slate-400 text-sm">Elevator</span>
              </div>

              {/* Row 2 */}
              {rooms.slice(3, 7).map((room) => {
                const isHovered = hoveredRoom === room.id;
                const isSelected = selectedRoom === room.id;
                
                return (
                  <div
                    key={room.id}
                    className={`
                      relative h-20 cursor-pointer transition-all duration-300 
                      rounded-lg border-2 backdrop-blur-sm flex flex-col items-center justify-center
                      ${getStatusColor(room.status)}
                      ${isHovered ? 'scale-105 shadow-lg tech-glow' : ''}
                      ${isSelected ? 'ring-2 ring-tech-cyan-400' : ''}
                    `}
                    onClick={() => setSelectedRoom(selectedRoom === room.id ? null : room.id)}
                    onMouseEnter={() => setHoveredRoom(room.id)}
                    onMouseLeave={() => setHoveredRoom(null)}
                  >
                    <span className="font-bold text-lg">{room.number}</span>
                    <div className="text-xs opacity-75 px-2 py-1 bg-slate-700/50 rounded mt-1">
                      {getStatusText(room.status)}
                    </div>
                    
                    {/* Enhanced Tooltip */}
                    {isHovered && (
                      <div className="absolute top-full left-1/2 transform -translate-x-1/2 mt-2 z-50 tech-glass-card p-3 rounded-lg shadow-lg border border-tech-cyan-400/30 min-w-[220px]">
                        <div className="text-sm font-bold text-tech-cyan-400 mb-2 flex items-center gap-2">
                          <span>{getRoomTypeIcon(room.type)}</span>
                          {room.id}
                        </div>
                        <div className="text-xs space-y-1">
                          <div className="flex justify-between">
                            <span>Type:</span>
                            <span className="text-tech-cyan-300">{room.type}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Capacity:</span>
                            <span className="text-tech-cyan-300">{room.capacity} people</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Status:</span>
                            <span className={room.status === 'available' ? 'text-emerald-400' : 
                                           room.status === 'occupied' ? 'text-red-400' : 'text-amber-400'}>
                              {getStatusText(room.status)}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span>Temperature:</span>
                            <span className="text-tech-cyan-300">{room.temperature}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Humidity:</span>
                            <span className="text-tech-cyan-300">{room.humidity}</span>
                          </div>
                          <div className="mt-2 pt-2 border-t border-slate-600/50">
                            <div className="text-xs text-slate-400 mb-1">Equipment:</div>
                            <div className="flex flex-wrap gap-2">
                              {room.equipment.map((eq, i) => (
                                <span key={i} className="text-xs bg-slate-700/50 px-2 py-1 rounded">
                                  {eq}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
              
              <div className="col-span-3 h-20 bg-slate-700/30 rounded border border-slate-600/50 flex items-center justify-center">
                <span className="text-slate-400 text-sm">Common Area</span>
              </div>

              {/* Row 3 */}
              <div className="col-span-1 h-20 bg-slate-700/30 rounded border border-slate-600/50 flex items-center justify-center">
                <span className="text-slate-400 text-sm rotate-90">Stairs</span>
              </div>
              
              {rooms.slice(7, 11).map((room) => {
                const isHovered = hoveredRoom === room.id;
                const isSelected = selectedRoom === room.id;
                
                return (
                  <div
                    key={room.id}
                    className={`
                      relative h-20 cursor-pointer transition-all duration-300 
                      rounded-lg border-2 backdrop-blur-sm flex flex-col items-center justify-center
                      ${getStatusColor(room.status)}
                      ${isHovered ? 'scale-105 shadow-lg tech-glow' : ''}
                      ${isSelected ? 'ring-2 ring-tech-cyan-400' : ''}
                    `}
                    onClick={() => setSelectedRoom(selectedRoom === room.id ? null : room.id)}
                    onMouseEnter={() => setHoveredRoom(room.id)}
                    onMouseLeave={() => setHoveredRoom(null)}
                  >
                    <span className="font-bold text-lg">{room.number}</span>
                    <div className="text-xs opacity-75 px-2 py-1 bg-slate-700/50 rounded mt-1">
                      {getStatusText(room.status)}
                    </div>
                    
                    {/* Enhanced Tooltip */}
                    {isHovered && (
                      <div className="absolute top-full left-1/2 transform -translate-x-1/2 mt-2 z-50 tech-glass-card p-3 rounded-lg shadow-lg border border-tech-cyan-400/30 min-w-[220px]">
                        <div className="text-sm font-bold text-tech-cyan-400 mb-2 flex items-center gap-2">
                          <span>{getRoomTypeIcon(room.type)}</span>
                          {room.id}
                        </div>
                        <div className="text-xs space-y-1">
                          <div className="flex justify-between">
                            <span>Type:</span>
                            <span className="text-tech-cyan-300">{room.type}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Capacity:</span>
                            <span className="text-tech-cyan-300">{room.capacity} people</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Status:</span>
                            <span className={room.status === 'available' ? 'text-emerald-400' : 
                                           room.status === 'occupied' ? 'text-red-400' : 'text-amber-400'}>
                              {getStatusText(room.status)}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span>Temperature:</span>
                            <span className="text-tech-cyan-300">{room.temperature}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Humidity:</span>
                            <span className="text-tech-cyan-300">{room.humidity}</span>
                          </div>
                          <div className="mt-2 pt-2 border-t border-slate-600/50">
                            <div className="text-xs text-slate-400 mb-1">Equipment:</div>
                            <div className="flex flex-wrap gap-2">
                              {room.equipment.map((eq, i) => (
                                <span key={i} className="text-xs bg-slate-700/50 px-2 py-1 rounded">
                                  {eq}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
              
              <div className="col-span-2 h-20 bg-slate-700/30 rounded border border-slate-600/50 flex items-center justify-center">
                <span className="text-slate-400 text-sm">Break Room</span>
              </div>

              {/* Row 4 */}
              <div className="col-span-3 h-20 bg-slate-700/30 rounded border border-slate-600/50 flex items-center justify-center">
                <span className="text-slate-400 text-sm">Reception Lobby</span>
              </div>
              
              {rooms.slice(11, 14).map((room) => {
                const isHovered = hoveredRoom === room.id;
                const isSelected = selectedRoom === room.id;
                
                return (
                  <div
                    key={room.id}
                    className={`
                      relative h-20 cursor-pointer transition-all duration-300 
                      rounded-lg border-2 backdrop-blur-sm flex flex-col items-center justify-center
                      ${getStatusColor(room.status)}
                      ${isHovered ? 'scale-105 shadow-lg tech-glow' : ''}
                      ${isSelected ? 'ring-2 ring-tech-cyan-400' : ''}
                    `}
                    onClick={() => setSelectedRoom(selectedRoom === room.id ? null : room.id)}
                    onMouseEnter={() => setHoveredRoom(room.id)}
                    onMouseLeave={() => setHoveredRoom(null)}
                  >
                    <span className="font-bold text-lg">{room.number}</span>
                    <div className="text-xs opacity-75 px-2 py-1 bg-slate-700/50 rounded mt-1">
                      {getStatusText(room.status)}
                    </div>
                    
                    {/* Enhanced Tooltip */}
                    {isHovered && (
                      <div className="absolute top-full left-1/2 transform -translate-x-1/2 mt-2 z-50 tech-glass-card p-3 rounded-lg shadow-lg border border-tech-cyan-400/30 min-w-[220px]">
                        <div className="text-sm font-bold text-tech-cyan-400 mb-2 flex items-center gap-2">
                          <span>{getRoomTypeIcon(room.type)}</span>
                          {room.id}
                        </div>
                        <div className="text-xs space-y-1">
                          <div className="flex justify-between">
                            <span>Type:</span>
                            <span className="text-tech-cyan-300">{room.type}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Capacity:</span>
                            <span className="text-tech-cyan-300">{room.capacity} people</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Status:</span>
                            <span className={room.status === 'available' ? 'text-emerald-400' : 
                                           room.status === 'occupied' ? 'text-red-400' : 'text-amber-400'}>
                              {getStatusText(room.status)}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span>Temperature:</span>
                            <span className="text-tech-cyan-300">{room.temperature}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Humidity:</span>
                            <span className="text-tech-cyan-300">{room.humidity}</span>
                          </div>
                          <div className="mt-2 pt-2 border-t border-slate-600/50">
                            <div className="text-xs text-slate-400 mb-1">Equipment:</div>
                            <div className="flex flex-wrap gap-2">
                              {room.equipment.map((eq, i) => (
                                <span key={i} className="text-xs bg-slate-700/50 px-2 py-1 rounded">
                                  {eq}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
              
              <div className="col-span-1 h-20 bg-slate-700/30 rounded border border-slate-600/50 flex items-center justify-center">
                <span className="text-slate-400 text-sm">Restroom</span>
              </div>
            </div>
          </div>

          {/* Selected Room Details */}
          {selectedRoom && (
            <div className="mt-6 tech-glass-card rounded-xl p-6 shadow-2xl w-full mx-auto">
              <h3 className="text-xl font-bold text-white mb-4">Room Details</h3>
              {(() => {
                const room = rooms.find((r) => r.id === selectedRoom);
                if (!room) return null;

                return (
                  <div className="grid md:grid-cols-2 gap-6">
                    <div className="space-y-3">
                      <div>
                        <h4 className="text-lg font-semibold text-white mb-2 flex items-center gap-2">
                          <span>{getRoomTypeIcon(room.type)}</span>
                          {room.id}
                        </h4>
                        <div className="space-y-2 text-sm">
                          <div className="flex justify-between">
                            <span className="text-slate-300">Room Type:</span>
                            <span className="text-tech-cyan-400">{room.type}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-slate-300">Capacity:</span>
                            <span className="text-tech-cyan-400">{room.capacity} people</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-slate-300">Status:</span>
                            <span className={`px-2 py-1 rounded text-xs ${
                              room.status === 'available' ? 'bg-emerald-500/20 text-emerald-400' : 
                              room.status === 'occupied' ? 'bg-red-500/20 text-red-400' : 'bg-amber-500/20 text-amber-400'
                            }`}>
                              {getStatusText(room.status)}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-slate-300">Temperature:</span>
                            <span className="text-white">{room.temperature}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-slate-300">Humidity:</span>
                            <span className="text-white">{room.humidity}</span>
                          </div>
                        </div>
                      </div>

                      <div>
                        <h5 className="font-medium text-white mb-1">Equipment & Features</h5>
                        <div className="flex flex-wrap gap-2">
                          {room.equipment.map((eq, i) => (
                            <span key={i} className="text-xs bg-slate-700/50 text-slate-300 px-2 py-1 rounded border border-slate-600">
                              {eq}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>

                    <div className="space-y-4">
                      <div>
                        <h5 className="font-medium text-white mb-2">Booking Actions</h5>
                        <div className="space-y-2">
                          {room.status === "available" ? (
                            <button 
                              className="w-full py-3 tech-button rounded-lg font-bold hover:scale-105 transition-all duration-300 tech-glow"
                              onClick={() => {
                                alert(`Booking ${room.id}...`);
                              }}
                            >
                              Book Now
                            </button>
                          ) : (
                            <button 
                              disabled 
                              className="w-full py-3 bg-slate-700/50 text-slate-400 rounded-lg font-bold cursor-not-allowed"
                            >
                              {room.status === "occupied" ? "Currently Occupied" : "Under Maintenance"}
                            </button>
                          )}
                          <button
                            className="w-full py-2 border border-slate-600 text-slate-300 hover:bg-slate-800 bg-transparent rounded-lg transition-colors"
                            onClick={() => {
                              alert(`Viewing schedule for ${room.id}...`);
                            }}
                          >
                            View Schedule
                          </button>
                        </div>
                      </div>

                      <div>
                        <h5 className="font-medium text-white mb-2">Environmental Data</h5>
                        <div className="grid grid-cols-2 gap-4">
                          <div className="tech-glass-card p-3 rounded-lg">
                            <div className="text-xs text-slate-400 mb-1">Temperature</div>
                            <div className="text-lg font-bold text-tech-cyan-400">{room.temperature}</div>
                          </div>
                          <div className="tech-glass-card p-3 rounded-lg">
                            <div className="text-xs text-slate-400 mb-1">Humidity</div>
                            <div className="text-lg font-bold text-tech-cyan-400">{room.humidity}</div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })()}
            </div>
          )}
        </div>
      </div>
    </div>
  );
} 