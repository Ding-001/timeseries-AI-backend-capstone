#!/usr/bin/env python3
"""
Fix issue of Variable.get() being called at module top-level in DAG files.
Replace Variable.get() with os.environ.get() to avoid Airflow initialization issues.
"""

import os
import re
from pathlib import Path

def fix_dag_variable_issues():
    """Fix Variable.get() issues in DAG files"""
    
    # DAG files directory
    dag_dir = Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags")
    
    # DAG files to fix
    dag_files = [
        "tft_model_lifecycle_dag.py",
        "tft_prediction_dag.py", 
        "tft_shadow_deployment_dag.py"
    ]
    
    print("Starting to fix Variable.get() issues in DAG files...")
    print("=" * 50)
    
    for dag_file in dag_files:
        file_path = dag_dir / dag_file
        if not file_path.exists():
            print(f"File does not exist: {dag_file}")
            continue
            
        print(f"\nProcessing file: {dag_file}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Backup original file
        backup_path = file_path.with_suffix('.py.backup')
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  Created backup: {backup_path.name}")
        
        # Fix 1: for tft_model_lifecycle_dag.py, remove duplicate imports/definitions
        if dag_file == "tft_model_lifecycle_dag.py":
            # Remove the first Variable.get() call
            content = re.sub(
                r'# Add project path\nTFT_PROJECT_PATH = Variable\.get\("TFT_PROJECT_PATH".*?\)\n',
                '',
                content,
                count=1
            )
            print("  Removed duplicate Variable.get() calls")
        
        # Fix 2: for other files, replace Variable.get() with os.environ.get()
        else:
            # Replace Variable.get() with os.environ.get()
            pattern = r'TFT_PROJECT_PATH = Variable\.get\("TFT_PROJECT_PATH", default_var="([^"]+)"\)'
            replacement = r'TFT_PROJECT_PATH = os.environ.get("TFT_PROJECT_PATH", "\1")'
            
            new_content = re.sub(pattern, replacement, content)
            
            if new_content != content:
                content = new_content
                print("  [OK] Replaced Variable.get() with os.environ.get()")
            else:
                print("  [INFO] No Variable.get() found to replace")
        
        # Write back fixed content
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  [OK] Saved fixed file")
    
    print("\n" + "=" * 50)
    print("Fix completed!")
    
    # Provide suggestions for setting environment variables
    print("\nRecommendation: Set environment variables in Airflow environment:")
    print("export TFT_PROJECT_PATH=/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast")
    
    return True

if __name__ == "__main__":
    fix_dag_variable_issues()