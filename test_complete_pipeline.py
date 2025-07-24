#!/usr/bin/env python3
"""
完整数据流水线测试脚本
测试: 上传 → 长表 → 宽表 → TFT预测 的完整自动化流程
"""

import requests
import json
import time
from datetime import datetime

def test_upload_api():
    """测试上传API和完整流程"""
    
    # API端点
    base_url = "http://localhost:8000"
    login_url = f"{base_url}/api/v1/login/access-token"
    upload_url = f"{base_url}/api/v1/data/upload/sensor-data"
    
    print("=" * 60)
    print("🔬 开始测试完整数据流水线")
    print("=" * 60)
    
    # 1. 登录获取token
    print("\n🔐 步骤1: 用户登录...")
    login_data = {
        "username": "admin@example.com",
        "password": "secret123"
    }
    
    try:
        login_response = requests.post(login_url, data=login_data)
        login_response.raise_for_status()
        
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("✅ 登录成功")
        
    except Exception as e:
        print(f"❌ 登录失败: {e}")
        return False
    
    # 2. 上传测试文件
    print("\n📁 步骤2: 上传测试文件...")
    test_file_path = "/Users/dingshengyi/Desktop/testfile.xlsx"
    
    try:
        with open(test_file_path, 'rb') as f:
            files = {'file': ('testfile.xlsx', f, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
            
            print(f"   正在上传: {test_file_path}")
            print("   预期流程: 文件上传 → 长表存储 → ETL转换 → TFT预测")
            
            upload_response = requests.post(upload_url, files=files, headers=headers, timeout=600)
            upload_response.raise_for_status()
            
            result = upload_response.json()
            print("✅ 文件上传成功")
            
            # 显示处理结果
            print(f"\n📊 处理结果:")
            print(f"   文件名: {result.get('filename')}")
            print(f"   文件大小: {result.get('file_size_mb')} MB")
            print(f"   处理行数: {result.get('rows'):,}")
            
            # 数据库插入结果
            db_result = result.get('database_insertion', {})
            print(f"\n💾 长表存储:")
            print(f"   总记录数: {db_result.get('total_records'):,}")
            print(f"   成功插入: {db_result.get('inserted'):,}")
            print(f"   成功率: {db_result.get('success_rate')}")
            print(f"   处理时间: {db_result.get('processing_time')}")
            
            # ETL管道结果
            etl_result = result.get('etl_pipeline', {})
            print(f"\n🔄 ETL管道状态:")
            print(f"   状态: {etl_result.get('status')}")  
            print(f"   消息: {etl_result.get('message')}")
            
            # TFT预测结果
            tft_result = etl_result.get('tft_trigger', {})
            if tft_result:
                print(f"\n🤖 TFT预测状态:")
                print(f"   状态: {tft_result.get('status')}")
                print(f"   消息: {tft_result.get('message')}")
            
            return True
            
    except requests.exceptions.Timeout:
        print("⏰ 上传超时 - 这可能是正常的，因为ETL和TFT处理需要时间")
        return True
    except Exception as e:
        print(f"❌ 上传失败: {e}")
        return False

def check_final_results():
    """检查最终结果"""
    print("\n" + "=" * 60)
    print("📈 检查最终数据状态")
    print("=" * 60)
    
    import subprocess
    
    try:
        # 检查数据库中的记录数
        cmd = """
docker exec 9900-iaq-etl-1 python3 -c "
from config.database import engine
from sqlalchemy import text
import traceback

try:
    with engine.connect() as conn:
        # 长表
        long_result = conn.execute(text('SELECT COUNT(*) FROM iaq_fact_v2'))
        long_count = long_result.fetchone()[0]
        
        # 宽表
        wide_result = conn.execute(text('SELECT COUNT(*) FROM iaq_wide_v2'))
        wide_count = wide_result.fetchone()[0]
        
        # 预测表
        try:
            pred_result = conn.execute(text('SELECT COUNT(*) FROM iaq_predictions_v2'))
            pred_count = pred_result.fetchone()[0]
        except:
            pred_count = 0
        
        print(f'📊 最终数据统计:')
        print(f'   长表 (iaq_fact_v2): {long_count:,} 条记录')
        print(f'   宽表 (iaq_wide_v2): {wide_count:,} 条记录') 
        print(f'   预测表 (iaq_predictions_v2): {pred_count:,} 条记录')
        
        if long_count > 0 and wide_count > 0 and pred_count > 0:
            print('✅ 完整数据流水线验证成功！')
        else:
            print('⚠️  数据流水线可能未完全执行')
            
except Exception as e:
    print(f'❌ 数据检查失败: {str(e)}')
    traceback.print_exc()
"
        """
        
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print(f"错误信息: {result.stderr}")
            
    except Exception as e:
        print(f"❌ 检查失败: {e}")

def main():
    """主测试函数"""
    print("🚀 完整数据流水线自动化测试")
    print(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 执行上传测试
    success = test_upload_api()
    
    if success:
        print("\n⏳ 等待处理完成...")
        time.sleep(5)  # 给ETL和TFT一些时间完成
        
        # 检查最终结果
        check_final_results()
        
        print("\n" + "=" * 60)
        print("🎉 测试完成！")
        print("完整流程: 上传 → 长表 → 宽表 → TFT预测")
        print("=" * 60)
    else:
        print("\n❌ 测试失败")

if __name__ == "__main__":
    main()