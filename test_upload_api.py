#!/usr/bin/env python3
"""
测试上传API功能
"""

import requests
import json
import pandas as pd
import tempfile
import os
from datetime import datetime, timedelta

def create_small_test_file(num_records=50):
    """创建小型测试文件"""
    print(f"创建包含 {num_records} 条记录的小型测试文件...")
    
    # 生成时间序列
    start_time = datetime.now() - timedelta(hours=2)
    time_series = [start_time + timedelta(minutes=i*15) for i in range(num_records)]
    
    # 创建测试数据
    spaces = ['K-C27-116', 'K-C27-117']
    metrics = ['CO2', 'Humidity']
    
    data = []
    for i, ts in enumerate(time_series):
        space = spaces[i % len(spaces)]
        for metric in metrics:
            if metric == 'CO2':
                value = 400 + (i % 200)  # 400-600 ppm
            else:  # Humidity
                value = 40 + (i % 20)    # 40-60%
                
            data.append({
                'Timeslot': ts,
                'SpaceIdentifier': space,
                'Level': 'L1',
                'Value': value,
                'Metric': metric
            })
    
    # 创建多个sheet的Excel文件
    df = pd.DataFrame(data)
    
    with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
        with pd.ExcelWriter(tmp.name, engine='openpyxl') as writer:
            # 为每个传感器类型创建单独的sheet
            sensors = ['CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy']
            
            for sensor in sensors:
                # 过滤当前传感器的数据
                sensor_data = df[df['sensor_type'] == sensor].copy()
                if not sensor_data.empty:
                    # 重命名列以匹配期望的格式
                    sensor_data = sensor_data.rename(columns={'timestamp': 'Timeslot', 'value': 'Value'})
                    sensor_data = sensor_data[['Timeslot', 'Value']]  # 只保留需要的列
                    sensor_data.to_excel(writer, sheet_name=sensor, index=False)
        
        return tmp.name

def test_backend_health():
    """测试后端健康状况"""
    try:
        response = requests.get('http://localhost:8000/api/v1/utils/health-check/', timeout=10)
        if response.status_code == 200:
            print("✅ 后端服务健康检查通过")
            return True
        else:
            print(f"❌ 后端健康检查失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 无法连接到后端服务: {e}")
        return False

def test_login():
    """测试登录功能"""
    try:
        login_data = {
            "username": "admin@example.com",
            "password": "secret123"
        }
        
        response = requests.post(
            'http://localhost:8000/api/v1/login/access-token',
            data=login_data,
            timeout=10
        )
        
        if response.status_code == 200:
            token_data = response.json()
            access_token = token_data.get('access_token')
            print("✅ 登录成功")
            return access_token
        else:
            print(f"❌ 登录失败: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ 登录请求失败: {e}")
        return None

def test_upload_api(access_token, test_file):
    """测试上传API"""
    try:
        headers = {
            'Authorization': f'Bearer {access_token}'
        }
        
        with open(test_file, 'rb') as f:
            files = {
                'file': ('test_data.xlsx', f, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            }
            
            print("🚀 开始上传测试文件...")
            print("⏱️  请耐心等待，这可能需要一些时间...")
            
            response = requests.post(
                'http://localhost:8000/api/v1/data/upload/sensor-data',
                headers=headers,
                files=files,
                timeout=120  # 2分钟超时
            )
            
            if response.status_code == 200:
                result = response.json()
                print("🎉 上传成功!")
                print(f"📊 处理结果:")
                print(f"   文件名: {result.get('filename', 'N/A')}")
                print(f"   处理行数: {result.get('rows', 'N/A')}")
                print(f"   数据列: {len(result.get('columns', []))}")
                
                db_result = result.get('database_insertion', {})
                print(f"💾 数据库插入结果:")
                print(f"   总记录数: {db_result.get('total_records', 'N/A')}")
                print(f"   成功插入: {db_result.get('inserted', 'N/A')}")
                print(f"   失败记录: {db_result.get('errors', 'N/A')}")
                print(f"   成功率: {db_result.get('success_rate', 'N/A')}")
                
                return True
            else:
                print(f"❌ 上传失败: {response.status_code}")
                print(f"错误信息: {response.text}")
                return False
                
    except requests.Timeout:
        print("⏱️  上传请求超时 - 可能文件太大或服务器处理缓慢")
        return False
    except Exception as e:
        print(f"❌ 上传请求失败: {e}")
        return False

def check_database_records():
    """检查数据库中的记录数"""
    try:
        import subprocess
        result = subprocess.run([
            'docker', 'exec', '9900-db-1', 'psql', '-U', 'postgres', '-d', 'app', 
            '-c', 'SELECT COUNT(*) FROM iaq_fact_v2;'
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            for line in lines:
                if line.strip().isdigit():
                    count = int(line.strip())
                    print(f"📊 数据库中当前有 {count} 条IAQ记录")
                    return count
        else:
            print(f"❌ 查询数据库失败: {result.stderr}")
            return None
            
    except Exception as e:
        print(f"❌ 检查数据库记录失败: {e}")
        return None

def main():
    print("🧪 开始API上传功能测试")
    print("="*50)
    
    # 1. 检查后端健康状况
    if not test_backend_health():
        print("❌ 后端服务不可用，请检查Docker容器状态")
        return False
    
    # 2. 测试登录
    access_token = test_login()
    if not access_token:
        print("❌ 无法获取访问令牌，请检查用户凭据")
        return False
    
    # 3. 检查数据库初始记录数
    initial_count = check_database_records()
    
    # 4. 创建测试文件
    test_file = create_small_test_file(20)  # 只创建20条记录
    print(f"📁 测试文件创建完成: {test_file}")
    
    try:
        # 5. 测试上传
        upload_success = test_upload_api(access_token, test_file)
        
        if upload_success:
            print("\n⏱️  等待数据处理完成...")
            import time
            time.sleep(5)  # 等待5秒让数据处理完成
            
            # 6. 检查最终记录数
            final_count = check_database_records()
            if initial_count is not None and final_count is not None:
                new_records = final_count - initial_count
                print(f"📈 新增记录数: {new_records}")
                
            print("\n🎉 测试完成!")
            return True
        else:
            print("\n❌ 上传测试失败")
            return False
            
    finally:
        # 清理测试文件
        try:
            os.remove(test_file)
            print("🗑️  测试文件已清理")
        except:
            pass

if __name__ == "__main__":
    success = main()
    if success:
        print("✅ 所有测试通过")
        exit(0)
    else:
        print("❌ 测试失败，请检查日志")
        exit(1)