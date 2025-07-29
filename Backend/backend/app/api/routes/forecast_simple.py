"""
全新的简化预测API - 避免模块缓存问题
使用直接数据库连接，无依赖注入
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Query
from sqlalchemy import create_engine, text
from app.core.config import settings

router = APIRouter(prefix="/forecast", tags=["forecast"])

@router.get("/test")
async def test_connection():
    """测试API连接"""
    return {"status": "ok", "message": "New forecast API is working", "timestamp": datetime.now().isoformat()}

@router.get("/hourly")
async def get_hourly_forecast(
    hours_ahead: int = Query(default=1, ge=1, le=24, description="获取未来几小时的预测数据")
):
    """
    获取预测数据 - 简化版，使用直接数据库连接
    """
    try:
        # 直接创建数据库连接
        engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))
        
        with engine.connect() as conn:
            # 1. 获取预测数据时间范围
            time_result = conn.execute(text("SELECT MIN(timeslot), MAX(timeslot) FROM iaq_predictions_v2"))
            time_range = time_result.fetchone()
            
            if not time_range or not time_range[0]:
                return {
                    "status": "error",
                    "message": "No prediction data available"
                }
            
            min_time, max_time = time_range
            start_time = min_time
            end_time = min(min_time + timedelta(hours=hours_ahead), max_time)
            
            print(f"🔍 查询时间范围: {start_time} 到 {end_time}")
            
            # 2. 查询预测数据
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
            
            result = conn.execute(query, {"start_time": start_time, "end_time": end_time})
            results = result.fetchall()
            
            print(f"🔍 查询结果: {len(results)} 条记录")
            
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
            
            # 3. 处理数据 - 按楼层和房间组织
            floors_data = {}
            
            for row in results:
                timeslot, space_id, level, building, co2, temp, humidity, occupancy = row
                
                # 处理楼层
                floor_key = level or "Unknown"
                if floor_key not in floors_data:
                    floors_data[floor_key] = {}
                
                # 处理房间
                if space_id not in floors_data[floor_key]:
                    floors_data[floor_key][space_id] = []
                
                # 添加预测数据点
                floors_data[floor_key][space_id].append({
                    "room_id": space_id,
                    "co2": float(co2) if co2 is not None else None,
                    "temperature": float(temp) if temp is not None else None,  
                    "humidity": float(humidity) if humidity is not None else None,
                    "occupancy": float(occupancy) if occupancy is not None else None,
                    "timestamp": timeslot.isoformat()
                })
            
            # 4. 构建最终响应
            response_floors = []
            for floor_id, rooms in floors_data.items():
                floor_rooms = []
                for room_id, forecasts in rooms.items():
                    floor_rooms.append({
                        "room_id": room_id,
                        "forecast_count": len(forecasts),
                        "forecasts": forecasts,
                        "anomalies": []  # 简化版暂不包含异常检测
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
        print(f"❌ API异常: {str(e)}")
        print(error_detail)
        
        return {
            "status": "error",
            "message": str(e),
            "traceback": error_detail.split('\n')[-3:-1]  # 只返回关键错误信息
        }

@router.get("/data-info")
async def get_data_info():
    """获取预测数据基本信息"""
    try:
        engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))
        
        with engine.connect() as conn:
            # 基本统计
            result = conn.execute(text("SELECT COUNT(*) FROM iaq_predictions_v2"))
            total_count = result.fetchone()[0]
            
            # 时间范围
            result = conn.execute(text("SELECT MIN(timeslot), MAX(timeslot) FROM iaq_predictions_v2"))
            time_range = result.fetchone()
            
            # 房间统计
            result = conn.execute(text("SELECT COUNT(DISTINCT space_identifier) FROM iaq_predictions_v2"))
            room_count = result.fetchone()[0]
            
            # 楼层统计
            result = conn.execute(text("SELECT level, COUNT(DISTINCT space_identifier) as room_count FROM iaq_predictions_v2 GROUP BY level ORDER BY level"))
            floor_stats = [{"floor": row[0], "rooms": row[1]} for row in result.fetchall()]
            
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