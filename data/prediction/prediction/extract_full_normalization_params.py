#!/usr/bin/env python3
"""提取完整的归一化参数，包括TFT模型参数和原始数据统计"""

import torch
import json
import pandas as pd
import numpy as np

def extract_tft_normalization_params(model_path):
    """从TFT模型中提取GroupNormalizer参数"""
    print(f"加载模型: {model_path}")
    checkpoint = torch.load(model_path, map_location='cpu')
    
    # 提取normalizer参数
    normalizers = {}
    
    # 查找state_dict中的normalizer参数
    state_dict = checkpoint['state_dict']
    
    for key, value in state_dict.items():
        if 'target_normalizer' in key and isinstance(value, dict):
            print(f"找到目标归一化器: {key}")
            normalizers.update(value)
        elif 'normalizer' in key:
            print(f"找到归一化器参数: {key}")
            
    # 如果在state_dict中没找到，检查超参数
    if not normalizers and 'hyper_parameters' in checkpoint:
        hparams = checkpoint['hyper_parameters']
        if 'target_normalizer' in hparams:
            normalizers = hparams['target_normalizer']
            
    return normalizers

def calculate_original_stats():
    """计算原始数据的统计参数"""
    print("计算原始数据统计...")
    
    # 读取训练数据计算统计参数
    train_file = "/data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/TFT_data/train_data.csv"
    print(f"读取训练数据: {train_file}")
    
    train_df = pd.read_csv(train_file)
    target_columns = ["Temp", "CO2", "Humidity", "Occupancy"]
    
    original_stats = {}
    for target in target_columns:
        if target in train_df.columns:
            values = train_df[target].dropna()
            original_stats[target] = {
                "mean": float(values.mean()),
                "std": float(values.std()),
                "min": float(values.min()),
                "max": float(values.max()),
                "count": int(len(values))
            }
            print(f"  {target}: 均值={original_stats[target]['mean']:.2f}, 标准差={original_stats[target]['std']:.2f}")
    
    return original_stats

def main():
    print("=== 提取完整归一化参数 ===")
    
    # 1. 提取TFT模型的归一化参数
    model_path = "../train/models/best_multi.ckpt"
    tft_params = extract_tft_normalization_params(model_path)
    
    print(f"\nTFT归一化参数结构:")
    if tft_params:
        for target, spaces in tft_params.items():
            print(f"  {target}: {len(spaces)}个房间")
            for space_name in list(spaces.keys())[:3]:
                params = spaces[space_name]
                print(f"    {space_name}: center={params.get('center', 'N/A')}, scale={params.get('scale', 'N/A')}")
    else:
        print("  未找到TFT归一化参数")
    
    # 2. 计算原始数据统计参数
    original_stats = calculate_original_stats()
    
    # 3. 合并所有参数
    full_params = {
        "tft_normalization": tft_params,
        "original_stats": original_stats,
        "metadata": {
            "model_path": model_path,
            "extraction_time": pd.Timestamp.now().isoformat(),
            "description": "完整的两步归一化参数：TFT GroupNormalizer + 原始数据标准化"
        }
    }
    
    # 4. 保存参数
    output_file = "full_denormalization_params.json"
    with open(output_file, 'w') as f:
        json.dump(full_params, f, indent=2)
    
    print(f"\n✅ 完整归一化参数已保存到: {output_file}")
    print(f"   包含TFT模型参数和原始数据统计参数")
    
    # 验证参数完整性
    print("\n=== 参数验证 ===")
    target_columns = ["Temp", "CO2", "Humidity", "Occupancy"]
    
    for target in target_columns:
        has_tft = target in tft_params
        has_original = target in original_stats
        print(f"  {target}: TFT参数={'✓' if has_tft else '✗'}, 原始统计={'✓' if has_original else '✗'}")
        
        if has_tft:
            n_spaces = len(tft_params[target])
            print(f"    TFT参数覆盖{n_spaces}个房间")

if __name__ == "__main__":
    main()