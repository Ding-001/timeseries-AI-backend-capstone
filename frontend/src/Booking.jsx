"use client"

import { useState, useEffect } from "react"
import { useNavigate } from "react-router-dom"
import Sidebar from "./Sidebar"
import { useUser } from "./UserContext"

export default function Booking() {
  const navigate = useNavigate()
  const { isDarkMode } = useUser()

  const [selectedFloor, setSelectedFloor] = useState("K17")
  const [selectedRoomCount, setSelectedRoomCount] = useState("4")
  const [showRooms, setShowRooms] = useState(false)
  const [selectedRoom, setSelectedRoom] = useState(null)
  const [hoveredRoom, setHoveredRoom] = useState(null)
  const [roomData, setRoomData] = useState({})
  const [animatedRooms, setAnimatedRooms] = useState(new Set())

  const floors = ["K17", "C27"]
  const roomCounts = [1, 2, 3, 4, 5, 6, 7]

  // 生成模擬房間數據
  useEffect(() => {
    if (showRooms) {
      const mockData = {}
      for (let i = 1; i <= Number.parseInt(selectedRoomCount); i++) {
        mockData[i] = {
          id: `${selectedFloor}-${i.toString().padStart(3, "0")}`,
          number: i.toString().padStart(3, "0"),
          temperature: (20 + Math.random() * 8).toFixed(1) + "°C",
          co2: Math.floor(400 + Math.random() * 600) + " ppm",
          occupancy: Math.floor(Math.random() * 8),
          maxCapacity: 8,
          humidity: Math.floor(40 + Math.random() * 20) + "%",
          status: ["available", "occupied", "maintenance"][Math.floor(Math.random() * 3)],
          type: ["Meeting Room", "Laboratory", "Office", "Research Room"][Math.floor(Math.random() * 4)],
          equipment: ["WiFi", "Projector", "Whiteboard", "Air Conditioning"].slice(
            0,
            Math.floor(Math.random() * 4) + 1,
          ),
        }
      }
      setRoomData(mockData)

      // 房間動畫效果
      setAnimatedRooms(new Set())
      for (let i = 1; i <= Number.parseInt(selectedRoomCount); i++) {
        setTimeout(() => {
          setAnimatedRooms((prev) => new Set([...prev, i]))
        }, i * 200) // 每個房間間隔200ms出現
      }
    }
  }, [showRooms, selectedFloor, selectedRoomCount])

  const handleShowRooms = () => {
    setShowRooms(true)
  }

  const handleBack = () => {
    setShowRooms(false)
    setSelectedRoom(null)
    setHoveredRoom(null)
    setAnimatedRooms(new Set())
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
              CODE DANCE
            </span>
          </div>

          {/* 選擇介面 */}
          <div className="flex-1 flex items-center justify-center p-8">
            <div className="w-full max-w-[900px] mx-auto px-16 py-20 tech-glass-card tech-border rounded-3xl shadow-tech-card">
              <h2 className="text-3xl font-semibold mb-16 text-center text-tech-cyan-400 tech-title">
                選擇樓層和房間配置
              </h2>

              <div className="space-y-12">
                {/* 樓層選擇 */}
                <div className="space-y-6">
                  <label className="block text-xl font-semibold text-tech-cyan-400 mb-6">樓層:</label>
                  <div className="flex gap-8 justify-center">
                    {floors.map((floor) => (
                      <button
                        key={floor}
                        onClick={() => setSelectedFloor(floor)}
                        className={`px-12 py-6 rounded-xl text-lg font-semibold transition-all duration-300 min-w-[120px] ${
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

                {/* 房間數量選擇 */}
                <div className="space-y-6">
                  <label className="block text-xl font-semibold text-tech-cyan-400 mb-6">房間數量:</label>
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
            CODE DANCE
          </span>
        </div>

        {/* 樓層標題 */}
        <div className="px-8 pt-6 pb-2">
          <div className="max-w-4xl mx-auto">
            <div className="bg-tech-cyan-400/20 backdrop-blur-sm rounded-2xl px-6 py-4 border border-tech-cyan-400/30">
              <h2 className="text-2xl font-bold text-tech-cyan-400 text-center">樓層 {selectedFloor} - 房間配置</h2>
            </div>
          </div>
        </div>

        {/* 房間網格 */}
        <div className="flex-1 overflow-y-auto">
          <div className="flex items-center justify-center p-8 min-h-full">
            <div className="max-w-4xl mx-auto">
              <div
                className={`grid gap-6 ${
                  Number.parseInt(selectedRoomCount) <= 4
                    ? "grid-cols-2"
                    : Number.parseInt(selectedRoomCount) <= 6
                      ? "grid-cols-3"
                      : "grid-cols-4"
                }`}
              >
                {Array.from({ length: Number.parseInt(selectedRoomCount) }, (_, i) => i + 1).map((roomNumber) => {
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
                        relative w-48 h-48 cursor-pointer transition-all duration-500 
                        rounded-2xl border-2 backdrop-blur-sm flex flex-col items-center justify-center
                        ${getRoomColor(roomNumber)}
                        ${isHovered && !isSelected ? "scale-105 shadow-lg transform -translate-y-1" : ""}
                        ${isSelected ? "tech-glow transform -translate-y-1 scale-105" : ""}
                        ${isAnimated ? "animate-fade-in-up" : "opacity-0"}
                      `}
                      style={{
                        animationDelay: `${(roomNumber - 1) * 200}ms`,
                        animationFillMode: "forwards",
                      }}
                    >
                      <div className="text-center">
                        <div className="text-2xl font-bold mb-2 text-white">
                          {roomNumber.toString().padStart(2, "0")}
                        </div>
                        {room && (
                          <div className="text-sm font-medium px-3 py-1 rounded-full backdrop-blur-sm bg-white/20 text-white">
                            {getStatusText(room.status)}
                          </div>
                        )}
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
                            <div className="text-sm font-bold text-tech-cyan-400 mb-2">房間 {room.id}</div>
                            <div className="text-xs space-y-1">
                              <div className="flex justify-between">
                                <span className="text-gray-600 dark:text-gray-400">類型:</span>
                                <span className="text-gray-800 dark:text-gray-200 font-medium">{room.type}</span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-gray-600 dark:text-gray-400">溫度:</span>
                                <span className="text-gray-800 dark:text-gray-200 font-medium">{room.temperature}</span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-gray-600 dark:text-gray-400">CO2:</span>
                                <span className="text-gray-800 dark:text-gray-200 font-medium">{room.co2}</span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-gray-600 dark:text-gray-400">人數:</span>
                                <span className="text-gray-800 dark:text-gray-200 font-medium">
                                  {room.occupancy}/{room.maxCapacity}
                                </span>
                              </div>
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            </div>
          </div>
        </div>

        {/* 選中房間的詳細資訊 - 加邊界 */}
        {selectedRoom && roomData[selectedRoom] && (
          <div className="border-t-2 border-tech-cyan-400/50 p-4 tech-glass-card shadow-lg">
            <div className="max-w-4xl mx-auto border border-tech-cyan-400/30 rounded-2xl p-4 bg-tech-cyan-400/5">
              <h3 className="text-lg font-semibold text-tech-cyan-400 mb-4 text-center">
                房間詳細資訊 - {roomData[selectedRoom].id}
              </h3>
              <div className="grid md:grid-cols-3 gap-4">
                <div className="space-y-3">
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">溫度:</span>
                    <span className="text-tech-cyan-400 font-semibold">{roomData[selectedRoom].temperature}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">CO2濃度:</span>
                    <span className="text-tech-cyan-400 font-semibold">{roomData[selectedRoom].co2}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">人數:</span>
                    <span className="text-tech-cyan-400 font-semibold">
                      {roomData[selectedRoom].occupancy}/{roomData[selectedRoom].maxCapacity}
                    </span>
                  </div>
                </div>
                <div className="space-y-3">
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">濕度:</span>
                    <span className="text-white/90">{roomData[selectedRoom].humidity}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">狀態:</span>
                    <span className="text-white/90">{getStatusText(roomData[selectedRoom].status)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">類型:</span>
                    <span className="text-white/90">{roomData[selectedRoom].type}</span>
                  </div>
                </div>
                <div>
                  <div className="text-gray-600 dark:text-gray-400 mb-3">設備:</div>
                  <div className="flex flex-wrap gap-2">
                    {roomData[selectedRoom].equipment.map((eq, i) => (
                      <span key={i} className="text-sm bg-tech-cyan-400/20 text-tech-cyan-400 px-3 py-1 rounded-lg">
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
    </div>
  )
}
