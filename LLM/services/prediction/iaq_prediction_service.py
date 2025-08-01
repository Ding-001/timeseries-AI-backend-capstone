#!/usr/bin/env python3
"""
IAQ预测服务 - 直接处理原始CSV格式数据并输出逆归一化预测结果
使用方法: python iaq_prediction_service.py input_csv_path [output_csv_path]

输入格式: C27_2025_IAQ_data_wide_merged.csv
- 列: BuildingIdentifier,SpaceIdentifier,Level,Timeslot,CO2,Humidity,Occupancy,Temp
输出: 包含逆归一化后物理量的预测结果
"""

import pandas as pd
import numpy as np
import torch
import json
import sys
import os
from datetime import datetime
from pathlib import Path
import holidays
import warnings
warnings.filterwarnings('ignore')

try:
    from pytorch_forecasting import TimeSeriesDataSet, TemporalFusionTransformer
    from pytorch_forecasting.data import MultiNormalizer, GroupNormalizer
    from sklearn.preprocessing import StandardScaler, LabelEncoder
except ImportError as e:
    print(f"错误: 缺少依赖包 {e}")
    print("请安装: pip install pytorch-forecasting scikit-learn")
    sys.exit(1)

class IAQPredictionService:
    def __init__(self, model_path="best_multi.ckpt", params_path="full_denormalization_params.json"):
        """
        初始化IAQ预测服务
        """
        self.script_dir = Path(__file__).parent
        self.model_path = self.script_dir / model_path
        self.params_path = self.script_dir / params_path
        
        # 检查文件存在性
        if not self.model_path.exists():
            raise FileNotFoundError(f"模型文件不存在: {self.model_path}")
        if not self.params_path.exists():
            raise FileNotFoundError(f"参数文件不存在: {self.params_path}")
            
        # 加载逆归一化参数
        with open(self.params_path, 'r') as f:
            self.full_params = json.load(f)
        
        self.target_columns = ["Temp", "CO2", "Humidity", "Occupancy"]
        
        # 动态构建房间映射，基于参数文件中的实际房间
        tft_norm_params = self.full_params['tft_normalization']
        available_spaces = set()
        for target in self.target_columns:
            if target in tft_norm_params:
                available_spaces.update(tft_norm_params[target].keys())
        
        # 创建动态映射
        self.available_spaces = sorted(list(available_spaces))
        self.space_mapping = {i: space for i, space in enumerate(self.available_spaces)}
        self.reverse_space_mapping = {v: k for k, v in self.space_mapping.items()}
        
        print(f"✓ IAQ预测服务初始化完成")
        print(f"  模型: {self.model_path}")
        print(f"  参数: {self.params_path}")

    def preprocess_data(self, df):
        """
        预处理原始CSV数据，转换为TFT所需格式
        """
        print("开始数据预处理...")
        
        # 复制数据避免修改原始数据
        processed_df = df.copy()
        
        # 转换时间格式
        processed_df['Timeslot'] = pd.to_datetime(processed_df['Timeslot'])
        
        # 过滤已知房间
        processed_df = processed_df[processed_df['SpaceIdentifier'].isin(self.available_spaces)]
        
        if len(processed_df) == 0:
            raise ValueError(f"没有找到已知房间的数据。已知房间: {self.available_spaces}")
        
        # 排序
        processed_df = processed_df.sort_values(['SpaceIdentifier', 'Timeslot']).reset_index(drop=True)
        
        # 创建时间索引
        min_time = processed_df['Timeslot'].min()
        processed_df['time_idx'] = ((processed_df['Timeslot'] - min_time).dt.total_seconds() / 3600).astype(int)
        
        # 创建时间特征
        processed_df['hour'] = processed_df['Timeslot'].dt.hour
        processed_df['weekday'] = processed_df['Timeslot'].dt.weekday
        processed_df['month'] = processed_df['Timeslot'].dt.month
        
        # 创建澳洲节假日标记
        aus_holidays = holidays.Australia(years=range(2024, 2026))
        processed_df['is_public_holiday'] = processed_df['Timeslot'].dt.date.isin(aus_holidays).astype(int)
        
        # 创建UNSW学期标记
        processed_df['unsw_term'] = 'term1'
        
        # 映射房间ID
        processed_df['SpaceIdentifier_num'] = processed_df['SpaceIdentifier'].map(self.reverse_space_mapping)
        processed_df = processed_df.dropna(subset=['SpaceIdentifier_num'])
        processed_df['SpaceIdentifier'] = processed_df['SpaceIdentifier_num'].astype(str)
        
        # 处理目标变量
        for col in self.target_columns:
            if col not in processed_df.columns:
                processed_df[col] = np.nan
            else:
                # 确保数据类型为数值型
                processed_df[col] = pd.to_numeric(processed_df[col], errors='coerce')
            # 创建mask列
            processed_df[f"{col}_mask"] = processed_df[col].isna().astype(int)
        
        # 数据标准化 (使用原始统计参数)
        original_stats = self.full_params['original_stats']
        for col in self.target_columns:
            if col in original_stats:
                mean_val = original_stats[col]['mean']
                std_val = original_stats[col]['std']
                processed_df[col] = (processed_df[col] - mean_val) / std_val
        
        # 填充缺失值为0 (标准化后)
        for col in self.target_columns:
            processed_df[col] = processed_df[col].fillna(0.0)
        
        print(f"  处理后数据形状: {processed_df.shape}")
        print(f"  时间范围: {processed_df['Timeslot'].min()} 到 {processed_df['Timeslot'].max()}")
        print(f"  房间数: {processed_df['SpaceIdentifier'].nunique()}")
        
        return processed_df

    def create_dataset(self, processed_df):
        """
        创建TFT数据集
        """
        print("创建TFT数据集...")
        
        # 检查数据长度
        min_required_length = 84 + 24  # encoder_length + prediction_length
        space_counts = processed_df.groupby('SpaceIdentifier').size()
        valid_spaces = space_counts[space_counts >= min_required_length].index
        
        if len(valid_spaces) == 0:
            raise ValueError(f"没有房间有足够长度的数据 (需要至少{min_required_length}个时间点)")
        
        processed_df = processed_df[processed_df['SpaceIdentifier'].isin(valid_spaces)]
        
        # 创建目标变量标准化器
        target_normalizer = MultiNormalizer([GroupNormalizer(groups=["SpaceIdentifier"]) for _ in self.target_columns])
        
        # 创建训练数据集 (用于建立normalizer)
        training = TimeSeriesDataSet(
            processed_df,
            time_idx="time_idx",
            target=self.target_columns,
            group_ids=["SpaceIdentifier"],
            min_encoder_length=84,
            max_encoder_length=168,
            min_prediction_length=1,
            max_prediction_length=24,
            time_varying_known_reals=["hour", "weekday", "is_public_holiday"],
            time_varying_unknown_reals=self.target_columns + [f"{col}_mask" for col in self.target_columns],
            static_categoricals=["SpaceIdentifier"],
            time_varying_known_categoricals=["unsw_term"],
            add_relative_time_idx=True,
            add_target_scales=True,
            target_normalizer=target_normalizer,
            allow_missing_timesteps=True
        )
        
        # 创建预测数据集
        prediction_dataset = TimeSeriesDataSet.from_dataset(training, processed_df, predict=True, stop_randomization=True)
        
        print(f"  训练集样本数: {len(training)}")
        print(f"  预测集样本数: {len(prediction_dataset)}")
        
        return training, prediction_dataset

    def load_model_and_predict(self, prediction_dataset):
        """
        加载模型并执行预测
        """
        print("加载模型并执行预测...")
        
        # ===== 默认：自动模式（Windows下推荐，支持GPU/CPU自动切换） =====
        model = TemporalFusionTransformer.load_from_checkpoint(str(self.model_path))
        # =========================================================
        # ===== Docker/Linux下如需强制用CPU，取消下方注释 =====
        # import os
        # os.environ["CUDA_VISIBLE_DEVICES"] = ""
        # model = TemporalFusionTransformer.load_from_checkpoint(str(self.model_path), map_location='cpu')
        # model.to('cpu')
        # =========================================================
        model.eval()
        
        # 执行预测
        try:
            predictions = model.predict(prediction_dataset, mode="prediction")
            print(f"  预测类型: {type(predictions)}")
            
            # 处理不同类型的预测结果
            if hasattr(predictions, 'cpu'):
                # 如果是tensor
                pred_values_tft_normalized = predictions.cpu()
                index_df = None
            elif isinstance(predictions, (list, tuple)):
                # 如果是列表或元组
                if len(predictions) > 0 and hasattr(predictions[0], 'cpu'):
                    pred_values_tft_normalized = torch.stack([p.cpu() for p in predictions], dim=0)
                else:
                    pred_values_tft_normalized = torch.tensor(predictions)
                index_df = None
            else:
                # 尝试转换为tensor
                pred_values_tft_normalized = torch.tensor(predictions)
                index_df = None
                
        except Exception as e:
            print(f"  预测过程出错: {e}")
            # 尝试不使用return_index
            predictions = model.predict(prediction_dataset)
            if hasattr(predictions, 'cpu'):
                pred_values_tft_normalized = predictions.cpu()
            else:
                pred_values_tft_normalized = torch.tensor(predictions)
            index_df = None
        
        print(f"  预测结果形状: {pred_values_tft_normalized.shape}")
        
        return pred_values_tft_normalized, index_df

    def denormalize_predictions(self, pred_values_tft_normalized, index_df):
        """
        执行两步逆归一化，得到物理量
        """
        print("执行两步逆归一化...")
        
        tft_norm_params = self.full_params['tft_normalization']
        original_stats = self.full_params['original_stats']
        
        pred_values_physical = pred_values_tft_normalized.clone()
        
        for sample_idx in range(pred_values_tft_normalized.shape[0]):
            # 获取房间ID
            if index_df is not None:
                space_id = index_df.iloc[sample_idx]['SpaceIdentifier']
                if isinstance(space_id, str):
                    space_id_int = int(space_id)
                    space_name = self.space_mapping.get(space_id_int, self.available_spaces[0] if self.available_spaces else "Unknown")
                else:
                    space_name = self.space_mapping.get(int(space_id), self.available_spaces[0] if self.available_spaces else "Unknown")
            else:
                # 如果没有索引信息，使用默认房间映射
                space_name = self.available_spaces[sample_idx % len(self.available_spaces)] if self.available_spaces else "Unknown"
            
            for target_idx, target in enumerate(self.target_columns):
                if target in tft_norm_params and space_name in tft_norm_params[target]:
                    # Step 1: 逆转TFT GroupNormalizer
                    tft_center = tft_norm_params[target][space_name]['center']
                    tft_scale = tft_norm_params[target][space_name]['scale']
                    
                    step1_values = pred_values_tft_normalized[sample_idx, :, target_idx] * tft_scale + tft_center
                    
                    # Step 2: 逆转原始数据标准化
                    if target in original_stats:
                        orig_mean = original_stats[target]['mean']
                        orig_std = original_stats[target]['std']
                        
                        step2_values = step1_values * orig_std + orig_mean
                        pred_values_physical[sample_idx, :, target_idx] = step2_values
                    else:
                        print(f"    警告: 找不到{target}的原始统计参数")
                        pred_values_physical[sample_idx, :, target_idx] = step1_values
                else:
                    print(f"    警告: 找不到{target}在{space_name}的TFT归一化参数")
        
        pred_values = pred_values_physical.numpy()
        
        print("逆归一化完成！")
        print("物理量预测结果统计:")
        for i, target in enumerate(self.target_columns):
            target_data = pred_values[:, :, i]
            print(f"  {target}: 均值={target_data.mean():.2f}, 范围=[{target_data.min():.2f}, {target_data.max():.2f}]")
            
            # 合理性检查
            if target == 'Temp':
                reasonable = 15 <= target_data.mean() <= 30 and 10 <= target_data.min() and target_data.max() <= 35
            elif target == 'CO2':
                reasonable = 300 <= target_data.mean() <= 800 and target_data.min() >= 250 and target_data.max() <= 2000
            elif target == 'Humidity':
                reasonable = 20 <= target_data.mean() <= 80 and target_data.min() >= 0 and target_data.max() <= 100
            elif target == 'Occupancy':
                reasonable = 0 <= target_data.mean() <= 50 and target_data.min() >= 0 and target_data.max() <= 100
            else:
                reasonable = True
                
            print(f"    合理性: {'✓' if reasonable else '✗'}")
        
        return pred_values, index_df

    def format_results(self, pred_values, index_df, input_df):
        """
        格式化预测结果为与输入相同的CSV格式
        """
        print("格式化预测结果...")
        
        results = []
        for i in range(pred_values.shape[0]):
            if index_df is not None:
                space_id = index_df.iloc[i]['SpaceIdentifier']
                space_name = self.space_mapping.get(int(space_id), f"Room_{space_id}")
            else:
                # 如果没有索引信息，使用默认房间映射
                space_name = self.available_spaces[i % len(self.available_spaces)] if self.available_spaces else f"Room_{i}"
            
            # 获取输入数据中该房间的基础信息
            room_matches = input_df[input_df['SpaceIdentifier'] == space_name]
            if len(room_matches) > 0:
                room_data = room_matches.iloc[0]
            else:
                # 如果找不到匹配的房间，使用第一个房间的数据作为模板
                room_data = input_df.iloc[0]
                # 但更新SpaceIdentifier为当前房间
                room_data = room_data.copy()
                room_data['SpaceIdentifier'] = space_name
            
            for t in range(pred_values.shape[1]):
                # 计算预测时间（基于最后一个时间点向后预测）
                room_times = input_df[input_df['SpaceIdentifier'] == space_name]['Timeslot']
                if len(room_times) > 0:
                    last_time = pd.to_datetime(room_times).max()
                else:
                    # 如果找不到该房间的时间，使用整体最大时间
                    last_time = pd.to_datetime(input_df['Timeslot']).max()
                
                predicted_time = last_time + pd.Timedelta(hours=t+1)
                
                row = {
                    'BuildingIdentifier': room_data['BuildingIdentifier'],
                    'SpaceIdentifier': space_name,
                    'Level': room_data['Level'],
                    'Timeslot': predicted_time.strftime('%Y-%m-%d %H:%M:%S'),
                    'CO2': round(pred_values[i, t, 1], 1),
                    'Humidity': round(pred_values[i, t, 2], 1),
                    'Occupancy': round(pred_values[i, t, 3], 1),
                    'Temp': round(pred_values[i, t, 0], 1)
                }
                results.append(row)
        
        results_df = pd.DataFrame(results)
        
        print(f"  结果条数: {len(results_df)}")
        return results_df

    def predict(self, input_csv_path, output_csv_path=None):
        """
        主预测方法
        """
        print(f"=== IAQ预测服务 ===")
        print(f"输入文件: {input_csv_path}")
        
        # 检查输入文件
        if not os.path.exists(input_csv_path):
            raise FileNotFoundError(f"输入文件不存在: {input_csv_path}")
        
        # 读取数据
        print("读取原始数据...")
        df = pd.read_csv(input_csv_path)
        print(f"  原始数据形状: {df.shape}")
        print(f"  列名: {list(df.columns)}")
        
        # 预处理数据
        processed_df = self.preprocess_data(df)
        
        # 创建数据集
        training, prediction_dataset = self.create_dataset(processed_df)
        
        # 预测
        pred_values_tft_normalized, index_df = self.load_model_and_predict(prediction_dataset)
        
        # 逆归一化
        pred_values, index_df = self.denormalize_predictions(pred_values_tft_normalized, index_df)
        
        # 格式化结果
        results_df = self.format_results(pred_values, index_df, df)
        
        # 保存结果
        if output_csv_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_csv_path = f"iaq_predictions_{timestamp}.csv"
        
        results_df.to_csv(output_csv_path, index=False)
        
        print(f"\n✓ 预测完成！")
        print(f"  输出文件: {output_csv_path}")
        print(f"  预测记录数: {len(results_df)}")
        print(f"  涉及房间: {results_df['SpaceIdentifier'].nunique()}")
        print(f"  时间范围: {results_df['Timeslot'].min()} 到 {results_df['Timeslot'].max()}")
        
        return results_df

def main():
    """
    命令行入口
    """
    if len(sys.argv) < 2:
        print("使用方法: python iaq_prediction_service.py input_csv_path [output_csv_path]")
        print("输入格式: C27_2025_IAQ_data_wide_merged.csv")
        sys.exit(1)
    
    input_csv_path = sys.argv[1]
    output_csv_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    # 创建服务实例
    service = IAQPredictionService()
    
    # 执行预测
    results = service.predict(input_csv_path, output_csv_path)
    
    print("\n=== 预测摘要 ===")
    for target in ["Temp", "CO2", "Humidity", "Occupancy"]:
        if target in results.columns:
            data = results[target]
            print(f"{target}: 均值={data.mean():.2f}, 范围=[{data.min():.2f}, {data.max():.2f}]")

if __name__ == "__main__":
    main()