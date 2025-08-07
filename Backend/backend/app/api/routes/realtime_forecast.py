from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from sqlmodel import Session, text
import pandas as pd
from decimal import Decimal
import statistics
import pytz
from app.api.deps import get_db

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

# 异常检测阈值配置
THRESHOLDS = {
    "co2": {"low": 300, "high": 2000, "peer_deviation_factor": 2.0},
    "temperature": {"low": 15, "high": 35, "peer_deviation_factor": 1.5},
    "humidity": {"low": 20, "high": 80, "peer_deviation_factor": 1.5},
    "occupancy": {"low": 0, "high": 10, "peer_deviation_factor": 2.0}
}

# 删除这个函数，使用依赖注入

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

@router.get("/hourly")
async def get_hourly_forecast_simple(
    hours_ahead: int = Query(default=1, ge=1, le=24, description="获取未来几小时的预测数据"),
    db: Session = Depends(get_db)
):
    """
    获取实时时间后指定小时数的预测数据，按楼层整理 - 简化版
    """
    try:
        # 获取预测数据时间范围
        time_result = db.execute(text("SELECT MIN(timeslot), MAX(timeslot) FROM iaq_predictions_v2"))
        time_range = time_result.fetchone()
        
        if not time_range or not time_range[0]:
            return {"error": "No prediction data available"}
        
        min_time, max_time = time_range
        start_time = min_time
        end_time = min(min_time + timedelta(hours=hours_ahead), max_time)
        
        # 查询预测数据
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
        
        result = db.execute(query, {"start_time": start_time, "end_time": end_time})
        results = result.fetchall()
        
        if not results:
            return {
                "error": f"No forecast data found for time range {start_time} to {end_time}",
                "available_range": f"{min_time} to {max_time}"
            }
        
        # 直接处理宽表格式数据
        floors_data = {}
        
        for row in results:
            timeslot, space_id, level, building, co2, temp, humidity, occupancy = row
            
            floor_key = level or "Unknown"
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
        
        # 构建响应并检测异常
        response_floors = []
        
        # 准备异常检测数据
        all_room_data = {}
        parameters = ["co2", "temperature", "humidity", "occupancy"]
        
        # 收集所有房间的数据用于同行比较
        for floor_id, rooms in floors_data.items():
            for room_id, forecasts in rooms.items():
                room_data = {"co2": [], "temperature": [], "humidity": [], "occupancy": []}
                for forecast in forecasts:
                    if forecast["co2"] is not None:
                        room_data["co2"].append(forecast["co2"])
                    if forecast["temperature"] is not None:
                        room_data["temperature"].append(forecast["temperature"])
                    if forecast["humidity"] is not None:
                        room_data["humidity"].append(forecast["humidity"])
                    if forecast["occupancy"] is not None:
                        room_data["occupancy"].append(forecast["occupancy"])
                all_room_data[room_id] = room_data
        
        # 检测同行异常
        peer_anomalies = detect_peer_anomalies(all_room_data, parameters)
        
        for floor_id, rooms in floors_data.items():
            floor_rooms = []
            for room_id, forecasts in rooms.items():
                # 检测单个房间的阈值异常
                room_data = all_room_data[room_id]
                threshold_anomalies = detect_anomalies(room_data, room_id, parameters)
                
                # 合并异常结果
                all_anomalies = threshold_anomalies + peer_anomalies.get(room_id, [])
                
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
        print(f"❌ API异常: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.get("/anomalies/summary")
async def get_anomaly_summary(
    hours_ahead: int = Query(default=1, ge=1, le=24, description="分析未来几小时的异常情况"),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    获取异常情况汇总
    """
    try:
        # 获取预测数据
        forecast_data = await get_hourly_forecast_simple(hours_ahead, db)
        
        # 检查返回的数据格式
        if isinstance(forecast_data, dict) and "error" in forecast_data:
            raise HTTPException(status_code=404, detail=forecast_data["error"])
        
        # 统计异常情况
        total_floors = forecast_data.get("total_floors", 0)
        floors = forecast_data.get("floors", [])
        total_rooms = sum(floor.get("room_count", 0) for floor in floors)
        
        # 收集所有异常
        all_anomalies = []
        rooms_with_anomalies = 0
        
        for floor in floors:
            for room in floor.get("rooms", []):
                room_anomalies = room.get("anomalies", [])
                if room_anomalies:
                    rooms_with_anomalies += 1
                    all_anomalies.extend(room_anomalies)
        
        # 统计异常类型
        by_type = {}
        by_severity = {"mild": 0, "moderate": 0, "severe": 0}
        by_parameter = {}
        
        for anomaly in all_anomalies:
            # 按类型统计
            threshold_type = anomaly.get("threshold_type", "unknown")
            by_type[threshold_type] = by_type.get(threshold_type, 0) + 1
            
            # 按严重程度统计
            severity = anomaly.get("severity", "mild")
            by_severity[severity] = by_severity.get(severity, 0) + 1
            
            # 按参数统计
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
        raise HTTPException(status_code=500, detail=f"Failed to generate anomaly summary: {str(e)}")