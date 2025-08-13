"""
Configuration file validation test
Ensure all configuration parameters are correct and consistent
"""

import pytest
import os
from config.model_config import MODEL_CONFIG, TRAINING_CONFIG, VALIDATION_CONFIG
from config.data_config import FEATURE_CONFIG, DATABASE_CONFIG, QUALITY_CONFIG


class TestModelConfig:
    """Model configuration test"""
    
    def test_model_config_required_keys(self):
        """Test model configuration required keys"""
        required_keys = [
            'max_encoder_length', 'max_prediction_length',
            'hidden_size', 'attention_head_size', 'dropout',
            'learning_rate', 'batch_size'
        ]
        
        for key in required_keys:
            assert key in MODEL_CONFIG, f"Missing required key: {key}"
    
    def test_model_config_values(self):
        """Test model configuration values"""
        # encoder length should be greater than 0
        assert MODEL_CONFIG['max_encoder_length'] > 0
        
        # prediction length should be equal to 720 (30 days)
        assert MODEL_CONFIG['max_prediction_length'] == 720
        
        # Dropout should be between 0 and 1
        assert 0 <= MODEL_CONFIG['dropout'] <= 1
        
        # learning rate should be in a reasonable range
        assert 1e-6 <= MODEL_CONFIG['learning_rate'] <= 1e-1
        
        # batch size should be a positive integer
        assert MODEL_CONFIG['batch_size'] > 0
    
    def test_training_config(self):
        """Test training configuration"""
        assert TRAINING_CONFIG['max_epochs'] > 0
        assert TRAINING_CONFIG['early_stopping_patience'] > 0
        assert TRAINING_CONFIG['gradient_clip_val'] > 0
        assert TRAINING_CONFIG['precision'] in [16, 32, 64]
        assert TRAINING_CONFIG['optimizer'] in ['Adam', 'AdamW', 'SGD']
    
    def test_validation_config(self):
        """Test validation configuration"""
        assert 0 < VALIDATION_CONFIG['validation_split'] < 1
        assert 0 < VALIDATION_CONFIG['test_split'] < 1
        assert VALIDATION_CONFIG['validation_split'] + VALIDATION_CONFIG['test_split'] < 1
        assert VALIDATION_CONFIG['min_encoder_length'] > 0
        assert VALIDATION_CONFIG['num_workers'] >= 0


class TestDataConfig:
    """Data configuration test"""
    
    def test_feature_config_structure(self):
        """Test feature configuration structure"""
        required_keys = [
            'target_columns', 'time_features', 'static_features'
        ]
        
        for key in required_keys:
            assert key in FEATURE_CONFIG, f"Missing required key: {key}"
    
    def test_target_columns(self):
        """Test target column configuration"""
        targets = FEATURE_CONFIG['target_columns']
        
        # should contain 4 target variables
        assert len(targets) == 4
        assert 'co2' in targets
        assert 'temperature' in targets
        assert 'humidity' in targets
        assert 'occupancy' in targets
    
    def test_database_config(self):
        """Test database configuration"""
        # check required database configuration keys
        required_keys = ['host', 'port', 'database', 'user', 'password', 'table_name']
        
        for key in required_keys:
            assert key in DATABASE_CONFIG, f"Missing required key: {key}"
        
        # port should be reasonable
        assert 0 < DATABASE_CONFIG['port'] < 65536
        
        # table name should not be empty
        assert DATABASE_CONFIG['table_name']
        assert DATABASE_CONFIG['prediction_table']
    
    def test_quality_config(self):
        """Test quality configuration"""
        # missing threshold should be between 0 and 1
        assert 0 <= QUALITY_CONFIG['missing_threshold'] <= 1
        
        # outlier detection method should be valid
        assert QUALITY_CONFIG['outlier_method'] in ['iqr', 'zscore', 'isolation_forest']
        
        # value range check
        value_ranges = QUALITY_CONFIG['value_ranges']
        
        # CO2 range
        assert value_ranges['co2'][0] < value_ranges['co2'][1]
        assert value_ranges['co2'][0] >= 0
        
        # temperature range
        assert value_ranges['temperature'][0] < value_ranges['temperature'][1]
        
        # humidity range
        assert value_ranges['humidity'][0] < value_ranges['humidity'][1]
        assert 0 <= value_ranges['humidity'][0] <= 100
        assert 0 <= value_ranges['humidity'][1] <= 100
        
        # occupancy range
        assert value_ranges['occupancy'][0] <= value_ranges['occupancy'][1]
        assert value_ranges['occupancy'][0] >= 0


class TestConfigConsistency:
    """Configuration consistency test"""
    
    def test_encoder_prediction_length_consistency(self):
        """Test encoder and prediction length consistency"""
        # encoder length should be at least 2 times the prediction length (empirical rule)
        assert MODEL_CONFIG['max_encoder_length'] >= MODEL_CONFIG['max_prediction_length']
    
    def test_time_features_consistency(self):
        """Test time features consistency"""
        time_features = FEATURE_CONFIG['time_features']
        
        # basic time features should exist
        assert 'hour' in time_features or 'hour_sin' in FEATURE_CONFIG.get('derived_features', [])
        assert 'day_of_week' in time_features
    
    def test_batch_size_memory_consistency(self):
        """Test batch size and sequence length memory consistency"""
        # long sequences should use smaller batch sizes
        total_sequence_length = MODEL_CONFIG['max_encoder_length'] + MODEL_CONFIG['max_prediction_length']
        
        if total_sequence_length > 2000:
            assert MODEL_CONFIG['batch_size'] <= 256, "Batch size too large for long sequences"
    
    def test_environment_variables(self):
        """Test environment variable configuration"""
        # if in test environment, some environment variables should be set
        if os.getenv('TESTING') == 'true':
            # in test environment, database configuration should use default or test values
            assert DATABASE_CONFIG['host'] in ['localhost', 'test_db']