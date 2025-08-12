#!/usr/bin/env python3
"""
Script to check DAG import errors
"""

import os
import sys
import importlib.util
import traceback

def check_dag_imports():
    """Check DAG file import issues"""
    dag_dir = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags"
    
    dag_files = [
        "tft_training_dag.py",
        "tft_prediction_dag.py", 
        "tft_shadow_deployment_dag.py",
        "tft_model_lifecycle_dag.py",
        "tft_maintenance_dag.py"
    ]
    
    results = {}
    
    for dag_file in dag_files:
        dag_path = os.path.join(dag_dir, dag_file)
        print(f"\nChecking {dag_file}...")
        
        try:
            # 尝试加载DAG模块
            spec = importlib.util.spec_from_file_location(dag_file[:-3], dag_path)
            module = importlib.util.module_from_spec(spec)
            
            # 临时修改路径以避免导入问题
            original_path = sys.path.copy()
            sys.path.insert(0, os.path.dirname(dag_path))
            
            # 执行模块
            spec.loader.exec_module(module)
            
            # 检查是否有dag对象
            if hasattr(module, 'dag'):
                dag = module.dag
                print(f"  DAG loaded successfully: {dag.dag_id}")
                print(f"  📅 调度: {dag.schedule_interval}")
                print(f"  Description: {dag.description}")
                print(f"  Tags: {dag.tags}")
                
                # 检查任务
                tasks = list(dag.tasks)
                print(f"  📋 任务数量: {len(tasks)}")
                for task in tasks[:3]:  # 只显示前3个
                    print(f"    - {task.task_id}")
                if len(tasks) > 3:
                    print(f"    ... 还有 {len(tasks) - 3} 个任务")
                
                results[dag_file] = {
                    'status': 'success',
                    'dag_id': dag.dag_id,
                    'schedule': str(dag.schedule_interval),
                    'task_count': len(tasks)
                }
            else:
                print(f"  DAG object not found")
                results[dag_file] = {
                    'status': 'error',
                    'error': '未找到dag对象'
                }
            
            # 恢复路径
            sys.path = original_path
            
        except Exception as e:
            print(f"  Import failed: {e}")
            print(f"  📜 详细错误:")
            traceback.print_exc()
            
            results[dag_file] = {
                'status': 'error',
                'error': str(e),
                'traceback': traceback.format_exc()
            }
    
    print("\n" + "="*60)
    print("📊 DAG检查结果汇总:")
    print("="*60)
    
    success_count = 0
    for dag_file, result in results.items():
        status_icon = "✅" if result['status'] == 'success' else "❌"
        print(f"{status_icon} {dag_file}: {result['status']}")
        if result['status'] == 'success':
            success_count += 1
            print(f"   DAG ID: {result['dag_id']}")
            print(f"   调度: {result['schedule']}")
        else:
            print(f"   错误: {result['error']}")
    
    print(f"\n成功率: {success_count}/{len(dag_files)} ({success_count/len(dag_files)*100:.1f}%)")
    
    return results

if __name__ == "__main__":
    check_dag_imports()