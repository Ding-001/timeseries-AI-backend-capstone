#!/usr/bin/env python3
"""
极简上传测试 - 直接创建测试数据验证数据库插入功能
绕过Excel预处理，直接测试核心功能
"""

import requests
import pandas as pd 
from datetime import datetime, timedelta
import tempfile
import os

def create_simple_csv():
    """创建简单的CSV测试文件"""
    # 创建少量测试数据
    data = []
    base_time = datetime.now()
    
    for i in range(10):  # 只创建10条记录
        data.append({
            'Timeslot': base_time + timedelta(minutes=i*15),
            'SpaceIdentifier': f'K-C27-11{6+i%2}',
            'Level': 'L1',
            'Value': 400 + i*10,
            'Metric': 'CO2'
        })
        data.append({
            'Timeslot': base_time + timedelta(minutes=i*15),
            'SpaceIdentifier': f'K-C27-11{6+i%2}',
            'Level': 'L1', 
            'Value': 50 + i*2,
            'Metric': 'Humidity'
        })
    
    df = pd.DataFrame(data)
    
    # 保存为CSV
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
        df.to_csv(f.name, index=False)
        return f.name

def direct_api_test():
    """直接API测试"""
    print("🧪 极简上传测试")
    print("="*30)
    
    # 1. 健康检查
    try:
        resp = requests.get('http://localhost:8000/api/v1/utils/health-check/', timeout=5)
        if resp.status_code != 200:
            print("❌ 后端服务异常")
            return False
    except:
        print("❌ 无法连接后端")
        return False
    
    print("✅ 后端连接正常")
    
    # 2. 登录
    try:
        login_resp = requests.post(
            'http://localhost:8000/api/v1/login/access-token',
            data={'username': 'admin@example.com', 'password': 'secret123'},
            timeout=10
        )
        if login_resp.status_code != 200:
            print("❌ 登录失败")
            return False
        
        token = login_resp.json().get('access_token')
        if not token:
            print("❌ 未获得令牌")
            return False
            
    except Exception as e:
        print(f"❌ 登录异常: {e}")
        return False
    
    print("✅ 登录成功")
    
    # 3. 创建简单测试文件
    csv_file = create_simple_csv()
    print(f"📁 创建测试文件: {os.path.basename(csv_file)}")
    
    # 4. 上传测试
    try:
        headers = {'Authorization': f'Bearer {token}'}
        
        with open(csv_file, 'rb') as f:
            files = {'file': ('test.csv', f, 'text/csv')}
            
            print("🚀 开始上传 (30秒超时)...")
            
            resp = requests.post(
                'http://localhost:8000/api/v1/data/upload/sensor-data',
                headers=headers,
                files=files,
                timeout=30
            )
            
            if resp.status_code == 200:
                result = resp.json()
                print("🎉 上传成功!")
                print(f"   处理记录: {result.get('rows', 'N/A')}")
                
                db_info = result.get('database_insertion', {})
                print(f"   插入记录: {db_info.get('inserted', 'N/A')}")
                print(f"   成功率: {db_info.get('success_rate', 'N/A')}")
                return True
            else:
                print(f"❌ 上传失败: {resp.status_code}")
                print(f"   错误: {resp.text[:200]}")
                return False
                
    except requests.Timeout:
        print("⏱️  上传超时 - 可能仍在处理中")
        return False
    except Exception as e:
        print(f"❌ 上传异常: {e}")
        return False
    finally:
        try:
            os.remove(csv_file)
        except:
            pass

if __name__ == "__main__":
    success = direct_api_test()
    if success:
        print("\n✅ 简单测试成功!")
    else:
        print("\n❌ 简单测试失败")
        print("\n💡 建议:")
        print("1. 检查后端日志: docker-compose logs backend --tail=20")
        print("2. 检查数据库连接")
        print("3. 手动测试数据库插入功能")