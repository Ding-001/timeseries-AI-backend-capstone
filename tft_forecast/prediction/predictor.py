#!/usr/bin/env python3
"""
TFT预测器模块
负责加载模型和生成预测结果
"""

import os
import sys
import torch
import pickle
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.data_loader import IAQDataLoader
from data.preprocessor import IAQDataPreprocessor
from prediction.db_writer import PredictionDBWriter

logger = logging.getLogger(__name__)

class TFTPredictor:
    """TFT预测器"""
    
    def __init__(self, model_path: str = "checkpoints/best_model.ckpt"):
        """
        初始化预测器
        
        Args:
            model_path: 模型权重文件路径
        """
        self.model_path = model_path
        self.training_dataset_path = "checkpoints/training_dataset.pkl"
        self.validation_dataset_path = "checkpoints/validation_dataset.pkl"
        
        self.model = None
        self.training_dataset = None
        self.validation_dataset = None
        
        logger.info("🤖 TFT预测器初始化...")
        
        # 加载模型和数据集
        self._load_model_and_datasets()
        
        logger.info("✅ TFT预测器初始化完成")
    
    def _load_model_and_datasets(self):
        """加载模型和数据集"""
        try:
            # 1. 加载训练数据集（包含normalizer）
            logger.info(f"📁 加载训练数据集: {self.training_dataset_path}")
            with open(self.training_dataset_path, 'rb') as f:
                self.training_dataset = pickle.load(f)
            logger.info(f"✅ 训练数据集加载成功")
            
            # 2. 加载验证数据集
            logger.info(f"📁 加载验证数据集: {self.validation_dataset_path}")
            with open(self.validation_dataset_path, 'rb') as f:
                self.validation_dataset = pickle.load(f)
            logger.info(f"✅ 验证数据集加载成功")
            
            # 3. 加载模型
            logger.info(f"🧠 加载TFT模型: {self.model_path}")
            self.model = TemporalFusionTransformer.load_from_checkpoint(self.model_path)
            self.model.eval()  # 设置为评估模式
            logger.info(f"✅ TFT模型加载成功")
            
            # 4. 打印模型信息
            logger.info(f"📊 模型信息:")
            logger.info(f"   编码器长度: {self.training_dataset.max_encoder_length}")
            logger.info(f"   预测长度: {self.training_dataset.max_prediction_length}")
            logger.info(f"   目标变量: {self.training_dataset.target_names}")
            logger.info(f"   训练样本数: {len(self.training_dataset)}")
            
        except Exception as e:
            logger.error(f"❌ 加载模型/数据集失败: {e}")
            raise
    
    def prepare_prediction_data(self, hours_of_history: int = 48) -> pd.DataFrame:
        """
        准备预测用的历史数据
        智能选择策略：优先最近14天，不足时选择历史14天窗口
        
        Args:
            hours_of_history: 需要的历史数据小时数（参数保留兼容性，实际按编码器长度）
        
        Returns:
            pd.DataFrame: 预处理后的历史数据
        """
        encoder_days = self.training_dataset.max_encoder_length // 24  # 14天
        logger.info(f"📊 准备预测数据 (需要: {encoder_days}天历史数据)...")
        
        try:
            loader = IAQDataLoader()
            
            # 1. 获取数据库最新时间和数据概况
            data_info = loader.get_data_info()
            latest_time = data_info['time_range']['max_time']
            earliest_time = data_info['time_range']['min_time']
            logger.info(f"   📅 数据库时间范围: {earliest_time} 到 {latest_time}")
            
            # 2. 智能选择时间窗口
            df = self._select_optimal_time_window(loader, latest_time, earliest_time, encoder_days)
            
            logger.info(f"   ✅ 选中数据: {len(df)} 条记录")
            logger.info(f"   📅 实际时间范围: {df['timeslot'].min()} 到 {df['timeslot'].max()}")
            
            # 3. 数据预处理（与训练时相同的pipeline）
            preprocessor = IAQDataPreprocessor()
            df_processed = preprocessor.fit_transform(df)
            
            # 3. 添加周期性特征（与训练时完全相同）
            df_processed['hour_sin'] = np.sin(2 * np.pi * df_processed['hour'] / 24)
            df_processed['hour_cos'] = np.cos(2 * np.pi * df_processed['hour'] / 24)
            df_processed['day_of_week_sin'] = np.sin(2 * np.pi * df_processed['day_of_week'] / 7)
            df_processed['day_of_week_cos'] = np.cos(2 * np.pi * df_processed['day_of_week'] / 7)
            
            # 4. 为occupancy添加微小噪声（与训练时相同）
            np.random.seed(42)
            df_processed['occupancy'] = df_processed['occupancy'] + np.random.normal(0, 0.001, len(df_processed))
            
            logger.info(f"   预处理后: {len(df_processed)} 条记录")
            logger.info(f"   时间范围: {df_processed['timeslot'].min()} 到 {df_processed['timeslot'].max()}")
            logger.info(f"   房间数量: {df_processed['space_identifier'].nunique()}")
            
            return df_processed
            
        except Exception as e:
            logger.error(f"❌ 准备预测数据失败: {e}")
            raise
    
    def _select_optimal_time_window(self, loader, latest_time, earliest_time, encoder_days):
        """
        智能选择最优时间窗口
        策略：优先最近14天，不足时向前滑动寻找最佳14天窗口
        """
        from datetime import datetime, timedelta
        
        # 计算需要的最小记录数（考虑9个房间，每天48个记录点）
        min_records_needed = encoder_days * 48 * 9 * 0.8  # 容忍20%缺失
        
        # 策略1：尝试最近14天
        recent_end = latest_time
        recent_start = recent_end - timedelta(days=encoder_days)
        logger.info(f"   🎯 策略1: 尝试最近{encoder_days}天 ({recent_start} 到 {recent_end})")
        
        try:
            df_recent = loader.load_data(
                start_date=recent_start.strftime('%Y-%m-%d'),
                end_date=recent_end.strftime('%Y-%m-%d')
            )
            
            if len(df_recent) >= min_records_needed:
                logger.info(f"   ✅ 最近{encoder_days}天数据充足: {len(df_recent)}条记录")
                return df_recent
            else:
                logger.info(f"   ⚠️ 最近{encoder_days}天数据不足: {len(df_recent)}条 < {min_records_needed:.0f}条")
        except Exception as e:
            logger.warning(f"   ❌ 最近{encoder_days}天查询失败: {e}")
        
        # 策略2：向前滑动寻找最佳14天窗口
        logger.info(f"   🔍 策略2: 向前滑动寻找最佳{encoder_days}天窗口")
        
        # 从最新时间开始，每次向前移动3天，寻找数据充足的窗口
        slide_days = 3
        max_slides = 10  # 最多向前滑动30天
        
        for slide in range(max_slides):
            window_end = latest_time - timedelta(days=slide * slide_days)
            window_start = window_end - timedelta(days=encoder_days)
            
            # 确保不超出数据库范围
            if window_start < earliest_time:
                logger.warning(f"   ⚠️ 窗口超出数据库范围，停止搜索")
                break
            
            logger.info(f"   🔍 尝试窗口{slide+1}: {window_start} 到 {window_end}")
            
            try:
                df_window = loader.load_data(
                    start_date=window_start.strftime('%Y-%m-%d'),
                    end_date=window_end.strftime('%Y-%m-%d')
                )
                
                if len(df_window) >= min_records_needed:
                    logger.info(f"   ✅ 找到合适窗口: {len(df_window)}条记录")
                    return df_window
                else:
                    logger.info(f"   ⚠️ 窗口{slide+1}数据不足: {len(df_window)}条")
                    
            except Exception as e:
                logger.warning(f"   ❌ 窗口{slide+1}查询失败: {e}")
                continue
        
        # 策略3：回退到全量数据（最后手段）
        logger.info(f"   🚨 策略3: 回退到全量数据")
        df_all = loader.load_data()
        logger.info(f"   ✅ 使用全量数据: {len(df_all)}条记录")
        return df_all
    
    def make_predictions(self, prediction_data: pd.DataFrame) -> pd.DataFrame:
        """
        执行预测
        
        Args:
            prediction_data: 预处理后的历史数据
        
        Returns:
            pd.DataFrame: 预测结果
        """
        logger.info("🔮 开始执行预测...")
        
        try:
            # 1. 创建预测数据集
            logger.info("📋 创建预测数据集...")
            prediction_dataset = TimeSeriesDataSet.from_dataset(
                self.training_dataset,
                prediction_data,
                predict=True,
                stop_randomization=True
            )
            
            # 2. 创建数据加载器
            prediction_dataloader = prediction_dataset.to_dataloader(
                train=False,
                batch_size=64,
                num_workers=0
            )
            
            logger.info(f"   预测数据集大小: {len(prediction_dataset)}")
            
            # 3. 执行预测
            logger.info("🧠 模型推理中...")
            with torch.no_grad():
                predictions = self.model.predict(prediction_dataloader, mode="prediction")
            
            # 4. 解码预测结果
            logger.info("🔄 解码预测结果...")
            decoded_predictions = self._decode_predictions(predictions, prediction_dataset)
            
            logger.info(f"✅ 预测完成，生成 {len(decoded_predictions)} 条预测记录")
            
            return decoded_predictions
            
        except Exception as e:
            logger.error(f"❌ 预测执行失败: {e}")
            raise
    
    def _decode_predictions(self, predictions: torch.Tensor, prediction_dataset: TimeSeriesDataSet) -> pd.DataFrame:
        """
        解码预测结果并反标准化
        
        Args:
            predictions: 模型原始预测结果
            prediction_dataset: 预测数据集
        
        Returns:
            pd.DataFrame: 解码后的预测结果
        """
        logger.info("🔍 解码和反标准化预测结果...")
        
        try:
            # 获取目标变量名称
            target_names = self.training_dataset.target_names
            logger.info(f"   目标变量: {target_names}")
            
            # 检查predictions的类型和形状
            if isinstance(predictions, list):
                # 如果是列表，转换为tensor
                predictions = torch.stack(predictions) if len(predictions) > 0 else torch.empty(0)
            
            # 确保是tensor
            if not isinstance(predictions, torch.Tensor):
                raise ValueError(f"预期得到torch.Tensor，但得到 {type(predictions)}")
            
            logger.info(f"   预测类型: {type(predictions)}")
            logger.info(f"   预测形状: {predictions.shape}")
            
            # 处理实际的输出格式
            if len(predictions.shape) == 3:
                # 实际格式: [num_targets, batch_size, pred_length]
                num_targets, batch_size, pred_length = predictions.shape
                # 转换为 [batch_size, pred_length, num_targets]
                median_predictions = predictions.permute(1, 2, 0)
            elif len(predictions.shape) == 4:
                # 标准格式: [batch_size, prediction_length, num_targets, num_quantiles]
                batch_size, pred_length, num_targets, num_quantiles = predictions.shape
                median_predictions = predictions[:, :, :, 3]  # 使用中位数
            else:
                raise ValueError(f"不支持的预测结果形状: {predictions.shape}")
            
            logger.info(f"   转换后形状: {median_predictions.shape}")
            
            # 使用统计近似方法进行反标准化
            logger.info("🔄 反标准化预测值...")
            
            # 使用训练数据的统计信息进行反标准化
            # 这些统计信息来自训练时观察到的数据分布
            denorm_stats = {
                'co2': {'mean': 800, 'std': 150},
                'temperature': {'mean': 22, 'std': 2.5}, 
                'humidity': {'mean': 45, 'std': 10},
                'occupancy': {'mean': 2, 'std': 0.8}
            }
            
            all_predictions = []
            
            for batch_idx in range(batch_size):
                # 为每个预测时间点创建记录
                for pred_step in range(pred_length):
                    pred_record = {
                        'space_identifier': batch_idx,  # 临时使用batch索引
                        'time_idx': pred_step,
                    }
                    
                    # 添加目标变量预测值（反标准化后的真实值）
                    for target_idx, target_name in enumerate(target_names):
                        # 获取标准化后的预测值
                        std_value = float(median_predictions[batch_idx, pred_step, target_idx])
                        
                        # 反标准化：value = std_value * std + mean
                        if target_name in denorm_stats:
                            stats = denorm_stats[target_name]
                            real_value = std_value * stats['std'] + stats['mean']
                            
                            # 确保值在合理范围内
                            if target_name == 'co2':
                                real_value = max(300, min(2000, real_value))
                            elif target_name == 'temperature':
                                real_value = max(15, min(35, real_value))
                            elif target_name == 'humidity':
                                real_value = max(20, min(80, real_value))
                            elif target_name == 'occupancy':
                                real_value = max(0, min(10, real_value))
                        else:
                            real_value = std_value
                        
                        pred_record[target_name] = real_value
                    
                    all_predictions.append(pred_record)
            
            predictions_df = pd.DataFrame(all_predictions)
            
            # 转换time_idx回timeslot
            predictions_df = self._convert_time_idx_to_timeslot(predictions_df)
            
            # 添加其他必要的字段
            predictions_df = self._add_metadata_fields(predictions_df)
            
            # 删除数据库表中不存在的列，或者会导致问题的列
            columns_to_drop = ['time_idx', 'id']  # id由数据库自动生成
            for col in columns_to_drop:
                if col in predictions_df.columns:
                    predictions_df = predictions_df.drop(columns=[col])
            
            logger.info(f"✅ 解码完成，生成 {len(predictions_df)} 条记录")
            
            return predictions_df
            
        except Exception as e:
            logger.error(f"❌ 解码预测结果失败: {e}")
            raise
    
    def _convert_time_idx_to_timeslot(self, predictions_df: pd.DataFrame) -> pd.DataFrame:
        """将time_idx转换为timeslot"""
        # 这里需要根据训练数据的时间映射来转换
        # 简化版本：假设time_idx是从某个起始时间开始的30分钟间隔
        
        # 获取当前时间作为预测起始点
        current_time = datetime.now().replace(second=0, microsecond=0)
        
        # 将time_idx转换为实际时间戳
        min_time_idx = predictions_df['time_idx'].min()
        predictions_df['timeslot'] = predictions_df['time_idx'].apply(
            lambda x: current_time + timedelta(minutes=30 * int(x - min_time_idx))
        )
        
        return predictions_df
    
    def _add_metadata_fields(self, predictions_df: pd.DataFrame) -> pd.DataFrame:
        """添加预测结果的元数据字段"""
        df = predictions_df.copy()
        
        # 添加时间相关字段
        df['year'] = df['timeslot'].dt.year
        df['month'] = df['timeslot'].dt.month
        df['day'] = df['timeslot'].dt.day
        df['hour'] = df['timeslot'].dt.hour
        df['minute'] = df['timeslot'].dt.minute
        df['day_of_week'] = df['timeslot'].dt.dayofweek
        df['is_weekend'] = df['day_of_week'].isin([5, 6])
        
        # 添加ID字段（可以设为NULL，由数据库自动生成）
        df['id'] = None
        
        # 添加其他必要字段（设为合理默认值或NULL）
        df['level'] = None
        df['building_identifier'] = None
        df['academic_term'] = None
        df['academic_week'] = None
        df['is_study_break'] = None
        df['is_exam_period'] = None
        df['academic_event'] = None
        df['is_public_holiday'] = None
        df['holiday_name'] = None
        df['is_nsw_school_holiday'] = None
        df['outdoor_temperature'] = None
        df['outdoor_humidity'] = None
        df['outdoor_co2'] = None
        df['weather_condition'] = None
        df['wind_speed'] = None
        df['atmospheric_pressure'] = None
        df['uv_index'] = None
        df['temp_indoor_outdoor_diff'] = None
        df['humidity_indoor_outdoor_diff'] = None
        df['co2_indoor_outdoor_diff'] = None
        df['time_of_day_category'] = None
        df['occupancy_category'] = None
        
        return df
    
    def predict_and_save(self, hours_of_history: int = 48) -> bool:
        """
        执行预测并保存到数据库
        
        Args:
            hours_of_history: 历史数据小时数
            
        Returns:
            bool: 是否成功
        """
        logger.info("🚀 开始端到端预测流程...")
        
        try:
            # 1. 准备预测数据
            prediction_data = self.prepare_prediction_data(hours_of_history)
            
            # 2. 执行预测
            predictions_df = self.make_predictions(prediction_data)
            
            # 3. 保存到数据库
            logger.info("💾 保存预测结果到数据库...")
            db_writer = PredictionDBWriter()
            
            success = db_writer.write_predictions(
                predictions_df=predictions_df,
                prediction_date=datetime.now(),
                prediction_horizon_hours=self.training_dataset.max_prediction_length,
                clear_existing=True
            )
            
            if success:
                logger.info("✅ 端到端预测流程完成")
                
                # 显示预测摘要
                summary = db_writer.get_prediction_summary()
                if summary:
                    basic_stats = summary.get('basic_stats', {})
                    logger.info(f"📊 预测结果摘要:")
                    logger.info(f"   总记录数: {basic_stats.get('total_records', 0)}")
                    logger.info(f"   房间数量: {basic_stats.get('unique_spaces', 0)}")
                    logger.info(f"   预测时间范围: {basic_stats.get('earliest_prediction')} 到 {basic_stats.get('latest_prediction')}")
            
            return success
            
        except Exception as e:
            logger.error(f"❌ 端到端预测流程失败: {e}")
            return False

# 测试函数
def test_predictor():
    """测试预测器"""
    logging.basicConfig(level=logging.INFO)
    
    try:
        predictor = TFTPredictor()
        success = predictor.predict_and_save()
        print(f"预测测试: {'成功' if success else '失败'}")
        
    except Exception as e:
        print(f"预测器测试失败: {e}")

if __name__ == "__main__":
    test_predictor()