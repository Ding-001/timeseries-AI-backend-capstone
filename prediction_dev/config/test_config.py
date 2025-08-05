"""
快速测试配置
用于验证Airflow DAG流程的小参数配置
"""

# 快速测试的模型配置
QUICK_TEST_MODEL_CONFIG = {
    "max_encoder_length": 48,      # 2天历史 (48小时) - 原来336小时
    "max_prediction_length": 24,   # 1天预测 (24小时) - 原来168小时  
    "hidden_size": 32,             # 隐藏层大小减小 - 原来128
    "attention_head_size": 4,      # 注意力头数减少 - 原来8
    "dropout": 0.1,
    "learning_rate": 5e-4,         # 学习率稍微提高以加快收敛
    "batch_size": 16,              # 批处理大小减小 - 原来64
    "loss_function": "QuantileLoss",
    "output_size": [7, 7, 7, 7],   # 保持不变
}

# 快速测试的训练配置
QUICK_TEST_TRAINING_CONFIG = {
    "max_epochs": 5,               # 最大轮数大幅减少 - 原来50
    "early_stopping_patience": 3,  # 早停耐心减少 - 原来10
    "reduce_lr_patience": 2,       # 学习率减少耐心 - 原来4
    "gradient_clip_val": 0.1,
    "precision": 32,
    "optimizer": "AdamW",
    "accelerator": "auto",
    "enable_progress_bar": True,
    "enable_model_summary": True,
}

# 快速测试的数据配置
QUICK_TEST_DATA_CONFIG = {
    "train_days": 30,              # 训练数据天数减少 - 原来90天
    "validation_split": 0.2,       # 验证集比例
    "test_split": 0.1,             # 测试集比例
    "min_encoder_length": 24,      # 最小编码器长度 - 原来168
    "target_columns": ["co2", "temperature", "humidity", "occupancy"],
}

# 快速测试的预测配置  
QUICK_TEST_PREDICTION_CONFIG = {
    "prediction_interval_minutes": 10,  # 预测间隔 - 原来120分钟
    "history_hours": 48,                # 历史数据小时数 - 原来336小时
    "enable_quality_check": True,
    "enable_db_write": True,
    "clear_existing": True,
}

# 快速测试的Airflow配置
QUICK_TEST_AIRFLOW_CONFIG = {
    "training_schedule": None,           # 手动触发训练DAG
    "prediction_schedule": "*/10 * * * *",  # 每10分钟运行预测DAG
    "maintenance_schedule": "0 */4 * * *",   # 每4小时运行维护DAG
    "shadow_timeout_minutes": 30,       # Shadow部署超时时间
    "lifecycle_timeout_hours": 2,       # 生命周期超时时间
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
    
    print("快速测试配置已应用")
    print("配置概要:")
    print(f"- 编码器长度: {QUICK_TEST_MODEL_CONFIG['max_encoder_length']}小时")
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
    print(f"{'参数':<12} {'生产配置':<12} {'测试配置':<12} {'加速倍数':<12}")
    print("-" * 60)
    
    for i, param in enumerate(CONFIG_COMPARISON["parameter"]):
        prod = CONFIG_COMPARISON["production"][i]
        test = CONFIG_COMPARISON["test"][i]
        speedup = CONFIG_COMPARISON["speedup_factor"][i]
        print(f"{param:<12} {prod:<12} {test:<12} {speedup}x")
    
    print("=" * 60)
    print("预计训练时间: 生产14小时 → 测试15-30分钟")
    print("预计总验证时间: 生产6小时 → 测试1小时")

if __name__ == "__main__":
    print_config_comparison()
    apply_test_config()