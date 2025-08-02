"""
测试客户端
"""

import requests
import json

def test_server():
    base_url = "http://localhost:8001"
    
    print("🔧 Testing simple server...")
    
    # 测试健康检查
    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        print(f"  Health check: {response.status_code} - {response.json()}")
    except Exception as e:
        print(f"  ❌ Health check failed: {e}")
        return False
    
    # 测试数据分析
    test_data = {
        "temperature": [22.0, 23.5, 24.1, 25.0],
        "co2": [450, 600, 750, 900], 
        "humidity": [45, 50, 55, 60],
        "occupancy": [10, 15, 20, 25]
    }
    
    try:
        response = requests.post(
            f"{base_url}/analyze",
            headers={"Content-Type": "application/json"},
            data=json.dumps(test_data),
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            insights = result.get("insights", [])
            print(f"  ✅ Analysis: {len(insights)} insights generated")
            
            for insight in insights:
                print(f"    - {insight['title']}: {insight['confidence']:.2f}")
            
            return True
        else:
            print(f"  ❌ Analysis failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"  ❌ Analysis request failed: {e}")
        return False

if __name__ == "__main__":
    success = test_server()
    if success:
        print("🎉 All tests passed!")
    else:
        print("❌ Tests failed!")