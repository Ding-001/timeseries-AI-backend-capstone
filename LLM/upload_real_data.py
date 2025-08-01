#!/usr/bin/env python3
"""
上传真实IAQ数据文件到系统
"""

import requests
import json
from pathlib import Path

def upload_real_iaq_data():
    """上传真实的IAQ数据文件"""
    
    # 数据文件路径
    data_file = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"
    
    print("📤 Uploading Real IAQ Data File")
    print("=" * 50)
    print(f"📁 File: {Path(data_file).name}")
    
    # 读取CSV文件内容
    try:
        with open(data_file, 'r') as f:
            csv_content = f.read()
        
        print(f"📊 Data size: {len(csv_content)} characters")
        print(f"📏 Lines: {len(csv_content.splitlines())} rows")
        
    except FileNotFoundError:
        print(f"❌ File not found: {data_file}")
        return None
    
    # 上传到LLM系统
    base_url = "http://localhost:8002"
    
    upload_data = {
        "csv_content": csv_content,
        "filename": "C27_optimal_9rooms_84days_30min.csv",
        "user_id": "real_data_test_user"
    }
    
    try:
        print("\n🚀 Uploading to LLM system...")
        response = requests.post(f"{base_url}/api/files/upload", json=upload_data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            file_id = result.get('file_id')
            print(f"✅ Upload successful!")
            print(f"📋 File ID: {file_id}")
            
            # 保存文件ID到本地，方便后续使用
            with open('real_data_file_id.txt', 'w') as f:
                f.write(file_id)
            
            print(f"💾 File ID saved to: real_data_file_id.txt")
            
            return file_id
            
        else:
            print(f"❌ Upload failed: {response.status_code}")
            print(f"Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Upload error: {e}")
        return None

if __name__ == "__main__":
    file_id = upload_real_iaq_data()
    
    if file_id:
        print(f"\n🎯 Ready for Q&A!")
        print(f"Use file_id: {file_id}")
        print(f"You can now ask questions about this IAQ data.")
    else:
        print(f"\n❌ Upload failed. Please check the server status.")