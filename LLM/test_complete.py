"""
完整功能测试
"""

import requests
import json
import time

def test_complete_workflow():
    base_url = "http://localhost:8001"
    
    print("🔧 Testing complete workflow...")
    
    # 1. 健康检查
    print("\n1. Health check...")
    response = requests.get(f"{base_url}/health")
    print(f"   Status: {response.status_code}")
    
    # 2. 上传CSV文件
    print("\n2. Uploading CSV file...")
    csv_data = """timestamp,temperature,humidity,co2,occupancy
2024-01-01 09:00,18.5,25,1200,60
2024-01-01 10:00,32.0,75,400,2
2024-01-01 11:00,23.5,50,800,25"""
    
    upload_data = {
        "csv_content": csv_data,
        "filename": "extreme_test.csv"
    }
    
    response = requests.post(f"{base_url}/upload", 
                           headers={"Content-Type": "application/json"},
                           data=json.dumps(upload_data))
    
    if response.status_code == 200:
        file_info = response.json()
        file_id = file_info['file_id']
        print(f"   ✅ File uploaded: {file_id}")
    else:
        print(f"   ❌ Upload failed: {response.status_code}")
        return
    
    # 3. 列出文件
    print("\n3. Listing files...")
    response = requests.get(f"{base_url}/files")
    if response.status_code == 200:
        files = response.json()['files']
        print(f"   ✅ Found {len(files)} files")
    
    # 4. 基于文件ID分析
    print("\n4. Analyzing uploaded file...")
    analysis_request = {"file_id": file_id}
    
    response = requests.post(f"{base_url}/analyze",
                           headers={"Content-Type": "application/json"},
                           data=json.dumps(analysis_request))
    
    if response.status_code == 200:
        result = response.json()
        insights = result['insights']
        print(f"   ✅ Generated {len(insights)} insights from uploaded file:")
        for insight in insights:
            print(f"      - {insight['title']}: {insight['confidence']:.2f}")
    else:
        print(f"   ❌ Analysis failed: {response.status_code}")
    
    # 5. 直接数据分析
    print("\n5. Direct data analysis...")
    direct_data = {
        "temperature": [22.0, 23.5],
        "humidity": [45, 50],
        "co2": [600, 700],
        "occupancy": [15, 18]
    }
    
    response = requests.post(f"{base_url}/analyze",
                           headers={"Content-Type": "application/json"},
                           data=json.dumps(direct_data))
    
    if response.status_code == 200:
        result = response.json()
        insights = result['insights']
        print(f"   ✅ Generated {len(insights)} insights from direct data")
    
    print("\n🎉 Complete workflow test finished!")

if __name__ == "__main__":
    test_complete_workflow()