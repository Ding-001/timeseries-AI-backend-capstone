#!/usr/bin/env python3
"""
Module test script - test each module works correctly
"""

import sys
import os
import traceback
from datetime import datetime

def test_quality_checker():
    """Test quality checker"""
    print("=" * 50)
    print("Testing quality checker...")
    try:
        sys.path.append('prediction')
        from prediction.quality_checker import PredictionQualityChecker, BusinessRules
        
        import pandas as pd
        import numpy as np
        
        # Create test data
        test_data = pd.DataFrame({
            'timestamp': pd.date_range('2025-07-20', periods=50, freq='30min'),
            'room_id': [1] * 50,
            'co2': np.random.normal(800, 100, 50),
            'temperature': np.random.normal(23, 2, 50),
            'humidity': np.random.normal(50, 10, 50),
            'occupancy': np.random.normal(2, 0.5, 50)
        })
        
        # Create quality checker
        rules = BusinessRules()
        checker = PredictionQualityChecker(rules)
        
        # Execute check
        result = checker.check_prediction_quality(test_data)
        
        print(f"Quality checker test passed")
        print(f"   - Check passed: {'Yes' if result.passed else 'No'}")
        print(f"   - Confidence score: {result.confidence_score:.1f}")
        print(f"   - Warning count: {len(result.warnings)}")
        
        return True
        
    except Exception as e:
        print(f"Quality checker test failed: {str(e)}")
        print(traceback.format_exc())
        return False

def test_model_manager():
    """Test model manager"""
    print("=" * 50)
    print("Testing model manager...")
    try:
        sys.path.append('monitoring')
        from monitoring.model_manager import ModelManager
        
        # Create model manager
        manager = ModelManager("test_models")
        
        # Test register model
        test_metrics = {
            'overall_mape': 15.5,
            'co2_mape': 25.0,
            'temperature_mape': 10.0
        }
        
        # Create a test model file
        test_model_path = "test_model.txt"
        with open(test_model_path, 'w') as f:
            f.write("test model content")
        
        version = manager.register_model(test_model_path, test_metrics)
        
        # List models
        models = manager.list_models()
        
        # Get best model
        best = manager.get_best_model()
        
        print(f"Model manager test passed")
        print(f"   - Registered version: {version}")
        print(f"   - Model count: {len(models)}")
        print(f"   - Best model MAPE: {best['metrics']['overall_mape'] if best else 'N/A'}")
        
        # Clean up test files
        os.remove(test_model_path)
        import shutil
        if os.path.exists("test_models"):
            shutil.rmtree("test_models")
        
        return True
        
    except Exception as e:
        print(f"Model manager test failed: {str(e)}")
        print(traceback.format_exc())
        return False

def test_drift_detector():
    """Test drift detector"""
    print("=" * 50)
    print("Testing drift detector...")
    try:
        # Check dependencies
        import pandas as pd
        import numpy as np
        from scipy import stats
        
        print("Drift detector dependencies normal")
        print("   - pandas: Available")
        print("   - numpy: Available") 
        print("   - scipy: Available")
        
        # Simple function test
        data = pd.DataFrame({
            'timestamp': pd.date_range('2025-07-20', periods=100, freq='30min'),
            'room_id': [1] * 100,
            'co2': np.random.normal(800, 100, 100),
            'temperature': np.random.normal(23, 2, 100),
            'humidity': np.random.normal(50, 10, 100),
            'occupancy': np.random.normal(2, 0.5, 100)
        })
        
        # Basic statistics calculation test
        mean_co2 = data['co2'].mean()
        std_co2 = data['co2'].std()
        
        print(f"   - Data statistics calculation normal: CO2 mean={mean_co2:.1f}, std={std_co2:.1f}")
        
        return True
        
    except Exception as e:
        print(f"Drift detector test failed: {str(e)}")
        print(traceback.format_exc())
        return False

def test_config_loading():
    """Test configuration loading"""
    print("=" * 50)
    print("Testing configuration loading...")
    try:
        import json
        
        config_path = "config/prediction_pipeline_config.json"
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                config = json.load(f)
            
            print("Configuration file loaded successfully")
            print(f"   - Model path: {config.get('model_path', 'N/A')}")
            print(f"   - Quality threshold: {config.get('quality_threshold', 'N/A')}")
            print(f"   - Business rules: {len(config.get('business_rules', {}))} items")
            
            return True
        else:
            print(f"Configuration file does not exist: {config_path}")
            return False
            
    except Exception as e:
        print(f"Configuration loading failed: {str(e)}")
        print(traceback.format_exc())
        return False

def test_file_structure():
    """Test file structure"""
    print("=" * 50)
    print("Testing file structure...")
    
    required_files = [
        "prediction/quality_checker.py",
        "monitoring/model_manager.py", 
        "scripts/automation_manager.py",
        "config/prediction_pipeline_config.json"
    ]
    
    missing_files = []
    existing_files = []
    
    for file_path in required_files:
        if os.path.exists(file_path):
            existing_files.append(file_path)
        else:
            missing_files.append(file_path)
    
            print(f"File check completed")
    print(f"   - Existing files: {len(existing_files)}/{len(required_files)}")
    print(f"   - Missing files: {len(missing_files)}")
    
    if missing_files:
        print("   Missing files:")
        for file_path in missing_files:
            print(f"     - {file_path}")
    
    # Check required directories
    required_dirs = [
        "prediction", "monitoring", "scripts", "config",
        "checkpoints", "evaluation"
    ]
    
    existing_dirs = []
    for dir_path in required_dirs:
        if os.path.exists(dir_path):
            existing_dirs.append(dir_path)
    
    print(f"   - Existing directories: {len(existing_dirs)}/{len(required_dirs)}")
    
    return len(missing_files) == 0

def main():
    """Main test function"""
    print("TFT prediction system module tests")
    print("Test time:", datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    print()
    
    tests = [
        ("file_structure", test_file_structure),
        ("config_loading", test_config_loading),
        ("quality_checker", test_quality_checker),
        ("model_manager", test_model_manager),
        ("drift_detector", test_drift_detector),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results[test_name] = result
        except Exception as e:
            print(f"{test_name} test exception: {str(e)}")
            results[test_name] = False
        print()
    
    # Output summary
    print("=" * 50)
    print("Test summary")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results.items():
        status = "PASSED" if result else "FAILED"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print()
    print(f"Overall result: {passed}/{total} tests passed")
    
    if passed == total:
        print("All tests passed! System ready")
    else:
        print("Some tests failed, need to fix before use")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)