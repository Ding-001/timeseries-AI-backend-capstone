from datetime import datetime, date
from typing import Dict, Any, Optional
import requests
import json
import logging

# configure logger
logger = logging.getLogger(__name__)


class WeatherService:
    """Weather data service"""

    def __init__(self):
        self.base_url = "https://archive-api.open-meteo.com/v1/archive"
        self.unsw_lat = -33.9173
        self.unsw_lon = 151.2313
        self.cache = {}

    def get_weather_data(self, target_date: datetime) -> Dict[str, Any]:
        """Get weather data for a specific date"""
        date_str = target_date.strftime("%Y-%m-%d")

        # check cache
        if date_str in self.cache:
            return self.cache[date_str]

        try:
            # call Open-Meteo API
            params = {
                "latitude": self.unsw_lat,
                "longitude": self.unsw_lon,
                "start_date": date_str,
                "end_date": date_str,
                "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,surface_pressure,cloud_cover",
                "timezone": "Australia/Sydney"
            }

            response = requests.get(self.base_url, params=params, timeout=15)
            response.raise_for_status()

            data = response.json()
            hourly_data = data.get("hourly", {})

            if not hourly_data or not hourly_data.get("time"):
                return self._get_default_weather()

            # take data at 12 noon as representative
            noon_index = 12  # 12 hour (0-23)
            if noon_index >= len(hourly_data["time"]):
                noon_index = 0

            weather_data = {
                "temperature": hourly_data["temperature_2m"][noon_index] or 22.0,
                "humidity": hourly_data["relative_humidity_2m"][noon_index] or 65.0,
                "precipitation": hourly_data["precipitation"][noon_index] or 0.0,
                "wind_speed": hourly_data["wind_speed_10m"][noon_index] or 5.0,
                "surface_pressure": hourly_data["surface_pressure"][noon_index] or 1013.25,
                "cloud_cover": hourly_data["cloud_cover"][noon_index] or 50.0,
                "weather_condition": self._determine_weather_condition(
                    hourly_data["precipitation"][noon_index] or 0.0,
                    hourly_data["cloud_cover"][noon_index] or 50.0
                ),
                "uv_index": self._calculate_uv_index(target_date),
                "outdoor_co2": 420.0  # global average
            }

            # cache result
            self.cache[date_str] = weather_data
            return weather_data

        except Exception as e:
            logger.error(f"Weather API error: {e}")
            return self._get_default_weather()

    def _get_default_weather(self) -> Dict[str, Any]:
        """Return default weather data"""
        return {
            "temperature": 22.0,
            "humidity": 65.0,
            "precipitation": 0.0,
            "wind_speed": 5.0,
            "surface_pressure": 1013.25,
            "cloud_cover": 50.0,
            "weather_condition": "partly_cloudy",
            "uv_index": 5,
            "outdoor_co2": 420.0
        }

    def _determine_weather_condition(self, precipitation: float, cloud_cover: float) -> str:
        """Determine weather condition based on precipitation and cloud cover"""
        if precipitation > 2.0:
            return "rainy"
        elif precipitation > 0.1:
            return "light_rain"
        elif cloud_cover > 80:
            return "cloudy"
        elif cloud_cover > 50:
            return "partly_cloudy"
        else:
            return "sunny"

    def _calculate_uv_index(self, target_date: datetime) -> int:
        """Simple UV index calculation"""
        month = target_date.month
        # australia summer (Dec, Jan, Feb) has higher UV, winter (Jun, Jul, Aug) has lower UV
        if month in [12, 1, 2]:
            return 9
        elif month in [6, 7, 8]:
            return 3
        else:
            return 6


class HolidayService:
    """Holiday data service"""

    def __init__(self):
        # 2025 australia public holidays
        self.public_holidays = {
            "2025-01-01": {"name": "New Year's Day", "type": "public"},
            "2025-01-27": {"name": "Australia Day", "type": "public"},
            "2025-04-18": {"name": "Good Friday", "type": "public"},
            "2025-04-19": {"name": "Easter Saturday", "type": "public"},
            "2025-04-20": {"name": "Easter Sunday", "type": "public"},
            "2025-04-21": {"name": "Easter Monday", "type": "public"},
            "2025-04-25": {"name": "Anzac Day", "type": "public"},
            "2025-06-09": {"name": "King's Birthday", "type": "public"},
            "2025-10-06": {"name": "Labour Day", "type": "public"},
            "2025-12-25": {"name": "Christmas Day", "type": "public"},
            "2025-12-26": {"name": "Boxing Day", "type": "public"}
        }

        # 2025 NSW school holidays
        self.school_holidays = [
            ("2025-01-01", "2025-01-31", "Summer Holidays"),
            ("2025-04-11", "2025-04-28", "Autumn Holidays"),
            ("2025-07-04", "2025-07-21", "Winter Holidays"),
            ("2025-09-26", "2025-10-13", "Spring Holidays"),
            ("2025-12-18", "2025-12-31", "Summer Holidays")
        ]

    def get_holiday_data(self, target_date: datetime) -> Dict[str, Any]:
        """Get holiday information for a specific date"""
        date_str = target_date.strftime("%Y-%m-%d")

        # check public holidays
        if date_str in self.public_holidays:
            holiday_info = self.public_holidays[date_str]
            return {
                "holiday_name": holiday_info["name"],
                "holiday_type": holiday_info["type"]
            }

        # check school holidays
        for start_date, end_date, name in self.school_holidays:
            if start_date <= date_str <= end_date:
                return {
                    "holiday_name": name,
                    "holiday_type": "school"
                }

        return {}

    def is_public_holiday(self, target_date: datetime) -> bool:
        """Check if it's a public holiday"""
        date_str = target_date.strftime("%Y-%m-%d")
        return date_str in self.public_holidays

    def is_school_holiday(self, target_date: datetime) -> bool:
        """Check if it's a school holiday"""
        date_str = target_date.strftime("%Y-%m-%d")

        for start_date, end_date, _ in self.school_holidays:
            if start_date <= date_str <= end_date:
                return True
        return False


class AcademicCalendarService:
    """Academic calendar data service"""

    def __init__(self):
        # UNSW 2025 academic year calendar
        self.terms = {
            "term_1": {
                "start": "2025-02-17",
                "end": "2025-05-09",
                "teaching_start": "2025-02-24",
                "teaching_end": "2025-04-25",
                "exam_start": "2025-04-28",
                "exam_end": "2025-05-09"
            },
            "term_2": {
                "start": "2025-06-02",
                "end": "2025-08-22",
                "teaching_start": "2025-06-02",
                "teaching_end": "2025-08-01",
                "exam_start": "2025-08-04",
                "exam_end": "2025-08-22"
            },
            "term_3": {
                "start": "2025-09-08",
                "end": "2025-11-28",
                "teaching_start": "2025-09-15",
                "teaching_end": "2025-11-14",
                "exam_start": "2025-11-17",
                "exam_end": "2025-11-28"
            },
            "summer": {
                "start": "2025-12-01",
                "end": "2026-02-14",
                "teaching_start": "2025-12-08",
                "teaching_end": "2026-01-24",
                "exam_start": "2026-01-27",
                "exam_end": "2026-02-07"
            }
        }

    def get_calendar_data(self, target_date: datetime) -> Dict[str, Any]:
        """Get academic calendar information for a specific date"""
        date_str = target_date.strftime("%Y-%m-%d")

        for term_name, term_info in self.terms.items():
            if term_info["start"] <= date_str <= term_info["end"]:
                if term_info["teaching_start"] <= date_str <= term_info["teaching_end"]:
                    period_type = "teaching"
                elif term_info["exam_start"] <= date_str <= term_info["exam_end"]:
                    period_type = "exam"
                else:
                    period_type = "break"

                return {
                    "period_type": period_type,
                    "term": term_name,
                    "academic_week": self._calculate_academic_week(target_date, term_info)
                }

        return {
            "period_type": "vacation",
            "term": None,
            "academic_week": None
        }

    def is_teaching_period(self, target_date: datetime) -> bool:
        """Check if it's a teaching period"""
        date_str = target_date.strftime("%Y-%m-%d")

        for term_info in self.terms.values():
            if term_info["teaching_start"] <= date_str <= term_info["teaching_end"]:
                return True
        return False

    def get_term_info(self, target_date: datetime) -> Optional[Dict[str, Any]]:
        """Get term information"""
        date_str = target_date.strftime("%Y-%m-%d")

        for term_name, term_info in self.terms.items():
            if term_info["start"] <= date_str <= term_info["end"]:
                return {
                    "term_name": term_name,
                    "term_start": term_info["start"],
                    "term_end": term_info["end"],
                    "teaching_start": term_info["teaching_start"],
                    "teaching_end": term_info["teaching_end"]
                }
        return None

    def _calculate_academic_week(self, target_date: datetime, term_info: Dict[str, str]) -> Optional[int]:
        """Calculate academic week"""
        try:
            teaching_start = datetime.strptime(
                term_info["teaching_start"], "%Y-%m-%d")
            if target_date >= teaching_start:
                delta = target_date - teaching_start
                return (delta.days // 7) + 1
        except:
            pass
        return None
