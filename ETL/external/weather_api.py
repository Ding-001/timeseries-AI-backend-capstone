#!/usr/bin/env python3
"""
weather data API service
"""
import requests
import logging
import math
from datetime import datetime
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class WeatherDataService:
    """weather data service"""
    
    def __init__(self):
        # use Open-Meteo free historical weather API
        self.base_url = "https://archive-api.open-meteo.com/v1/archive"
        
        # UNSW Kensington campus coordinates (more accurate)
        self.lat = -33.9173
        self.lon = 151.2313
        
        # Sydney CBD coordinates (as backup)
        self.sydney_lat = -33.8688
        self.sydney_lon = 151.2093
        
        # add cache mechanism to avoid repeated API calls
        self._weather_cache = {}
    
    def get_weather_data(self, timestamp: datetime) -> Optional[Dict[str, Any]]:
        """
        get weather data for a given timestamp
        """
        try:
            # call Open-Meteo historical weather API
            return self._get_openmeteo_weather_data(timestamp)
            
        except Exception as e:
            logger.error(f"error getting weather data: {str(e)}")
            return self._get_default_weather_data()
    
    def _get_default_weather_data(self) -> Dict[str, Any]:
        """get default weather data"""
        return {
            'outdoor_temperature': 22.0,  # Sydney average temperature
            'outdoor_humidity': 65.0,     # Sydney average humidity
            'outdoor_co2': 420.0,         # global average CO2 concentration
            'weather_condition': 'clear',
            'wind_speed': 10.0,
            'atmospheric_pressure': 1013.25,
            'uv_index': 5.0
        }
    
    def _get_simulated_weather_data(self, timestamp: datetime) -> Dict[str, Any]:
        """
        generate simulated weather data based on time
        """
        import math
        
        # simple simulation based on time
        hour = timestamp.hour
        day_of_year = timestamp.timetuple().tm_yday
        
        # temperature: simulated based on time and season
        base_temp = 20 + 8 * math.sin((day_of_year - 80) * 2 * math.pi / 365)  # season change
        daily_temp = base_temp + 5 * math.sin((hour - 6) * math.pi / 12)  # daily change
        
        # humidity: simulated based on temperature
        humidity = 70 - (daily_temp - 20) * 2
        humidity = max(30, min(90, humidity))
        
        # CO2 concentration: slightly higher in urban environment
        co2 = 420 + 30 * math.sin(hour * math.pi / 12)  # daily change
        
        return {
            'outdoor_temperature': round(daily_temp, 1),
            'outdoor_humidity': round(humidity, 1),
            'outdoor_co2': round(co2, 1),
            'weather_condition': 'partly_cloudy',
            'wind_speed': 8.0 + 5 * math.sin(hour * math.pi / 24),
            'atmospheric_pressure': 1013.25,
            'uv_index': max(0, 8 * math.sin((hour - 6) * math.pi / 12)) if 6 <= hour <= 18 else 0
        }
    
    def _get_openmeteo_weather_data(self, timestamp: datetime) -> Dict[str, Any]:
        """
        get historical weather data from Open-Meteo API (with cache)
        """
        try:
            # format date as cache key
            date_str = timestamp.strftime('%Y-%m-%d')
            
            # check cache
            if date_str in self._weather_cache:
                daily_data = self._weather_cache[date_str]
                return self._extract_hourly_data(daily_data, timestamp)
            
            # build API request URL
            params = {
                'latitude': self.lat,
                'longitude': self.lon,
                'start_date': date_str,
                'end_date': date_str,
                'hourly': 'temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,surface_pressure,cloud_cover',
                'timezone': 'Australia/Sydney'
            }
            
            response = requests.get(self.base_url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            if 'hourly' not in data:
                logger.warning("Open-Meteo API returned data format exception, using default values")
                return self._get_default_weather_data()
            
            # cache the whole day's data
            self._weather_cache[date_str] = data['hourly']
            
            # extract the data for the current hour
            return self._extract_hourly_data(data['hourly'], timestamp)
            
        except Exception as e:
            logger.error(f"failed to call Open-Meteo API: {str(e)}")
            return self._get_default_weather_data()
    
    def _extract_hourly_data(self, hourly_data: Dict[str, Any], timestamp: datetime) -> Dict[str, Any]:
        """
        extract the weather data for the current hour from the cached daily data
        """
        try:
            times = hourly_data['time']
            target_time = timestamp.strftime('%Y-%m-%dT%H:00')
            
            # find the matching time index
            try:
                time_index = times.index(target_time)
            except ValueError:
                # if the exact time is not found, use the nearest time
                target_hour = timestamp.hour
                if target_hour < len(times):
                    time_index = target_hour
                else:
                    time_index = 0
            
            # extract the weather data
            weather_data = {
                'outdoor_temperature': hourly_data['temperature_2m'][time_index] if hourly_data['temperature_2m'][time_index] is not None else 22.0,
                'outdoor_humidity': hourly_data['relative_humidity_2m'][time_index] if hourly_data['relative_humidity_2m'][time_index] is not None else 65.0,
                'outdoor_co2': 420.0,  # fixed CO2 concentration value
                'weather_condition': self._determine_weather_condition(
                    hourly_data['precipitation'][time_index] if hourly_data['precipitation'][time_index] is not None else 0,
                    hourly_data['cloud_cover'][time_index] if hourly_data['cloud_cover'][time_index] is not None else 0
                ),
                'wind_speed': hourly_data['wind_speed_10m'][time_index] if hourly_data['wind_speed_10m'][time_index] is not None else 10.0,
                'atmospheric_pressure': hourly_data['surface_pressure'][time_index] if hourly_data['surface_pressure'][time_index] is not None else 1013.25,
                'uv_index': self._calculate_uv_index(timestamp)
            }
            
            if len(self._weather_cache) <= 5 or timestamp.hour == 0:  # only record the first few times or at the beginning of each day
                logger.debug(f"get weather data: {timestamp.strftime('%Y-%m-%d %H:%M')}")
            
            return weather_data
            
        except Exception as e:
            logger.error(f"failed to extract hourly weather data: {str(e)}")
            return self._get_default_weather_data()
    
    def _determine_weather_condition(self, precipitation: float, cloud_cover: float) -> str:
        """
        determine the weather condition based on precipitation and cloud cover
        """
        if precipitation > 1.0:
            return 'rain'
        elif precipitation > 0.1:
            return 'light_rain'
        elif cloud_cover > 80:
            return 'cloudy'
        elif cloud_cover > 40:
            return 'partly_cloudy'
        else:
            return 'clear'
    
    def _calculate_uv_index(self, timestamp: datetime) -> float:
        """
        simple UV index calculation (based on time and season)
        """
        hour = timestamp.hour
        month = timestamp.month
        
        # only UV during the day
        if hour < 6 or hour > 18:
            return 0.0
        
        # UV is stronger in summer
        seasonal_factor = 1.0
        if month in [12, 1, 2]:  # summer
            seasonal_factor = 1.3
        elif month in [6, 7, 8]:  # winter
            seasonal_factor = 0.7
        
        # UV is strongest at noon
        daily_factor = max(0, 8 * math.sin((hour - 6) * math.pi / 12))
        
        return round(daily_factor * seasonal_factor, 1)