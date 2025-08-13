from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from sqlmodel import Session, text
import pandas as pd
from decimal import Decimal
import statistics
import pytz
import logging
from app.api.deps import get_db

router = APIRouter(prefix="/realtime-forecast", tags=["realtime-forecast"])

# configure logger
logger = logging.getLogger(__name__)


class ForecastData(BaseModel):
    room_id: str
    co2: Optional[float] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    occupancy: Optional[float] = None
    timestamp: str


class AnomalyInfo(BaseModel):
    parameter: str
    value: float
    threshold_type: str  # "high", "low", "peer_deviation"
    threshold_value: Optional[float] = None
    severity: str  # "mild", "moderate", "severe"


class RoomForecast(BaseModel):
    room_id: str
    forecasts: List[ForecastData]
    anomalies: List[AnomalyInfo]


class FloorData(BaseModel):
    floor_id: str
    room_count: int
    rooms: List[RoomForecast]


class HourlyForecastResponse(BaseModel):
    total_floors: int
    forecast_time: str
    floors: List[FloorData]


# anomaly detection threshold configuration
THRESHOLDS = {
    "co2": {"low": 300, "high": 2000, "peer_deviation_factor": 2.0},
    "temperature": {"low": 15, "high": 35, "peer_deviation_factor": 1.5},
    "humidity": {"low": 20, "high": 80, "peer_deviation_factor": 1.5},
    "occupancy": {"low": 0, "high": 10, "peer_deviation_factor": 2.0}
}

# remove this function, use dependency injection


def detect_anomalies(room_data: Dict[str, List[float]], room_id: str, parameters: List[str]) -> List[AnomalyInfo]:
    """Detect anomalous data"""
    anomalies = []

    for param in parameters:
        if param not in room_data or not room_data[param]:
            continue

        # get current room parameter values
        room_values = [v for v in room_data[param] if v is not None]
        if not room_values:
            continue

        avg_value = statistics.mean(room_values)

        # threshold detection
        threshold_config = THRESHOLDS.get(param, {})
        low_threshold = threshold_config.get("low")
        high_threshold = threshold_config.get("high")

        severity = "mild"
        if low_threshold and avg_value < low_threshold:
            if avg_value < low_threshold * 0.8:
                severity = "severe"
            elif avg_value < low_threshold * 0.9:
                severity = "moderate"

            anomalies.append(AnomalyInfo(
                parameter=param,
                value=avg_value,
                threshold_type="low",
                threshold_value=low_threshold,
                severity=severity
            ))

        if high_threshold and avg_value > high_threshold:
            if avg_value > high_threshold * 1.2:
                severity = "severe"
            elif avg_value > high_threshold * 1.1:
                severity = "moderate"

            anomalies.append(AnomalyInfo(
                parameter=param,
                value=avg_value,
                threshold_type="high",
                threshold_value=high_threshold,
                severity=severity
            ))

    return anomalies


def detect_peer_anomalies(all_room_data: Dict[str, Dict[str, List[float]]], parameters: List[str]) -> Dict[str, List[AnomalyInfo]]:
    """Detect anomalies by comparing with other rooms in the same time period"""
    peer_anomalies = {}

    for param in parameters:
        # collect average values of all rooms for this parameter
        param_values = []
        room_averages = {}

        for room_id, room_data in all_room_data.items():
            if param in room_data and room_data[param]:
                values = [v for v in room_data[param] if v is not None]
                if values:
                    avg_val = statistics.mean(values)
                    param_values.append(avg_val)
                    room_averages[room_id] = avg_val

        if len(param_values) < 2:
            continue

        # calculate statistical metrics
        overall_mean = statistics.mean(param_values)
        if len(param_values) > 1:
            overall_std = statistics.stdev(param_values)
        else:
            overall_std = 0

        # detect deviation level
        deviation_factor = THRESHOLDS.get(
            param, {}).get("peer_deviation_factor", 2.0)

        for room_id, avg_value in room_averages.items():
            if room_id not in peer_anomalies:
                peer_anomalies[room_id] = []

            # detect significant deviation
            if overall_std > 0:
                z_score = abs(avg_value - overall_mean) / overall_std
                if z_score > deviation_factor:
                    severity = "mild"
                    if z_score > deviation_factor * 2:
                        severity = "severe"
                    elif z_score > deviation_factor * 1.5:
                        severity = "moderate"

                    peer_anomalies[room_id].append(AnomalyInfo(
                        parameter=param,
                        value=avg_value,
                        threshold_type="peer_deviation",
                        threshold_value=overall_mean,
                        severity=severity
                    ))

    return peer_anomalies


@router.get("/hourly")
async def get_hourly_forecast_simple(
    hours_ahead: int = Query(default=1, ge=1, le=24,
                             description="Get forecast data for the next few hours"),
    db: Session = Depends(get_db)
):
    """
    Get forecast data for specified hours after real-time, organized by floor - simplified version
    """
    try:
        # get prediction data time range
        time_result = db.execute(
            text("SELECT MIN(timeslot), MAX(timeslot) FROM iaq_predictions_v2"))
        time_range = time_result.fetchone()

        if not time_range or not time_range[0]:
            return {"error": "No prediction data available"}

        min_time, max_time = time_range
        start_time = min_time
        end_time = min(min_time + timedelta(hours=hours_ahead), max_time)

        # query prediction data
        query = text("""
        SELECT 
            timeslot,
            space_identifier,
            level,
            building_identifier,
            co2,
            temperature,
            humidity,
            occupancy
        FROM iaq_predictions_v2 
        WHERE timeslot >= :start_time AND timeslot < :end_time
        ORDER BY level, space_identifier, timeslot
        """)

        result = db.execute(
            query, {"start_time": start_time, "end_time": end_time})
        results = result.fetchall()

        if not results:
            return {
                "error": f"No forecast data found for time range {start_time} to {end_time}",
                "available_range": f"{min_time} to {max_time}"
            }

        # directly process wide table format data
        floors_data = {}

        for row in results:
            timeslot, space_id, level, building, co2, temp, humidity, occupancy = row

            # Handle level extraction from space_id if level is None or empty
            if not level and space_id:
                # Try to extract floor from space_id (e.g., "K-C27-G18" -> floor G, "K-C27-106" -> floor 1)
                parts = space_id.split('-')
                if len(parts) >= 3:
                    room_number = parts[2]  # Get the room number part (e.g., "G18", "106")
                    if room_number:
                        first_char = room_number[0]
                        if first_char == 'G':
                            level = 'G'  # Ground floor
                        elif first_char == 'L' and len(room_number) > 1 and room_number[1:2].isdigit():
                            level = first_char + room_number[1]  # e.g., "LG" -> "LG", "L1" -> "L1"
                        elif first_char.isdigit():
                            if first_char == '0':
                                level = 'G'  # Ground floor
                            else:
                                level = f'L{first_char}'  # e.g., "1" -> "L1", "2" -> "L2"
            
            floor_key = level or "G"  # Default to ground floor instead of "Unknown"
            if floor_key not in floors_data:
                floors_data[floor_key] = {}

            if space_id not in floors_data[floor_key]:
                floors_data[floor_key][space_id] = []

            floors_data[floor_key][space_id].append({
                "room_id": space_id,
                "co2": float(co2) if co2 is not None else None,
                "temperature": float(temp) if temp is not None else None,
                "humidity": float(humidity) if humidity is not None else None,
                "occupancy": float(occupancy) if occupancy is not None else None,
                "timestamp": timeslot.isoformat()
            })

        # build response and detect anomalies
        response_floors = []

        # prepare anomaly detection data
        all_room_data = {}
        parameters = ["co2", "temperature", "humidity", "occupancy"]

        # collect data from all rooms for peer comparison
        for floor_id, rooms in floors_data.items():
            for room_id, forecasts in rooms.items():
                room_data = {"co2": [], "temperature": [],
                             "humidity": [], "occupancy": []}
                for forecast in forecasts:
                    if forecast["co2"] is not None:
                        room_data["co2"].append(forecast["co2"])
                    if forecast["temperature"] is not None:
                        room_data["temperature"].append(
                            forecast["temperature"])
                    if forecast["humidity"] is not None:
                        room_data["humidity"].append(forecast["humidity"])
                    if forecast["occupancy"] is not None:
                        room_data["occupancy"].append(forecast["occupancy"])
                all_room_data[room_id] = room_data

        # detect peer anomalies
        peer_anomalies = detect_peer_anomalies(all_room_data, parameters)

        for floor_id, rooms in floors_data.items():
            floor_rooms = []
            for room_id, forecasts in rooms.items():
                # detect threshold anomalies for individual room
                room_data = all_room_data[room_id]
                threshold_anomalies = detect_anomalies(
                    room_data, room_id, parameters)

                # merge anomaly results
                all_anomalies = threshold_anomalies + \
                    peer_anomalies.get(room_id, [])

                floor_rooms.append({
                    "room_id": room_id,
                    "forecasts": forecasts,
                    "anomalies": all_anomalies
                })

            response_floors.append({
                "floor_id": floor_id,
                "room_count": len(floor_rooms),
                "rooms": floor_rooms
            })

        return {
            "total_floors": len(response_floors),
            "forecast_time": start_time.isoformat(),
            "floors": response_floors
        }

    except Exception as e:
        logger.error(f"API exception: {str(e)}")
        import traceback
        logger.debug(f"Full traceback: {traceback.format_exc()}")
        raise HTTPException(
            status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/anomalies/summary")
async def get_anomaly_summary(
    hours_ahead: int = Query(default=1, ge=1, le=24,
                             description="Analyze anomalies for the next few hours"),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get anomaly summary
    """
    try:
        # get prediction data
        forecast_data = await get_hourly_forecast_simple(hours_ahead, db)

        # check returned data format
        if isinstance(forecast_data, dict) and "error" in forecast_data:
            raise HTTPException(status_code=404, detail=forecast_data["error"])

        # count anomalies
        total_floors = forecast_data.get("total_floors", 0)
        floors = forecast_data.get("floors", [])
        total_rooms = sum(floor.get("room_count", 0) for floor in floors)

        # collect all anomalies
        all_anomalies = []
        rooms_with_anomalies = 0

        for floor in floors:
            for room in floor.get("rooms", []):
                room_anomalies = room.get("anomalies", [])
                if room_anomalies:
                    rooms_with_anomalies += 1
                    all_anomalies.extend(room_anomalies)

        # count anomaly types
        by_type = {}
        by_severity = {"mild": 0, "moderate": 0, "severe": 0}
        by_parameter = {}

        for anomaly in all_anomalies:
            # count by type
            threshold_type = anomaly.get("threshold_type", "unknown")
            by_type[threshold_type] = by_type.get(threshold_type, 0) + 1

            # count by severity
            severity = anomaly.get("severity", "mild")
            by_severity[severity] = by_severity.get(severity, 0) + 1

            # count by parameter
            parameter = anomaly.get("parameter", "unknown")
            by_parameter[parameter] = by_parameter.get(parameter, 0) + 1

        total_anomalies = len(all_anomalies)
        anomaly_rate = rooms_with_anomalies / total_rooms if total_rooms > 0 else 0.0

        return {
            "summary": {
                "total_rooms": total_rooms,
                "total_floors": total_floors,
                "total_anomalies": total_anomalies,
                "rooms_with_anomalies": rooms_with_anomalies,
                "anomaly_rate": round(anomaly_rate, 3)
            },
            "breakdown": {
                "by_type": by_type,
                "by_severity": by_severity,
                "by_parameter": by_parameter
            },
            "forecast_time": forecast_data.get("forecast_time", "")
        }

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to generate anomaly summary: {str(e)}")
