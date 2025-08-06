#!/usr/bin/env python3
"""
测试真实CSV数据格式
"""

import pandas as pd
import tempfile
import os
from datetime import datetime, timedelta

def create_real_csv_data():
    """创建符合实际格式的CSV数据"""
    # 生成测试数据
    base_time = datetime.now()
    spaces = ['K-C27-116', 'K-C27-201', 'K-C27-LG01']
    
    data = []
    for i in range(30):  # 生成30条记录
        for space in spaces:
            timestamp = base_time + timedelta(minutes=i*30)
            
            # 模拟不同类型的传感器数据
            data.append({
                'BuildingIdentifier': 'C27',
                'SpaceIdentifier': space,
                'Level': 'L1' if '116' in space else ('L2' if '201' in space else 'LG'),
                'Timeslot': timestamp.isoformat(),
                'PropertyValue': 400 + (i % 20) * 10  # CO2数据
            })
            
            data.append({
                'BuildingIdentifier': 'C27',
                'SpaceIdentifier': space,
                'Level': 'L1' if '116' in space else ('L2' if '201' in space else 'LG'),
                'Timeslot': timestamp.isoformat(),
                'PropertyValue': 20 + (i % 10) * 0.5  # 温度数据
            })
            
            data.append({
                'BuildingIdentifier': 'C27',
                'SpaceIdentifier': space,
                'Level': 'L1' if '116' in space else ('L2' if '201' in space else 'LG'),
                'Timeslot': timestamp.isoformat(),
                'PropertyValue': 40 + (i % 20) * 2  # 湿度数据
            })
    
    df = pd.DataFrame(data)
    return df

def test_csv_processing():
    """测试CSV处理逻辑"""
    try:
        from Backend.backend.preprocess.main_optimized import preprocess_csv
        
        # 创建测试CSV数据
        df = create_real_csv_data()
        
        print("📊 原始数据:")
        print(f"列名: {list(df.columns)}")
        print(f"数据形状: {df.shape}")
        print("\n前3行数据:")
        print(df.head(3))
        
        # 保存为临时CSV文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            df.to_csv(f.name, index=False)
            csv_path = f.name
        
        try:
            print("\n🔄 测试CSV预处理...")
            df_clean = preprocess_csv(csv_path)
            
            if df_clean is not None and not df_clean.empty:
                print("✅ CSV预处理成功!")
                print(f"处理后的数据: {len(df_clean)} 行, {len(df_clean.columns)} 列")
                print(f"列名: {list(df_clean.columns)}")
                print("\n前3行数据:")
                print(df_clean.head(3))
                
                # 检查必要列是否存在
                required_cols = ['Timeslot', 'SpaceIdentifier', 'Value', 'Metric']
                missing_cols = [col for col in required_cols if col not in df_clean.columns]
                if missing_cols:
                    print(f"⚠️ 缺少必要列: {missing_cols}")
                    return False
                else:
                    print("✅ 所有必要列都存在")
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
    print("🧪 开始测试真实CSV格式...")
    
    # 测试CSV预处理
    success = test_csv_processing()
    
    if success:
        print("\n✅ CSV格式测试通过!")
    else:
        print("\n❌ CSV格式测试失败!") 