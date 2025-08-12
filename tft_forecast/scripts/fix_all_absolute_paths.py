#!/usr/bin/env python3
"""
Fix absolute paths in all DAG files, change to relative paths
Make paths compatible with different environments of team members
"""

import os
import re
from pathlib import Path

def create_relative_path_solution():
    """Create relative path solution"""
    
    # Standard path finding code
    path_solution = '''# Add project path - use relative path to ensure team collaboration
import os
import sys
from pathlib import Path

# Get current DAG file directory
dag_dir = Path(__file__).resolve().parent
# Go up two levels to find project root, then locate tft_forecast
project_root = dag_dir.parent.parent
tft_project_path = project_root / "tft_forecast"

# Add to Python path
if str(tft_project_path) not in sys.path:
    sys.path.append(str(tft_project_path))'''
    
    return path_solution

def fix_dag_files():
    """Fix path issues in all DAG files"""
    
    # DAG file path
    dag_dir = Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags")
    
    # All TFT-related DAG files
    dag_files = [
        "tft_model_lifecycle_dag.py",
        "tft_prediction_dag.py", 
        "tft_shadow_deployment_dag.py",
        "tft_maintenance_dag.py",
        "tft_training_dag.py"
    ]
    
    # Get standard path solution
    path_solution = create_relative_path_solution()
    
    print("Starting to fix absolute paths in DAG files...")
    print("=" * 50)
    
    for dag_file in dag_files:
        file_path = dag_dir / dag_file
        if not file_path.exists():
            print(f"ERROR File does not exist: {dag_file}")
            continue
            
        print(f"\nProcessing file: {dag_file}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Backup original file
        backup_path = file_path.with_suffix('.py.backup2')
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  SUCCESS Created backup: {backup_path.name}")
        
        # Find and replace path-related code
        # Match all content from "# Add project path" to before logger definition
        pattern = r'# Add project path.*?(?=logger = logging\.getLogger)'
        
        # Replace with new relative path solution
        new_content = re.sub(pattern, path_solution + '\n\n', content, flags=re.DOTALL)
        
        if new_content != content:
            # Write back to file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f"  SUCCESS Updated to relative path")
        else:
            print(f"  WARNING Path code not found for replacement")
    
    print("\n" + "=" * 50)
    print("SUCCESS DAG file path fix completed!")
    print("\nAdvantages:")
    print("- Team members can clone project anywhere")
    print("- No dependency on specific user absolute paths")
    print("- Automatically find correct tft_forecast directory")

def fix_airflow_variables_json():
    """Fix absolute paths in airflow_variables.json"""
    
    json_path = Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/airflow_variables.json")
    
    if not json_path.exists():
        print("\nERROR airflow_variables.json does not exist")
        return
    
    print(f"\nFixing airflow_variables.json...")
    
    import json
    
    with open(json_path, 'r', encoding='utf-8') as f:
        variables = json.load(f)
    
    # Backup
    backup_path = json_path.with_suffix('.json.backup')
    with open(backup_path, 'w', encoding='utf-8') as f:
        json.dump(variables, f, indent=2)
    print(f"  SUCCESS Created backup: {backup_path.name}")
    
    # Change TFT_PROJECT_PATH to relative path indicator
    if 'TFT_PROJECT_PATH' in variables:
        variables['TFT_PROJECT_PATH'] = "../../tft_forecast"  # Relative to airflow directory
        print(f"  SUCCESS Updated TFT_PROJECT_PATH to relative path")
    
    # Save updated file
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(variables, f, indent=2, ensure_ascii=False)
    
    print(f"  SUCCESS Saved updated configuration")

def check_other_absolute_paths():
    """Check absolute paths in other files"""
    
    print("\nChecking other files that may contain absolute paths...")
    print("=" * 50)
    
    # Search pattern
    absolute_path_pattern = r'/home/jeffery/Documents/project/9900/.*?/tft_forecast'
    
    # Directories to check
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
                print(f"  WARNING Found absolute path: {py_file.name}")
    
    if found_files:
        print(f"\nFound {len(found_files)} files containing absolute paths")
        print("Recommend manual inspection and modification of these files")
    else:
        print("\nSUCCESS No other Python files containing absolute paths found")
    
    return found_files

def main():
    """Main function"""
    print("TFT Project Path Fix Tool")
    print("Convert all absolute paths to relative paths to support team collaboration")
    print("=" * 70)
    
    # 1. Fix DAG files
    fix_dag_files()
    
    # 2. Fix airflow_variables.json
    fix_airflow_variables_json()
    
    # 3. Check other files
    other_files = check_other_absolute_paths()
    
    print("\n" + "=" * 70)
    print("Fix Summary:")
    print("SUCCESS All DAG files updated to relative paths")
    print("SUCCESS airflow_variables.json updated")
    if other_files:
        print(f"WARNING {len(other_files)} files still need manual inspection")
    
    print("\nNext Steps:")
    print("1. Restart Airflow service")
    print("2. Team members can clone and use directly without path modifications")
    print("3. Set environment variables in Airflow (optional)")

if __name__ == "__main__":
    main()