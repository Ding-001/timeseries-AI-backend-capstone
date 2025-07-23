#!/usr/bin/env python3
"""
直接测试API功能，不依赖Docker容器
"""

import sys
sys.path.insert(0, '/Users/dingshengyi/9900/Backend/backend')

from app.api.routes.realtime_forecast import get_hourly_forecast, get_anomaly_summary
import asyncio
import json
from datetime import datetime

async def test_api():
    print("🧪 测试实时预测API功能")
    print("=" * 50)
    
    try:
        # 测试小时预测接口
        print("1. 测试小时预测接口...")
        result = await get_hourly_forecast(hours_ahead=1)
        print("✅ API接口调用成功")
        print(f"   响应结构: {type(result)}")
        
        # 输出结果
        if hasattr(result, 'total_floors'):
            print(f"   总楼层数: {result.total_floors}")
            print(f"   预测时间: {result.forecast_time}")
            print(f"   楼层数据: {len(result.floors)} 个楼层")
        
    except Exception as e:
        print(f"❌ API测试失败: {str(e)}")
        
        # 如果是404错误，说明没有数据，这是正常的
        if "No forecast data found" in str(e):
            print("✅ 这是预期结果 - 预测表目前为空")
        else:
            print(f"🔍 错误详情: {type(e).__name__}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 50)
    print("🏁 API测试完成")

if __name__ == "__main__":
    asyncio.run(test_api())