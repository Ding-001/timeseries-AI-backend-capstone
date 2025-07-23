#!/usr/bin/env python3
"""
天气数据API服务
"""
import requests
import logging
import math
from datetime import datetime
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class WeatherDataService:
    """天气数据服务"""
    
    def __init__(self):
        # 使用Open-Meteo免费历史天气API
        self.base_url = "https://archive-api.open-meteo.com/v1/archive"
        
        # UNSW Kensington校区坐标（更精确）
        self.lat = -33.9173
        self.lon = 151.2313
        
        # 悉尼市中心坐标（作为备选）
        self.sydney_lat = -33.8688
        self.sydney_lon = 151.2093
        
        # 添加缓存机制避免重复API调用
        self._weather_cache = {}
    
    def get_weather_data(self, timestamp: datetime) -> Optional[Dict[str, Any]]:
        """
        获取指定时间的天气数据
        """
        try:
            # 调用Open-Meteo历史天气API
            return self._get_openmeteo_weather_data(timestamp)
            
        except Exception as e:
            logger.error(f"获取天气数据时出错: {str(e)}")
            return self._get_default_weather_data()
    
    def _get_default_weather_data(self) -> Dict[str, Any]:
        """获取默认天气数据"""
        return {
            'outdoor_temperature': 22.0,  # 悉尼平均气温
            'outdoor_humidity': 65.0,     # 悉尼平均湿度
            'outdoor_co2': 420.0,         # 全球平均CO2浓度
            'weather_condition': 'clear',
            'wind_speed': 10.0,
            'atmospheric_pressure': 1013.25,
            'uv_index': 5.0
        }
    
    def _get_simulated_weather_data(self, timestamp: datetime) -> Dict[str, Any]:
        """
        基于时间生成模拟天气数据
        """
        import math
        
        # 基于时间的简单模拟
        hour = timestamp.hour
        day_of_year = timestamp.timetuple().tm_yday
        
        # 温度：基于时间和季节的模拟
        base_temp = 20 + 8 * math.sin((day_of_year - 80) * 2 * math.pi / 365)  # 季节变化
        daily_temp = base_temp + 5 * math.sin((hour - 6) * math.pi / 12)  # 日间变化
        
        # 湿度：与温度相关的模拟
        humidity = 70 - (daily_temp - 20) * 2
        humidity = max(30, min(90, humidity))
        
        # CO2浓度：城市环境下稍高
        co2 = 420 + 30 * math.sin(hour * math.pi / 12)  # 日间变化
        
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
        从Open-Meteo API获取历史天气数据（带缓存）
        """
        try:
            # 格式化日期作为缓存键
            date_str = timestamp.strftime('%Y-%m-%d')
            
            # 检查缓存
            if date_str in self._weather_cache:
                daily_data = self._weather_cache[date_str]
                return self._extract_hourly_data(daily_data, timestamp)
            
            # 构建API请求URL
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
                logger.warning("Open-Meteo API返回数据格式异常，使用默认值")
                return self._get_default_weather_data()
            
            # 缓存整天的数据
            self._weather_cache[date_str] = data['hourly']
            
            # 提取当前小时的数据
            return self._extract_hourly_data(data['hourly'], timestamp)
            
        except Exception as e:
            logger.error(f"调用Open-Meteo API失败: {str(e)}")
            return self._get_default_weather_data()
    
    def _extract_hourly_data(self, hourly_data: Dict[str, Any], timestamp: datetime) -> Dict[str, Any]:
        """
        从缓存的每日数据中提取指定小时的天气数据
        """
        try:
            times = hourly_data['time']
            target_time = timestamp.strftime('%Y-%m-%dT%H:00')
            
            # 找到匹配的时间索引
            try:
                time_index = times.index(target_time)
            except ValueError:
                # 如果找不到精确时间，使用最接近的时间
                target_hour = timestamp.hour
                if target_hour < len(times):
                    time_index = target_hour
                else:
                    time_index = 0
            
            # 提取天气数据
            weather_data = {
                'outdoor_temperature': hourly_data['temperature_2m'][time_index] if hourly_data['temperature_2m'][time_index] is not None else 22.0,
                'outdoor_humidity': hourly_data['relative_humidity_2m'][time_index] if hourly_data['relative_humidity_2m'][time_index] is not None else 65.0,
                'outdoor_co2': 420.0,  # CO2浓度固定值
                'weather_condition': self._determine_weather_condition(
                    hourly_data['precipitation'][time_index] if hourly_data['precipitation'][time_index] is not None else 0,
                    hourly_data['cloud_cover'][time_index] if hourly_data['cloud_cover'][time_index] is not None else 0
                ),
                'wind_speed': hourly_data['wind_speed_10m'][time_index] if hourly_data['wind_speed_10m'][time_index] is not None else 10.0,
                'atmospheric_pressure': hourly_data['surface_pressure'][time_index] if hourly_data['surface_pressure'][time_index] is not None else 1013.25,
                'uv_index': self._calculate_uv_index(timestamp)
            }
            
            if len(self._weather_cache) <= 5 or timestamp.hour == 0:  # 只在前几次或每天开始时记录
                logger.debug(f"获取天气数据: {timestamp.strftime('%Y-%m-%d %H:%M')}")
            
            return weather_data
            
        except Exception as e:
            logger.error(f"提取小时天气数据失败: {str(e)}")
            return self._get_default_weather_data()
    
    def _determine_weather_condition(self, precipitation: float, cloud_cover: float) -> str:
        """
        根据降水和云覆盖确定天气状况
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
        简单的UV指数计算（基于时间和季节）
        """
        hour = timestamp.hour
        month = timestamp.month
        
        # 只在白天有UV
        if hour < 6 or hour > 18:
            return 0.0
        
        # 夏季UV更强
        seasonal_factor = 1.0
        if month in [12, 1, 2]:  # 夏季
            seasonal_factor = 1.3
        elif month in [6, 7, 8]:  # 冬季
            seasonal_factor = 0.7
        
        # 正午UV最强
        daily_factor = max(0, 8 * math.sin((hour - 6) * math.pi / 12))
        
        return round(daily_factor * seasonal_factor, 1)