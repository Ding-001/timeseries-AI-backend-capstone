#!/usr/bin/env python3
"""
Simple DAG syntax validation script, does not depend on Airflow runtime environment
"""

import ast
import sys
import os
from pathlib import Path

def validate_python_syntax(file_path):
    """Validate Python file syntax"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            source = f.read()
        
        # Compile and check syntax
        ast.parse(source)
        return True, None
    except SyntaxError as e:
        return False, f"Syntax error: {e}"
    except Exception as e:
        return False, f"Other error: {e}"

def main():
    """Main function"""
    # DAG file path
    dag_dir = Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags")
    
    # DAG files to validate
    dag_files = [
        "tft_prediction_dag.py",
        "tft_training_dag.py", 
        "tft_model_lifecycle_dag.py",
        "tft_shadow_deployment_dag.py",
        "tft_maintenance_dag.py"
    ]
    
    print("Starting DAG file syntax validation...")
    print("=" * 50)
    
    all_valid = True
    
    for dag_file in dag_files:
        file_path = dag_dir / dag_file
        if file_path.exists():
            valid, error = validate_python_syntax(file_path)
            status = "PASS" if valid else "FAIL"
            print(f"{dag_file}: {status}")
            if error:
                print(f"  Error details: {error}")
                all_valid = False
        else:
            print(f"{dag_file}: WARNING - File does not exist")
            all_valid = False
    
    print("=" * 50)
    if all_valid:
        print("All DAG files syntax validation passed!")
        return 0
    else:
        print("Syntax errors or missing files exist")
        return 1

if __name__ == "__main__":
    sys.exit(main())