from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
import psycopg2
import pandas as pd
from decimal import Decimal
import statistics

router = APIRouter(prefix="/realtime-forecast", tags=["realtime-forecast"])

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

# 数据库连接配置
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "app",
    "user": "postgres",
    "password": "changethis"
}

# 异常检测阈值配置
THRESHOLDS = {
    "co2": {"low": 300, "high": 2000, "peer_deviation_factor": 2.0},
    "temperature": {"low": 15, "high": 35, "peer_deviation_factor": 1.5},
    "humidity": {"low": 20, "high": 80, "peer_deviation_factor": 1.5},
    "occupancy": {"low": 0, "high": 10, "peer_deviation_factor": 2.0}
}

def get_db_connection():
    """获取数据库连接"""
    try:
        return psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database connection failed: {str(e)}")

def detect_anomalies(room_data: Dict[str, List[float]], room_id: str, parameters: List[str]) -> List[AnomalyInfo]:
    """检测异常数据"""
    anomalies = []
    
    for param in parameters:
        if param not in room_data or not room_data[param]:
            continue
            
        # 获取当前房间的参数值
        room_values = [v for v in room_data[param] if v is not None]
        if not room_values:
            continue
            
        avg_value = statistics.mean(room_values)
        
        # 阈值检测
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
    """检测同时间段其他房间对比的异常"""
    peer_anomalies = {}
    
    for param in parameters:
        # 收集所有房间在该参数上的平均值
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
            
        # 计算统计指标
        overall_mean = statistics.mean(param_values)
        if len(param_values) > 1:
            overall_std = statistics.stdev(param_values)
        else:
            overall_std = 0
        
        # 检测偏离程度
        deviation_factor = THRESHOLDS.get(param, {}).get("peer_deviation_factor", 2.0)
        
        for room_id, avg_value in room_averages.items():
            if room_id not in peer_anomalies:
                peer_anomalies[room_id] = []
                
            # 检测显著偏离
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

@router.get("/hourly", response_model=HourlyForecastResponse)
async def get_hourly_forecast(
    hours_ahead: int = Query(default=1, ge=1, le=24, description="获取未来几小时的预测数据")
) -> HourlyForecastResponse:
    """
    获取实时时间后指定小时数的预测数据，按楼层整理
    """
    try:
        # 计算目标时间范围
        now = datetime.now().replace(minute=0, second=0, microsecond=0)
        start_time = now + timedelta(hours=1)
        end_time = start_time + timedelta(hours=hours_ahead)
        
        # 连接数据库
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 查询预测数据
        query = """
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
        WHERE timeslot >= %s AND timeslot < %s
        ORDER BY level, space_identifier, timeslot
        """
        
        cursor.execute(query, (start_time, end_time))
        results = cursor.fetchall()
        
        if not results:
            raise HTTPException(status_code=404, detail="No forecast data found for the specified time range")
        
        # 整理数据结构
        floors_data = {}
        all_room_data = {}  # 用于异常检测
        
        for row in results:
            timeslot, space_id, level, building, co2, temp, humidity, occupancy = row
            
            # 处理楼层
            floor_key = level or "Unknown"
            if floor_key not in floors_data:
                floors_data[floor_key] = {}
            
            # 处理房间
            if space_id not in floors_data[floor_key]:
                floors_data[floor_key][space_id] = []
                all_room_data[space_id] = {"co2": [], "temperature": [], "humidity": [], "occupancy": []}
            
            # 添加预测数据
            forecast = ForecastData(
                room_id=space_id,
                co2=float(co2) if co2 is not None else None,
                temperature=float(temp) if temp is not None else None,
                humidity=float(humidity) if humidity is not None else None,
                occupancy=float(occupancy) if occupancy is not None else None,
                timestamp=timeslot.isoformat()
            )
            
            floors_data[floor_key][space_id].append(forecast)
            
            # 收集用于异常检测的数据
            if co2 is not None:
                all_room_data[space_id]["co2"].append(float(co2))
            if temp is not None:
                all_room_data[space_id]["temperature"].append(float(temp))
            if humidity is not None:
                all_room_data[space_id]["humidity"].append(float(humidity))
            if occupancy is not None:
                all_room_data[space_id]["occupancy"].append(float(occupancy))
        
        cursor.close()
        conn.close()
        
        # 执行异常检测
        parameters = ["co2", "temperature", "humidity", "occupancy"]
        peer_anomalies = detect_peer_anomalies(all_room_data, parameters)
        
        # 构建响应数据
        response_floors = []
        for floor_id, rooms in floors_data.items():
            floor_rooms = []
            for room_id, forecasts in rooms.items():
                # 检测当前房间的异常
                room_anomalies = detect_anomalies(all_room_data, room_id, parameters)
                
                # 添加同时间段对比异常
                if room_id in peer_anomalies:
                    room_anomalies.extend(peer_anomalies[room_id])
                
                floor_rooms.append(RoomForecast(
                    room_id=room_id,
                    forecasts=forecasts,
                    anomalies=room_anomalies
                ))
            
            response_floors.append(FloorData(
                floor_id=floor_id,
                room_count=len(floor_rooms),
                rooms=floor_rooms
            ))
        
        return HourlyForecastResponse(
            total_floors=len(response_floors),
            forecast_time=start_time.isoformat(),
            floors=response_floors
        )
        
    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.get("/anomalies/summary")
async def get_anomaly_summary(
    hours_ahead: int = Query(default=1, ge=1, le=24, description="分析未来几小时的异常情况")
) -> Dict[str, Any]:
    """
    获取异常情况汇总
    """
    try:
        # 获取预测数据
        forecast_data = await get_hourly_forecast(hours_ahead)
        
        # 统计异常情况
        total_rooms = sum(floor.room_count for floor in forecast_data.floors)
        total_anomalies = 0
        anomaly_by_type = {}
        anomaly_by_severity = {"mild": 0, "moderate": 0, "severe": 0}
        anomaly_by_parameter = {}
        
        for floor in forecast_data.floors:
            for room in floor.rooms:
                total_anomalies += len(room.anomalies)
                
                for anomaly in room.anomalies:
                    # 按类型统计
                    if anomaly.threshold_type not in anomaly_by_type:
                        anomaly_by_type[anomaly.threshold_type] = 0
                    anomaly_by_type[anomaly.threshold_type] += 1
                    
                    # 按严重程度统计
                    anomaly_by_severity[anomaly.severity] += 1
                    
                    # 按参数统计
                    if anomaly.parameter not in anomaly_by_parameter:
                        anomaly_by_parameter[anomaly.parameter] = 0
                    anomaly_by_parameter[anomaly.parameter] += 1
        
        return {
            "summary": {
                "total_rooms": total_rooms,
                "total_floors": forecast_data.total_floors,
                "total_anomalies": total_anomalies,
                "anomaly_rate": round(total_anomalies / total_rooms if total_rooms > 0 else 0, 2)
            },
            "breakdown": {
                "by_type": anomaly_by_type,
                "by_severity": anomaly_by_severity,
                "by_parameter": anomaly_by_parameter
            },
            "forecast_time": forecast_data.forecast_time
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate anomaly summary: {str(e)}")