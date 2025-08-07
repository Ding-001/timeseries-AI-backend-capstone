#!/usr/bin/env python3
"""
简单的API功能测试脚本
不依赖复杂的测试框架，直接测试关键功能
"""

import sys
import os
import traceback
from datetime import datetime, timedelta

# 添加项目路径
sys.path.insert(0, '/Users/dingshengyi/9900/Backend/backend')

# 测试数据库连接
def test_database_connection():
    """测试数据库连接"""
    print("正在测试数据库连接...")
    try:
        import psycopg2
        
        DB_CONFIG = {
            "host": "localhost",
            "port": 5432,
            "database": "app",
            "user": "postgres",
            "password": "changethis"
        }
        
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # 检查iaq_predictions_v2表是否存在
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'iaq_predictions_v2'
            );
        """)
        
        table_exists = cursor.fetchone()[0]
        print(f"✅ 数据库连接成功")
        print(f"✅ iaq_predictions_v2表存在: {table_exists}")
        
        if table_exists:
            # 检查表中是否有数据
            cursor.execute("SELECT COUNT(*) FROM iaq_predictions_v2;")
            count = cursor.fetchone()[0]
            print(f"✅ 表中共有 {count} 条记录")
            
            if count > 0:
                # 查看最新的几条记录
                cursor.execute("""
                    SELECT timeslot, space_identifier, level, co2, temperature 
                    FROM iaq_predictions_v2 
                    ORDER BY timeslot DESC 
                    LIMIT 3;
                """)
                
                records = cursor.fetchall()
                print("✅ 最新的3条记录:")
                for record in records:
                    print(f"   时间: {record[0]}, 房间: {record[1]}, 楼层: {record[2]}, CO2: {record[3]}, 温度: {record[4]}")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ 数据库连接失败: {str(e)}")
        traceback.print_exc()
        return False

# 测试异常检测逻辑
def test_anomaly_detection():
    """测试异常检测算法"""
    print("\n正在测试异常检测逻辑...")
    try:
        from app.api.routes.realtime_forecast import detect_anomalies, detect_peer_anomalies, THRESHOLDS
        
        # 测试数据
        room_data = {
            "co2": [2500.0, 2600.0, 2400.0],  # 超过高阈值2000
            "temperature": [10.0, 12.0, 11.0],  # 低于低阈值15
            "humidity": [45.0, 50.0, 48.0],  # 正常范围
            "occupancy": [2.0, 3.0, 2.5]  # 正常范围
        }
        
        parameters = ["co2", "temperature", "humidity", "occupancy"]
        anomalies = detect_anomalies(room_data, "TEST_ROOM", parameters)
        
        print(f"✅ 检测到 {len(anomalies)} 个异常:")
        for anomaly in anomalies:
            print(f"   参数: {anomaly.parameter}, 值: {anomaly.value}, 类型: {anomaly.threshold_type}, 严重程度: {anomaly.severity}")
        
        # 测试同时间段异常检测
        all_room_data = {
            "ROOM_A": {"co2": [800.0], "temperature": [22.0]},
            "ROOM_B": {"co2": [850.0], "temperature": [23.0]},
            "ROOM_C": {"co2": [2000.0], "temperature": [22.5]},  # CO2异常高
        }
        
        peer_anomalies = detect_peer_anomalies(all_room_data, ["co2", "temperature"])
        total_peer_anomalies = sum(len(anomalies) for anomalies in peer_anomalies.values())
        print(f"✅ 同时间段对比检测到 {total_peer_anomalies} 个异常")
        
        return True
        
    except Exception as e:
        print(f"❌ 异常检测测试失败: {str(e)}")
        traceback.print_exc()
        return False

# 测试API数据结构
def test_api_data_structure():
    """测试API数据结构"""
    print("\n正在测试API数据结构...")
    try:
        from app.api.routes.realtime_forecast import (
            ForecastData, AnomalyInfo, RoomForecast, FloorData, HourlyForecastResponse
        )
        
        # 创建测试数据
        now = datetime.now()
        
        forecast_data = ForecastData(
            room_id="TEST_ROOM",
            co2=800.5,
            temperature=22.3,
            humidity=45.2,
            occupancy=2.1,
            timestamp=now.isoformat()
        )
        
        anomaly_info = AnomalyInfo(
            parameter="co2",
            value=2500.0,
            threshold_type="high",
            threshold_value=2000.0,
            severity="severe"
        )
        
        room_forecast = RoomForecast(
            room_id="TEST_ROOM",
            forecasts=[forecast_data],
            anomalies=[anomaly_info]
        )
        
        floor_data = FloorData(
            floor_id="L1",
            room_count=1,
            rooms=[room_forecast]
        )
        
        response = HourlyForecastResponse(
            total_floors=1,
            forecast_time=now.isoformat(),
            floors=[floor_data]
        )
        
        print("✅ API数据结构验证成功")
        print(f"   总楼层数: {response.total_floors}")
        print(f"   预测时间: {response.forecast_time}")
        print(f"   楼层数据: {len(response.floors)} 个楼层")
        
        return True
        
    except Exception as e:
        print(f"❌ API数据结构测试失败: {str(e)}")
        traceback.print_exc()
        return False

def main():
    """主测试函数"""
    print("=== 实时预测API功能测试 ===\n")
    
    tests = [
        ("数据库连接", test_database_connection),
        ("异常检测算法", test_anomaly_detection),
        ("API数据结构", test_api_data_structure),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n--- {test_name} 测试 ---")
        result = test_func()
        results.append((test_name, result))
    
    print("\n=== 测试结果汇总 ===")
    passed = 0
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n总计: {passed}/{len(results)} 个测试通过")
    
    if passed == len(results):
        print("🎉 所有测试通过！API已准备就绪。")
    else:
        print("⚠️  部分测试失败，请检查配置和依赖。")

if __name__ == "__main__":
    main()