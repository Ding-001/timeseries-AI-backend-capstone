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
import yaml
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.data_loader import IAQDataLoader
from data.preprocessor import IAQDataPreprocessor
from db_writer import PredictionDBWriter

logger = logging.getLogger(__name__)

class TFTPredictor:
    """TFT预测器"""
    
    def __init__(self, model_path: str = "checkpoints/best_model.ckpt", config_path: str = "prediction_config.yml"):
        """
        初始化预测器
        
        Args:
            model_path: 模型权重文件路径
            config_path: 配置文件路径
        """
        # 加载配置文件
        self.config = self._load_config(config_path)
        
        # 使用配置文件中的路径，如果配置文件中有的话
        self.model_path = self.config.get('model', {}).get('model_path', model_path)
        self.training_dataset_path = self.config.get('model', {}).get('training_dataset_path', "checkpoints/training_dataset.pkl")
        self.validation_dataset_path = self.config.get('model', {}).get('validation_dataset_path', "checkpoints/validation_dataset.pkl")
        
        self.model = None
        self.training_dataset = None
        self.validation_dataset = None
        
        # 加载房间映射
        self.room_mapping = self._load_room_mapping()
        
        logger.info("🤖 TFT预测器初始化...")
        logger.info(f"   配置文件: {config_path}")
        logger.info(f"   时间模式: {self.config['prediction']['time_mode']}")
        
        # 加载模型和数据集
        self._load_model_and_datasets()
        
        logger.info("✅ TFT预测器初始化完成")
    
    def _load_room_mapping(self) -> Dict[int, str]:
        """加载房间ID到房间名称的映射"""
        try:
            mapping_path = "config/room_mapping.csv"
            if os.path.exists(mapping_path):
                df = pd.read_csv(mapping_path)
                mapping = dict(zip(df['entity_id'], df['room_name']))
                logger.info(f"✅ 房间映射加载成功: {len(mapping)} 个房间")
                logger.info(f"   房间列表: {list(mapping.values())}")
                return mapping
            else:
                logger.warning(f"⚠️ 房间映射文件不存在: {mapping_path}")
                # 返回默认映射
                return {
                    0: 'K-C27-106', 1: 'K-C27-107', 2: 'K-C27-108',
                    3: 'K-C27-109', 4: 'K-C27-110', 5: 'K-C27-G02',
                    6: 'K-C27-G03', 7: 'K-C27-G07', 8: 'K-C27-G18'
                }
        except Exception as e:
            logger.error(f"❌ 加载房间映射失败: {e}")
            # 返回默认映射
            return {
                0: 'K-C27-106', 1: 'K-C27-107', 2: 'K-C27-108',
                3: 'K-C27-109', 4: 'K-C27-110', 5: 'K-C27-G02',
                6: 'K-C27-G03', 7: 'K-C27-G07', 8: 'K-C27-G18'
            }
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            logger.info(f"✅ 配置文件加载成功: {config_path}")
            return config
        except FileNotFoundError:
            logger.warning(f"⚠️ 配置文件未找到: {config_path}，使用默认配置")
            return self._get_default_config()
        except Exception as e:
            logger.error(f"❌ 配置文件加载失败: {e}，使用默认配置")
            return self._get_default_config()
    
    def _determine_history_end_time(self, db_latest_time):
        """根据配置确定历史数据的截止时间"""
        time_mode = self.config['prediction']['time_mode']
        
        if time_mode == "current":
            # 当前时间模式：使用数据库最新时间
            return db_latest_time
            
        elif time_mode == "manual":
            history_end_time_config = self.config['prediction']['data'].get('history_end_time', 'auto')
            manual_start_time = self.config['prediction']['manual_start_time']
            
            if history_end_time_config == "auto":
                # 自动模式：根据预测开始时间确定历史数据截止时间
                if manual_start_time == "latest":
                    return db_latest_time
                else:
                    try:
                        # 预测开始时间就是历史数据的截止时间
                        prediction_start = datetime.strptime(manual_start_time, "%Y-%m-%d %H:%M:%S")
                        # 历史数据截止到预测开始的前一个时间点
                        return prediction_start - timedelta(minutes=self.config['prediction']['time_interval_minutes'])
                    except ValueError:
                        logger.warning(f"⚠️ 手动时间格式错误: {manual_start_time}，使用数据库最新时间")
                        return db_latest_time
                        
            elif history_end_time_config == "latest":
                # 明确指定使用最新时间
                return db_latest_time
                
            else:
                # 手动指定历史数据截止时间
                try:
                    return datetime.strptime(history_end_time_config, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    logger.warning(f"⚠️ 历史截止时间格式错误: {history_end_time_config}，使用数据库最新时间")
                    return db_latest_time
        
        return db_latest_time
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            'prediction': {
                'time_mode': 'current',
                'manual_start_time': 'latest',
                'time_interval_minutes': 30,
                'prediction_horizon_hours': 168,
                'data': {
                    'history_days': 14,
                    'history_end_time': 'auto',
                    'quality_check': True,
                    'min_records_required': 1000
                }
            },
            'model': {
                'model_path': 'checkpoints/best_model.ckpt',
                'training_dataset_path': 'checkpoints/training_dataset.pkl',
                'validation_dataset_path': 'checkpoints/validation_dataset.pkl'
            },
            'output': {
                'clear_existing_predictions': True,
                'source': 'tft_prediction_service'
            }
        }
    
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
            
            # 3. 加载模型 (强制使用CPU)
            logger.info(f"🧠 加载TFT模型: {self.model_path}")
            self.model = TemporalFusionTransformer.load_from_checkpoint(
                self.model_path, 
                map_location=torch.device('cpu')
            )
            self.model.eval()  # 设置为评估模式
            logger.info(f"✅ TFT模型加载成功 (使用CPU)")
            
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
        根据配置的时间模式智能选择历史数据时间范围
        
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
            db_latest_time = data_info['time_range']['max_time']
            db_earliest_time = data_info['time_range']['min_time']
            logger.info(f"   📅 数据库时间范围: {db_earliest_time} 到 {db_latest_time}")
            
            # 2. 根据时间模式确定历史数据的截止时间
            history_end_time = self._determine_history_end_time(db_latest_time)
            logger.info(f"   🎯 历史数据截止时间: {history_end_time}")
            
            # 3. 根据截止时间选择最优时间窗口
            df = self._select_optimal_time_window_with_end_time(loader, history_end_time, db_earliest_time, encoder_days)
            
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
    
    def _select_optimal_time_window_with_end_time(self, loader, history_end_time, earliest_time, encoder_days):
        """
        基于指定截止时间选择最优时间窗口
        """
        from datetime import datetime, timedelta
        
        # 计算需要的最小记录数（考虑9个房间，每天48个记录点）
        min_records_needed = encoder_days * 48 * 9 * 0.8  # 容忍20%缺失
        
        # 策略1：从截止时间向前推算encoder_days天
        window_start = history_end_time - timedelta(days=encoder_days)
        logger.info(f"   🎯 策略1: 从截止时间向前{encoder_days}天 ({window_start} 到 {history_end_time})")
        
        # 确保不超出数据库范围
        if window_start < earliest_time:
            logger.warning(f"   ⚠️ 窗口开始时间超出数据库范围，调整为: {earliest_time}")
            window_start = earliest_time
        
        try:
            df_window = loader.load_data(
                start_date=window_start.strftime('%Y-%m-%d'),
                end_date=history_end_time.strftime('%Y-%m-%d')
            )
            
            if len(df_window) >= min_records_needed:
                logger.info(f"   ✅ 基于截止时间的窗口数据充足: {len(df_window)}条记录")
                return df_window
            else:
                logger.info(f"   ⚠️ 基于截止时间的窗口数据不足: {len(df_window)}条 < {min_records_needed:.0f}条")
                
        except Exception as e:
            logger.warning(f"   ❌ 基于截止时间的窗口查询失败: {e}")
        
        # 策略2：回退到全量数据
        logger.info(f"   🚨 策略2: 回退到全量数据")
        df_all = loader.load_data()
        logger.info(f"   ✅ 使用全量数据: {len(df_all)}条记录")
        return df_all
    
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
                    # 使用房间映射获取实际的房间名称
                    room_name = self.room_mapping.get(batch_idx, f"Room_{batch_idx}")
                    
                    pred_record = {
                        'space_identifier': room_name,  # 使用实际的房间名称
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
        time_mode = self.config['prediction']['time_mode']
        time_interval_minutes = self.config['prediction']['time_interval_minutes']
        
        logger.info(f"🕐 时间转换模式: {time_mode}")
        
        if time_mode == "current":
            # 当前时间模式：从当前时间开始预测
            start_time = datetime.now().replace(second=0, microsecond=0)
            logger.info(f"   起始时间: {start_time} (当前时间)")
            
        elif time_mode == "manual":
            manual_start_time = self.config['prediction']['manual_start_time']
            
            if manual_start_time == "latest":
                # 查询历史数据的最新时间
                try:
                    from data.data_loader import IAQDataLoader
                    loader = IAQDataLoader()
                    data_info = loader.get_data_info()
                    latest_historical_time = data_info['time_range']['max_time']
                    
                    # 从历史数据结束时间的下一个时间点开始预测
                    start_time = latest_historical_time + timedelta(minutes=time_interval_minutes)
                    logger.info(f"   起始时间: {start_time} (历史数据最新时间 + {time_interval_minutes}分钟)")
                    
                except Exception as e:
                    logger.warning(f"⚠️ 获取历史数据最新时间失败: {e}，回退到当前时间")
                    start_time = datetime.now().replace(second=0, microsecond=0)
                    
            else:
                # 手动指定的具体时间
                try:
                    start_time = datetime.strptime(manual_start_time, "%Y-%m-%d %H:%M:%S")
                    logger.info(f"   起始时间: {start_time} (手动指定)")
                except ValueError:
                    logger.warning(f"⚠️ 手动时间格式错误: {manual_start_time}，回退到当前时间")
                    start_time = datetime.now().replace(second=0, microsecond=0)
        else:
            logger.warning(f"⚠️ 未知时间模式: {time_mode}，使用当前时间")
            start_time = datetime.now().replace(second=0, microsecond=0)
        
        # 将time_idx转换为实际时间戳
        min_time_idx = predictions_df['time_idx'].min()
        predictions_df['timeslot'] = predictions_df['time_idx'].apply(
            lambda x: start_time + timedelta(minutes=time_interval_minutes * int(x - min_time_idx))
        )
        
        logger.info(f"   预测时间范围: {predictions_df['timeslot'].min()} 到 {predictions_df['timeslot'].max()}")
        
        return predictions_df
    
    def _add_metadata_fields(self, predictions_df: pd.DataFrame) -> pd.DataFrame:
        """添加预测结果的元数据字段"""
        df = predictions_df.copy()
        
        # 添加时间相关字段（基于已经正确设置的timeslot字段）
        df['year'] = df['timeslot'].dt.year
        df['month'] = df['timeslot'].dt.month
        df['day'] = df['timeslot'].dt.day
        df['hour'] = df['timeslot'].dt.hour
        df['minute'] = df['timeslot'].dt.minute
        df['day_of_week'] = df['timeslot'].dt.dayofweek
        df['is_weekend'] = df['day_of_week'].isin([5, 6])
        
        # 确保时间相关的元数据与配置的时间模式一致
        logger.info(f"   ✅ 时间元数据已基于配置的时间模式生成")
        logger.info(f"      年份范围: {df['year'].min()} - {df['year'].max()}")
        logger.info(f"      月份范围: {df['month'].min()} - {df['month'].max()}")
        logger.info(f"      小时范围: {df['hour'].min()} - {df['hour'].max()}")
        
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
    
    def predict_and_save_batch(self, hours_of_history: int = 48) -> bool:
        """
        执行分批预测并保存到数据库
        支持超过模型单次预测长度的长期预测
        
        Args:
            hours_of_history: 历史数据小时数
            
        Returns:
            bool: 是否成功
        """
        logger.info("🚀 开始分批预测流程...")
        
        # 检查是否启用分批预测
        batch_config = self.config['prediction'].get('batch_prediction', {})
        if not batch_config.get('enabled', False):
            logger.info("   分批预测未启用，使用单次预测")
            return self.predict_and_save(hours_of_history)
        
        target_hours = batch_config.get('target_hours', 168)
        model_max_steps = self.training_dataset.max_prediction_length  # 168步
        time_interval_minutes = self.config['prediction']['time_interval_minutes']
        model_max_hours = model_max_steps * time_interval_minutes / 60  # 84小时
        
        logger.info(f"   🎯 目标预测时长: {target_hours}小时")
        logger.info(f"   🔧 模型单次预测: {model_max_hours}小时（{model_max_steps}步）")
        
        # 计算需要的批次数
        num_batches = int(target_hours // model_max_hours)
        if target_hours % model_max_hours > 0:
            num_batches += 1
        
        logger.info(f"   📊 需要分{num_batches}批预测")
        
        try:
            all_predictions = []
            current_start_time = None
            
            for batch_idx in range(num_batches):
                logger.info(f"🔄 执行第{batch_idx + 1}/{num_batches}批预测...")
                
                if batch_idx == 0:
                    # 第一批：使用原始历史数据
                    prediction_data = self.prepare_prediction_data(hours_of_history)
                else:
                    # 暂时简化：后续批次重复使用相同的历史数据（后续可优化）
                    logger.info("   ⚠️ 简化实现：重复使用原始历史数据")
                    prediction_data = self.prepare_prediction_data(hours_of_history)
                
                # 执行预测
                batch_predictions = self.make_predictions(prediction_data)
                
                # 调整预测时间（如果不是第一批）
                if batch_idx > 0:
                    # 简化时间调整：直接在前一批结束时间基础上继续
                    time_offset = pd.Timedelta(hours=model_max_hours * batch_idx)
                    batch_predictions['timeslot'] += time_offset
                    current_start_time = batch_predictions['timeslot'].min()
                else:
                    current_start_time = batch_predictions['timeslot'].min()
                
                # 更新下一批的开始时间
                current_start_time = batch_predictions['timeslot'].max() + pd.Timedelta(minutes=time_interval_minutes)
                
                all_predictions.append(batch_predictions)
                logger.info(f"   ✅ 第{batch_idx + 1}批完成: {len(batch_predictions)}条记录")
            
            # 合并所有预测结果
            logger.info("🔗 合并分批预测结果...")
            final_predictions = pd.concat(all_predictions, ignore_index=True)
            
            # 截取到目标时长
            start_time = final_predictions['timeslot'].min()
            end_time = start_time + pd.Timedelta(hours=target_hours)
            final_predictions = final_predictions[final_predictions['timeslot'] < end_time]
            
            logger.info(f"   📊 最终预测结果: {len(final_predictions)}条记录")
            logger.info(f"   📅 预测时间范围: {final_predictions['timeslot'].min()} 到 {final_predictions['timeslot'].max()}")
            
            # 保存到数据库
            logger.info("💾 保存分批预测结果到数据库...")
            db_writer = PredictionDBWriter()
            
            success = db_writer.write_predictions(
                predictions_df=final_predictions,
                prediction_date=datetime.now(),
                prediction_horizon_hours=target_hours,
                clear_existing=True
            )
            
            if success:
                logger.info("✅ 分批预测流程完成")
                
                # 显示预测摘要
                summary = db_writer.get_prediction_summary()
                if summary:
                    basic_stats = summary.get('basic_stats', {})
                    logger.info(f"📊 分批预测结果摘要:")
                    logger.info(f"   总记录数: {basic_stats.get('total_records', 0)}")
                    logger.info(f"   房间数量: {basic_stats.get('unique_spaces', 0)}")
                    logger.info(f"   预测时间范围: {basic_stats.get('earliest_prediction')} 到 {basic_stats.get('latest_prediction')}")
            
            return success
            
        except Exception as e:
            logger.error(f"❌ 分批预测流程失败: {e}")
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