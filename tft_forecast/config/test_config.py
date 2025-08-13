"""
Quick test configuration
Small parameter configuration for validating Airflow DAG workflows
"""

# Quick test model configuration
QUICK_TEST_MODEL_CONFIG = {
    "max_encoder_length": 48,      # 2 days history (48 hours) - originally 336 hours
    "max_prediction_length": 24,   # 1 day prediction (24 hours) - originally 168 hours  
    "hidden_size": 32,             # Hidden layer size reduced - originally 128
    "attention_head_size": 4,      # Attention head count reduced - originally 8
    "dropout": 0.1,
    "learning_rate": 5e-4,         # Learning rate slightly increased for faster convergence
    "batch_size": 16,              # Batch size reduced - originally 64
    "loss_function": "QuantileLoss",
    "output_size": [7, 7, 7, 7],   # Keep unchanged
}

# Quick test training configuration
QUICK_TEST_TRAINING_CONFIG = {
    "max_epochs": 5,               # Maximum epochs greatly reduced - originally 50
    "early_stopping_patience": 3,  # Early stopping patience reduced - originally 10
    "reduce_lr_patience": 2,       # Learning rate reduction patience - originally 4
    "gradient_clip_val": 0.1,
    "precision": 32,
    "optimizer": "AdamW",
    "accelerator": "auto",
    "enable_progress_bar": True,
    "enable_model_summary": True,
}

# Quick test data configuration
QUICK_TEST_DATA_CONFIG = {
    "train_days": 30,              # Training data days reduced - originally 90 days
    "validation_split": 0.2,       # Validation set proportion
    "test_split": 0.1,             # Test set proportion
    "min_encoder_length": 24,      # Minimum encoder length - originally 168
    "target_columns": ["co2", "temperature", "humidity", "occupancy"],
}

# Quick test prediction configuration  
QUICK_TEST_PREDICTION_CONFIG = {
    "prediction_interval_minutes": 10,  # Prediction interval - originally 120 minutes
    "history_hours": 48,                # Historical data hours - originally 336 hours
    "enable_quality_check": True,
    "enable_db_write": True,
    "clear_existing": True,
}

# Quick test Airflow configuration
QUICK_TEST_AIRFLOW_CONFIG = {
    "training_schedule": None,           # Manually trigger training DAG
    "prediction_schedule": "*/10 * * * *",  # Run prediction DAG every 10 minutes
    "maintenance_schedule": "0 */4 * * *",   # Run maintenance DAG every 4 hours
    "shadow_timeout_minutes": 30,       # Shadow deployment timeout
    "lifecycle_timeout_hours": 2,       # Lifecycle timeout
}

# Environment variables for testing
TEST_ENVIRONMENT_VARS = {
    "TFT_TEST_MODE": "true",
    "TFT_QUICK_TRAINING": "true", 
    "TFT_MAX_EPOCHS": "5",
    "TFT_BATCH_SIZE": "16",
    "TFT_ENCODER_LENGTH": "48",
    "TFT_PREDICTION_LENGTH": "24",
}

def get_test_model_config():
    """Get model config for testing"""
    return QUICK_TEST_MODEL_CONFIG.copy()

def get_test_training_config():
    """Get training config for testing"""
    return QUICK_TEST_TRAINING_CONFIG.copy()

def get_test_data_config():
    """Get data config for testing"""
    return QUICK_TEST_DATA_CONFIG.copy()

def apply_test_config():
    """Apply test config to environment variables"""
    import os
    for key, value in TEST_ENVIRONMENT_VARS.items():
        os.environ[key] = str(value)
    
    print("Quick test configuration applied")
    print("Configuration summary:")
    print(f"- Encoder length: {QUICK_TEST_MODEL_CONFIG['max_encoder_length']} hours")
    print(f"- Prediction length: {QUICK_TEST_MODEL_CONFIG['max_prediction_length']} hours") 
    print(f"- Max epochs: {QUICK_TEST_TRAINING_CONFIG['max_epochs']}")
    print(f"- Batch size: {QUICK_TEST_MODEL_CONFIG['batch_size']}")
    print(f"- Training data: {QUICK_TEST_DATA_CONFIG['train_days']} days")

def restore_production_config():
    """Restore production config"""
    import os
    
    # Remove test environment variables
    for key in TEST_ENVIRONMENT_VARS.keys():
        if key in os.environ:
            del os.environ[key]
    
    print("Production config restored")

# Configuration comparison
CONFIG_COMPARISON = {
    "parameter": ["Encoder Length", "Prediction Length", "Max Epochs", "Batch Size", "Hidden Size", "Training Days"],
    "production": [336, 168, 50, 64, 128, 90],
    "test": [48, 24, 5, 16, 32, 30],
    "speedup_factor": [7, 7, 10, 4, 4, 3]
}

def print_config_comparison():
    """Print configuration comparison"""
    print("\nQuick Test Configuration Comparison:")
    print("=" * 60)
    print(f"{'Parameter':<12} {'Production':<12} {'Test':<12} {'Speedup':<12}")
    print("-" * 60)
    
    for i, param in enumerate(CONFIG_COMPARISON["parameter"]):
        prod = CONFIG_COMPARISON["production"][i]
        test = CONFIG_COMPARISON["test"][i]
        speedup = CONFIG_COMPARISON["speedup_factor"][i]
        print(f"{param:<12} {prod:<12} {test:<12} {speedup}x")
    
    print("=" * 60)
    print("Estimated training time: Production 14 hours → Test 15-30 minutes")
    print("Estimated total validation time: Production 6 hours → Test 1 hour")

if __name__ == "__main__":
    print_config_comparison()
    apply_test_config()