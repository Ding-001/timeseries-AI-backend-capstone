#!/usr/bin/env python3
"""修复的评估脚本 - 正确处理房间分组的数据"""

import pandas as pd
import numpy as np
import json
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

def calculate_metrics(y_true, y_pred):
    """计算评估指标"""
    mae = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2 = r2_score(y_true, y_pred)
    mape = np.mean(np.abs((y_true - y_pred) / (np.abs(y_true) + 1e-8))) * 100
    correlation = np.corrcoef(y_true, y_pred)[0, 1] if len(y_true) > 1 else 0
    
    return {
        "MAE": mae, "RMSE": rmse, "R2": r2, 
        "MAPE": mape, "Correlation": correlation
    }

def denormalize_test_data_by_room(test_df, full_params, target_columns):
    """按房间正确逆归一化测试数据"""
    denormalized_df = test_df.copy()
    
    tft_norm_params = full_params['tft_normalization']
    original_stats = full_params['original_stats']
    
    print("开始按房间逆归一化测试数据...")
    
    for idx, row in test_df.iterrows():
        space_name = row['SpaceIdentifier']
        
        for target in target_columns:
            normalized_val = test_df.at[idx, target]
            
            if target in tft_norm_params and space_name in tft_norm_params[target]:
                # Step 1: 逆转TFT GroupNormalizer
                tft_center = tft_norm_params[target][space_name]['center']
                tft_scale = tft_norm_params[target][space_name]['scale']
                step1_val = normalized_val * tft_scale + tft_center
                
                # Step 2: 逆转原始数据标准化
                if target in original_stats:
                    orig_mean = original_stats[target]['mean']
                    orig_std = original_stats[target]['std']
                    physical_val = step1_val * orig_std + orig_mean
                    denormalized_df.at[idx, target] = physical_val
    
    return denormalized_df

def main():
    print("=== 修复的预测精度评估 ===")
    
    # 读取数据
    pred_df = pd.read_csv("../results/prediction_results_physical.csv")
    test_df = pd.read_csv("../input_data/test_data.csv")
    
    with open("../prediction/full_denormalization_params.json", 'r') as f:
        full_params = json.load(f)
    
    target_columns = ["Temp", "CO2", "Humidity", "Occupancy"]
    
    print(f"预测数据: {len(pred_df)}行")
    print(f"测试数据: {len(test_df)}行")
    
    # 分析测试数据结构
    print(f"\n测试数据结构分析:")
    spaces = test_df['SpaceIdentifier'].unique()
    print(f"  房间数: {len(spaces)}")
    
    # 每个房间的数据量
    space_counts = test_df['SpaceIdentifier'].value_counts()
    rows_per_room = space_counts.iloc[0]
    print(f"  每房间行数: {rows_per_room}")
    
    # 逆归一化测试数据
    print(f"\n逆归一化测试数据...")
    test_physical = denormalize_test_data_by_room(test_df, full_params, target_columns)
    
    # 分析预测数据结构
    samples = pred_df['sample'].unique()
    print(f"\n预测数据结构:")
    print(f"  样本数: {len(samples)}")
    print(f"  每样本时间步: 24")
    
    # 假设预测样本对应不同房间的相同时间段
    results = {}
    
    for target in target_columns:
        print(f"\n=== 评估 {target} ===")
        
        target_pred_data = pred_df[pred_df['target'] == target].sort_values(['sample', 'time_step'])
        
        all_predictions = []
        all_actuals = []
        
        # 按样本处理（假设每个样本对应一个房间）
        for sample_idx in range(len(samples)):
            if sample_idx >= len(spaces):
                break
                
            space_name = spaces[sample_idx]
            
            # 获取该样本的预测值
            sample_preds = target_pred_data[target_pred_data['sample'] == sample_idx]['predicted_physical'].values
            
            if len(sample_preds) != 24:
                print(f"  警告: 样本{sample_idx}预测值数量异常: {len(sample_preds)}")
                continue
            
            # 获取对应房间的测试数据（取前24行）
            space_data = test_physical[test_physical['SpaceIdentifier'] == space_name]
            space_actuals = space_data[target].iloc[:24].values
            
            if len(space_actuals) != 24:
                print(f"  警告: 房间{space_name}测试值数量异常: {len(space_actuals)}")
                continue
            
            print(f"  样本{sample_idx}({space_name}):")
            print(f"    预测值范围: [{sample_preds.min():.2f}, {sample_preds.max():.2f}]")
            print(f"    真实值范围: [{space_actuals.min():.2f}, {space_actuals.max():.2f}]")
            
            # 计算该样本的相关性
            sample_corr = np.corrcoef(sample_preds, space_actuals)[0, 1]
            print(f"    相关性: {sample_corr:.4f}")
            
            all_predictions.extend(sample_preds)
            all_actuals.extend(space_actuals)
        
        if len(all_predictions) > 0:
            # 计算整体指标
            metrics = calculate_metrics(np.array(all_actuals), np.array(all_predictions))
            results[target] = metrics
            
            print(f"\n📊 {target} 性能指标:")
            print(f"  MAE: {metrics['MAE']:.4f}")
            print(f"  RMSE: {metrics['RMSE']:.4f}")
            print(f"  R²: {metrics['R2']:.4f}")
            print(f"  MAPE: {metrics['MAPE']:.2f}%")
            print(f"  相关系数: {metrics['Correlation']:.4f}")
            
            # 性能评价
            performance = "优秀" if metrics['R2'] > 0.7 else "良好" if metrics['R2'] > 0.3 else "一般" if metrics['R2'] > 0 else "需改进"
            print(f"  🎯 性能评价: {performance}")
    
    # 计算整体指标
    if results:
        all_preds = []
        all_actuals = []
        
        for target in target_columns:
            if target in results:
                target_pred_data = pred_df[pred_df['target'] == target].sort_values(['sample', 'time_step'])
                
                for sample_idx in range(min(len(samples), len(spaces))):
                    space_name = spaces[sample_idx]
                    sample_preds = target_pred_data[target_pred_data['sample'] == sample_idx]['predicted_physical'].values
                    space_data = test_physical[test_physical['SpaceIdentifier'] == space_name]
                    space_actuals = space_data[target].iloc[:24].values
                    
                    if len(sample_preds) == 24 and len(space_actuals) == 24:
                        all_preds.extend(sample_preds)
                        all_actuals.extend(space_actuals)
        
        if all_preds:
            overall_metrics = calculate_metrics(np.array(all_actuals), np.array(all_preds))
            results["Overall"] = overall_metrics
            
            print(f"\n=== 整体性能 ===")
            print(f"📊 整体指标:")
            print(f"  MAE: {overall_metrics['MAE']:.4f}")
            print(f"  RMSE: {overall_metrics['RMSE']:.4f}")
            print(f"  R²: {overall_metrics['R2']:.4f}")
            print(f"  MAPE: {overall_metrics['MAPE']:.2f}%")
            print(f"  相关系数: {overall_metrics['Correlation']:.4f}")
            
            overall_performance = "优秀" if overall_metrics['R2'] > 0.7 else "良好" if overall_metrics['R2'] > 0.5 else "一般" if overall_metrics['R2'] > 0.3 else "需改进"
            print(f"  🎯 整体性能: {overall_performance}")
    
    # 保存修复后的结果
    with open("fixed_evaluation_results.json", "w") as f:
        json.dump(results, f, indent=2)
    
    if results:
        metrics_df = pd.DataFrame(results).T
        metrics_df.to_csv("fixed_evaluation_metrics.csv")
    
    print(f"\n✅ 修复后的评估完成，结果保存到:")
    print(f"  📄 fixed_evaluation_results.json")
    print(f"  📊 fixed_evaluation_metrics.csv")

if __name__ == "__main__":
    main()