#!/usr/bin/env python3
"""
简化的API测试 - 完全复制SQL模拟的成功逻辑
"""
import sys
sys.path.append('/Users/dingshengyi/9900/Backend/backend')

from fastapi import FastAPI, HTTPException
from app.api.deps import get_db
from sqlmodel import text
from datetime import timedelta
import uvicorn

app = FastAPI()

@app.get("/api/v1/realtime-forecast/simple")
async def simple_forecast():
    """简化的预测API - 复制成功的SQL逻辑"""
    try:
        # 使用成功验证的数据库连接方式
        session_gen = get_db()
        session = next(session_gen)
        
        print("🔍 步骤1: 获取预测数据时间范围")
        time_range_query = text('SELECT MIN(timeslot), MAX(timeslot) FROM iaq_predictions_v2')
        time_result = session.execute(time_range_query)
        time_range = time_result.fetchone()
        
        if not time_range or not time_range[0]:
            return {"error": "No prediction data available"}
        
        min_time, max_time = time_range
        print(f"   数据范围: {min_time} 到 {max_time}")
        
        # 计算查询时间范围
        hours_ahead = 1
        start_time = min_time
        end_time = min(min_time + timedelta(hours=hours_ahead), max_time)
        print(f"   查询范围: {start_time} 到 {end_time}")
        
        # 执行主查询
        query = text('''
        SELECT 
            timeslot,
            space_identifier,
            level,
            co2,
            temperature,
            humidity,
            occupancy
        FROM iaq_predictions_v2 
        WHERE timeslot >= :start_time AND timeslot < :end_time
        ORDER BY level, space_identifier, timeslot
        ''')
        
        result = session.execute(query, {'start_time': start_time, 'end_time': end_time})
        results = result.fetchall()
        
        print(f"   查询结果: {len(results)} 条记录")
        
        # 简化的数据处理
        forecasts = []
        for row in results:
            timeslot, space_id, level, co2, temp, humidity, occupancy = row
            forecasts.append({
                'timestamp': timeslot.isoformat(),
                'room_id': space_id,
                'level': level,
                'co2': float(co2) if co2 else None,
                'temperature': float(temp) if temp else None,
                'humidity': float(humidity) if humidity else None,
                'occupancy': float(occupancy) if occupancy else None
            })
        
        session.close()
        
        return {
            "status": "success",
            "total_records": len(forecasts),
            "forecast_time": start_time.isoformat(),
            "data_range": f"{min_time} to {max_time}",
            "forecasts": forecasts[:5]  # 只返回前5条作为示例
        }
        
    except Exception as e:
        print(f"❌ API异常: {str(e)}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)