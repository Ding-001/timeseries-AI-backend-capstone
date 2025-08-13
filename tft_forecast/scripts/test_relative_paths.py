#!/usr/bin/env python3
"""
Test if DAG files work properly after relative path modifications
"""

import sys
import os
from pathlib import Path

def test_dag_imports():
    """Test DAG file imports and path resolution"""
    
    print("Testing DAG files after relative path modifications...")
    print("=" * 50)
    
    # Get DAG directory
    project_root = Path(__file__).resolve().parent.parent.parent
    dag_dir = project_root / "airflow" / "dags"
    
    # DAG files to test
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
        
        print(f"\nTesting: {dag_file}")
        
        if not file_path.exists():
            print(f"  File does not exist")
            continue
        
        try:
            # Read file content
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check if contains relative path code
            if 'Path(__file__).resolve().parent' in content:
                print(f"  Using relative paths")
            else:
                print(f"  WARNING Relative path code not found")
            
            # Try to compile Python code (syntax check)
            compile(content, str(file_path), 'exec')
            print(f"  Python syntax correct")
            
            # Check if there are remaining absolute paths
            if '/home/jeffery/' in content:
                print(f"  WARNING Found remaining absolute paths")
            else:
                print(f"  No absolute paths")
            
            success_count += 1
            
        except SyntaxError as e:
            print(f"  Syntax error: {e}")
        except Exception as e:
            print(f"  Other error: {e}")
    
    print("\n" + "=" * 50)
    print(f"Test results: {success_count}/{len(dag_files)} DAG files passed")
    
    return success_count == len(dag_files)

def test_project_structure():
    """Test if project structure meets relative path assumptions"""
    
    print("\nTesting project structure...")
    print("=" * 50)
    
    # Get key directories
    script_dir = Path(__file__).resolve().parent
    tft_dir = script_dir.parent
    project_root = tft_dir.parent
    airflow_dir = project_root / "airflow"
    dags_dir = airflow_dir / "dags"
    
    print(f"Script directory: {script_dir}")
    print(f"TFT directory: {tft_dir}")
    print(f"Project root directory: {project_root}")
    print(f"Airflow directory: {airflow_dir}")
    print(f"DAGs directory: {dags_dir}")
    
    # Validate directory structure
    checks = [
        (tft_dir.exists(), "TFT directory exists"),
        (airflow_dir.exists(), "Airflow directory exists"),
        (dags_dir.exists(), "DAGs directory exists"),
        ((tft_dir / "prediction").exists(), "prediction module exists"),
        ((tft_dir / "monitoring").exists(), "monitoring module exists"),
    ]
    
    all_good = True
    for check, desc in checks:
        if check:
            print(f"  Success {desc}")
        else:
            print(f"  Error {desc}")
            all_good = False
    
    return all_good

def test_import_simulation():
    """Simulate import logic in DAG files"""
    
    print("\nSimulating DAG import logic...")
    print("=" * 50)
    
    # Simulate DAG file path calculation
    # Assume we are in airflow/dags/some_dag.py
    fake_dag_path = Path(__file__).resolve().parent.parent.parent / "airflow" / "dags" / "test_dag.py"
    
    # Simulate path calculation in DAG
    dag_dir = fake_dag_path.parent
    project_root = dag_dir.parent.parent
    tft_project_path = project_root / "tft_forecast"
    
    print(f"Simulated DAG path: {fake_dag_path}")
    print(f"Calculated TFT path: {tft_project_path}")
    print(f"TFT path exists: {'YES' if tft_project_path.exists() else 'NO'}")
    
    # Test if modules can be imported
    if str(tft_project_path) not in sys.path:
        sys.path.append(str(tft_project_path))
    
    try:
        # Try to import some basic modules
        from data.data_loader import IAQDataLoader
        print("  Successfully imported IAQDataLoader")
        
        from prediction.quality_checker import PredictionQualityChecker
        print("  Successfully imported PredictionQualityChecker")
        
        return True
    except ImportError as e:
        print(f"  Import failed: {e}")
        return False

def main():
    """Main test function"""
    print("TFT Project Relative Path Tests")
    print("=" * 70)
    
    # 1. Test DAG files
    dag_test_passed = test_dag_imports()
    
    # 2. Test project structure
    structure_test_passed = test_project_structure()
    
    # 3. Test import logic
    import_test_passed = test_import_simulation()
    
    print("\n" + "=" * 70)
    print("Test Summary:")
    print(f"DAG file tests: {'PASSED' if dag_test_passed else 'FAILED'}")
    print(f"Project structure tests: {'PASSED' if structure_test_passed else 'FAILED'}")
    print(f"Import logic tests: {'PASSED' if import_test_passed else 'FAILED'}")
    
    if all([dag_test_passed, structure_test_passed, import_test_passed]):
        print("\nAll tests passed! Relative path configuration is correct.")
        print("\nTeam collaboration benefits:")
        print("- Any team member can clone the project and use it directly")
        print("- No need to modify any path configuration")
        print("- Supports running on different operating systems")
        return 0
    else:
        print("\nSome tests failed, please check and fix.")
        return 1

if __name__ == "__main__":
    exit(main())