"use client";

import { useState, useEffect, useRef, useMemo } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router-dom";
import ReactECharts from "echarts-for-react";
import { DataGrid } from "react-data-grid";
import "react-data-grid/lib/styles.css";
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";
import {
  getSensorDataAPI,
  getRealtimeForecastAPI,
  getSensorDataStatsAPI,
} from "./api";
import Copyright from "./Copyright";

function ForecastDataGrid({ data, isDarkMode }) {
  const columns = useMemo(
    () => [
      {
        key: "rowNumber",
        name: "#",
        width: 60,
        frozen: true,
        formatter: ({ row, rowIdx }) => (
          <div
            className={`text-center font-medium ${
              isDarkMode ? "text-tech-cyan-400/80" : "text-tech-cyan-600"
            }`}
          >
            {rowIdx + 1}
          </div>
        ),
      },
      {
        key: "timestamp",
        name: "Time",
        minWidth: 120,
        resizable: true,
        formatter: ({ row }) => (
          <div
            className={`px-2 ${isDarkMode ? "text-white/90" : "text-gray-800"}`}
          >
            {row.timestamp
              ? new Date(row.timestamp).toLocaleTimeString([], {
                  hour: "2-digit",
                  minute: "2-digit",
                })
              : "N/A"}
          </div>
        ),
        headerCellClass: "rdg-header-cell-custom",
        cellClass: "rdg-cell-custom",
      },
      {
        key: "temperature",
        name: "Temperature (°C)",
        minWidth: 150,
        resizable: true,
        formatter: ({ row }) => (
          <div className="px-2 text-tech-cyan-400 font-medium">
            {row.temperature ? row.temperature.toFixed(1) : "N/A"}
          </div>
        ),
        headerCellClass: "rdg-header-cell-custom",
        cellClass: "rdg-cell-custom",
      },
      {
        key: "co2",
        name: "CO2 (ppm)",
        minWidth: 130,
        resizable: true,
        formatter: ({ row }) => (
          <div className="px-2 text-green-400 font-medium">
            {row.co2 ? Math.floor(row.co2) : "N/A"}
          </div>
        ),
        headerCellClass: "rdg-header-cell-custom",
        cellClass: "rdg-cell-custom",
      },
      {
        key: "humidity",
        name: "Humidity (%)",
        minWidth: 140,
        resizable: true,
        formatter: ({ row }) => (
          <div className="px-2 text-blue-400 font-medium">
            {row.humidity ? Math.floor(row.humidity) : "N/A"}
          </div>
        ),
        headerCellClass: "rdg-header-cell-custom",
        cellClass: "rdg-cell-custom",
      },
      {
        key: "occupancy",
        name: "Occupancy",
        minWidth: 120,
        resizable: true,
        formatter: ({ row }) => (
          <div className="px-2 text-yellow-400 font-medium">
            {row.occupancy ? Math.floor(row.occupancy) : "N/A"}
          </div>
        ),
        headerCellClass: "rdg-header-cell-custom",
        cellClass: "rdg-cell-custom",
      },
    ],
    [isDarkMode]
  );

  const rows = useMemo(
    () =>
      data.map((row, index) => ({
        ...row,
        id: index,
        rowNumber: index + 1,
      })),
    [data]
  );

  return (
    <div className="relative h-full data-grid-container">
      <DataGrid
        rows={rows}
        columns={columns}
        className="rdg-tech-theme fill"
        rowKeyGetter={(row) => row.id}
        style={{
          "--rdg-selection-color": "#06b6d4",
          "--rdg-font-size": "14px",
        }}
      />

      {/* Cell count indicator in bottom right */}
      <div
        className={`absolute bottom-2 right-2 z-30 backdrop-blur-sm px-3 py-1 rounded-lg border text-xs pointer-events-none ${
          isDarkMode
            ? "bg-slate-900/90 border-tech-cyan-400/30 text-tech-cyan-400/80"
            : "bg-white/90 border-tech-cyan-600/30 text-tech-cyan-600"
        }`}
      >
        {data.length} rows × 5 columns
      </div>
    </div>
  );
}

export default function Booking() {
  const navigate = useNavigate();
  const { isDarkMode } = useUser();

  const [selectedBuilding, setSelectedBuilding] = useState("");
  const [selectedFloor, setSelectedFloor] = useState("");
  const [showRooms, setShowRooms] = useState(false);
  const [selectedRoom, setSelectedRoom] = useState(null);
  const [hoveredRoom, setHoveredRoom] = useState(null);
  const [roomData, setRoomData] = useState({});
  const [animatedRooms, setAnimatedRooms] = useState(new Set());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [availableBuildings, setAvailableBuildings] = useState([]);
  const [availableFloors, setAvailableFloors] = useState([]);
  const [sensorAvailableFloors, setSensorAvailableFloors] = useState([]);
  const [forecastAvailableFloors, setForecastAvailableFloors] = useState([]);
  const [dataInitialized, setDataInitialized] = useState(false);
  const [tooltipPosition, setTooltipPosition] = useState({ x: 0, y: 0 });
  const [forecastMode, setForecastMode] = useState(false);
  const [forecastData, setForecastData] = useState(null);
  const [floorsLoading, setFloorsLoading] = useState(false);
  const hoveredRoomRef = useRef(null);

  const getRoomDetailData = (room) => {
    if (!room || !room.allForecasts) return [];
    return room.allForecasts;
  };

  const getMetricUnit = (seriesName) => {
    switch (seriesName) {
      case "Temperature":
        return "°C";
      case "CO2":
        return "ppm";
      case "Humidity":
        return "%";
      case "Occupancy":
        return "";
      default:
        return "";
    }
  };

  const getMetricDisplayNames = () => {
    return ["Temperature", "CO2", "Humidity", "Occupancy"];
  };

  const getTimeLabels = (data) => {
    return data.map((item) =>
      new Date(item.timestamp).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      })
    );
  };

  const generateChartSeries = (data) => {
    const series = [];

    // Temperature series
    if (
      data.some(
        (item) => item.temperature !== null && item.temperature !== undefined
      )
    ) {
      series.push({
        name: "Temperature",
        type: "line",
        yAxisIndex: 0,
        data: data.map((item) => item.temperature || null),
        smooth: true,
        lineStyle: { color: "#22d3ee", width: 2 },
        itemStyle: { color: "#22d3ee" },
        symbol: "circle",
        symbolSize: 4,
      });
    }

    // CO2 series
    if (data.some((item) => item.co2 !== null && item.co2 !== undefined)) {
      series.push({
        name: "CO2",
        type: "line",
        yAxisIndex: 1,
        data: data.map((item) => item.co2 || null),
        smooth: true,
        lineStyle: { color: "#10b981", width: 2, type: "dashed" },
        itemStyle: { color: "#10b981" },
        symbol: "diamond",
        symbolSize: 4,
      });
    }

    // Humidity series
    if (
      data.some((item) => item.humidity !== null && item.humidity !== undefined)
    ) {
      series.push({
        name: "Humidity",
        type: "line",
        yAxisIndex: 1,
        data: data.map((item) => item.humidity || null),
        smooth: true,
        lineStyle: { color: "#3b82f6", width: 2 },
        itemStyle: { color: "#3b82f6" },
        symbol: "triangle",
        symbolSize: 4,
      });
    }

    // Occupancy series
    if (
      data.some(
        (item) => item.occupancy !== null && item.occupancy !== undefined
      )
    ) {
      series.push({
        name: "Occupancy",
        type: "line",
        yAxisIndex: 0,
        data: data.map((item) => item.occupancy || null),
        smooth: true,
        lineStyle: { color: "#eab308", width: 2 },
        itemStyle: { color: "#eab308" },
        symbol: "rect",
        symbolSize: 4,
      });
    }

    return series;
  };

  const initializeBuildingAndFloorData = async () => {
    try {
      setLoading(true);
      setError("");

      // Get sensor data statistics
      const statsResponse = await getSensorDataStatsAPI();
      console.log("Sensor data statistics:", statsResponse);

      if (statsResponse.total_records === 0) {
        setError("No sensor data available. Please upload sensor data first.");
        return;
      }

      // Get sensor data to analyze available buildings and floors
      const sensorResponse = await getSensorDataAPI({ limit: 1000 });
      const sensorData = sensorResponse.data || [];

      if (sensorData.length === 0) {
        setError("No sensor data returned from API.");
        return;
      }

      // Extract unique buildings and floors
      const buildingSet = new Set();
      const floorSet = new Set();

      sensorData.forEach((item) => {
        if (item.building) {
          buildingSet.add(item.building);
        }
        if (item.level) {
          // Filter out room numbers (like LG02, LG03)
          const level = item.level;
          // Keep only standard floor formats: LG, G, L1, L2, exclude room numbers
          if (level && /^(LG|G|L\d+)$/.test(level)) {
            floorSet.add(level);
          }
        }
      });

      const buildings = Array.from(buildingSet).sort();

      // Custom floor sorting: LG -> G -> L1 -> L2 -> ...
      const floors = Array.from(floorSet).sort((a, b) => {
        // LG (Lower Ground) should be first
        if (a === "LG" && b !== "LG") return -1;
        if (b === "LG" && a !== "LG") return 1;

        // G (Ground) after LG
        if (a === "G" && b !== "G" && b !== "LG") return -1;
        if (b === "G" && a !== "G" && a !== "LG") return 1;

        // L-prefixed floors sorted by number
        if (a.startsWith("L") && b.startsWith("L")) {
          const numA = parseInt(a.substring(1));
          const numB = parseInt(b.substring(1));
          return numA - numB;
        }

        // Other cases sorted alphabetically
        return a.localeCompare(b);
      });

      console.log("Available buildings:", buildings);
      console.log("Available floors:", floors);

      setAvailableBuildings(buildings);
      setAvailableFloors(floors);
      setSensorAvailableFloors(floors);

      // Set default building and floor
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

  const loadForecastFloorsAndData = async () => {
    try {
      setFloorsLoading(true);
      console.log("Loading forecast floors...");

      const response = await getRealtimeForecastAPI(24);
      if (response && response.floors) {
        // Extract available floors from forecast data
        const forecastFloors = new Set();
        response.floors.forEach((floor) => {
          // Convert floor ID format
          const floorId = floor.floor_id;
          if (floorId === "0" || floorId === "G") {
            forecastFloors.add("G");
          } else if (floorId && /^\d+$/.test(floorId)) {
            forecastFloors.add(`L${floorId}`);
          } else if (floorId && /^L\d+$/.test(floorId)) {
            forecastFloors.add(floorId);
          } else if (floorId === "LG") {
            forecastFloors.add("LG");
          } else {
            forecastFloors.add(floorId);
          }
        });

        // Custom floor sorting
        const sortedForecastFloors = Array.from(forecastFloors).sort((a, b) => {
          if (a === "LG" && b !== "LG") return -1;
          if (b === "LG" && a !== "LG") return 1;
          if (a === "G" && b !== "G" && b !== "LG") return -1;
          if (b === "G" && a !== "G" && a !== "LG") return 1;
          if (a.startsWith("L") && b.startsWith("L")) {
            const numA = parseInt(a.substring(1));
            const numB = parseInt(b.substring(1));
            return numA - numB;
          }
          return a.localeCompare(b);
        });

        console.log("Forecast available floors:", sortedForecastFloors);
        setForecastAvailableFloors(sortedForecastFloors);
        setForecastData(response);

        return { floors: sortedForecastFloors, data: response };
      } else {
        throw new Error("Invalid forecast data structure");
      }
    } catch (error) {
      console.error("Error loading forecast floors:", error);
      setError(`Failed to load forecast data: ${error.message}`);
      return null;
    } finally {
      setFloorsLoading(false);
    }
  };

  const loadForecastData = async () => {
    try {
      setLoading(true);
      console.log("Loading full 24-hour forecast data...");

      const response = await getRealtimeForecastAPI(24);
      if (response && response.floors) {
        setForecastData(response);
        console.log("Forecast data loaded:", response);
        return response;
      } else {
        throw new Error("Invalid forecast data structure");
      }
    } catch (error) {
      console.error("Error loading forecast data:", error);
      setError(`Failed to load forecast data: ${error.message}`);
      return null;
    } finally {
      setLoading(false);
    }
  };

  const generateRoomDataFromSensor = async () => {
    if (!showRooms || !selectedBuilding || !selectedFloor) return;

    setLoading(true);
    setError("");

    try {
      if (forecastMode) {
        // Forecast mode: get prediction data
        const forecastResponse = await loadForecastData();
        if (!forecastResponse) {
          setError("Failed to load forecast data");
          return;
        }

        // Convert forecast data to room format
        const mockData = {};

        forecastResponse.floors.forEach((floor) => {
          // Floor matching logic - handle different floor ID formats
          let floorMatches = false;

          // Direct match
          if (floor.floor_id === selectedFloor) {
            floorMatches = true;
          }
          // L1 format matches numeric floors (L1 -> 1, L2 -> 2)
          else if (
            selectedFloor.startsWith("L") &&
            floor.floor_id === selectedFloor.substring(1)
          ) {
            floorMatches = true;
          }
          // Numeric floors match L format (1 -> L1, 2 -> L2)
          else if (selectedFloor === `L${floor.floor_id}`) {
            floorMatches = true;
          }

          if (floorMatches) {
            floor.rooms.forEach((room) => {
              const roomId = room.room_id;

              // Get latest forecast data (usually first)
              const latestForecast = room.forecasts[0];

              if (latestForecast) {
                // Extract display number from room ID
                const displayNumber = roomId.replace(/^.*-/, "");

                // Smart floor check: determine correct floor from room number
                const roomFloorFromNumber = Math.floor(
                  parseInt(displayNumber) / 100
                );
                const expectedFloor =
                  roomFloorFromNumber === 0
                    ? "G"
                    : roomFloorFromNumber.toString();

                if (floor.floor_id !== expectedFloor) {
                  console.log(
                    `Warning: Room ${roomId} number shows floor ${roomFloorFromNumber}, but actually in backend floor ${floor.floor_id}`
                  );
                }

                // Determine status based on forecast data
                let status = "available";
                if (latestForecast.co2 && latestForecast.co2 > 1000) {
                  status = "occupied";
                } else if (
                  latestForecast.occupancy &&
                  latestForecast.occupancy > 5
                ) {
                  status = "occupied";
                }

                // Add anomaly check
                if (room.anomalies && room.anomalies.length > 0) {
                  const severityLevels = room.anomalies.map((a) => a.severity);
                  if (severityLevels.includes("severe")) {
                    status = "maintenance";
                  }
                }

                mockData[roomId] = {
                  id: roomId,
                  number: displayNumber,
                  temp1: latestForecast.temperature
                    ? `${latestForecast.temperature.toFixed(1)}°C (Predicted)`
                    : "No Prediction",
                  temp2: latestForecast.temperature
                    ? `${latestForecast.temperature.toFixed(1)}°C (Predicted)`
                    : "No Prediction",
                  co2: latestForecast.co2
                    ? `${Math.floor(latestForecast.co2)} ppm (Predicted)`
                    : "No Prediction",
                  occupancy: latestForecast.occupancy
                    ? `${Math.floor(latestForecast.occupancy)} (Predicted)`
                    : "No Prediction",
                  humidity: latestForecast.humidity
                    ? `${Math.floor(latestForecast.humidity)}% (Predicted)`
                    : "No Prediction",
                  maxCapacity: 8,
                  status: status,
                  type: "Room",
                  equipment: ["WiFi", "Air Conditioning"],
                  lastUpdated: latestForecast.timestamp,
                  building: selectedBuilding,
                  level: selectedFloor,
                  isForecast: true,
                  forecastTime: forecastResponse.forecast_time,
                  anomalies: room.anomalies || [],
                  allForecasts: room.forecasts,
                };
              }
            });
          }
        });

        console.log("Generated forecast room data:", mockData);
        setRoomData(mockData);
      } else {
        // Sensor mode: get current sensor data
        const sensorResponse = await getSensorDataAPI({ limit: 1000 });
        const sensorData = sensorResponse.data || [];

        // Check for valid sensor data
        if (sensorData.length === 0) {
          setError(
            "No sensor data available for the selected building and floor."
          );
          setRoomData({});
          setAnimatedRooms(new Set());
          return;
        }

        // Filter data: show only selected building and floor
        const filteredData = sensorData.filter(
          (item) =>
            item.building === selectedBuilding && item.level === selectedFloor
        );

        console.log(
          `Filtered data (Building: ${selectedBuilding}, Floor: ${selectedFloor}):`,
          filteredData
        );

        if (filteredData.length === 0) {
          setError(
            `No sensor data found for building "${selectedBuilding}" on floor "${selectedFloor}".`
          );
          setRoomData({});
          setAnimatedRooms(new Set());
          return;
        }

        // Group sensor data by space
        const spaceData = {};
        filteredData.forEach((item) => {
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

        // Check for available space data
        if (availableSpaces.length === 0) {
          setError(
            `No valid space data found for building "${selectedBuilding}" on floor "${selectedFloor}".`
          );
          setRoomData({});
          setAnimatedRooms(new Set());
          return;
        }

        // Sort by space identifier for consistent display
        const orderedAvailableSpaces = availableSpaces.sort();

        console.log(
          `Found ${orderedAvailableSpaces.length} rooms:`,
          orderedAvailableSpaces
        );

        // Generate room data - create room for each available space
        const mockData = {};

        orderedAvailableSpaces.forEach((spaceKey, index) => {
          const space = spaceData[spaceKey];

          // Get sensor data, separate Temp1 and Temp2
          const temp1 = space?.metrics?.Temp1?.value;
          const temp2 = space?.metrics?.Temp2?.value;
          const co2 = space?.metrics?.CO2?.value || space?.metrics?.co2?.value;
          const humidity =
            space?.metrics?.Humidity?.value || space?.metrics?.humidity?.value;
          const occupancy =
            space?.metrics?.Occupancy?.value ||
            space?.metrics?.occupancy?.value;

          // Determine room status based on available data
          let status = "unknown";
          if (typeof temp1 === "number" || typeof temp2 === "number") {
            // If temperature data available, room is available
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

          // Extract display number from room ID
          const displayNumber = spaceKey.replace(/^.*-/, ""); // Extract last part as room number

          mockData[spaceKey] = {
            id: spaceKey,
            number: displayNumber,
            temp1:
              typeof temp1 === "number" ? temp1.toFixed(1) + "°C" : "No Sensor",
            temp2:
              typeof temp2 === "number" ? temp2.toFixed(1) + "°C" : "No Sensor",
            co2:
              typeof co2 === "number" ? Math.floor(co2) + " ppm" : "No Sensor",
            occupancy:
              typeof occupancy === "number"
                ? Math.floor(occupancy)
                : "No Sensor",
            maxCapacity: 8,
            humidity:
              typeof humidity === "number"
                ? Math.floor(humidity) + "%"
                : "No Sensor",
            status: status,
            type: "Room",
            equipment: ["WiFi", "Air Conditioning"],
            lastUpdated:
              space?.metrics?.Temp2?.timestamp ||
              space?.metrics?.Temp1?.timestamp ||
              space?.metrics?.Temperature?.timestamp ||
              space?.metrics?.CO2?.timestamp ||
              space?.metrics?.temperature?.timestamp ||
              space?.metrics?.co2?.timestamp,
            building: space?.building || selectedBuilding,
            level: space?.level || selectedFloor,
            isForecast: false,
          };
        });

        console.log("Generated room data:", mockData); // Debug log
        setRoomData(mockData);
      }

      // Simplified room animation
      setAnimatedRooms(new Set());
      setTimeout(() => {
        setAnimatedRooms((prev) => {
          const currentRoomKeys = Object.keys(roomData);
          const newAnimatedRooms = new Set([...prev]);
          currentRoomKeys.forEach((roomKey) => {
            newAnimatedRooms.add(roomKey);
          });
          return newAnimatedRooms;
        });
      }, 100);
    } catch (err) {
      console.error("Failed to fetch sensor data:", err);
      setError(`Failed to load sensor data: ${err.message}`);

      // Show error state instead of fallback data
      setRoomData({});
      setAnimatedRooms(new Set());
    } finally {
      setLoading(false);
    }
  };

  // Initialize data
  useEffect(() => {
    initializeBuildingAndFloorData();
  }, []);

  // Handle data mode switching
  useEffect(() => {
    const handleModeSwitch = async () => {
      if (!dataInitialized) return;

      if (forecastMode) {
        // Switch to forecast mode
        if (forecastAvailableFloors.length === 0) {
          // First time loading forecast floors
          const result = await loadForecastFloorsAndData();
          if (result && result.floors.length > 0) {
            setAvailableFloors(result.floors);
            // If current floor not in forecast floors, select first
            if (!result.floors.includes(selectedFloor)) {
              setSelectedFloor(result.floors[0]);
            }
          }
        } else {
          // Use cached forecast floors
          setAvailableFloors(forecastAvailableFloors);
          // If current floor not in forecast floors, select first
          if (!forecastAvailableFloors.includes(selectedFloor)) {
            setSelectedFloor(forecastAvailableFloors[0]);
          }
        }
      } else {
        // Switch to sensor mode
        setAvailableFloors(sensorAvailableFloors);
        // If current floor not in sensor floors, select first
        if (!sensorAvailableFloors.includes(selectedFloor)) {
          setSelectedFloor(sensorAvailableFloors[0]);
        }
      }
    };

    handleModeSwitch();
  }, [forecastMode, dataInitialized]);

  // generate room data
  useEffect(() => {
    if (dataInitialized) {
      generateRoomDataFromSensor();
    }
  }, [
    showRooms,
    selectedBuilding,
    selectedFloor,
    dataInitialized,
    forecastMode,
  ]);

  const handleShowRooms = () => {
    setShowRooms(true);
  };

  const handleBack = () => {
    setShowRooms(false);
    setSelectedRoom(null);
    setHoveredRoom(null);
    setAnimatedRooms(new Set());
    setError("");
    setForecastData(null);
    // Reset forecast mode when going back
    setForecastMode(false);
  };

  const getRoomColor = (roomKey) => {
    const data = roomData[roomKey];
    if (!data)
      return "bg-tech-cyan-400/40 border-tech-cyan-400 backdrop-blur-md";

    // In forecast mode, check for anomalies
    if (data.isForecast && data.anomalies && data.anomalies.length > 0) {
      const hasServereAnomaly = data.anomalies.some(
        (a) => a.severity === "severe"
      );
      if (hasServereAnomaly) {
        return "bg-red-500/60 border-red-400 text-white backdrop-blur-md hover:bg-red-500/70 animate-pulse";
      }
      const hasModerateAnomaly = data.anomalies.some(
        (a) => a.severity === "moderate"
      );
      if (hasModerateAnomaly) {
        return "bg-amber-500/50 border-amber-400 text-white backdrop-blur-md hover:bg-amber-500/60";
      }
    }

    switch (data.status) {
      case "available":
        return "bg-emerald-500/40 border-emerald-400 text-white backdrop-blur-md hover:bg-emerald-500/50";
      case "occupied":
        return "bg-red-500/40 border-red-400 text-white backdrop-blur-md hover:bg-red-500/50";
      case "maintenance":
        return "bg-amber-500/40 border-amber-400 text-white backdrop-blur-md hover:bg-amber-500/50";
      case "unknown":
        return "bg-gray-500/40 border-gray-400 text-white backdrop-blur-md hover:bg-gray-500/50";
      case "no-data":
        return "bg-slate-600/40 border-slate-500 text-white backdrop-blur-md hover:bg-slate-600/50";
      default:
        return "bg-tech-cyan-500/40 border-tech-cyan-400 text-white backdrop-blur-md hover:bg-tech-cyan-500/50";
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
                Select Building and Floor
              </h2>

              <div className="space-y-12">
                {loading && !dataInitialized && (
                  <div className="text-center text-tech-cyan-400">
                    Loading available buildings and floors...
                  </div>
                )}

                {error && !dataInitialized && (
                  <div className="text-center text-red-400 mb-4">{error}</div>
                )}

                {dataInitialized && (
                  <>
                    {/* building selection */}
                    <div className="space-y-6">
                      <label className="block text-xl font-semibold text-tech-cyan-400 mb-6">
                        Building:
                      </label>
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

                    {/* floor selection */}
                    <div className="space-y-6">
                      <label className="block text-xl font-semibold text-tech-cyan-400 mb-6">
                        Floor:{" "}
                        {floorsLoading && (
                          <span className="text-sm text-tech-cyan-400/60 ml-2 animate-pulse">
                            Loading...
                          </span>
                        )}
                      </label>
                      <div className="flex gap-4 justify-center flex-wrap max-w-2xl mx-auto">
                        {availableFloors.map((floor, index) => (
                          <button
                            key={floor}
                            onClick={() => setSelectedFloor(floor)}
                            className={`px-8 py-4 rounded-xl text-lg font-semibold transition-all duration-300 min-w-[100px] animate-fade-in-up ${
                              selectedFloor === floor
                                ? "tech-button tech-glow"
                                : "tech-glass-card hover:bg-tech-cyan-400/20 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                            }`}
                            style={{
                              animationDelay: `${index * 50}ms`,
                            }}
                            disabled={floorsLoading}
                          >
                            {floor}
                          </button>
                        ))}
                      </div>
                    </div>

                    {/* forecast mode selection */}
                    <div className="space-y-6">
                      <label className="block text-xl font-semibold text-tech-cyan-400 mb-6">
                        Data Mode:
                      </label>
                      <div className="flex gap-4 justify-center items-center flex-wrap">
                        <button
                          onClick={() => setForecastMode(false)}
                          className={`px-8 py-4 rounded-xl text-lg font-semibold transition-all duration-300 min-w-[140px] ${
                            !forecastMode
                              ? "tech-button tech-glow"
                              : "tech-glass-card hover:bg-tech-cyan-400/20 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                          }`}
                        >
                          Current Data
                        </button>
                        <button
                          onClick={() => setForecastMode(true)}
                          className={`px-8 py-4 rounded-xl text-lg font-semibold transition-all duration-300 min-w-[140px] ${
                            forecastMode
                              ? "tech-button tech-glow"
                              : "tech-glass-card hover:bg-tech-cyan-400/20 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                          }`}
                        >
                          Forecast Data
                        </button>
                      </div>
                    </div>
                  </>
                )}

                {/* show room button */}
                {dataInitialized && selectedBuilding && selectedFloor && (
                  <div className="flex justify-center mt-16">
                    <button
                      onClick={handleShowRooms}
                      className="px-16 py-6 rounded-xl text-lg font-semibold tech-button min-w-[200px]"
                      style={{
                        fontFamily:
                          "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                      }}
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
    );
  }

  // room grid interface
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

        {/* building title and refresh button */}
        <div className="px-8 pt-6 pb-2 tech-glass-card border-b border-tech-cyan-400/30">
          <div
            className="max-w-4xl mx-auto flex items-center justify-between"
            style={{ paddingLeft: "24px", paddingRight: "24px" }}
          >
            <div>
              <h2 className="text-2xl font-bold text-tech-cyan-400 text-center drop-shadow-lg">
                Building {selectedBuilding} - Floor {selectedFloor}
              </h2>
              <div className="text-sm text-tech-cyan-400/80 mt-1 text-center">
                {forecastMode ? (
                  <>Forecast Mode - 24 hours ahead</>
                ) : (
                  <>Current Data Mode</>
                )}
              </div>
            </div>
            <div className="flex items-center justify-end">
              <div
                className="text-sm text-white/70"
                style={{ marginRight: "32px" }}
              >
                Rooms: {Object.keys(roomData).length} | Building:{" "}
                {selectedBuilding} | Floor: {selectedFloor}
                {forecastMode && forecastData && (
                  <>
                    <br />
                    Forecast Time:{" "}
                    {new Date(forecastData.forecast_time).toLocaleString()}
                  </>
                )}
              </div>
              {error && (
                <div
                  className="text-yellow-400 text-sm"
                  style={{ marginRight: "32px" }}
                >
                  {error}
                </div>
              )}
              <button
                onClick={generateRoomDataFromSensor}
                disabled={loading}
                className="px-4 py-2 bg-tech-cyan-400 hover:bg-tech-cyan-500 disabled:bg-gray-400 disabled:cursor-not-allowed rounded-lg text-sm font-medium text-black transition tech-glow hover:shadow-tech-cyan-400/50"
                style={{ marginRight: "16px" }}
              >
                {loading
                  ? "Loading..."
                  : forecastMode
                  ? "Refresh Forecast"
                  : "Refresh Data"}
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

        {/* room grid */}
        <div className="flex-1 overflow-y-auto">
          <div className="flex items-center justify-center p-8 min-h-full">
            <div className="max-w-4xl mx-auto">
              {/* room grid container - use unified tech-glass-card style */}
              <div className="tech-glass-card rounded-3xl p-8 shadow-2xl">
                {loading ? (
                  <div className="flex items-center justify-center py-20">
                    <div className="text-tech-cyan-400 text-lg">
                      Loading sensor data...
                    </div>
                  </div>
                ) : Object.keys(roomData).length === 0 ? (
                  <div className="flex flex-col items-center justify-center py-20">
                    <div className="text-red-400 text-lg mb-4">
                      No Room Data Available
                    </div>
                    <div className="text-white/70 text-center max-w-md">
                      {error ||
                        "No sensor data found. Please ensure sensor data has been uploaded and the system is collecting data properly."}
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
                      const room = roomData[roomKey];
                      const isHovered = hoveredRoom === roomKey;
                      const isSelected = selectedRoom === roomKey;
                      const isAnimated = animatedRooms.has(roomKey);

                      // calculate grid layout parameters
                      const totalRooms = Object.keys(roomData).length;
                      const cols =
                        totalRooms <= 4 ? 2 : totalRooms <= 6 ? 3 : 4;
                      const currentRow = Math.floor(index / cols);
                      const isFirstRow = currentRow === 0;

                      return (
                        <div
                          key={roomKey}
                          ref={isHovered ? hoveredRoomRef : null}
                          onClick={() =>
                            setSelectedRoom(
                              selectedRoom === roomKey ? null : roomKey
                            )
                          }
                          onMouseEnter={(e) => {
                            setHoveredRoom(roomKey);
                            const rect =
                              e.currentTarget.getBoundingClientRect();
                            const viewportHeight = window.innerHeight;
                            const spaceAbove = rect.top;
                            const spaceBelow = viewportHeight - rect.bottom;

                            // smart positioning: choose the side with more space
                            const showBelow =
                              spaceAbove < 300 || spaceAbove < spaceBelow;

                            setTooltipPosition({
                              x: rect.left + rect.width / 2,
                              y: showBelow ? rect.bottom + 12 : rect.top - 12,
                              showBelow,
                            });
                          }}
                          onMouseLeave={() => {
                            setHoveredRoom(null);
                          }}
                          className={`
                          relative w-48 h-48 cursor-pointer transition-all duration-300 
                          rounded-2xl border-2 backdrop-blur-sm flex flex-col items-center justify-center
                          ${getRoomColor(roomKey)}
                          ${
                            isHovered && !isSelected
                              ? "scale-105 shadow-lg transform -translate-y-1"
                              : ""
                          }
                          ${
                            isSelected
                              ? "tech-glow transform -translate-y-1 scale-105"
                              : ""
                          }
                          opacity-100
                        `}
                        >
                          <div className="text-center">
                            <div
                              className="text-2xl font-bold mb-2 text-white px-4 py-2 rounded-xl backdrop-blur-md bg-black/30 border border-white/20 shadow-lg"
                              style={{
                                backdropFilter: "blur(12px) saturate(150%)",
                                WebkitBackdropFilter:
                                  "blur(12px) saturate(150%)",
                                textShadow: "0 2px 4px rgba(0,0,0,0.5)",
                              }}
                            >
                              {room?.number || roomKey}
                            </div>
                            {room && (
                              <>
                                <div
                                  className="text-sm font-medium px-3 py-1 rounded-full backdrop-blur-md bg-white/30 text-white border border-white/20 shadow-md"
                                  style={{
                                    backdropFilter: "blur(8px) saturate(120%)",
                                    WebkitBackdropFilter:
                                      "blur(8px) saturate(120%)",
                                  }}
                                >
                                  {getStatusText(room.status)}
                                </div>

                                {/* forecast mode and anomaly indicator */}
                                {room.isForecast && (
                                  <div className="text-xs text-tech-cyan-400 mt-1 flex items-center justify-center gap-1">
                                    Forecast
                                    {room.anomalies &&
                                      room.anomalies.length > 0 && (
                                        <span className="text-red-400 animate-pulse">
                                          !
                                        </span>
                                      )}
                                  </div>
                                )}
                              </>
                            )}
                            {/* debug information */}
                            <div className="text-xs text-white/50 mt-1">
                              {room?.id || "No ID"}
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* selected room details - full animation support */}
        <div
          className={`border-t-2 border-tech-cyan-400/50 tech-glass-card shadow-lg transition-all duration-500 ease-in-out ${
            selectedRoom && roomData[selectedRoom]
              ? "max-h-[90vh] opacity-100"
              : "max-h-0 opacity-0"
          } overflow-hidden`}
        >
          <div
            className={`transition-all duration-500 ease-in-out ${
              selectedRoom && roomData[selectedRoom]
                ? "transform translate-y-0 opacity-100"
                : "transform -translate-y-8 opacity-0"
            } overflow-y-auto max-h-[88vh] custom-scrollbar`}
          >
            {selectedRoom && roomData[selectedRoom] ? (
              <div className="p-4">
                <div
                  className="max-w-4xl mx-auto rounded-2xl p-4"
                  style={{ paddingLeft: "24px", paddingRight: "24px" }}
                >
                  <h3 className="text-lg font-semibold text-tech-cyan-400 mb-4 text-center transition-all duration-300">
                    Room Details - {roomData[selectedRoom].id}
                    {roomData[selectedRoom].isForecast && (
                      <span className="text-sm text-tech-cyan-400/70 block">
                        Forecast Data (24 hours)
                      </span>
                    )}
                  </h3>

                  {/* anomaly warning */}
                  {roomData[selectedRoom].anomalies &&
                    roomData[selectedRoom].anomalies.length > 0 && (
                      <div className="mb-6 p-4 bg-red-500/10 border border-red-400/30 rounded-lg">
                        <h4 className="text-red-400 font-semibold mb-2 flex items-center">
                          Warning: Anomalies Detected (
                          {roomData[selectedRoom].anomalies.length})
                        </h4>
                        <div className="grid gap-2">
                          {roomData[selectedRoom].anomalies.map(
                            (anomaly, index) => (
                              <div
                                key={index}
                                className="text-sm text-red-300 bg-red-500/5 p-2 rounded border-l-2 border-red-400"
                              >
                                <span className="font-medium capitalize">
                                  {anomaly.parameter}
                                </span>
                                :
                                <span className="ml-1">
                                  {anomaly.value.toFixed(2)}
                                </span>
                                <span className="ml-2 text-red-400">
                                  ({anomaly.threshold_type} threshold,{" "}
                                  {anomaly.severity} severity)
                                </span>
                              </div>
                            )
                          )}
                        </div>
                      </div>
                    )}
                  <div className="grid md:grid-cols-3 gap-4">
                    <div className="space-y-3">
                      <div className="flex justify-between">
                        <span className="text-gray-600 dark:text-gray-400">
                          Temp 1:
                        </span>
                        <span className="text-tech-cyan-400 font-semibold">
                          {roomData[selectedRoom].temp1}
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-gray-600 dark:text-gray-400">
                          Temp 2:
                        </span>
                        <span className="text-tech-cyan-400 font-semibold">
                          {roomData[selectedRoom].temp2}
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
                          {roomData[selectedRoom].occupancy === "No Sensor"
                            ? "No Sensor"
                            : `${roomData[selectedRoom].occupancy}/${roomData[selectedRoom].maxCapacity}`}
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
                      <div className="flex justify-between">
                        <span className="text-gray-600 dark:text-gray-400">
                          Building:
                        </span>
                        <span className="text-white/90">
                          {roomData[selectedRoom].building}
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
                      {roomData[selectedRoom].lastUpdated && (
                        <div className="mt-3 text-xs text-gray-500 dark:text-gray-400">
                          {roomData[selectedRoom].isForecast
                            ? "Forecast time: "
                            : "Last updated: "}
                          {new Date(
                            roomData[selectedRoom].lastUpdated
                          ).toLocaleString()}
                        </div>
                      )}
                    </div>
                  </div>

                  {/* forecast timeline and line chart (only show in forecast mode) */}
                  {roomData[selectedRoom].isForecast &&
                    roomData[selectedRoom].allForecasts &&
                    roomData[selectedRoom].allForecasts.length > 1 && (
                      <div className="mt-6 p-4 bg-tech-cyan-400/5 border border-tech-cyan-400/20 rounded-lg">
                        <h4 className="text-tech-cyan-400 font-semibold mb-3">
                          24-Hour Forecast Chart
                        </h4>

                        {/* ECharts interactive line chart */}
                        <div className="mb-6 bg-black/10 p-4 rounded-lg">
                          <div className="min-h-[600px]">
                            <ReactECharts
                              option={{
                                title: {
                                  text: `${selectedRoom.replace(
                                    /_/g,
                                    " "
                                  )} - Sensor Data Forecast`,
                                  textStyle: {
                                    fontSize: 16,
                                    fontWeight: "bold",
                                    color: "#22d3ee",
                                  },
                                },
                                tooltip: {
                                  trigger: "axis",
                                  axisPointer: { type: "line" },
                                  backgroundColor: "rgba(0, 0, 0, 0.8)",
                                  textStyle: { color: "#fff" },
                                  formatter: function (params) {
                                    let result =
                                      params[0].axisValueLabel + "<br/>";
                                    params.forEach((param) => {
                                      const value =
                                        param.value !== null &&
                                        param.value !== undefined
                                          ? param.value.toFixed(2)
                                          : "N/A";
                                      const unit = getMetricUnit(
                                        param.seriesName
                                      );
                                      result += `<span style="color:${param.color};">●</span> ${param.seriesName}: ${value} ${unit}<br/>`;
                                    });
                                    return result;
                                  },
                                },
                                legend: {
                                  data: getMetricDisplayNames(),
                                  top: 40,
                                  type: "scroll",
                                  textStyle: { fontSize: 12, color: "#22d3ee" },
                                  selected: {
                                    Temperature: true,
                                    CO2: true,
                                    Humidity: true,
                                    Occupancy: true,
                                  },
                                  selector: [
                                    {
                                      type: "all",
                                      title: "All",
                                    },
                                    {
                                      type: "inverse",
                                      title: "Inverse",
                                    },
                                  ],
                                },
                                grid: {
                                  left: "8%",
                                  right: "10%",
                                  bottom: "15%",
                                  top: "25%",
                                  containLabel: true,
                                },
                                toolbox: {
                                  feature: {
                                    dataZoom: { yAxisIndex: "none" },
                                    brush: { type: ["lineX", "clear"] },
                                    saveAsImage: {},
                                  },
                                },
                                dataZoom: [
                                  {
                                    type: "inside",
                                    xAxisIndex: [0],
                                    start: 0,
                                    end: 100,
                                  },
                                  {
                                    show: true,
                                    xAxisIndex: [0],
                                    type: "slider",
                                    top: "85%",
                                    start: 0,
                                    end: 100,
                                  },
                                ],
                                xAxis: {
                                  type: "category",
                                  data: getTimeLabels(
                                    getRoomDetailData(roomData[selectedRoom])
                                  ),
                                  axisLabel: {
                                    rotate: 45,
                                    fontSize: 10,
                                    color: "#22d3ee",
                                  },
                                },
                                yAxis: [
                                  {
                                    type: "value",
                                    name: "Temperature & Occupancy",
                                    position: "left",
                                    axisLabel: {
                                      formatter: function (value, index) {
                                        // if only show occupancy, not show unit
                                        return Math.round(value).toString();
                                      },
                                      color: "#22d3ee",
                                    },
                                    nameTextStyle: { color: "#22d3ee" },
                                  },
                                  {
                                    type: "value",
                                    name: "CO2 (ppm) & Humidity (%)",
                                    position: "right",
                                    axisLabel: {
                                      formatter: function (value, index) {
                                        // get the series data of the current chart to determine what indicator is displayed
                                        const series = generateChartSeries(
                                          getRoomDetailData(
                                            roomData[selectedRoom]
                                          )
                                        );
                                        const rightAxisSeries = series.filter(
                                          (s) => s.yAxisIndex === 1
                                        );
                                        const hasCO2 = rightAxisSeries.some(
                                          (s) => s.name === "CO2"
                                        );
                                        const hasHumidity =
                                          rightAxisSeries.some(
                                            (s) => s.name === "Humidity"
                                          );

                                        // if only CO2, show ppm
                                        if (hasCO2 && !hasHumidity) {
                                          return value.toFixed(0) + " ppm";
                                        }
                                        // if only Humidity, show %
                                        else if (hasHumidity && !hasCO2) {
                                          return value.toFixed(0) + "%";
                                        }
                                        // if both have, determine based on value range
                                        else if (hasCO2 && hasHumidity) {
                                          if (value >= 0 && value <= 100) {
                                            return value.toFixed(0) + "%"; // humidity range
                                          } else {
                                            return value.toFixed(0) + " ppm"; // CO2 range
                                          }
                                        }
                                        // default case
                                        return value.toFixed(0);
                                      },
                                      color: "#10b981",
                                    },
                                    nameTextStyle: { color: "#10b981" },
                                  },
                                ],
                                series: generateChartSeries(
                                  getRoomDetailData(roomData[selectedRoom])
                                ),
                              }}
                              style={{ height: "600px", width: "100%" }}
                              notMerge={true}
                              lazyUpdate={true}
                            />
                          </div>
                        </div>

                        {/* data table - use DataGrid component */}
                        <div
                          className="relative overflow-hidden rounded-xl border border-tech-cyan-400/20 shadow-lg"
                          style={{ height: "400px" }}
                        >
                          <ForecastDataGrid
                            data={getRoomDetailData(roomData[selectedRoom])}
                            isDarkMode={isDarkMode}
                          />
                        </div>
                      </div>
                    )}
                </div>
              </div>
            ) : (
              <div className="p-4">
                <div
                  className="max-w-4xl mx-auto rounded-2xl p-4"
                  style={{ paddingLeft: "24px", paddingRight: "24px" }}
                >
                  {/* placeholder content, ensure disappearance animation works */}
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
          animation: fade-in-up 0.6s ease-out backwards;
        }

        /* custom scrollbar style */
        .custom-scrollbar {
          scrollbar-width: thin;
          scrollbar-color: #22d3ee rgba(34, 211, 238, 0.2);
        }

        .custom-scrollbar::-webkit-scrollbar {
          width: 8px;
        }

        .custom-scrollbar::-webkit-scrollbar-track {
          background: rgba(34, 211, 238, 0.1);
          border-radius: 4px;
        }

        .custom-scrollbar::-webkit-scrollbar-thumb {
          background: #22d3ee;
          border-radius: 4px;
          transition: background 0.2s ease;
        }

        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
          background: #0891b2;
        }
      `}</style>
      <Copyright />

      {/* Portal rendered hover tooltip - unified style + animation */}
      {typeof document !== "undefined" &&
        createPortal(
          <div
            className={`fixed pointer-events-none transition-all duration-300 ease-out ${
              hoveredRoom && roomData[hoveredRoom]
                ? "opacity-100 scale-100"
                : "opacity-0 scale-95"
            }`}
            style={{
              left: tooltipPosition.x,
              top: tooltipPosition.y,
              transform: tooltipPosition.showBelow
                ? "translateX(-50%)"
                : "translate(-50%, -100%)",
              zIndex: 999999,
            }}
          >
            {hoveredRoom && roomData[hoveredRoom] && (
              <div
                className="tech-glass-card p-4 min-w-[240px] shadow-2xl"
                style={{ borderRadius: "0.75rem" }}
              >
                <div className="text-sm font-bold text-tech-cyan-400 mb-2 drop-shadow-sm flex items-center justify-between">
                  <span>Room {roomData[hoveredRoom].id}</span>
                  {roomData[hoveredRoom].isForecast && (
                    <span className="text-xs text-tech-cyan-400/70">
                      Forecast
                    </span>
                  )}
                </div>

                {/* anomaly warning */}
                {roomData[hoveredRoom].anomalies &&
                  roomData[hoveredRoom].anomalies.length > 0 && (
                    <div className="mb-2 p-2 bg-red-500/10 border border-red-400/30 rounded text-xs">
                      <span className="text-red-400">
                        WARNING: {roomData[hoveredRoom].anomalies.length} anomal
                        {roomData[hoveredRoom].anomalies.length === 1
                          ? "y"
                          : "ies"}{" "}
                        detected
                      </span>
                    </div>
                  )}

                <div className="text-xs space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="text-gray-600 dark:text-gray-400">
                      Type:
                    </span>
                    <span className="text-gray-800 dark:text-gray-200 font-medium">
                      {roomData[hoveredRoom].type}
                    </span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-gray-600 dark:text-gray-400">
                      Temp 1:
                    </span>
                    <span className="text-gray-800 dark:text-gray-200 font-medium">
                      {roomData[hoveredRoom].temp1}
                    </span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-gray-600 dark:text-gray-400">
                      Temp 2:
                    </span>
                    <span className="text-gray-800 dark:text-gray-200 font-medium">
                      {roomData[hoveredRoom].temp2}
                    </span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-gray-600 dark:text-gray-400">
                      CO2:
                    </span>
                    <span className="text-gray-800 dark:text-gray-200 font-medium">
                      {roomData[hoveredRoom].co2}
                    </span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-gray-600 dark:text-gray-400">
                      Occupancy:
                    </span>
                    <span className="text-gray-800 dark:text-gray-200 font-medium">
                      {roomData[hoveredRoom].occupancy === "No Sensor" ||
                      roomData[hoveredRoom].occupancy === "No Prediction"
                        ? roomData[hoveredRoom].isForecast
                          ? "No Prediction"
                          : "No Sensor"
                        : `${roomData[hoveredRoom].occupancy}/${roomData[hoveredRoom].maxCapacity}`}
                    </span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-gray-600 dark:text-gray-400">
                      Building:
                    </span>
                    <span className="text-gray-800 dark:text-gray-200 font-medium">
                      {roomData[hoveredRoom].building}
                    </span>
                  </div>
                </div>
              </div>
            )}
          </div>,
          document.body
        )}
    </div>
  );
}
