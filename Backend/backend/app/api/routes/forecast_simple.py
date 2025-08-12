"""
New simplified prediction API - avoiding module caching issues
Using direct database connection, no dependency injection
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import logging
from fastapi import APIRouter, Query
from sqlalchemy import create_engine, text
from app.core.config import settings

router = APIRouter(prefix="/forecast", tags=["forecast"])

# configure logger
logger = logging.getLogger(__name__)


@router.get("/test")
async def test_connection():
    """Test API connection"""
    return {"status": "ok", "message": "New forecast API is working", "timestamp": datetime.now().isoformat()}


@router.get("/hourly")
async def get_hourly_forecast(
    hours_ahead: int = Query(
        default=1, ge=1, le=24, description="Get forecast data for the next few hours")
):
    """
    Get forecast data - simplified version, using direct database connection
    """
    try:
        # create database connection directly
        engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))

        with engine.connect() as conn:
            # 1. get prediction data time range
            time_result = conn.execute(
                text("SELECT MIN(timeslot), MAX(timeslot) FROM iaq_predictions_v2"))
            time_range = time_result.fetchone()

            if not time_range or not time_range[0]:
                return {
                    "status": "error",
                    "message": "No prediction data available"
                }

            min_time, max_time = time_range
            start_time = min_time
            end_time = min(min_time + timedelta(hours=hours_ahead), max_time)

            logger.info(f"Query time range: {start_time} to {end_time}")

            # 2. query prediction data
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

            result = conn.execute(
                query, {"start_time": start_time, "end_time": end_time})
            results = result.fetchall()

            logger.info(f"Query results: {len(results)} records")

            if not results:
                return {
                    "status": "error",
                    "message": f"No forecast data found for time range {start_time} to {end_time}",
                    "available_range": f"{min_time} to {max_time}",
                    "debug_info": {
                        "query_start": start_time.isoformat(),
                        "query_end": end_time.isoformat(),
                        "data_start": min_time.isoformat(),
                        "data_end": max_time.isoformat()
                    }
                }

            # 3. process data - organize by floor and room
            floors_data = {}

            for row in results:
                timeslot, space_id, level, building, co2, temp, humidity, occupancy = row

                # process floor
                floor_key = level or "Unknown"
                if floor_key not in floors_data:
                    floors_data[floor_key] = {}

                # process room
                if space_id not in floors_data[floor_key]:
                    floors_data[floor_key][space_id] = []

                # add prediction data point
                floors_data[floor_key][space_id].append({
                    "room_id": space_id,
                    "co2": float(co2) if co2 is not None else None,
                    "temperature": float(temp) if temp is not None else None,
                    "humidity": float(humidity) if humidity is not None else None,
                    "occupancy": float(occupancy) if occupancy is not None else None,
                    "timestamp": timeslot.isoformat()
                })

            # 4. build final response
            response_floors = []
            for floor_id, rooms in floors_data.items():
                floor_rooms = []
                for room_id, forecasts in rooms.items():
                    floor_rooms.append({
                        "room_id": room_id,
                        "forecast_count": len(forecasts),
                        "forecasts": forecasts,
                        "anomalies": []  # simplified version doesn't include anomaly detection
                    })

                response_floors.append({
                    "floor_id": floor_id,
                    "room_count": len(floor_rooms),
                    "rooms": floor_rooms
                })

            return {
                "status": "success",
                "total_floors": len(response_floors),
                "total_records": len(results),
                "forecast_time": start_time.isoformat(),
                "query_range": {
                    "start": start_time.isoformat(),
                    "end": end_time.isoformat()
                },
                "data_range": {
                    "start": min_time.isoformat(),
                    "end": max_time.isoformat()
                },
                "floors": response_floors
            }

    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        logger.error(f"API exception: {str(e)}")
        logger.debug(f"Full traceback: {error_detail}")

        return {
            "status": "error",
            "message": str(e),
            # only return key error information
            "traceback": error_detail.split('\n')[-3:-1]
        }


@router.get("/data-info")
async def get_data_info():
    """Get basic information about prediction data"""
    try:
        engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))

        with engine.connect() as conn:
            # basic statistics
            result = conn.execute(
                text("SELECT COUNT(*) FROM iaq_predictions_v2"))
            total_count = result.fetchone()[0]

            # time range
            result = conn.execute(
                text("SELECT MIN(timeslot), MAX(timeslot) FROM iaq_predictions_v2"))
            time_range = result.fetchone()

            # room statistics
            result = conn.execute(
                text("SELECT COUNT(DISTINCT space_identifier) FROM iaq_predictions_v2"))
            room_count = result.fetchone()[0]

            # floor statistics
            result = conn.execute(text(
                "SELECT level, COUNT(DISTINCT space_identifier) as room_count FROM iaq_predictions_v2 GROUP BY level ORDER BY level"))
            floor_stats = [{"floor": row[0], "rooms": row[1]}
                           for row in result.fetchall()]

            return {
                "status": "success",
                "total_records": total_count,
                "time_range": {
                    "start": time_range[0].isoformat() if time_range[0] else None,
                    "end": time_range[1].isoformat() if time_range[1] else None
                },
                "total_rooms": room_count,
                "floor_statistics": floor_stats,
                "current_time": datetime.now().isoformat()
            }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
