from datetime import datetime, date
from typing import Optional, Dict, Any
import logging
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.services.date_services import WeatherService, HolidayService, AcademicCalendarService

router = APIRouter(prefix="/date-info", tags=["date-info"])

# initialize services
weather_service = WeatherService()
calendar_service = AcademicCalendarService()
holidays_service = HolidayService()

# configure logger
logger = logging.getLogger(__name__)


# response models
class WeatherResponse(BaseModel):
    date: str
    temperature: float
    humidity: float
    precipitation: float
    wind_speed: float
    surface_pressure: float
    cloud_cover: float
    weather_condition: str
    uv_index: int
    outdoor_co2: float


class HolidayResponse(BaseModel):
    date: str
    is_public_holiday: bool
    is_school_holiday: bool
    holiday_name: Optional[str] = None
    holiday_type: Optional[str] = None


class AcademicCalendarResponse(BaseModel):
    date: str
    is_teaching_period: bool
    term_info: Optional[Dict[str, Any]] = None
    academic_week: Optional[int] = None
    period_type: Optional[str] = None


class ComprehensiveDateInfoResponse(BaseModel):
    date: str
    weather: WeatherResponse
    holiday: HolidayResponse
    academic: AcademicCalendarResponse


@router.get("/weather", response_model=WeatherResponse)
async def get_weather_data(
    date_str: str = Query(..., description="Date format: YYYY-MM-DD",
                          example="2025-07-23")
) -> WeatherResponse:
    """
    Get weather information for a specific date
    """
    try:
        # parse date
        target_date = datetime.strptime(date_str, "%Y-%m-%d")

        # get weather data
        weather_data = weather_service.get_weather_data(target_date)

        return WeatherResponse(
            date=date_str,
            temperature=weather_data["temperature"],
            humidity=weather_data["humidity"],
            precipitation=weather_data["precipitation"],
            wind_speed=weather_data["wind_speed"],
            surface_pressure=weather_data["surface_pressure"],
            cloud_cover=weather_data["cloud_cover"],
            weather_condition=weather_data["weather_condition"],
            uv_index=weather_data["uv_index"],
            outdoor_co2=weather_data["outdoor_co2"]
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400, detail=f"Invalid date format: {str(e)}")
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get weather data: {str(e)}")


@router.get("/holiday", response_model=HolidayResponse)
async def get_holiday_data(
    date_str: str = Query(..., description="Date format: YYYY-MM-DD",
                          example="2025-07-23")
) -> HolidayResponse:
    """
    Get holiday information for a specific date
    """
    try:
        # parse date
        target_date = datetime.strptime(date_str, "%Y-%m-%d")

        # get holiday data
        holiday_data = holidays_service.get_holiday_data(target_date)
        is_public = holidays_service.is_public_holiday(target_date)
        is_school = holidays_service.is_school_holiday(target_date)

        return HolidayResponse(
            date=date_str,
            is_public_holiday=is_public,
            is_school_holiday=is_school,
            holiday_name=holiday_data.get("holiday_name"),
            holiday_type=holiday_data.get("holiday_type")
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400, detail=f"Invalid date format: {str(e)}")
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get holiday data: {str(e)}")


@router.get("/academic", response_model=AcademicCalendarResponse)
async def get_academic_calendar_data(
    date_str: str = Query(..., description="Date format: YYYY-MM-DD",
                          example="2025-07-23")
) -> AcademicCalendarResponse:
    """
    Get academic calendar information for a specific date
    """
    try:
        # parse date
        target_date = datetime.strptime(date_str, "%Y-%m-%d")

        # get academic calendar data
        calendar_data = calendar_service.get_calendar_data(target_date)
        is_teaching = calendar_service.is_teaching_period(target_date)
        term_info = calendar_service.get_term_info(target_date)

        return AcademicCalendarResponse(
            date=date_str,
            is_teaching_period=is_teaching,
            term_info=term_info,
            academic_week=calendar_data.get("academic_week"),
            period_type=calendar_data.get("period_type")
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400, detail=f"Invalid date format: {str(e)}")
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get academic calendar data: {str(e)}")


@router.get("/comprehensive", response_model=ComprehensiveDateInfoResponse)
async def get_comprehensive_date_info(
    date_str: str = Query(..., description="Date format: YYYY-MM-DD",
                          example="2025-07-23")
) -> ComprehensiveDateInfoResponse:
    """
    Get comprehensive information for a specific date (weather, holiday, academic calendar)
    """
    try:
        # get all data
        weather_data = await get_weather_data(date_str)
        holiday_data = await get_holiday_data(date_str)
        academic_data = await get_academic_calendar_data(date_str)

        return ComprehensiveDateInfoResponse(
            date=date_str,
            weather=weather_data,
            holiday=holiday_data,
            academic=academic_data
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get comprehensive date info: {str(e)}")


@router.get("/weather/range")
async def get_weather_range(
    start_date: str = Query(..., description="Start date: YYYY-MM-DD"),
    end_date: str = Query(..., description="End date: YYYY-MM-DD")
) -> Dict[str, Any]:
    """
    Get weather data for a date range
    """
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")

        if start > end:
            raise HTTPException(
                status_code=400, detail="Start date must be before end date")

        # calculate date difference, limit query range
        date_diff = (end - start).days
        if date_diff > 30:
            raise HTTPException(
                status_code=400, detail="Date range cannot exceed 30 days")

        weather_data = []
        current_date = start

        while current_date <= end:
            try:
                weather = weather_service.get_weather_data(current_date)
                weather["date"] = current_date.strftime("%Y-%m-%d")
                weather_data.append(weather)
            except Exception as e:
                # log error but continue processing other dates
                logger.error(f"Error getting weather for {current_date}: {e}")

            current_date = current_date.replace(day=current_date.day + 1)

        return {
            "start_date": start_date,
            "end_date": end_date,
            "data": weather_data,
            "count": len(weather_data)
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400, detail=f"Invalid date format: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get weather range: {str(e)}")
