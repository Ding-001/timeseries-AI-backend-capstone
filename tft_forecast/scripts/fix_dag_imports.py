#!/usr/bin/env python3
"""
Script to fix DAG import issues
"""

import os
import sys

def add_error_handling_to_dags():
    """Add better error handling to DAG files"""
    
    dag_files = [
        "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags/tft_training_dag.py",
        "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags/tft_model_lifecycle_dag.py",
        "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags/tft_maintenance_dag.py"
    ]
    
    # Error handling prefix to add
    error_handling_prefix = '''# Error handling: ensure normal import outside Airflow environment
import os
import sys

# Add project path
TFT_PROJECT_PATH = os.environ.get('TFT_PROJECT_PATH', '/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast')
if TFT_PROJECT_PATH not in sys.path:
    sys.path.append(TFT_PROJECT_PATH)

'''
    
    for dag_file in dag_files:
        print(f"Checking file: {dag_file}")
        
        # Read current content
        with open(dag_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Find TFT_PROJECT_PATH definition location
        if 'TFT_PROJECT_PATH = Variable.get("TFT_PROJECT_PATH"' in content:
            print(f"  {dag_file} already contains path setup")
        else:
            print(f"  WARNING {dag_file} missing path setup")
        
        # Check if error handling exists
        if '# Error handling: ensure normal import outside Airflow environment' in content:
            print(f"  {dag_file} already contains error handling")
        else:
            print(f"  Adding error handling for {dag_file}")
            
            # Find sys.path.append location and add error handling before it
            lines = content.split('\n')
            
            # Find sys.path.append line
            insert_index = -1
            for i, line in enumerate(lines):
                if 'sys.path.append(TFT_PROJECT_PATH)' in line:
                    insert_index = i
                    break
            
            if insert_index > 0:
                # Insert error handling before sys.path.append
                new_lines = lines[:insert_index] + [error_handling_prefix.strip()] + lines[insert_index:]
                
                # Write back to file
                with open(dag_file, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(new_lines))
                
                print(f"  Error handling added for {dag_file}")

def check_import_issues():
    """Check specific import issues"""
    print("\nTarget Checking specific import issues...")
    
    # Check if key modules can be imported
    test_imports = [
        'data.data_loader',
        'monitoring.ops_toolkit', 
        'monitoring.system_monitor',
        'monitoring.model_manager',
        'prediction.predictor'
    ]
    
    # Set project path
    tft_path = '/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast'
    if tft_path not in sys.path:
        sys.path.append(tft_path)
    
    for module_name in test_imports:
        try:
            __import__(module_name)
            print(f"  Success {module_name}: Import successful")
        except ImportError as e:
            print(f"  Error {module_name}: Import failed - {e}")
        except Exception as e:
            print(f"  Warning {module_name}: Other error - {e}")

if __name__ == "__main__":
    print("Configuration Fix DAG import issues")
    print("="*50)
    
    add_error_handling_to_dags()
    check_import_issues()
    
    print("\nFile Fix recommendations:")
    print("1. Ensure Airflow environment variables are set correctly")
    print("2. Set TFT_PROJECT_PATH variable in Airflow Web UI")
    print("3. Restart Airflow service to reload DAG")
    print("4. Check Airflow logs for detailed error information")