#!/usr/bin/env python3
"""
直接测试 realtime_forecast API 功能
"""

import asyncio
import sys
import os

# 添加路径以便导入
sys.path.append('/Users/dingshengyi/9900/Backend')

from backend.app.api.routes.realtime_forecast import get_hourly_forecast, get_anomaly_summary

async def test_hourly_forecast():
    """测试小时预测功能"""
    print("=" * 60)
    print("测试小时预测 API")
    print("=" * 60)
    
    try:
        # 测试获取未来1小时的预测数据
        result = await get_hourly_forecast(hours_ahead=1)
        
        print(f"✅ API 调用成功")
        print(f"总楼层数: {result.total_floors}")
        print(f"预测时间: {result.forecast_time}")
        
        total_rooms = sum(floor.room_count for floor in result.floors)
        total_forecasts = sum(len(room.forecasts) for floor in result.floors for room in floor.rooms)
        total_anomalies = sum(len(room.anomalies) for floor in result.floors for room in floor.rooms)
        
        print(f"总房间数: {total_rooms}")
        print(f"总预测记录数: {total_forecasts}")
        print(f"总异常数: {total_anomalies}")
        
        # 显示前几个房间的详细信息
        if result.floors:
            first_floor = result.floors[0]
            print(f"\n楼层 '{first_floor.floor_id}' 详情:")
            print(f"  房间数: {first_floor.room_count}")
            
            if first_floor.rooms:
                first_room = first_floor.rooms[0]
                print(f"  房间 '{first_room.room_id}' 详情:")
                print(f"    预测记录数: {len(first_room.forecasts)}")
                print(f"    异常数: {len(first_room.anomalies)}")
                
                if first_room.forecasts:
                    first_forecast = first_room.forecasts[0]
                    print(f"    第一条预测:")
                    print(f"      时间: {first_forecast.timestamp}")
                    print(f"      CO2: {first_forecast.co2}")
                    print(f"      温度: {first_forecast.temperature}")
                    print(f"      湿度: {first_forecast.humidity}")
                    print(f"      占用: {first_forecast.occupancy}")
                
                if first_room.anomalies:
                    print(f"    异常情况:")
                    for anomaly in first_room.anomalies:
                        print(f"      {anomaly.parameter}: {anomaly.threshold_type} - {anomaly.severity}")
        
        return True
        
    except Exception as e:
        print(f"❌ API 调用失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

async def test_anomaly_summary():
    """测试异常汇总功能"""
    print("\n" + "=" * 60)
    print("测试异常汇总 API")
    print("=" * 60)
    
    try:
        # 测试异常汇总
        result = await get_anomaly_summary(hours_ahead=1)
        
        print(f"✅ 异常汇总 API 调用成功")
        
        summary = result["summary"]
        breakdown = result["breakdown"]
        
        print(f"总房间数: {summary['total_rooms']}")
        print(f"总楼层数: {summary['total_floors']}")
        print(f"总异常数: {summary['total_anomalies']}")
        print(f"异常率: {summary['anomaly_rate']}")
        
        print(f"\n按类型分布:")
        for anomaly_type, count in breakdown["by_type"].items():
            print(f"  {anomaly_type}: {count}")
        
        print(f"\n按严重程度分布:")
        for severity, count in breakdown["by_severity"].items():
            print(f"  {severity}: {count}")
        
        print(f"\n按参数分布:")
        for parameter, count in breakdown["by_parameter"].items():
            print(f"  {parameter}: {count}")
        
        return True
        
    except Exception as e:
        print(f"❌ 异常汇总 API 调用失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """主测试函数"""
    print("开始测试 realtime_forecast API 功能")
    
    # 测试小时预测
    forecast_success = await test_hourly_forecast()
    
    # 测试异常汇总
    anomaly_success = await test_anomaly_summary()
    
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    print(f"小时预测 API: {'✅ 成功' if forecast_success else '❌ 失败'}")
    print(f"异常汇总 API: {'✅ 成功' if anomaly_success else '❌ 失败'}")
    
    if forecast_success and anomaly_success:
        print("\n🎉 所有测试通过！realtime_forecast.py 功能正常工作")
    else:
        print("\n⚠️  部分测试失败，请检查错误信息")

if __name__ == "__main__":
    asyncio.run(main())