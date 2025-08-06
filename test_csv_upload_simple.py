#!/usr/bin/env python3
"""
简单的CSV文件上传测试
"""

import pandas as pd
import tempfile
import os
from datetime import datetime, timedelta

def create_test_csv():
    """创建测试CSV数据"""
    # 生成测试数据
    base_time = datetime.now()
    spaces = ['K-C27-116', 'K-C27-201', 'K-C27-LG01']
    metrics = ['CO2', 'Temperature', 'Humidity']
    
    data = []
    for i in range(50):  # 生成50条记录
        for space in spaces:
            for metric in metrics:
                timestamp = base_time + timedelta(minutes=i*30)
                if metric == 'CO2':
                    value = 400 + (i % 20) * 10  # 400-600 ppm
                elif metric == 'Temperature':
                    value = 20 + (i % 10) * 0.5  # 20-25°C
                else:  # Humidity
                    value = 40 + (i % 20) * 2  # 40-80%
                
                data.append({
                    'BuildingIdentifier': 'C27',
                    'SpaceIdentifier': space,
                    'Level': 'L1' if '116' in space else ('L2' if '201' in space else 'LG'),
                    'Timeslot': timestamp.isoformat(),
                    'PropertyValue': value
                })
    
    df = pd.DataFrame(data)
    return df

def test_csv_processing():
    """测试CSV处理逻辑"""
    try:
        from Backend.backend.preprocess.main_optimized import preprocess_csv
        
        # 创建测试CSV数据
        df = create_test_csv()
        
        # 保存为临时CSV文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            df.to_csv(f.name, index=False)
            csv_path = f.name
        
        try:
            print("🔄 测试CSV预处理...")
            df_clean = preprocess_csv(csv_path)
            
            if df_clean is not None and not df_clean.empty:
                print("✅ CSV预处理成功!")
                print(f"处理后的数据: {len(df_clean)} 行, {len(df_clean.columns)} 列")
                print(f"列名: {list(df_clean.columns)}")
                print("\n前5行数据:")
                print(df_clean.head())
                return True
            else:
                print("❌ CSV预处理失败")
                return False
                
        finally:
            # 清理临时文件
            try:
                os.remove(csv_path)
            except:
                pass
                
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False

if __name__ == "__main__":
    print("🧪 开始测试CSV上传功能...")
    
    # 测试CSV预处理
    success = test_csv_processing()
    
    if success:
        print("\n✅ CSV上传功能测试通过!")
    else:
        print("\n❌ CSV上传功能测试失败!") 