#!/usr/bin/env python3
"""
通过HTTP请求测试 realtime_forecast API
"""

import requests
import json
from datetime import datetime

def test_api_endpoints():
    """测试API端点"""
    base_url = "http://localhost:8000/api/v1"  # API路径包含前缀
    
    print("=" * 60)
    print("通过HTTP请求测试 realtime_forecast API")
    print("=" * 60)
    
    # 测试小时预测端点
    try:
        print("测试: GET /realtime-forecast/hourly")
        response = requests.get(f"{base_url}/realtime-forecast/hourly?hours_ahead=1", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 小时预测 API 成功")
            print(f"  总楼层数: {data.get('total_floors', 0)}")
            print(f"  预测时间: {data.get('forecast_time', '')}")
            
            total_rooms = sum(floor.get('room_count', 0) for floor in data.get('floors', []))
            print(f"  总房间数: {total_rooms}")
        else:
            print(f"❌ 小时预测 API 失败: HTTP {response.status_code}")
            print(f"  响应: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("⚠️  无法连接到API服务器 (localhost:8000)")
        print("  请确保Backend API服务器正在运行")
    except Exception as e:
        print(f"❌ 小时预测API测试异常: {str(e)}")
    
    # 测试异常汇总端点
    try:
        print("\n测试: GET /realtime-forecast/anomalies/summary")
        response = requests.get(f"{base_url}/realtime-forecast/anomalies/summary?hours_ahead=1", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 异常汇总 API 成功")
            
            summary = data.get('summary', {})
            print(f"  总异常数: {summary.get('total_anomalies', 0)}")
            print(f"  异常率: {summary.get('anomaly_rate', 0)}")
        else:
            print(f"❌ 异常汇总 API 失败: HTTP {response.status_code}")
            print(f"  响应: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("⚠️  无法连接到API服务器 (localhost:8000)")
    except Exception as e:
        print(f"❌ 异常汇总API测试异常: {str(e)}")

def show_usage_examples():
    """显示API使用示例"""
    print("\n" + "=" * 60)
    print("API 使用示例")
    print("=" * 60)
    
    examples = [
        {
            "description": "获取未来1小时的预测数据",
            "curl": "curl -X GET 'http://localhost:8000/api/v1/realtime-forecast/hourly?hours_ahead=1'"
        },
        {
            "description": "获取未来6小时的预测数据",
            "curl": "curl -X GET 'http://localhost:8000/api/v1/realtime-forecast/hourly?hours_ahead=6'"
        },
        {
            "description": "获取异常情况汇总",
            "curl": "curl -X GET 'http://localhost:8000/api/v1/realtime-forecast/anomalies/summary?hours_ahead=1'"
        }
    ]
    
    for i, example in enumerate(examples, 1):
        print(f"{i}. {example['description']}")
        print(f"   {example['curl']}")
        print()

if __name__ == "__main__":
    test_api_endpoints()
    show_usage_examples()
    
    print("=" * 60)
    print("测试完成")
    print("=" * 60)
    print("注意：如果看到连接错误，请先启动Backend API服务器：")
    print("  cd /Users/dingshengyi/9900/Backend")
    print("  uvicorn backend.app.main:app --reload --port 8000")
    print("然后访问: http://localhost:8000/api/v1/realtime-forecast/hourly?hours_ahead=1")