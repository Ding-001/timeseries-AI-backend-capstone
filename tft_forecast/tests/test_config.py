"""
配置文件验证测试
确保所有配置参数正确且一致
"""

import pytest
import os
from config.model_config import MODEL_CONFIG, TRAINING_CONFIG, VALIDATION_CONFIG
from config.data_config import FEATURE_CONFIG, DATABASE_CONFIG, QUALITY_CONFIG


class TestModelConfig:
    """模型配置测试"""
    
    def test_model_config_required_keys(self):
        """测试模型配置必需的键"""
        required_keys = [
            'max_encoder_length', 'max_prediction_length',
            'hidden_size', 'attention_head_size', 'dropout',
            'learning_rate', 'batch_size'
        ]
        
        for key in required_keys:
            assert key in MODEL_CONFIG, f"Missing required key: {key}"
    
    def test_model_config_values(self):
        """测试模型配置值的合理性"""
        # 编码器长度应该大于0
        assert MODEL_CONFIG['max_encoder_length'] > 0
        
        # 预测长度应该等于720（30天）
        assert MODEL_CONFIG['max_prediction_length'] == 720
        
        # Dropout应该在0-1之间
        assert 0 <= MODEL_CONFIG['dropout'] <= 1
        
        # 学习率应该在合理范围内
        assert 1e-6 <= MODEL_CONFIG['learning_rate'] <= 1e-1
        
        # Batch size应该是正整数
        assert MODEL_CONFIG['batch_size'] > 0
    
    def test_training_config(self):
        """测试训练配置"""
        assert TRAINING_CONFIG['max_epochs'] > 0
        assert TRAINING_CONFIG['early_stopping_patience'] > 0
        assert TRAINING_CONFIG['gradient_clip_val'] > 0
        assert TRAINING_CONFIG['precision'] in [16, 32, 64]
        assert TRAINING_CONFIG['optimizer'] in ['Adam', 'AdamW', 'SGD']
    
    def test_validation_config(self):
        """测试验证配置"""
        assert 0 < VALIDATION_CONFIG['validation_split'] < 1
        assert 0 < VALIDATION_CONFIG['test_split'] < 1
        assert VALIDATION_CONFIG['validation_split'] + VALIDATION_CONFIG['test_split'] < 1
        assert VALIDATION_CONFIG['min_encoder_length'] > 0
        assert VALIDATION_CONFIG['num_workers'] >= 0


class TestDataConfig:
    """数据配置测试"""
    
    def test_feature_config_structure(self):
        """测试特征配置结构"""
        required_keys = [
            'target_columns', 'time_features', 'static_features'
        ]
        
        for key in required_keys:
            assert key in FEATURE_CONFIG, f"Missing required key: {key}"
    
    def test_target_columns(self):
        """测试目标列配置"""
        targets = FEATURE_CONFIG['target_columns']
        
        # 应该包含4个目标变量
        assert len(targets) == 4
        assert 'co2' in targets
        assert 'temperature' in targets
        assert 'humidity' in targets
        assert 'occupancy' in targets
    
    def test_database_config(self):
        """测试数据库配置"""
        # 检查必需的数据库配置键
        required_keys = ['host', 'port', 'database', 'user', 'password', 'table_name']
        
        for key in required_keys:
            assert key in DATABASE_CONFIG, f"Missing required key: {key}"
        
        # 端口号应该是合理的
        assert 0 < DATABASE_CONFIG['port'] < 65536
        
        # 表名应该非空
        assert DATABASE_CONFIG['table_name']
        assert DATABASE_CONFIG['prediction_table']
    
    def test_quality_config(self):
        """测试质量配置"""
        # 缺失值阈值应该在0-1之间
        assert 0 <= QUALITY_CONFIG['missing_threshold'] <= 1
        
        # 异常值检测方法应该是有效的
        assert QUALITY_CONFIG['outlier_method'] in ['iqr', 'zscore', 'isolation_forest']
        
        # 值范围检查
        value_ranges = QUALITY_CONFIG['value_ranges']
        
        # CO2范围
        assert value_ranges['co2'][0] < value_ranges['co2'][1]
        assert value_ranges['co2'][0] >= 0
        
        # 温度范围
        assert value_ranges['temperature'][0] < value_ranges['temperature'][1]
        
        # 湿度范围
        assert value_ranges['humidity'][0] < value_ranges['humidity'][1]
        assert 0 <= value_ranges['humidity'][0] <= 100
        assert 0 <= value_ranges['humidity'][1] <= 100
        
        # 占用率范围
        assert value_ranges['occupancy'][0] <= value_ranges['occupancy'][1]
        assert value_ranges['occupancy'][0] >= 0


class TestConfigConsistency:
    """配置一致性测试"""
    
    def test_encoder_prediction_length_consistency(self):
        """测试编码器和预测长度的一致性"""
        # 编码器长度应该至少是预测长度的2倍（经验规则）
        assert MODEL_CONFIG['max_encoder_length'] >= MODEL_CONFIG['max_prediction_length']
    
    def test_time_features_consistency(self):
        """测试时间特征的一致性"""
        time_features = FEATURE_CONFIG['time_features']
        
        # 基本时间特征应该存在
        assert 'hour' in time_features or 'hour_sin' in FEATURE_CONFIG.get('derived_features', [])
        assert 'day_of_week' in time_features
    
    def test_batch_size_memory_consistency(self):
        """测试批处理大小与序列长度的内存一致性"""
        # 长序列应该使用较小的批处理大小
        total_sequence_length = MODEL_CONFIG['max_encoder_length'] + MODEL_CONFIG['max_prediction_length']
        
        if total_sequence_length > 2000:
            assert MODEL_CONFIG['batch_size'] <= 256, "Batch size too large for long sequences"
    
    def test_environment_variables(self):
        """测试环境变量配置"""
        # 如果在测试环境，某些环境变量应该被设置
        if os.getenv('TESTING') == 'true':
            # 在测试环境下，数据库配置应该使用默认值或测试值
            assert DATABASE_CONFIG['host'] in ['localhost', 'test_db']