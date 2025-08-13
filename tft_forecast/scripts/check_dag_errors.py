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
            # Try to load DAG module
            spec = importlib.util.spec_from_file_location(dag_file[:-3], dag_path)
            module = importlib.util.module_from_spec(spec)
            
            # Temporarily modify path to avoid import issues
            original_path = sys.path.copy()
            sys.path.insert(0, os.path.dirname(dag_path))
            
            # Execute module
            spec.loader.exec_module(module)
            
            # Check if dag object exists
            if hasattr(module, 'dag'):
                dag = module.dag
                print(f"  DAG loaded successfully: {dag.dag_id}")
                print(f"  Schedule: {dag.schedule_interval}")
                print(f"  Description: {dag.description}")
                print(f"  Tags: {dag.tags}")
                
                # Check tasks
                tasks = list(dag.tasks)
                print(f"  Task count: {len(tasks)}")
                for task in tasks[:3]:  # show only first 3
                    print(f"    - {task.task_id}")
                if len(tasks) > 3:
                    print(f"    ... {len(tasks) - 3} more tasks")
                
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
                    'error': 'dag object not found'
                }
            
            # Restore sys.path
            sys.path = original_path
            
        except Exception as e:
            print(f"  Import failed: {e}")
            print(f"  Detailed error:")
            traceback.print_exc()
            
            results[dag_file] = {
                'status': 'error',
                'error': str(e),
                'traceback': traceback.format_exc()
            }
    
    print("\n" + "="*60)
    print("DAG check results summary:")
    print("="*60)
    
    success_count = 0
    for dag_file, result in results.items():
        status_label = "OK" if result['status'] == 'success' else "ERROR"
        print(f"{status_label} {dag_file}: {result['status']}")
        if result['status'] == 'success':
            success_count += 1
            print(f"   DAG ID: {result['dag_id']}")
            print(f"   Schedule: {result['schedule']}")
        else:
            print(f"   Error: {result['error']}")
    
    print(f"\nSuccess rate: {success_count}/{len(dag_files)} ({success_count/len(dag_files)*100:.1f}%)")
    
    return results

if __name__ == "__main__":
    check_dag_imports()