#!/usr/bin/env python3
"""完全修复的评估脚本 - 使用时间戳精确对齐预测和真实值"""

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

def identify_prediction_time_range(test_df):
    """识别预测对应的时间范围"""
    print("=== 分析测试数据时间结构 ===")
    
    # 分析每个房间的时间范围
    for space in test_df['SpaceIdentifier'].unique():
        space_data = test_df[test_df['SpaceIdentifier'] == space].sort_values('time_idx')
        print(f"房间 {space}:")
        print(f"  时间范围: {space_data['time_idx'].min()} - {space_data['time_idx'].max()}")
        print(f"  总时间点: {len(space_data)}")
        print(f"  最后24个时间点: {space_data['time_idx'].iloc[-24:].tolist()}")
        print()
    
    # 返回最后24个时间点（预测通常对应测试集的最后部分）
    last_24_time_idx = sorted(test_df['time_idx'].unique())[-24:]
    return last_24_time_idx

def main():
    print("=== 完全修复的预测精度评估 ===")
    
    # 读取数据
    pred_df = pd.read_csv("../results/prediction_results_physical.csv")
    test_df = pd.read_csv("../input_data/test_data.csv")
    
    with open("../prediction/full_denormalization_params.json", 'r') as f:
        full_params = json.load(f)
    
    target_columns = ["Temp", "CO2", "Humidity", "Occupancy"]
    
    print(f"预测数据: {len(pred_df)}行")
    print(f"测试数据: {len(test_df)}行")
    
    # 逆归一化测试数据
    print(f"\\n逆归一化测试数据...")
    test_physical = denormalize_test_data_by_room(test_df, full_params, target_columns)
    
    # 识别预测对应的时间范围
    prediction_time_idx = identify_prediction_time_range(test_df)
    print(f"预测对应的时间索引: {prediction_time_idx}")
    
    # 房间映射（确保顺序一致）
    space_mapping = {0: "K-C27-106", 1: "K-C27-107", 2: "K-C27-108", 
                     3: "K-C27-109", 4: "K-C27-110", 5: "K-C27-G02", 
                     6: "K-C27-G03", 7: "K-C27-G07", 8: "K-C27-G18"}
    
    results = {}
    
    for target in target_columns:
        print(f"\\n=== 评估 {target} ===")
        
        target_pred_data = pred_df[pred_df['target'] == target].sort_values(['sample', 'time_step'])
        
        all_predictions = []
        all_actuals = []
        
        # 按样本处理（每个样本对应一个房间）
        for sample_idx in range(9):  # 9个房间
            space_name = space_mapping[sample_idx]
            
            # 获取该样本的预测值（24个时间步）
            sample_preds = target_pred_data[target_pred_data['sample'] == sample_idx]['predicted_physical'].values
            
            if len(sample_preds) != 24:
                print(f"  警告: 样本{sample_idx}预测值数量异常: {len(sample_preds)}")
                continue
            
            # 获取对应房间在预测时间范围内的真实值
            space_data = test_physical[
                (test_physical['SpaceIdentifier'] == space_name) & 
                (test_physical['time_idx'].isin(prediction_time_idx))
            ].sort_values('time_idx')
            
            if len(space_data) != 24:
                print(f"  警告: 房间{space_name}在预测时间范围内的数据点数量: {len(space_data)}")
                # 如果数据不足24个点，尝试取最后24个点
                space_data = test_physical[test_physical['SpaceIdentifier'] == space_name].sort_values('time_idx').tail(24)
            
            space_actuals = space_data[target].values[:24]  # 确保取24个值
            
            if len(space_actuals) != 24:
                print(f"  错误: 房间{space_name}真实值数量仍然异常: {len(space_actuals)}")
                continue
            
            print(f"  样本{sample_idx}({space_name}):")
            print(f"    预测值范围: [{sample_preds.min():.2f}, {sample_preds.max():.2f}]")
            print(f"    真实值范围: [{space_actuals.min():.2f}, {space_actuals.max():.2f}]")
            
            # 计算该样本的相关性
            if len(sample_preds) == len(space_actuals):
                sample_corr = np.corrcoef(sample_preds, space_actuals)[0, 1]
                print(f"    相关性: {sample_corr:.4f}")
                
                all_predictions.extend(sample_preds)
                all_actuals.extend(space_actuals)
            else:
                print(f"    错误: 预测值和真实值数量不匹配")
        
        if len(all_predictions) > 0:
            # 计算整体指标
            metrics = calculate_metrics(np.array(all_actuals), np.array(all_predictions))
            results[target] = metrics
            
            print(f"\\n📊 {target} 性能指标:")
            print(f"  MAE: {metrics['MAE']:.4f}")
            print(f"  RMSE: {metrics['RMSE']:.4f}")
            print(f"  R²: {metrics['R2']:.4f}")
            print(f"  MAPE: {metrics['MAPE']:.2f}%")
            print(f"  相关系数: {metrics['Correlation']:.4f}")
            
            # 性能评价
            if metrics['R2'] > 0.7:
                performance = "优秀"
            elif metrics['R2'] > 0.5:
                performance = "良好" 
            elif metrics['R2'] > 0.3:
                performance = "一般"
            elif metrics['R2'] > 0:
                performance = "可接受"
            else:
                performance = "需改进"
            print(f"  🎯 性能评价: {performance}")
    
    # 计算整体指标
    if results:
        all_preds = []
        all_actuals = []
        
        for target in target_columns:
            if target in results:
                target_pred_data = pred_df[pred_df['target'] == target].sort_values(['sample', 'time_step'])
                
                for sample_idx in range(9):
                    space_name = space_mapping[sample_idx]
                    sample_preds = target_pred_data[target_pred_data['sample'] == sample_idx]['predicted_physical'].values
                    
                    space_data = test_physical[
                        (test_physical['SpaceIdentifier'] == space_name) & 
                        (test_physical['time_idx'].isin(prediction_time_idx))
                    ].sort_values('time_idx')
                    
                    if len(space_data) < 24:
                        space_data = test_physical[test_physical['SpaceIdentifier'] == space_name].sort_values('time_idx').tail(24)
                    
                    space_actuals = space_data[target].values[:24]
                    
                    if len(sample_preds) == 24 and len(space_actuals) == 24:
                        all_preds.extend(sample_preds)
                        all_actuals.extend(space_actuals)
        
        if all_preds:
            overall_metrics = calculate_metrics(np.array(all_actuals), np.array(all_preds))
            results["Overall"] = overall_metrics
            
            print(f"\\n=== 整体性能 ===")
            print(f"📊 整体指标:")
            print(f"  MAE: {overall_metrics['MAE']:.4f}")
            print(f"  RMSE: {overall_metrics['RMSE']:.4f}")
            print(f"  R²: {overall_metrics['R2']:.4f}")
            print(f"  MAPE: {overall_metrics['MAPE']:.2f}%")
            print(f"  相关系数: {overall_metrics['Correlation']:.4f}")
            
            if overall_metrics['R2'] > 0.8:
                overall_performance = "优秀"
            elif overall_metrics['R2'] > 0.6:
                overall_performance = "良好"
            elif overall_metrics['R2'] > 0.4:
                overall_performance = "一般"
            elif overall_metrics['R2'] > 0:
                overall_performance = "可接受"
            else:
                overall_performance = "需改进"
            print(f"  🎯 整体性能: {overall_performance}")
    
    # 保存修复后的结果
    with open("corrected_evaluation_results.json", "w") as f:
        json.dump(results, f, indent=2)
    
    if results:
        metrics_df = pd.DataFrame(results).T
        metrics_df.to_csv("corrected_evaluation_metrics.csv")
    
    print(f"\\n✅ 完全修复的评估完成，结果保存到:")
    print(f"  📄 corrected_evaluation_results.json")
    print(f"  📊 corrected_evaluation_metrics.csv")
    
    return results

if __name__ == "__main__":
    main()