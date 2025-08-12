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

# 用于测试的环境变量
TEST_ENVIRONMENT_VARS = {
    "TFT_TEST_MODE": "true",
    "TFT_QUICK_TRAINING": "true", 
    "TFT_MAX_EPOCHS": "5",
    "TFT_BATCH_SIZE": "16",
    "TFT_ENCODER_LENGTH": "48",
    "TFT_PREDICTION_LENGTH": "24",
}

def get_test_model_config():
    """获取测试用模型配置"""
    return QUICK_TEST_MODEL_CONFIG.copy()

def get_test_training_config():
    """获取测试用训练配置"""
    return QUICK_TEST_TRAINING_CONFIG.copy()

def get_test_data_config():
    """获取测试用数据配置"""
    return QUICK_TEST_DATA_CONFIG.copy()

def apply_test_config():
    """应用测试配置到环境变量"""
    import os
    for key, value in TEST_ENVIRONMENT_VARS.items():
        os.environ[key] = str(value)
    
    print("Quick test configuration applied")
    print("Configuration summary:")
    print(f"- Encoder length: {QUICK_TEST_MODEL_CONFIG['max_encoder_length']} hours")
    print(f"- 预测长度: {QUICK_TEST_MODEL_CONFIG['max_prediction_length']}小时") 
    print(f"- 最大轮数: {QUICK_TEST_TRAINING_CONFIG['max_epochs']}")
    print(f"- 批处理大小: {QUICK_TEST_MODEL_CONFIG['batch_size']}")
    print(f"- 训练数据: {QUICK_TEST_DATA_CONFIG['train_days']}天")

def restore_production_config():
    """恢复生产配置"""
    import os
    
    # 移除测试环境变量
    for key in TEST_ENVIRONMENT_VARS.keys():
        if key in os.environ:
            del os.environ[key]
    
    print("已恢复生产配置")

# 配置对比
CONFIG_COMPARISON = {
    "parameter": ["编码器长度", "预测长度", "最大轮数", "批处理大小", "隐藏层大小", "训练天数"],
    "production": [336, 168, 50, 64, 128, 90],
    "test": [48, 24, 5, 16, 32, 30],
    "speedup_factor": [7, 7, 10, 4, 4, 3]
}

def print_config_comparison():
    """打印配置对比"""
    print("\n快速测试配置对比:")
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