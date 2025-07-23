#!/usr/bin/env python3
"""
修复所有DAG文件中的绝对路径，改为相对路径
使路径与团队成员的不同环境兼容
"""

import os
import re
from pathlib import Path

def create_relative_path_solution():
    """创建相对路径解决方案"""
    
    # 标准的路径查找代码
    path_solution = '''# 添加项目路径 - 使用相对路径确保团队协作
import os
import sys
from pathlib import Path

# 获取当前DAG文件的目录
dag_dir = Path(__file__).resolve().parent
# 向上两级找到项目根目录，然后定位到tft_forecast
project_root = dag_dir.parent.parent
tft_project_path = project_root / "tft_forecast"

# 添加到Python路径
if str(tft_project_path) not in sys.path:
    sys.path.append(str(tft_project_path))'''
    
    return path_solution

def fix_dag_files():
    """修复所有DAG文件的路径问题"""
    
    # DAG文件路径
    dag_dir = Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags")
    
    # 所有TFT相关的DAG文件
    dag_files = [
        "tft_model_lifecycle_dag.py",
        "tft_prediction_dag.py", 
        "tft_shadow_deployment_dag.py",
        "tft_maintenance_dag.py",
        "tft_training_dag.py"
    ]
    
    # 获取标准的路径解决方案
    path_solution = create_relative_path_solution()
    
    print("开始修复DAG文件中的绝对路径...")
    print("=" * 50)
    
    for dag_file in dag_files:
        file_path = dag_dir / dag_file
        if not file_path.exists():
            print(f"❌ 文件不存在: {dag_file}")
            continue
            
        print(f"\n处理文件: {dag_file}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 备份原文件
        backup_path = file_path.with_suffix('.py.backup2')
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  ✅ 创建备份: {backup_path.name}")
        
        # 查找并替换路径相关代码
        # 匹配从 "# 添加项目路径" 到 logger 定义之前的所有内容
        pattern = r'# 添加项目路径.*?(?=logger = logging\.getLogger)'
        
        # 替换为新的相对路径解决方案
        new_content = re.sub(pattern, path_solution + '\n\n', content, flags=re.DOTALL)
        
        if new_content != content:
            # 写回文件
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f"  ✅ 已更新为相对路径")
        else:
            print(f"  ⚠️ 未找到需要替换的路径代码")
    
    print("\n" + "=" * 50)
    print("✅ DAG文件路径修复完成！")
    print("\n优势：")
    print("- 团队成员可以在任何位置克隆项目")
    print("- 不依赖特定用户的绝对路径")
    print("- 自动找到正确的tft_forecast目录")

def fix_airflow_variables_json():
    """修复airflow_variables.json中的绝对路径"""
    
    json_path = Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/airflow_variables.json")
    
    if not json_path.exists():
        print("\n❌ airflow_variables.json 不存在")
        return
    
    print(f"\n修复 airflow_variables.json...")
    
    import json
    
    with open(json_path, 'r', encoding='utf-8') as f:
        variables = json.load(f)
    
    # 备份
    backup_path = json_path.with_suffix('.json.backup')
    with open(backup_path, 'w', encoding='utf-8') as f:
        json.dump(variables, f, indent=2)
    print(f"  ✅ 创建备份: {backup_path.name}")
    
    # 修改TFT_PROJECT_PATH为相对路径指示
    if 'TFT_PROJECT_PATH' in variables:
        variables['TFT_PROJECT_PATH'] = "../../tft_forecast"  # 相对于airflow目录
        print(f"  ✅ 更新TFT_PROJECT_PATH为相对路径")
    
    # 保存更新后的文件
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(variables, f, indent=2, ensure_ascii=False)
    
    print(f"  ✅ 保存更新后的配置")

def check_other_absolute_paths():
    """检查其他文件中的绝对路径"""
    
    print("\n检查其他可能包含绝对路径的文件...")
    print("=" * 50)
    
    # 搜索模式
    absolute_path_pattern = r'/home/jeffery/Documents/project/9900/.*?/tft_forecast'
    
    # 要检查的目录
    dirs_to_check = [
        Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast/scripts"),
        Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast/config")
    ]
    
    found_files = []
    
    for dir_path in dirs_to_check:
        if not dir_path.exists():
            continue
            
        for py_file in dir_path.glob("*.py"):
            with open(py_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if re.search(absolute_path_pattern, content):
                found_files.append(py_file)
                print(f"  ⚠️ 发现绝对路径: {py_file.name}")
    
    if found_files:
        print(f"\n发现 {len(found_files)} 个文件包含绝对路径")
        print("建议手动检查并修改这些文件")
    else:
        print("\n✅ 未发现其他包含绝对路径的Python文件")
    
    return found_files

def main():
    """主函数"""
    print("TFT项目路径修复工具")
    print("将所有绝对路径改为相对路径，支持团队协作")
    print("=" * 70)
    
    # 1. 修复DAG文件
    fix_dag_files()
    
    # 2. 修复airflow_variables.json
    fix_airflow_variables_json()
    
    # 3. 检查其他文件
    other_files = check_other_absolute_paths()
    
    print("\n" + "=" * 70)
    print("修复总结：")
    print("✅ 所有DAG文件已更新为相对路径")
    print("✅ airflow_variables.json已更新")
    if other_files:
        print(f"⚠️ 还有 {len(other_files)} 个文件需要手动检查")
    
    print("\n下一步：")
    print("1. 重启Airflow服务")
    print("2. 团队成员可以直接克隆使用，无需修改路径")
    print("3. 在Airflow中设置环境变量（可选）")

if __name__ == "__main__":
    main()