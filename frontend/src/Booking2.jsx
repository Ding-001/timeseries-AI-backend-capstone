"use client"

import { useState, useEffect } from "react"
import { useNavigate } from "react-router-dom"
import Sidebar from "./Sidebar"
import { useUser } from "./UserContext"

export default function Booking2() {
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

      // 房間動畫效果 - 中心固定，旁邊一個一個出現
      setAnimatedRooms(new Set())
      for (let i = 1; i <= Number.parseInt(selectedRoomCount); i++) {
        setTimeout(() => {
          setAnimatedRooms((prev) => new Set([...prev, i]))
        }, i * 300) // 每個房間間隔300ms出現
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

  // 計算房間在思維導圖中的位置
  const getRoomPosition = (roomNumber, total) => {
    const angle = (roomNumber - 1) * (360 / total) - 90 // -90 讓第一個房間在頂部
    const radius = 220 // 距離中心的像素距離

    const x = 50 + (radius / 8) * Math.cos((angle * Math.PI) / 180) // 轉換為百分比
    const y = 50 + (radius / 8) * Math.sin((angle * Math.PI) / 180)

    return { x: `${x}%`, y: `${y}%`, angle }
  }

  const getRoomColor = (roomNumber) => {
    const data = roomData[roomNumber]
    if (!data) return "bg-tech-cyan-400/40 border-tech-cyan-400 backdrop-blur-md"

    switch (data.status) {
      case "available":
        return "bg-emerald-500/40 border-emerald-400 text-white backdrop-blur-md"
      case "occupied":
        return "bg-red-500/40 border-red-400 text-white backdrop-blur-md"
      case "maintenance":
        return "bg-amber-500/40 border-amber-400 text-white backdrop-blur-md"
      default:
        return "bg-tech-cyan-500/40 border-tech-cyan-400 text-white backdrop-blur-md"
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

  // 思維導圖介面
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

        {/* 思維導圖容器 */}
        <div className="flex-1 relative overflow-hidden">
          {/* 中央樓層節點 - 橢圓形 */}
          <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 z-20">
            <div className="w-[44px] h-[32px] rounded-full tech-glass-card border-4 border-tech-cyan-400 flex items-center justify-center tech-glow bg-slate-800/80 backdrop-blur-md">
              <div className="text-center">
                <div className="text-lg font-bold text-tech-cyan-400">樓層</div>
                <div className="text-2xl font-bold text-tech-cyan-400">{selectedFloor}</div>
              </div>
            </div>
          </div>

          {/* 房間節點 */}
          {Array.from({ length: Number.parseInt(selectedRoomCount) }, (_, i) => i + 1).map((roomNumber) => {
            const position = getRoomPosition(roomNumber, Number.parseInt(selectedRoomCount))
            const room = roomData[roomNumber]
            const isHovered = hoveredRoom === roomNumber
            const isSelected = selectedRoom === roomNumber
            const isAnimated = animatedRooms.has(roomNumber)

            return (
              <div key={roomNumber}>
                {/* 連接線 */}
                <svg
                  className={`absolute top-0 left-0 w-full h-full pointer-events-none z-10 transition-opacity duration-500 ${
                    isAnimated ? "opacity-100" : "opacity-0"
                  }`}
                  style={{
                    zIndex: 10,
                    transitionDelay: `${(roomNumber - 1) * 300}ms`,
                  }}
                >
                  <line
                    x1="50%"
                    y1="50%"
                    x2={position.x}
                    y2={position.y}
                    stroke="rgba(6, 182, 212, 0.4)"
                    strokeWidth="2"
                    strokeDasharray="8,4"
                    className="tech-glow"
                  />
                </svg>

                {/* 房間節點 - 橢圓形 */}
                <div
                  style={{
                    left: position.x,
                    top: position.y,
                    animationDelay: `${(roomNumber - 1) * 300}ms`,
                  }}
                  onClick={() => setSelectedRoom(selectedRoom === roomNumber ? null : roomNumber)}
                  onMouseEnter={() => setHoveredRoom(roomNumber)}
                  onMouseLeave={() => setHoveredRoom(null)}
                  className={`
                    absolute transform -translate-x-1/2 -translate-y-1/2 z-20
                    w-[28px] h-[20px] rounded-full cursor-pointer transition-all duration-500 
                    tech-glass-card border-2 backdrop-blur-md flex items-center justify-center
                    ${getRoomColor(roomNumber)}
                    ${isHovered && !isSelected ? "scale-110 shadow-lg" : ""}
                    ${isSelected ? "tech-glow scale-110" : ""}
                    ${isAnimated ? "animate-bounce-in" : "opacity-0 scale-0"}
                  `}
                >
                  <div className="text-center">
                    <div className="bg-gray-900/80 backdrop-blur-sm rounded-2xl px-3 py-1 mb-1 border border-gray-700">
                      <div className="text-lg font-bold text-white">{roomNumber.toString().padStart(2, "0")}</div>
                    </div>
                    {room && (
                      <div className="text-sm text-white/80">
                        {room.occupancy}/{room.maxCapacity}
                      </div>
                    )}
                  </div>

                  {/* 懸停提示框 */}
                  {isHovered && room && (
                    <div
                      className="absolute left-1/2 transform -translate-x-1/2 z-50 animate-fade-in"
                      style={{
                        bottom: "100%",
                        marginBottom: "16px",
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
              </div>
            )
          })}
        </div>

        {/* 選中房間的詳細資訊 */}
        {selectedRoom && roomData[selectedRoom] && (
          <div className="border-t-2 border-tech-cyan-400/50 p-4 tech-glass-card shadow-lg">
            <div className="max-w-4xl mx-auto border border-tech-cyan-400/30 rounded-2xl p-[3px] bg-tech-cyan-400/5">
              <h3 className="text-lg font-semibold text-tech-cyan-400 mb-4 text-center">
                房間詳細資訊 - {roomData[selectedRoom].id}
              </h3>
              <div className="grid md:grid-cols-3 gap-3">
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
        @keyframes bounce-in {
          0% {
            opacity: 0;
            transform: translate(-50%, -50%) scale(0);
          }
          50% {
            opacity: 1;
            transform: translate(-50%, -50%) scale(1.1);
          }
          100% {
            opacity: 1;
            transform: translate(-50%, -50%) scale(1);
          }
        }
        .animate-bounce-in {
          animation: bounce-in 0.6s ease-out forwards;
        }
      `}</style>
    </div>
  )
}
