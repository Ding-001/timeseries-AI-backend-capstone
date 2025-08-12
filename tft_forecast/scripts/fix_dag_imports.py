#!/usr/bin/env python3
"""
修复DAG导入问题的脚本
"""

import os
import sys

def add_error_handling_to_dags():
    """为DAG文件添加更好的错误处理"""
    
    dag_files = [
        "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags/tft_training_dag.py",
        "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags/tft_model_lifecycle_dag.py",
        "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags/tft_maintenance_dag.py"
    ]
    
    # 需要添加的错误处理前缀
    error_handling_prefix = '''# 错误处理: 确保在Airflow环境外也能正常导入
import os
import sys

# 添加项目路径
TFT_PROJECT_PATH = os.environ.get('TFT_PROJECT_PATH', '/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast')
if TFT_PROJECT_PATH not in sys.path:
    sys.path.append(TFT_PROJECT_PATH)

'''
    
    for dag_file in dag_files:
        print(f"检查文件: {dag_file}")
        
        # 读取当前内容
        with open(dag_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 查找TFT_PROJECT_PATH的定义位置
        if 'TFT_PROJECT_PATH = Variable.get("TFT_PROJECT_PATH"' in content:
            print(f"  {dag_file} already contains path setup")
        else:
            print(f"  WARNING {dag_file} missing path setup")
        
        # 检查是否有错误处理
        if '# 错误处理: 确保在Airflow环境外也能正常导入' in content:
            print(f"  {dag_file} already contains error handling")
        else:
            print(f"  Adding error handling for {dag_file}")
            
            # 找到sys.path.append的位置，在其前添加错误处理
            lines = content.split('\n')
            
            # 找到sys.path.append的行
            insert_index = -1
            for i, line in enumerate(lines):
                if 'sys.path.append(TFT_PROJECT_PATH)' in line:
                    insert_index = i
                    break
            
            if insert_index > 0:
                # 在sys.path.append之前插入错误处理
                new_lines = lines[:insert_index] + [error_handling_prefix.strip()] + lines[insert_index:]
                
                # 写回文件
                with open(dag_file, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(new_lines))
                
                print(f"  Error handling added for {dag_file}")

def check_import_issues():
    """检查具体的导入问题"""
    print("\n🔍 检查具体的导入问题...")
    
    # 检查是否能导入关键模块
    test_imports = [
        'data.data_loader',
        'monitoring.ops_toolkit', 
        'monitoring.system_monitor',
        'monitoring.model_manager',
        'prediction.predictor'
    ]
    
    # 设置项目路径
    tft_path = '/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast'
    if tft_path not in sys.path:
        sys.path.append(tft_path)
    
    for module_name in test_imports:
        try:
            __import__(module_name)
            print(f"  ✅ {module_name}: 导入成功")
        except ImportError as e:
            print(f"  ❌ {module_name}: 导入失败 - {e}")
        except Exception as e:
            print(f"  ⚠️ {module_name}: 其他错误 - {e}")

if __name__ == "__main__":
    print("🔧 修复DAG导入问题")
    print("="*50)
    
    add_error_handling_to_dags()
    check_import_issues()
    
    print("\n📋 修复建议:")
    print("1. 确保Airflow环境变量正确设置")
    print("2. 在Airflow Web UI中设置TFT_PROJECT_PATH变量")
    print("3. 重启Airflow服务以重新加载DAG")
    print("4. 检查Airflow日志以获取详细错误信息")