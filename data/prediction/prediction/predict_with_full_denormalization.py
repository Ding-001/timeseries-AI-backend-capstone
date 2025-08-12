#!/usr/bin/env python3
"""Complete denormalization prediction script: two-step denormalization to physical quantities"""

import pandas as pd
import numpy as np
import torch
import json
from pytorch_forecasting import TimeSeriesDataSet, TemporalFusionTransformer
from pytorch_forecasting.data import MultiNormalizer, GroupNormalizer

def main():
    print("=== Complete Denormalization Prediction ===")
    
    # Load data
    train_df = pd.read_csv("../input_data/train_data.csv")
    test_df = pd.read_csv("../input_data/test_data.csv")
    train_df['Timeslot'] = pd.to_datetime(train_df['Timeslot'])
    test_df['Timeslot'] = pd.to_datetime(test_df['Timeslot'])
    
    with open("../input_data/data_info.json", 'r') as f:
        data_info = json.load(f)
    
    target_columns = data_info["target_columns"]
    print(f"Target variables: {target_columns}")
    
    # 创建数据集
    target_normalizer = MultiNormalizer([GroupNormalizer(groups=["SpaceIdentifier"]) for _ in target_columns])
    
    training = TimeSeriesDataSet(
        train_df, time_idx="time_idx", target=target_columns, group_ids=["SpaceIdentifier"],
        min_encoder_length=84, max_encoder_length=168, min_prediction_length=1, max_prediction_length=24,
        time_varying_known_reals=["hour", "weekday", "is_public_holiday"],
        time_varying_unknown_reals=target_columns + [f"{col}_mask" for col in target_columns],
        static_categoricals=["SpaceIdentifier"], time_varying_known_categoricals=["unsw_term"],
        add_relative_time_idx=True, add_target_scales=True, target_normalizer=target_normalizer, allow_missing_timesteps=True
    )
    
    test_dataset = TimeSeriesDataSet.from_dataset(training, test_df, predict=True, stop_randomization=True)
    
    # 加载模型
    model = TemporalFusionTransformer.load_from_checkpoint("../train/models/best_multi.ckpt")
    model.eval()
    
    # 执行预测
    print("Executing prediction...")
    predictions = model.predict(test_dataset, mode="prediction", return_index=True)
    
    # 提取预测结果
    pred_list = predictions[0]  # 预测值列表
    index_df = predictions[1]   # 索引信息
    
    # 将预测张量堆叠
    pred_values_tft_normalized = torch.stack([tensor.cpu() for tensor in pred_list], dim=-1)
    print(f"TFT归一化预测结果形状: {pred_values_tft_normalized.shape}")
    
    # 加载完整逆归一化参数
    print("加载完整逆归一化参数...")
    with open("full_denormalization_params.json", 'r') as f:
        full_params = json.load(f)
    
    tft_norm_params = full_params['tft_normalization']
    original_stats = full_params['original_stats']
    
    # 房间映射
    space_mapping = {0: "K-C27-106", 1: "K-C27-107", 2: "K-C27-108", 
                     3: "K-C27-109", 4: "K-C27-110", 5: "K-C27-G02", 
                     6: "K-C27-G03", 7: "K-C27-G07", 8: "K-C27-G18"}
    
    # 执行两步逆归一化
    print("执行两步逆归一化...")
    pred_values_physical = pred_values_tft_normalized.clone()
    
    for sample_idx in range(pred_values_tft_normalized.shape[0]):
        # 获取房间ID
        space_id = index_df.iloc[sample_idx]['SpaceIdentifier']
        if isinstance(space_id, (int, float)):
            space_name = space_mapping.get(int(space_id), "K-C27-106")
        else:
            space_name = str(space_id)
        
        print(f"  样本{sample_idx}: 房间{space_name}")
        
        for target_idx, target in enumerate(target_columns):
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
    
    # 转换为numpy
    pred_values = pred_values_physical.numpy()
    
    print(f"\\n完整逆归一化成功！")
    print(f"物理量预测结果统计:")
    for i, target in enumerate(target_columns):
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
    
    # 保存结果
    results = []
    for i in range(pred_values.shape[0]):
        for t in range(pred_values.shape[1]):
            for j, target in enumerate(target_columns):
                results.append({
                    'sample': i, 'time_step': t, 'target': target, 
                    'predicted_physical': pred_values[i, t, j]
                })
    
    pd.DataFrame(results).to_csv("../results/prediction_results_physical.csv", index=False)
    
    # 保存统计信息
    stats = {}
    for i, target in enumerate(target_columns):
        target_data = pred_values[:, :, i]
        stats[target] = {
            "mean": float(target_data.mean()),
            "std": float(target_data.std()),
            "min": float(target_data.min()),
            "max": float(target_data.max()),
            "unit": "°C" if target == "Temp" else "ppm" if target == "CO2" else "%" if target in ["Humidity", "Occupancy"] else ""
        }
    
    with open("../results/prediction_stats_physical.json", "w") as f:
        json.dump(stats, f, indent=2)
    
    print(f"\\n物理量预测结果已保存:")
    print(f"  prediction_results_physical.csv - 详细预测结果")
    print(f"  prediction_stats_physical.json - 统计信息")

if __name__ == "__main__":
    main()