"""
TFT模型配置文件
基于现有成功配置，针对30天预测优化
"""

# 模型架构配置
MODEL_CONFIG = {
    "max_encoder_length": 1440,     # 60天历史 (1440小时) - 用于30天预测
    "max_prediction_length": 720,   # 30天预测 (720小时)
    "hidden_size": 128,             # 已验证的隐藏层大小
    "attention_head_size": 8,       # 注意力头数
    "dropout": 0.1,                 # 防过拟合
    "learning_rate": 3e-4,          # 稳定学习率
    "batch_size": 256,              # 适应更长序列的批处理
    "loss_function": "QuantileLoss", # 不确定性量化
    "output_size": 7,    # 7个分位数
    
    # 目标变量处理策略
    "min_variance_threshold": 1e-10,  # 最小方差阈值
    "enable_noise_injection": True,   # 是否为零方差变量添加噪声
    "noise_std": 0.001,               # 噪声标准差
    "zero_variance_targets": ["occupancy"],  # 允许添加噪声的目标变量
}

# 参数选择理由：
# - 编码器长度1440h: 60天历史能捕捉2个完整月度周期，足够预测30天
# - 预测长度720h: 30天 = 720小时（数据粒度30分钟 = 1440个时间点）
# - 批处理减小: 从512→256，因为序列长度增加4倍，避免内存不足

# 训练配置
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

# 验证配置
VALIDATION_CONFIG = {
    "validation_split": 0.2,
    "test_split": 0.1,
    "min_encoder_length": 720,  # 最小编码器长度30天
    "num_workers": 0,           # 数据加载线程数
}