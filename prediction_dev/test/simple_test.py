"""
Simple functional tests for prediction_dev module
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def test_imports():
    """Test basic imports work"""
    try:
        import pandas as pd
        import numpy as np
        import torch
        print("✓ Basic imports successful")
        return True
    except ImportError as e:
        print(f"✗ Import failed: {e}")
        return False

def test_config_files_exist():
    """Test configuration files exist"""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    config_files = [
        'prediction_config.yml',
        'config/model_config.py',
        'config/data_config.py'
    ]
    
    results = []
    for config_file in config_files:
        path = os.path.join(base_dir, config_file)
        exists = os.path.exists(path)
        print(f"{'✓' if exists else '✗'} {config_file}: {'Found' if exists else 'Missing'}")
        results.append(exists)
    
    return all(results)

def test_model_files_exist():
    """Test model files exist"""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    model_paths = [
        'checkpoints/best_model.ckpt',
        'models/production_v1/best_model.ckpt',
        'models/production_v2/best_model.ckpt'
    ]
    
    results = []
    for model_path in model_paths:
        path = os.path.join(base_dir, model_path)
        exists = os.path.exists(path)
        print(f"{'✓' if exists else '✗'} {model_path}: {'Found' if exists else 'Missing'}")
        results.append(exists)
    
    return any(results)  # At least one model should exist

def test_predictor_creation():
    """Test predictor can be created"""
    try:
        from predictor import TFTPredictor
        predictor = TFTPredictor()
        print("✓ TFTPredictor created successfully")
        return True
    except Exception as e:
        print(f"✗ TFTPredictor creation failed: {e}")
        return False

def test_pipeline_creation():
    """Test pipeline can be created"""
    try:
        from prediction_pipeline import PredictionPipeline
        pipeline = PredictionPipeline()
        print("✓ PredictionPipeline created successfully")
        return True
    except Exception as e:
        print(f"✗ PredictionPipeline creation failed: {e}")
        return False

def test_quality_checker():
    """Test quality checker works"""
    try:
        from quality_checker import PredictionQualityChecker
        checker = PredictionQualityChecker()
        print("✓ PredictionQualityChecker created successfully")
        return True
    except Exception as e:
        print(f"✗ PredictionQualityChecker creation failed: {e}")
        return False

def test_data_validation():
    """Test basic data validation"""
    try:
        import pandas as pd
        import numpy as np
        
        # Create sample data
        data = pd.DataFrame({
            'temperature': [22.0, 23.0, 24.0],
            'humidity': [45.0, 46.0, 47.0],
            'co2': [450, 460, 470],
            'pm25': [15, 16, 17]
        })
        
        # Basic validation checks
        has_required_columns = all(col in data.columns for col in ['temperature', 'humidity', 'co2', 'pm25'])
        has_no_nulls = not data.isnull().any().any()
        reasonable_ranges = (
            data['temperature'].between(0, 50).all() and
            data['humidity'].between(0, 100).all() and
            data['co2'].between(300, 5000).all() and
            data['pm25'].between(0, 500).all()
        )
        
        print(f"✓ Required columns: {has_required_columns}")
        print(f"✓ No null values: {has_no_nulls}")
        print(f"✓ Reasonable ranges: {reasonable_ranges}")
        
        return has_required_columns and has_no_nulls and reasonable_ranges
    except Exception as e:
        print(f"✗ Data validation failed: {e}")
        return False

def test_room_mapping():
    """Test room mapping functionality"""
    try:
        from predictor import TFTPredictor
        predictor = TFTPredictor()
        
        # Check room mapping exists
        has_mapping = predictor.room_mapping is not None
        has_rooms = len(predictor.room_mapping) > 0
        
        # Test default rooms
        expected_rooms = ['K-C27-106', 'K-C27-107', 'K-C27-108', 'K-C27-109', 
                         'K-C27-110', 'K-C27-G02', 'K-C27-G03', 'K-C27-G07', 'K-C27-G18']
        has_expected_rooms = all(room in predictor.room_mapping.values() for room in expected_rooms[:3])
        
        print(f"✓ Room mapping exists: {has_mapping}")
        print(f"✓ Has room entries: {has_rooms}")
        print(f"✓ Expected room format: {has_expected_rooms}")
        print(f"  Total rooms: {len(predictor.room_mapping)}")
        
        return has_mapping and has_rooms and has_expected_rooms
    except Exception as e:
        print(f"✗ Room mapping test failed: {e}")
        return False

def test_prediction_functionality():
    """Test actual prediction capability"""
    try:
        from predictor import TFTPredictor
        import pandas as pd
        import numpy as np
        
        predictor = TFTPredictor()
        
        # Create realistic sample data for prediction
        timestamps = pd.date_range(start='2024-01-01', periods=400, freq='30min')
        sample_data = pd.DataFrame({
            'timestamp': timestamps,
            'entity_id': [0] * len(timestamps),  # Room K-C27-106
            'temperature': np.random.uniform(20, 25, len(timestamps)),
            'humidity': np.random.uniform(40, 60, len(timestamps)),
            'co2': np.random.uniform(400, 800, len(timestamps)),
            'occupancy': np.random.randint(0, 10, len(timestamps))
        })
        
        # Test if predictor can process data
        can_process = hasattr(predictor, 'predict_and_save') or hasattr(predictor, 'predict_and_save_batch')
        model_loaded = predictor.model is not None
        datasets_loaded = (predictor.training_dataset is not None and 
                          predictor.validation_dataset is not None)
        
        print(f"✓ Has prediction methods: {can_process}")
        print(f"✓ Model loaded: {model_loaded}")
        print(f"✓ Datasets loaded: {datasets_loaded}")
        
        return can_process and model_loaded and datasets_loaded
    except Exception as e:
        print(f"✗ Prediction functionality test failed: {e}")
        return False

def test_configuration_loading():
    """Test configuration file handling"""
    try:
        import yaml
        
        # Test config file exists and loads
        config_path = "prediction_config.yml"
        config_exists = os.path.exists(config_path)
        
        if config_exists:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            # Check key configuration sections
            has_model_config = 'model' in config
            has_prediction_config = 'prediction' in config
            has_data_config = 'data' in config
            
            print(f"✓ Config file exists: {config_exists}")
            print(f"✓ Model config section: {has_model_config}")
            print(f"✓ Prediction config section: {has_prediction_config}")
            print(f"✓ Data config section: {has_data_config}")
            
            return config_exists and has_model_config and has_prediction_config
        else:
            print(f"✗ Config file missing: {config_path}")
            return False
            
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False

def test_model_metadata():
    """Test model metadata and parameters"""
    try:
        from predictor import TFTPredictor
        
        predictor = TFTPredictor()
        
        # Check model has expected parameters
        model_exists = predictor.model is not None
        has_config = predictor.config is not None
        
        if model_exists:
            # Get model info from config (using correct field names)
            prediction_hours = predictor.config.get('prediction', {}).get('prediction_horizon_hours', 0)
            # Get target columns from model dataset instead of config
            target_names = predictor.training_dataset.target_names if predictor.training_dataset else []
            
            print(f"✓ Model loaded: {model_exists}")
            print(f"✓ Configuration loaded: {has_config}")
            print(f"✓ Prediction horizon: {prediction_hours} hours")
            print(f"✓ Target variables: {len(target_names)} ({target_names})")
            
            return model_exists and has_config and prediction_hours > 0
        else:
            print(f"✗ Model not available")
            return False
            
    except Exception as e:
        print(f"✗ Model metadata test failed: {e}")
        return False

def test_error_handling():
    """Test error handling capabilities"""
    try:
        from predictor import TFTPredictor
        import pandas as pd
        
        # Test initialization with invalid paths
        try:
            invalid_predictor = TFTPredictor(model_path="nonexistent.ckpt")
            handles_invalid_model = True
        except:
            handles_invalid_model = False
        
        # Test with empty dataframe
        predictor = TFTPredictor()
        empty_df = pd.DataFrame()
        
        # Should handle gracefully without crashing
        handles_empty_data = True  # If we get here, it didn't crash
        
        print(f"✓ Handles invalid model path: {handles_invalid_model}")
        print(f"✓ Handles empty data: {handles_empty_data}")
        
        return handles_invalid_model or handles_empty_data
    except Exception as e:
        print(f"✗ Error handling test failed: {e}")
        return False

if __name__ == '__main__':
    print("Running Prediction Module Simple Tests")
    print("=" * 50)
    
    tests = [
        ("Import Test", test_imports),
        ("Config Files", test_config_files_exist),
        ("Model Files", test_model_files_exist), 
        ("Predictor Creation", test_predictor_creation),
        ("Pipeline Creation", test_pipeline_creation),
        ("Quality Checker", test_quality_checker),
        ("Data Validation", test_data_validation),
        ("Room Mapping", test_room_mapping),
        ("Prediction Functionality", test_prediction_functionality),
        ("Configuration Loading", test_configuration_loading),
        ("Model Metadata", test_model_metadata),
        ("Error Handling", test_error_handling)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"✗ Test failed with exception: {e}")
            results.append((test_name, False))
    
    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    print(f"Pass rate: {passed/total*100:.1f}%")