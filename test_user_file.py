#!/usr/bin/env python3
"""
测试用户提供的文件上传
"""

import requests
import json
import os

def test_backend_simple():
    """简单测试后端连接"""
    try:
        response = requests.get('http://localhost:8000/api/v1/utils/health-check/', timeout=5)
        return response.status_code == 200
    except:
        return False

def test_login():
    """测试登录"""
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
            return response.json().get('access_token')
        return None
    except:
        return None

def upload_file(file_path, access_token):
    """上传指定文件"""
    if not os.path.exists(file_path):
        print(f"❌ 文件不存在: {file_path}")
        return False
    
    try:
        headers = {
            'Authorization': f'Bearer {access_token}'
        }
        
        file_size = os.path.getsize(file_path)
        print(f"📁 文件大小: {file_size/1024:.1f}KB")
        
        with open(file_path, 'rb') as f:
            files = {
                'file': (os.path.basename(file_path), f, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            }
            
            print("🚀 开始上传...")
            
            response = requests.post(
                'http://localhost:8000/api/v1/data/upload/sensor-data',
                headers=headers,
                files=files,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                print("🎉 上传成功!")
                print(f"   文件名: {result.get('filename')}")
                print(f"   文件大小: {result.get('file_size_mb')}MB")
                print(f"   处理行数: {result.get('rows')}")
                
                db_result = result.get('database_insertion', {})
                print(f"💾 数据库结果:")
                print(f"   插入记录: {db_result.get('inserted')}")  
                print(f"   成功率: {db_result.get('success_rate')}")
                print(f"   处理时间: {db_result.get('processing_time')}")
                return True
            else:
                print(f"❌ 上传失败: {response.status_code}")
                print(f"   错误: {response.text}")
                return False
                
    except Exception as e:
        print(f"❌ 上传异常: {e}")
        return False

def main():
    file_path = "/Users/dingshengyi/Desktop/testfile.xlsx"
    
    print("🧪 测试用户文件上传")
    print("="*40)
    
    # 检查后端
    if not test_backend_simple():
        print("❌ 后端服务不可用")
        return False
    
    print("✅ 后端服务正常")
    
    # 登录
    token = test_login()
    if not token:
        print("❌ 登录失败")
        return False
    
    print("✅ 登录成功")
    
    # 上传文件
    success = upload_file(file_path, token)
    
    if success:
        print("\n🎉 测试完成!")
        return True
    else:
        print("\n❌ 测试失败")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)