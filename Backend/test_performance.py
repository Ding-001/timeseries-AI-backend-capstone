#!/usr/bin/env python3
"""
后端性能测试脚本
测试批量数据插入的性能优化效果
"""

import asyncio
import aiohttp
import json
import time
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from decimal import Decimal
import tempfile
import os

def generate_test_data(num_records: int = 10000) -> pd.DataFrame:
    """生成测试用的传感器数据"""
    print(f"生成 {num_records} 条测试数据...")
    
    # 时间范围：过去30天
    start_time = datetime.now() - timedelta(days=30)
    time_range = pd.date_range(start=start_time, periods=num_records, freq='15min')
    
    # 空间标识符
    spaces = [f"K-C27-{room:03d}" for room in range(101, 401)]  # 300个房间
    
    # 指标类型
    metrics = ['CO2', 'Humidity', 'Temperature', 'Occupancy']
    
    data = []
    for i, ts in enumerate(time_range):
        space = np.random.choice(spaces)
        metric = np.random.choice(metrics)
        
        # 生成合理的传感器数值
        if metric == 'CO2':
            value = np.random.normal(800, 200)  # CO2 ppm
        elif metric == 'Humidity':
            value = np.random.normal(50, 15)  # 湿度 %
        elif metric == 'Temperature':
            value = np.random.normal(22, 3)  # 温度 °C
        else:  # Occupancy
            value = np.random.randint(0, 20)  # 人数
        
        data.append({
            'Timeslot': ts,
            'SpaceIdentifier': space,
            'Metric': metric,
            'Value': max(0, value),  # 确保非负值
            'BuildingIdentifier': 'C27',
            'Level': f'L{np.random.randint(1, 5)}'
        })
    
    df = pd.DataFrame(data)
    print(f"数据生成完成: {len(df)} 条记录")
    return df

async def test_upload_performance(test_data_size: int = 10000):
    """测试上传性能"""
    print(f"\n=== 开始性能测试：{test_data_size} 条记录 ===")
    
    # 生成测试数据
    df = generate_test_data(test_data_size)
    
    # 保存为临时Excel文件
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp_file:
        df.to_excel(tmp_file.name, index=False)
        excel_path = tmp_file.name
    
    try:
        # 准备上传请求
        url = "http://localhost:8000/api/v1/upload/sensor-data"
        
        # 模拟登录获取token（你需要根据实际情况调整）
        login_url = "http://localhost:8000/api/v1/login/access-token"
        login_data = {
            "username": "admin@example.com",
            "password": "secret123"
        }
        
        start_time = time.time()
        
        async with aiohttp.ClientSession() as session:
            # 登录获取token
            print("正在登录...")
            async with session.post(login_url, data=login_data) as response:
                if response.status != 200:
                    print(f"登录失败: {response.status}")
                    return
                
                login_result = await response.json()
                token = login_result.get("access_token")
                
                if not token:
                    print("未获取到访问令牌")
                    return
            
            # 上传文件
            print("开始上传文件...")
            headers = {"Authorization": f"Bearer {token}"}
            
            with open(excel_path, 'rb') as f:
                data = aiohttp.FormData()
                data.add_field('file', f, filename='test_data.xlsx', 
                              content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                
                upload_start = time.time()
                async with session.post(url, data=data, headers=headers) as response:
                    upload_end = time.time()
                    upload_time = upload_end - upload_start
                    
                    if response.status == 200:
                        result = await response.json()
                        
                        print(f"\n=== 上传成功 ===")
                        print(f"文件名: {result.get('filename', 'N/A')}")
                        print(f"处理行数: {result.get('rows', 'N/A')}")
                        print(f"上传用时: {upload_time:.2f}秒")
                        
                        # 数据库插入统计
                        db_stats = result.get('database_insertion', {})
                        total_records = db_stats.get('total_records', 0)
                        inserted = db_stats.get('inserted', 0)
                        errors = db_stats.get('errors', 0)
                        success_rate = db_stats.get('success_rate', '0%')
                        
                        print(f"\n=== 数据库性能统计 ===")
                        print(f"总记录数: {total_records}")
                        print(f"成功插入: {inserted}")
                        print(f"插入失败: {errors}")
                        print(f"成功率: {success_rate}")
                        
                        # 计算性能指标
                        if upload_time > 0:
                            records_per_sec = total_records / upload_time
                            print(f"处理速度: {records_per_sec:.0f} 记录/秒")
                        
                        total_time = time.time() - start_time
                        print(f"总耗时: {total_time:.2f}秒")
                        
                    else:
                        error_text = await response.text()
                        print(f"上传失败: {response.status}")
                        print(f"错误信息: {error_text}")
        
    finally:
        # 清理临时文件
        if os.path.exists(excel_path):
            os.unlink(excel_path)

async def run_performance_tests():
    """运行一系列性能测试"""
    test_sizes = [1000, 5000, 10000, 25000, 50000]
    
    print("开始后端性能测试...")
    print("=" * 50)
    
    for size in test_sizes:
        try:
            await test_upload_performance(size)
            print("\n" + "=" * 50)
            
            # 测试间隔，避免数据库压力过大
            if size < 50000:
                print("等待5秒后继续下一个测试...")
                await asyncio.sleep(5)
            else:
                print("等待10秒后继续下一个测试...")
                await asyncio.sleep(10)
                
        except Exception as e:
            print(f"测试 {size} 条记录时发生错误: {e}")
            continue
    
    print("\n所有性能测试完成！")

if __name__ == "__main__":
    # 检查后端服务是否运行
    print("请确保后端服务正在运行 (http://localhost:8000)")
    print("如果需要，请先运行: docker-compose up backend")
    input("按Enter键开始测试...")
    
    # 运行测试
    asyncio.run(run_performance_tests())