"""
TFT Model Configuration
Based on existing successful config, optimized for 30-day prediction
"""

# Model architecture config
MODEL_CONFIG = {
    "max_encoder_length": 1440,     # 60 days history (1440 hours) - for 30-day prediction
    "max_prediction_length": 720,   # 30-day prediction (720 hours)
    "hidden_size": 128,             # verified hidden layer size
    "attention_head_size": 8,       # attention head count
    "dropout": 0.1,                 # prevent overfitting
    "learning_rate": 3e-4,          # stable learning rate
    "batch_size": 256,              # batch processing for longer sequences
    "loss_function": "QuantileLoss", # uncertainty quantification
    "output_size": 7,    # 7 quantiles
    
    # target variable processing strategy
    "min_variance_threshold": 1e-10,  # min variance threshold
    "enable_noise_injection": True,   # whether to add noise to zero variance vars
    "noise_std": 0.001,               # noise standard deviation
    "zero_variance_targets": ["occupancy"],  # target vars that allow noise injection
}

# Parameter selection rationale:
# - Encoder length 1440h: 60-day history captures 2 complete monthly cycles, enough for 30-day prediction
# - Prediction length 720h: 30 days = 720 hours (data granularity 30min = 1440 time points)
# - Batch size reduced: from 512->256, sequence length increased 4x, avoid memory issues

# Training config
TRAINING_CONFIG = {
    "max_epochs": 200,
    "early_stopping_patience": 10,
    "reduce_lr_patience": 4,
    "gradient_clip_val": 0.1,
    "precision": 32,
    "optimizer": "AdamW",
    "reduce_on_plateau_reduction": 2.0,
    "reduce_on_plateau_min_lr": 1e-05,
    "weight_decay": 0.0,
}

# Validation config
VALIDATION_CONFIG = {
    "validation_split": 0.2,
    "test_split": 0.1,
    "min_encoder_length": 720,  # min encoder length 30 days
    "num_workers": 0,           # data loading thread count
}