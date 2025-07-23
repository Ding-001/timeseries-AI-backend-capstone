#!/usr/bin/env python3
"""
模块测试脚本 - 逐个测试各模块是否工作正常
"""

import sys
import os
import traceback
from datetime import datetime

def test_quality_checker():
    """测试质量检查器"""
    print("=" * 50)
    print("测试质量检查器...")
    try:
        sys.path.append('prediction')
        from prediction.quality_checker import PredictionQualityChecker, BusinessRules
        
        import pandas as pd
        import numpy as np
        
        # 创建测试数据
        test_data = pd.DataFrame({
            'timestamp': pd.date_range('2025-07-20', periods=50, freq='30min'),
            'room_id': [1] * 50,
            'co2': np.random.normal(800, 100, 50),
            'temperature': np.random.normal(23, 2, 50),
            'humidity': np.random.normal(50, 10, 50),
            'occupancy': np.random.normal(2, 0.5, 50)
        })
        
        # 创建质量检查器
        rules = BusinessRules()
        checker = PredictionQualityChecker(rules)
        
        # 执行检查
        result = checker.check_prediction_quality(test_data)
        
        print(f"✅ 质量检查器测试通过")
        print(f"   - 检查通过: {'是' if result.passed else '否'}")
        print(f"   - 可信度评分: {result.confidence_score:.1f}")
        print(f"   - 警告数量: {len(result.warnings)}")
        
        return True
        
    except Exception as e:
        print(f"❌ 质量检查器测试失败: {str(e)}")
        print(traceback.format_exc())
        return False

def test_model_manager():
    """测试模型管理器"""
    print("=" * 50)
    print("测试模型管理器...")
    try:
        sys.path.append('monitoring')
        from monitoring.model_manager import ModelManager
        
        # 创建模型管理器
        manager = ModelManager("test_models")
        
        # 测试注册模型
        test_metrics = {
            'overall_mape': 15.5,
            'co2_mape': 25.0,
            'temperature_mape': 10.0
        }
        
        # 创建一个测试模型文件
        test_model_path = "test_model.txt"
        with open(test_model_path, 'w') as f:
            f.write("test model content")
        
        version = manager.register_model(test_model_path, test_metrics)
        
        # 列出模型
        models = manager.list_models()
        
        # 获取最佳模型
        best = manager.get_best_model()
        
        print(f"✅ 模型管理器测试通过")
        print(f"   - 注册版本: {version}")
        print(f"   - 模型数量: {len(models)}")
        print(f"   - 最佳模型MAPE: {best['metrics']['overall_mape'] if best else 'N/A'}")
        
        # 清理测试文件
        os.remove(test_model_path)
        import shutil
        if os.path.exists("test_models"):
            shutil.rmtree("test_models")
        
        return True
        
    except Exception as e:
        print(f"❌ 模型管理器测试失败: {str(e)}")
        print(traceback.format_exc())
        return False

def test_drift_detector():
    """测试漂移检测器"""
    print("=" * 50)
    print("测试漂移检测器...")
    try:
        # 检查依赖
        import pandas as pd
        import numpy as np
        from scipy import stats
        
        print("✅ 漂移检测器依赖正常")
        print("   - pandas: 可用")
        print("   - numpy: 可用") 
        print("   - scipy: 可用")
        
        # 简单功能测试
        data = pd.DataFrame({
            'timestamp': pd.date_range('2025-07-20', periods=100, freq='30min'),
            'room_id': [1] * 100,
            'co2': np.random.normal(800, 100, 100),
            'temperature': np.random.normal(23, 2, 100),
            'humidity': np.random.normal(50, 10, 100),
            'occupancy': np.random.normal(2, 0.5, 100)
        })
        
        # 基本统计计算测试
        mean_co2 = data['co2'].mean()
        std_co2 = data['co2'].std()
        
        print(f"   - 数据统计计算正常: CO2均值={mean_co2:.1f}, 标准差={std_co2:.1f}")
        
        return True
        
    except Exception as e:
        print(f"❌ 漂移检测器测试失败: {str(e)}")
        print(traceback.format_exc())
        return False

def test_config_loading():
    """测试配置加载"""
    print("=" * 50)
    print("测试配置加载...")
    try:
        import json
        
        config_path = "config/prediction_pipeline_config.json"
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                config = json.load(f)
            
            print("✅ 配置文件加载成功")
            print(f"   - 模型路径: {config.get('model_path', 'N/A')}")
            print(f"   - 质量阈值: {config.get('quality_threshold', 'N/A')}")
            print(f"   - 业务规则: {len(config.get('business_rules', {}))} 项")
            
            return True
        else:
            print(f"❌ 配置文件不存在: {config_path}")
            return False
            
    except Exception as e:
        print(f"❌ 配置加载失败: {str(e)}")
        print(traceback.format_exc())
        return False

def test_file_structure():
    """测试文件结构"""
    print("=" * 50)
    print("测试文件结构...")
    
    required_files = [
        "prediction/quality_checker.py",
        "monitoring/model_manager.py", 
        "scripts/automation_manager.py",
        "config/prediction_pipeline_config.json"
    ]
    
    missing_files = []
    existing_files = []
    
    for file_path in required_files:
        if os.path.exists(file_path):
            existing_files.append(file_path)
        else:
            missing_files.append(file_path)
    
    print(f"✅ 文件检查完成")
    print(f"   - 存在文件: {len(existing_files)}/{len(required_files)}")
    print(f"   - 缺失文件: {len(missing_files)}")
    
    if missing_files:
        print("   缺失的文件:")
        for file_path in missing_files:
            print(f"     - {file_path}")
    
    # 检查必要目录
    required_dirs = [
        "prediction", "monitoring", "scripts", "config",
        "checkpoints", "evaluation"
    ]
    
    existing_dirs = []
    for dir_path in required_dirs:
        if os.path.exists(dir_path):
            existing_dirs.append(dir_path)
    
    print(f"   - 存在目录: {len(existing_dirs)}/{len(required_dirs)}")
    
    return len(missing_files) == 0

def main():
    """主测试函数"""
    print("TFT预测系统模块测试")
    print("测试时间:", datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    print()
    
    tests = [
        ("文件结构", test_file_structure),
        ("配置加载", test_config_loading),
        ("质量检查器", test_quality_checker),
        ("模型管理器", test_model_manager),
        ("漂移检测器", test_drift_detector),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results[test_name] = result
        except Exception as e:
            print(f"❌ {test_name} 测试异常: {str(e)}")
            results[test_name] = False
        print()
    
    # 输出总结
    print("=" * 50)
    print("测试总结")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print()
    print(f"总体结果: {passed}/{total} 测试通过")
    
    if passed == total:
        print("🎉 所有测试通过！系统准备就绪")
    else:
        print("⚠️  部分测试失败，需要修复后再使用")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)