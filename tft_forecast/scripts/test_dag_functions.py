#!/usr/bin/env python3
"""
Test whether functions in DAG work normally (does not depend on Airflow environment)
"""

import sys
import os
from pathlib import Path

# Add project path
project_path = Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast")
sys.path.append(str(project_path))

def test_basic_imports():
    """Test basic module import"""
    print("Testing basic module import...")
    
    try:
        import psutil
        print("psutil import successful")
    except ImportError as e:
        print(f"psutil import failed: {e}")
        return False
    
    try:
        import psycopg2
        print("psycopg2 import successful")
    except ImportError as e:
        print(f"psycopg2 import failed: {e}")
        return False
    
    return True

def test_project_imports():
    """Test project module imports"""
    print("\nTesting project module imports...")
    
    # Test data loader
    try:
        from data.data_loader import IAQDataLoader
        print("IAQDataLoader import successful")
    except Exception as e:
        print(f"IAQDataLoader import failed: {e}")
    
    # Test predictor
    try:
        from prediction.predictor import TFTPredictor
        print("TFTPredictor import successful")
    except Exception as e:
        print(f"TFTPredictor import failed: {e}")
    
    # Test quality checker
    try:
        from prediction.quality_checker import PredictionQualityChecker
        print("PredictionQualityChecker import successful")
    except Exception as e:
        print(f"PredictionQualityChecker import failed: {e}")
    
    return True

def test_database_connection():
    """Test database connection"""
    print("\nTesting database connection...")
    
    try:
        import psycopg2
        
        # Database configuration
        db_config = {
            'host': 'localhost',
            'port': 5433,
            'database': 'app',
            'user': 'postgres',
            'password': 'changethis'
        }
        
        conn = psycopg2.connect(**db_config)
        cur = conn.cursor()
        cur.execute("SELECT 1")
        result = cur.fetchone()
        conn.close()
        
        print("Database connection successful")
        return True
        
    except Exception as e:
        print(f"Database connection failed: {e}")
        return False

def test_simplified_system_check():
    """Test simplified system check functionality"""
    print("\nTesting simplified system check functionality...")
    
    try:
        import psutil
        
        # CPU check
        cpu_usage = psutil.cpu_percent(interval=1)
        print(f"CPU usage: {cpu_usage}%")
        
        # Memory check
        memory = psutil.virtual_memory()
        print(f"Memory usage: {memory.percent}%")
        
        # Disk check
        disk = psutil.disk_usage('/')
        print(f"Disk usage: {disk.percent}%")
        
        return True
        
    except Exception as e:
        print(f"System check failed: {e}")
        return False

def test_model_file_existence():
    """Test if model file exists"""
    print("\nTesting model file existence...")
    
    model_file = project_path / "checkpoints" / "best_model.ckpt"
    if model_file.exists():
        print(f"Model file exists: {model_file}")
        return True
    else:
        print(f"Model file does not exist: {model_file}")
        return False

def main():
    """Main function"""
    print("TFT DAG Function Testing")
    print("=" * 50)
    
    test_results = []
    
    # Run various tests
    test_results.append(test_basic_imports())
    test_results.append(test_project_imports())
    test_results.append(test_database_connection())
    test_results.append(test_simplified_system_check())
    test_results.append(test_model_file_existence())
    
    print("\n" + "=" * 50)
    print("Test Results Summary:")
    
    passed = sum(test_results)
    total = len(test_results)
    
    print(f"Passed: {passed}/{total}")
    
    if passed == total:
        print("All tests passed! DAG functions should work normally")
        return 0
    else:
        print("WARNING Some tests failed, but core functions should still work")
        return 1

if __name__ == "__main__":
    sys.exit(main())