"""
quick test configuration for airflow DAG validation
"""

# quick test model config
QUICK_TEST_MODEL_CONFIG = {
    "max_encoder_length": 48,      # 2 days history (was 336)
    "max_prediction_length": 24,   # 1 day prediction (was 168)
    "hidden_size": 32,             # reduced from 128
    "attention_head_size": 4,      # reduced from 8
    "dropout": 0.1,
    "learning_rate": 5e-4,         # increased for faster convergence
    "batch_size": 16,              # reduced from 64
    "loss_function": "QuantileLoss",
    "output_size": [7, 7, 7, 7],   # unchanged
}

# quick test training config
QUICK_TEST_TRAINING_CONFIG = {
    "max_epochs": 5,               # reduced from 50
    "early_stopping_patience": 3,  # reduced from 10
    "reduce_lr_patience": 2,       # reduced from 4
    "gradient_clip_val": 0.1,
    "precision": 32,
    "optimizer": "AdamW",
    "accelerator": "auto",
    "enable_progress_bar": True,
    "enable_model_summary": True,
}

# quick test data config
QUICK_TEST_DATA_CONFIG = {
    "train_days": 30,              # reduced from 90 days
    "validation_split": 0.2,       # validation ratio
    "test_split": 0.1,             # test ratio
    "min_encoder_length": 24,      # reduced from 168
    "target_columns": ["co2", "temperature", "humidity", "occupancy"],
}

# quick test prediction config
QUICK_TEST_PREDICTION_CONFIG = {
    "prediction_interval_minutes": 10,  # was 120 minutes
    "history_hours": 48,                # was 336 hours
    "enable_quality_check": True,
    "enable_db_write": True,
    "clear_existing": True,
}

# quick test airflow config
QUICK_TEST_AIRFLOW_CONFIG = {
    "training_schedule": None,           # manual trigger
    "prediction_schedule": "*/10 * * * *",  # every 10 minutes
    "maintenance_schedule": "0 */4 * * *",   # every 4 hours
    "shadow_timeout_minutes": 30,       # shadow timeout
    "lifecycle_timeout_hours": 2,       # lifecycle timeout
}

# test env vars
TEST_ENVIRONMENT_VARS = {
    "TFT_TEST_MODE": "true",
    "TFT_QUICK_TRAINING": "true",
    "TFT_MAX_EPOCHS": "5",
    "TFT_BATCH_SIZE": "16",
    "TFT_ENCODER_LENGTH": "48",
    "TFT_PREDICTION_LENGTH": "24",
}


def get_test_model_config():
    """get test model config"""
    return QUICK_TEST_MODEL_CONFIG.copy()


def get_test_training_config():
    """get test training config"""
    return QUICK_TEST_TRAINING_CONFIG.copy()


def get_test_data_config():
    """get test data config"""
    return QUICK_TEST_DATA_CONFIG.copy()


def apply_test_config():
    """apply test config to env vars"""
    import os
    for key, value in TEST_ENVIRONMENT_VARS.items():
        os.environ[key] = str(value)

    print("test config applied")
    print("config summary:")
    print(f"- encoder: {QUICK_TEST_MODEL_CONFIG['max_encoder_length']}h")
    print(f"- prediction: {QUICK_TEST_MODEL_CONFIG['max_prediction_length']}h")
    print(f"- epochs: {QUICK_TEST_TRAINING_CONFIG['max_epochs']}")
    print(f"- batch: {QUICK_TEST_MODEL_CONFIG['batch_size']}")
    print(f"- data: {QUICK_TEST_DATA_CONFIG['train_days']}d")


def restore_production_config():
    """restore production config"""
    import os

    # remove test env vars
    for key in TEST_ENVIRONMENT_VARS.keys():
        if key in os.environ:
            del os.environ[key]

    print("production config restored")


# config comparison
CONFIG_COMPARISON = {
    "parameter": ["encoder", "prediction", "epochs", "batch", "hidden", "days"],
    "production": [336, 168, 50, 64, 128, 90],
    "test": [48, 24, 5, 16, 32, 30],
    "speedup_factor": [7, 7, 10, 4, 4, 3]
}


def print_config_comparison():
    """print config comparison"""
    print("\nquick test config comparison:")
    print("=" * 60)
    print(f"{'param':<12} {'prod':<12} {'test':<12} {'speedup':<12}")
    print("-" * 60)

    for i, param in enumerate(CONFIG_COMPARISON["parameter"]):
        prod = CONFIG_COMPARISON["production"][i]
        test = CONFIG_COMPARISON["test"][i]
        speedup = CONFIG_COMPARISON["speedup_factor"][i]
        print(f"{param:<12} {prod:<12} {test:<12} {speedup}x")

    print("=" * 60)
    print("training: 14h → 15-30min")
    print("validation: 6h → 1h")


if __name__ == "__main__":
    print_config_comparison()
    apply_test_config()
