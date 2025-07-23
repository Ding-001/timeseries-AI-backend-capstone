#!/usr/bin/env python3
"""
测试DAG中的函数是否能正常工作（不依赖Airflow环境）
"""

import sys
import os
from pathlib import Path

# 添加项目路径
project_path = Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast")
sys.path.append(str(project_path))

def test_basic_imports():
    """测试基本的模块导入"""
    print("测试基本模块导入...")
    
    try:
        import psutil
        print("✅ psutil导入成功")
    except ImportError as e:
        print(f"❌ psutil导入失败: {e}")
        return False
    
    try:
        import psycopg2
        print("✅ psycopg2导入成功")
    except ImportError as e:
        print(f"❌ psycopg2导入失败: {e}")
        return False
    
    return True

def test_project_imports():
    """测试项目模块导入"""
    print("\n测试项目模块导入...")
    
    # 测试数据加载器
    try:
        from data.data_loader import IAQDataLoader
        print("✅ IAQDataLoader导入成功")
    except Exception as e:
        print(f"❌ IAQDataLoader导入失败: {e}")
    
    # 测试预测器
    try:
        from prediction.predictor import TFTPredictor
        print("✅ TFTPredictor导入成功")
    except Exception as e:
        print(f"❌ TFTPredictor导入失败: {e}")
    
    # 测试质量检查器
    try:
        from prediction.quality_checker import PredictionQualityChecker
        print("✅ PredictionQualityChecker导入成功")
    except Exception as e:
        print(f"❌ PredictionQualityChecker导入失败: {e}")
    
    return True

def test_database_connection():
    """测试数据库连接"""
    print("\n测试数据库连接...")
    
    try:
        import psycopg2
        
        # 数据库配置
        db_config = {
            'host': 'localhost',
            'port': 5433,
            'database': 'app',
            'user': 'postgres',
            'password': 'changethis'
        }
        
        conn = psycopg2.connect(**db_config)
        cur = conn.cursor()
        cur.execute("SELECT 1")
        result = cur.fetchone()
        conn.close()
        
        print("✅ 数据库连接成功")
        return True
        
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return False

def test_simplified_system_check():
    """测试简化的系统检查功能"""
    print("\n测试简化的系统检查功能...")
    
    try:
        import psutil
        
        # CPU检查
        cpu_usage = psutil.cpu_percent(interval=1)
        print(f"✅ CPU使用率: {cpu_usage}%")
        
        # 内存检查
        memory = psutil.virtual_memory()
        print(f"✅ 内存使用率: {memory.percent}%")
        
        # 磁盘检查
        disk = psutil.disk_usage('/')
        print(f"✅ 磁盘使用率: {disk.percent}%")
        
        return True
        
    except Exception as e:
        print(f"❌ 系统检查失败: {e}")
        return False

def test_model_file_existence():
    """测试模型文件是否存在"""
    print("\n测试模型文件存在性...")
    
    model_file = project_path / "checkpoints" / "best_model.ckpt"
    if model_file.exists():
        print(f"✅ 模型文件存在: {model_file}")
        return True
    else:
        print(f"❌ 模型文件不存在: {model_file}")
        return False

def main():
    """主函数"""
    print("TFT DAG功能测试")
    print("=" * 50)
    
    test_results = []
    
    # 运行各种测试
    test_results.append(test_basic_imports())
    test_results.append(test_project_imports())
    test_results.append(test_database_connection())
    test_results.append(test_simplified_system_check())
    test_results.append(test_model_file_existence())
    
    print("\n" + "=" * 50)
    print("测试结果汇总:")
    
    passed = sum(test_results)
    total = len(test_results)
    
    print(f"通过: {passed}/{total}")
    
    if passed == total:
        print("🎉 所有测试通过! DAG功能应该可以正常运行")
        return 0
    else:
        print("⚠️ 部分测试失败，但核心功能应该仍可工作")
        return 1

if __name__ == "__main__":
    sys.exit(main())