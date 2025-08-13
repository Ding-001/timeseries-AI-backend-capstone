"use client";

import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";
import {
  getSensorDataAPI,
  getRealtimeForecastAPI,
  getSensorDataStatsAPI,
} from "./api";
import Copyright from "./Copyright";

export default function Booking2() {
  const navigate = useNavigate();
  const { isDarkMode } = useUser();

  const [selectedBuilding, setSelectedBuilding] = useState("C27");
  const [selectedRoomCount, setSelectedRoomCount] = useState("4");
  const [showRooms, setShowRooms] = useState(false);
  const [selectedRoom, setSelectedRoom] = useState(null);
  const [hoveredRoom, setHoveredRoom] = useState(null);
  const [roomData, setRoomData] = useState({});
  const [animatedRooms, setAnimatedRooms] = useState(new Set());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const buildings = ["K17", "C27"];
  const roomCounts = [1, 2, 3, 4, 5, 6, 7];

  // generate room data from sensor data
  const generateRoomDataFromSensor = async () => {
    if (!showRooms) return;

    setLoading(true);
    setError("");

    try {
      // get original sensor data
      const sensorResponse = await getSensorDataAPI({ limit: 500 });
      const sensorData = sensorResponse.data || [];

      // check if there is valid sensor data
      if (sensorData.length === 0) {
        // get statistics to diagnose problems
        try {
          const statsResponse = await getSensorDataStatsAPI();
          console.log("Sensor data statistics:", statsResponse);

          if (statsResponse.total_records === 0) {
            setError(
              "No sensor data in database. Please upload sensor data files through the Upload Data page first."
            );
          } else {
            setError(
              `Database has ${statsResponse.total_records} sensor records, but no data returned. Check API filters or data format.`
            );
          }
        } catch (statsError) {
          console.error("Failed to get stats:", statsError);
          setError(
            "No sensor data available. Please upload sensor data first or check if the system is collecting data."
          );
        }
        setRoomData({});
        setAnimatedRooms(new Set());
        return;
      }

      // group sensor data by space
      const spaceData = {};
      sensorData.forEach((item) => {
        if (item.space && item.building) {
          const spaceKey = item.space;
          if (!spaceData[spaceKey]) {
            spaceData[spaceKey] = {
              space: item.space,
              building: item.building,
              level: item.level,
              metrics: {},
            };
          }
          spaceData[spaceKey].metrics[item.metric] = {
            value: item.value,
            timestamp: item.ts,
          };
        }
      });

      console.log("Converted space data:", spaceData); // Debug log

      const availableSpaces = Object.keys(spaceData);

      // check if there is available space data
      if (availableSpaces.length === 0) {
        setError(
          "No valid space data found in sensor readings. Please check the data format."
        );
        setRoomData({});
        setAnimatedRooms(new Set());
        return;
      }

      // prioritize rooms with data, arrange in specific order
      const preferredRooms = [
        "K-C27-G02",
        "K-C27-G03",
        "K-C27-G07",
        "K-C27-G18",
        "K-C27-106",
        "K-C27-107",
        "K-C27-108",
        "K-C27-109",
        "K-C27-110",
      ];

      // filter out actual available rooms, arrange in priority order
      const orderedAvailableSpaces = preferredRooms
        .filter((room) => availableSpaces.includes(room))
        .concat(
          availableSpaces.filter((room) => !preferredRooms.includes(room))
        );

      // generate room data - only use real data
      const mockData = {};

      for (let i = 1; i <= Number.parseInt(selectedRoomCount); i++) {
        const spaceKey = orderedAvailableSpaces[i - 1];

        // if there is not enough real space data, do not create this room
        if (!spaceKey) {
          break;
        }

        const space = spaceData[spaceKey];

        // get sensor data, according to the actual data structure of the backend
        const temperature =
          space?.metrics?.Temp2?.value || space?.metrics?.Temp1?.value;
        const co2 = space?.metrics?.CO2?.value;
        const humidity = space?.metrics?.Humidity?.value;
        const occupancy = space?.metrics?.Occupancy?.value;

        // determine room status based on available data
        let status = "unknown";
        if (typeof temperature === "number") {
          // if there is temperature data, consider the room available
          status = "available";
        } else if (typeof co2 === "number") {
          if (co2 <= 800) {
            status = "available";
          } else if (co2 <= 1000) {
            status = "occupied";
          } else {
            status = "maintenance";
          }
        }

        // extract display number from room ID
        const displayNumber = spaceKey.replace("K-C27-", "");

        mockData[i] = {
          id: spaceKey,
          number: displayNumber,
          temperature:
            typeof temperature === "number"
              ? temperature.toFixed(1) + "°C"
              : "No Sensor",
          co2: typeof co2 === "number" ? Math.floor(co2) + " ppm" : "No Sensor",
          occupancy:
            typeof occupancy === "number" ? Math.floor(occupancy) : "No Sensor",
          maxCapacity: 8,
          humidity:
            typeof humidity === "number"
              ? Math.floor(humidity) + "%"
              : "No Sensor",
          status: status,
          type: "Room", // simplify type, because we do not have this real data
          equipment: ["WiFi", "Air Conditioning"], // basic equipment
          lastUpdated:
            space?.metrics?.Temp2?.timestamp ||
            space?.metrics?.Temp1?.timestamp ||
            space?.metrics?.Temperature?.timestamp ||
            space?.metrics?.CO2?.timestamp ||
            space?.metrics?.temperature?.timestamp ||
            space?.metrics?.co2?.timestamp,
          building: space?.building || selectedBuilding,
          level: space?.level || selectedBuilding,
        };
      }

      // if there is no available space but user wants to show room, create placeholder room
      if (
        Object.keys(mockData).length === 0 &&
        Number.parseInt(selectedRoomCount) > 0
      ) {
        // create placeholder room to show "no data" status
        for (let i = 1; i <= Number.parseInt(selectedRoomCount); i++) {
          mockData[i] = {
            id: `${selectedBuilding}-${i.toString().padStart(3, "0")}`,
            number: i.toString().padStart(3, "0"),
            temperature: "N/A",
            co2: "N/A",
            occupancy: "N/A",
            maxCapacity: 8,
            humidity: "N/A",
            status: "no-data",
            type: "Room",
            equipment: [],
            lastUpdated: null,
            building: selectedBuilding,
            level: selectedBuilding,
          };
        }
      }

      console.log("Generated room data (Booking2):", mockData); // Debug log
      setRoomData(mockData);

      // simplify room animation effect
      setAnimatedRooms(new Set());
      const roomCount = Object.keys(mockData).length;
      for (let i = 1; i <= roomCount; i++) {
        setAnimatedRooms((prev) => new Set([...prev, i]));
      }
    } catch (err) {
      console.error("Failed to fetch sensor data:", err);
      setError(`Failed to load sensor data: ${err.message}`);

      // do not use fake data as fallback, directly show error status
      setRoomData({});
      setAnimatedRooms(new Set());
    } finally {
      setLoading(false);
    }
  };

  // generate room data
  useEffect(() => {
    generateRoomDataFromSensor();
  }, [showRooms, selectedBuilding, selectedRoomCount]);

  const handleShowRooms = () => {
    setShowRooms(true);
  };

  const handleBack = () => {
    setShowRooms(false);
    setSelectedRoom(null);
    setHoveredRoom(null);
    setAnimatedRooms(new Set());
  };

  // calculate room position in mind map
  const getRoomPosition = (roomNumber, total) => {
    const angle = (roomNumber - 1) * (360 / total) - 90; // -90 makes the first room at the top
    const radius = 220; // distance from center in pixels

    const x = 50 + (radius / 8) * Math.cos((angle * Math.PI) / 180); // convert to percentage
    const y = 50 + (radius / 8) * Math.sin((angle * Math.PI) / 180);

    return { x: `${x}%`, y: `${y}%`, angle };
  };

  const getRoomColor = (roomNumber) => {
    const data = roomData[roomNumber];
    if (!data)
      return "bg-tech-cyan-400/40 border-tech-cyan-400 backdrop-blur-md";

    switch (data.status) {
      case "available":
        return "bg-emerald-500/40 border-emerald-400 text-white backdrop-blur-md";
      case "occupied":
        return "bg-red-500/40 border-red-400 text-white backdrop-blur-md";
      case "maintenance":
        return "bg-amber-500/40 border-amber-400 text-white backdrop-blur-md";
      case "unknown":
        return "bg-gray-500/40 border-gray-400 text-white backdrop-blur-md";
      case "no-data":
        return "bg-slate-600/40 border-slate-500 text-white backdrop-blur-md";
      default:
        return "bg-tech-cyan-500/40 border-tech-cyan-400 text-white backdrop-blur-md";
    }
  };

  const getStatusText = (status) => {
    switch (status) {
      case "available":
        return "Available";
      case "occupied":
        return "Occupied";
      case "maintenance":
        return "Maintenance";
      case "unknown":
        return "Unknown";
      case "no-data":
        return "No Data";
      default:
        return "Unknown";
    }
  };

  if (!showRooms) {
    // select interface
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

          {/* select interface */}
          <div className="flex-1 flex items-center justify-center p-8">
            <div className="w-full max-w-[900px] mx-auto px-16 py-20 tech-glass-card tech-border rounded-3xl shadow-tech-card">
              <h2 className="text-3xl font-semibold mb-16 text-center text-tech-cyan-400 tech-title">
                Select Building and Room Configuration
              </h2>

              <div className="space-y-12">
                {/* building selection */}
                <div className="space-y-6">
                  <label className="block text-xl font-semibold text-tech-cyan-400 mb-6">
                    Building:
                  </label>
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

                {/* room count selection */}
                <div className="space-y-6">
                  <label className="block text-xl font-semibold text-tech-cyan-400 mb-6">
                    Number of Rooms:
                  </label>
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

                {/* show room button */}
                <div className="flex justify-center mt-16">
                  <button
                    onClick={handleShowRooms}
                    className="px-16 py-6 rounded-xl text-lg font-semibold tech-button min-w-[200px]"
                    style={{
                      fontFamily:
                        "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                    }}
                  >
                    Show the Room
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // mind map interface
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

        {/* mind map container */}
        <div className="flex-1 relative overflow-hidden">
          {/* central building node - ellipse */}
          <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 z-20">
            <div className="w-[44px] h-[32px] rounded-full tech-glass-card border-4 border-tech-cyan-400 flex items-center justify-center tech-glow bg-slate-800/80 backdrop-blur-md">
              <div className="text-center">
                <div className="text-lg font-bold text-tech-cyan-400">
                  Building
                </div>
                <div className="text-2xl font-bold text-tech-cyan-400">
                  {selectedBuilding}
                </div>
              </div>
            </div>
          </div>

          {/* room node */}
          {Array.from(
            { length: Number.parseInt(selectedRoomCount) },
            (_, i) => i + 1
          ).map((roomNumber) => {
            const position = getRoomPosition(
              roomNumber,
              Number.parseInt(selectedRoomCount)
            );
            const room = roomData[roomNumber];
            const isHovered = hoveredRoom === roomNumber;
            const isSelected = selectedRoom === roomNumber;
            const isAnimated = animatedRooms.has(roomNumber);

            return (
              <div key={roomNumber}>
                {/* connection line */}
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

                {/* room node - ellipse */}
                <div
                  style={{
                    left: position.x,
                    top: position.y,
                    animationDelay: `${(roomNumber - 1) * 300}ms`,
                  }}
                  onClick={() =>
                    setSelectedRoom(
                      selectedRoom === roomNumber ? null : roomNumber
                    )
                  }
                  onMouseEnter={() => setHoveredRoom(roomNumber)}
                  onMouseLeave={() => setHoveredRoom(null)}
                  className={`
                    absolute transform -translate-x-1/2 -translate-y-1/2 z-20
                    w-[28px] h-[20px] rounded-full cursor-pointer transition-all duration-300 
                    tech-glass-card border-2 backdrop-blur-md flex items-center justify-center
                    ${getRoomColor(roomNumber)}
                    ${isHovered && !isSelected ? "scale-110 shadow-lg" : ""}
                    ${isSelected ? "tech-glow scale-110" : ""}
                    opacity-100 scale-100
                  `}
                >
                  <div className="text-center">
                    <div className="bg-gray-900/80 backdrop-blur-sm rounded-2xl px-3 py-1 mb-1 border border-gray-700">
                      <div className="text-lg font-bold text-white">
                        {room?.number || roomNumber.toString().padStart(2, "0")}
                      </div>
                    </div>
                    {room && (
                      <div className="text-sm text-white/80">
                        {room.occupancy}/{room.maxCapacity}
                      </div>
                    )}
                  </div>

                  {/* hover tooltip */}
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
                          isDarkMode
                            ? "bg-gray-800 border-gray-600"
                            : "bg-white border-gray-200"
                        }`}
                        style={{
                          backdropFilter: "blur(24px) saturate(200%)",
                          WebkitBackdropFilter: "blur(24px) saturate(200%)",
                          background: isDarkMode
                            ? "rgba(31, 41, 55, 0.98)"
                            : "rgba(255, 255, 255, 0.98)",
                        }}
                      >
                        <div className="text-sm font-bold text-tech-cyan-400 mb-2">
                          Room {room.id}
                        </div>
                        <div className="text-xs space-y-1">
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">
                              Type:
                            </span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">
                              {room.type}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">
                              Temperature:
                            </span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">
                              {room.temperature}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">
                              CO2:
                            </span>
                            <span className="text-gray-800 dark:text-gray-200 font-medium">
                              {room.co2}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">
                              Occupancy:
                            </span>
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
            );
          })}
        </div>

        {/* selected room details */}
        {selectedRoom && roomData[selectedRoom] && (
          <div className="border-t-2 border-tech-cyan-400/50 p-4 tech-glass-card shadow-lg">
            <div className="max-w-4xl mx-auto border border-tech-cyan-400/30 rounded-2xl p-[3px] bg-tech-cyan-400/5">
              <h3 className="text-lg font-semibold text-tech-cyan-400 mb-4 text-center">
                Room Details - {roomData[selectedRoom].id}
              </h3>
              <div className="grid md:grid-cols-3 gap-4">
                <div className="space-y-3">
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">
                      Temperature:
                    </span>
                    <span className="text-tech-cyan-400 font-semibold">
                      {roomData[selectedRoom].temperature}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">
                      CO2 Level:
                    </span>
                    <span className="text-tech-cyan-400 font-semibold">
                      {roomData[selectedRoom].co2}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">
                      Occupancy:
                    </span>
                    <span className="text-tech-cyan-400 font-semibold">
                      {roomData[selectedRoom].occupancy}/
                      {roomData[selectedRoom].maxCapacity}
                    </span>
                  </div>
                </div>
                <div className="space-y-3">
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">
                      Humidity:
                    </span>
                    <span className="text-white/90">
                      {roomData[selectedRoom].humidity}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">
                      Status:
                    </span>
                    <span className="text-white/90">
                      {getStatusText(roomData[selectedRoom].status)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600 dark:text-gray-400">
                      Type:
                    </span>
                    <span className="text-white/90">
                      {roomData[selectedRoom].type}
                    </span>
                  </div>
                </div>
                <div>
                  <div className="text-gray-600 dark:text-gray-400 mb-3">
                    Equipment:
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {roomData[selectedRoom].equipment.map((eq, i) => (
                      <span
                        key={i}
                        className="text-sm bg-tech-cyan-400/20 text-tech-cyan-400 px-3 py-1 rounded-lg"
                      >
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
      <Copyright />
    </div>
  );
}
