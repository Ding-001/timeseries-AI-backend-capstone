"""
测试文件上传功能
"""

import requests
import json

def test_file_upload():
    base_url = "http://localhost:8001"
    
    # 创建测试CSV数据
    csv_data = """timestamp,temperature,humidity,co2,occupancy
2024-01-01 09:00,22.5,45,650,15
2024-01-01 10:00,23.0,48,720,20
2024-01-01 11:00,24.1,52,800,25
2024-01-01 12:00,25.2,55,450,8
2024-01-01 13:00,24.8,50,680,22"""
    
    print("🔧 Testing file upload...")
    
    # 测试上传
    upload_data = {
        "csv_content": csv_data,
        "filename": "test_data.csv"
    }
    
    try:
        response = requests.post(
            f"{base_url}/upload",
            headers={"Content-Type": "application/json"},
            data=json.dumps(upload_data),
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"  ✅ Upload successful: {result['filename']}")
            print(f"     File ID: {result['file_id']}")
            print(f"     Rows: {result['summary']['basic_info']['row_count']}")
            print(f"     Columns: {result['summary']['basic_info']['column_count']}")
            return result['file_id']
        else:
            print(f"  ❌ Upload failed: {response.status_code}")
            print(f"     Error: {response.text}")
            return None
            
    except Exception as e:
        print(f"  ❌ Upload request failed: {e}")
        return None

def test_file_list():
    base_url = "http://localhost:8001"
    
    print("🔧 Testing file list...")
    
    try:
        response = requests.get(f"{base_url}/files", timeout=5)
        
        if response.status_code == 200:
            result = response.json()
            files = result.get("files", [])
            print(f"  ✅ Found {len(files)} files")
            
            for file_info in files:
                print(f"     - {file_info['filename']} ({file_info['row_count']} rows)")
            
            return len(files) > 0
        else:
            print(f"  ❌ File list failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"  ❌ File list request failed: {e}")
        return False

if __name__ == "__main__":
    # 先启动服务器，然后测试
    print("请先启动服务器: python simple_server.py")
    input("按回车继续测试...")
    
    file_id = test_file_upload()
    if file_id:
        test_file_list()
        print("🎉 File upload tests completed!")