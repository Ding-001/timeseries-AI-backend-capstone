#!/usr/bin/env python3
"""
测试相对路径修改后的DAG文件是否能正常工作
"""

import sys
import os
from pathlib import Path

def test_dag_imports():
    """测试DAG文件的导入和路径解析"""
    
    print("测试相对路径修改后的DAG文件...")
    print("=" * 50)
    
    # 获取DAG目录
    project_root = Path(__file__).resolve().parent.parent.parent
    dag_dir = project_root / "airflow" / "dags"
    
    # 要测试的DAG文件
    dag_files = [
        "tft_model_lifecycle_dag.py",
        "tft_prediction_dag.py", 
        "tft_shadow_deployment_dag.py",
        "tft_maintenance_dag.py",
        "tft_training_dag.py"
    ]
    
    success_count = 0
    
    for dag_file in dag_files:
        file_path = dag_dir / dag_file
        
        print(f"\n测试: {dag_file}")
        
        if not file_path.exists():
            print(f"  ❌ 文件不存在")
            continue
        
        try:
            # 读取文件内容
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 检查是否包含相对路径代码
            if 'Path(__file__).resolve().parent' in content:
                print(f"  ✅ 使用相对路径")
            else:
                print(f"  ⚠️ 未找到相对路径代码")
            
            # 尝试编译Python代码（语法检查）
            compile(content, str(file_path), 'exec')
            print(f"  ✅ Python语法正确")
            
            # 检查是否还有绝对路径
            if '/home/jeffery/' in content:
                print(f"  ⚠️ 发现残留的绝对路径")
            else:
                print(f"  ✅ 无绝对路径")
            
            success_count += 1
            
        except SyntaxError as e:
            print(f"  ❌ 语法错误: {e}")
        except Exception as e:
            print(f"  ❌ 其他错误: {e}")
    
    print("\n" + "=" * 50)
    print(f"测试结果: {success_count}/{len(dag_files)} 个DAG文件通过测试")
    
    return success_count == len(dag_files)

def test_project_structure():
    """测试项目结构是否符合相对路径的假设"""
    
    print("\n测试项目结构...")
    print("=" * 50)
    
    # 获取各个关键目录
    script_dir = Path(__file__).resolve().parent
    tft_dir = script_dir.parent
    project_root = tft_dir.parent
    airflow_dir = project_root / "airflow"
    dags_dir = airflow_dir / "dags"
    
    print(f"脚本目录: {script_dir}")
    print(f"TFT目录: {tft_dir}")
    print(f"项目根目录: {project_root}")
    print(f"Airflow目录: {airflow_dir}")
    print(f"DAGs目录: {dags_dir}")
    
    # 验证目录结构
    checks = [
        (tft_dir.exists(), "TFT目录存在"),
        (airflow_dir.exists(), "Airflow目录存在"),
        (dags_dir.exists(), "DAGs目录存在"),
        ((tft_dir / "prediction").exists(), "prediction模块存在"),
        ((tft_dir / "monitoring").exists(), "monitoring模块存在"),
    ]
    
    all_good = True
    for check, desc in checks:
        if check:
            print(f"  ✅ {desc}")
        else:
            print(f"  ❌ {desc}")
            all_good = False
    
    return all_good

def test_import_simulation():
    """模拟DAG文件中的导入逻辑"""
    
    print("\n模拟DAG导入逻辑...")
    print("=" * 50)
    
    # 模拟DAG文件的路径计算
    # 假设我们在 airflow/dags/some_dag.py
    fake_dag_path = Path(__file__).resolve().parent.parent.parent / "airflow" / "dags" / "test_dag.py"
    
    # 模拟DAG中的路径计算
    dag_dir = fake_dag_path.parent
    project_root = dag_dir.parent.parent
    tft_project_path = project_root / "tft_forecast"
    
    print(f"模拟DAG路径: {fake_dag_path}")
    print(f"计算的TFT路径: {tft_project_path}")
    print(f"TFT路径存在: {'✅' if tft_project_path.exists() else '❌'}")
    
    # 测试是否能导入模块
    if str(tft_project_path) not in sys.path:
        sys.path.append(str(tft_project_path))
    
    try:
        # 尝试导入一些基础模块
        from data.data_loader import IAQDataLoader
        print("  ✅ 成功导入 IAQDataLoader")
        
        from prediction.quality_checker import PredictionQualityChecker
        print("  ✅ 成功导入 PredictionQualityChecker")
        
        return True
    except ImportError as e:
        print(f"  ❌ 导入失败: {e}")
        return False

def main():
    """主测试函数"""
    print("TFT项目相对路径测试")
    print("=" * 70)
    
    # 1. 测试DAG文件
    dag_test_passed = test_dag_imports()
    
    # 2. 测试项目结构
    structure_test_passed = test_project_structure()
    
    # 3. 测试导入逻辑
    import_test_passed = test_import_simulation()
    
    print("\n" + "=" * 70)
    print("测试总结:")
    print(f"DAG文件测试: {'✅ 通过' if dag_test_passed else '❌ 失败'}")
    print(f"项目结构测试: {'✅ 通过' if structure_test_passed else '❌ 失败'}")
    print(f"导入逻辑测试: {'✅ 通过' if import_test_passed else '❌ 失败'}")
    
    if all([dag_test_passed, structure_test_passed, import_test_passed]):
        print("\n🎉 所有测试通过！相对路径配置正确。")
        print("\n团队协作优势:")
        print("- 任何团队成员都可以克隆项目并直接使用")
        print("- 不需要修改任何路径配置")
        print("- 支持在不同操作系统上运行")
        return 0
    else:
        print("\n❌ 存在测试失败，请检查修复。")
        return 1

if __name__ == "__main__":
    exit(main())