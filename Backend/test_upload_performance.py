#!/usr/bin/env python3
"""
测试优化后的上传性能
验证批量插入功能是否正常工作
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

import pandas as pd
import tempfile
from datetime import datetime, timedelta
from decimal import Decimal
import uuid

from app.api.routes.data_upload import (
    preprocess_excel,
    convert_processed_data_to_iaq_facts_v2,
    batch_insert_iaq_facts_v2_optimized
)

def create_test_excel(num_records=1000):
    """创建测试用的Excel文件"""
    print(f"创建包含 {num_records} 条记录的测试数据...")
    
    # 生成时间序列
    start_time = datetime.now() - timedelta(days=7)
    time_series = [start_time + timedelta(minutes=i*15) for i in range(num_records)]
    
    # 创建测试数据
    spaces = ['K-C27-116', 'K-C27-117', 'K-C27-118', 'K-C27-119', 'K-C27-120']
    metrics = ['CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy']
    
    data = []
    for i, ts in enumerate(time_series):
        space = spaces[i % len(spaces)]
        for metric in metrics:
            if metric == 'CO2':
                value = 400 + (i % 600)  # 400-1000 ppm
            elif metric == 'Humidity':
                value = 30 + (i % 40)    # 30-70%
            elif metric in ['Temp1', 'Temp2']:  
                value = 20 + (i % 10)    # 20-30°C
            else:  # Occupancy
                value = i % 2            # 0 or 1
                
            data.append({
                'Timeslot': ts,
                'SpaceIdentifier': space,
                'Level': 'L1',
                'Value': value,
                'Metric': metric
            })
    
    # 创建DataFrame并保存为Excel
    df = pd.DataFrame(data)
    
    with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
        df.to_excel(tmp.name, index=False)
        return tmp.name

def test_upload_performance():
    """测试上传性能"""
    print("🧪 开始上传性能测试...")
    
    try:
        # 1. 创建测试数据
        test_file = create_test_excel(5000)  # 5000条记录
        print(f"✅ 测试文件创建完成: {test_file}")
        
        # 2. 测试预处理
        print("📊 开始预处理测试...")
        start_time = datetime.now()
        df_clean = preprocess_excel(test_file)
        preprocess_time = (datetime.now() - start_time).total_seconds()
        
        if df_clean is None or df_clean.empty:
            print("❌ 预处理失败")
            return False
            
        print(f"✅ 预处理完成: {len(df_clean)} 条记录, 用时 {preprocess_time:.2f}s")
        
        # 3. 测试数据转换
        print("🔄 开始数据转换测试...")
        start_time = datetime.now()
        iaq_facts = convert_processed_data_to_iaq_facts_v2(df_clean)
        convert_time = (datetime.now() - start_time).total_seconds()
        
        if not iaq_facts:
            print("❌ 数据转换失败")
            return False
            
        print(f"✅ 数据转换完成: {len(iaq_facts)} 条记录, 用时 {convert_time:.2f}s")
        
        # 4. 测试批量插入
        print("💾 开始批量插入测试...")
        start_time = datetime.now()
        insert_result = batch_insert_iaq_facts_v2_optimized(iaq_facts)
        insert_time = (datetime.now() - start_time).total_seconds()
        
        # 5. 显示结果
        print("\n" + "="*60)
        print("📊 性能测试结果:")
        print(f"  预处理时间: {preprocess_time:.2f}s")
        print(f"  数据转换时间: {convert_time:.2f}s") 
        print(f"  批量插入时间: {insert_time:.2f}s")
        print(f"  总时间: {preprocess_time + convert_time + insert_time:.2f}s")
        print("\n💾 数据库操作结果:")
        print(f"  成功插入: {insert_result['inserted']} 条")
        print(f"  失败记录: {insert_result['errors']} 条")
        print(f"  成功率: {insert_result.get('success_rate', 0):.1f}%")
        print(f"  插入速度: {insert_result.get('records_per_second', 0):.0f} 记录/秒")
        print("="*60)
        
        # 6. 清理测试文件
        try:
            os.remove(test_file)
        except:
            pass
            
        return insert_result['inserted'] > 0
        
    except Exception as e:
        print(f"❌ 测试过程中发生错误: {e}")
        import traceback
        print(f"错误详情: {traceback.format_exc()}")
        return False

if __name__ == "__main__":
    success = test_upload_performance()
    if success:
        print("🎉 性能测试完成，上传功能正常！")
        sys.exit(0)
    else:
        print("❌ 性能测试失败，需要进一步检查！")
        sys.exit(1)