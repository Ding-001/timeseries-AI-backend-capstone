#!/usr/bin/env python3
"""
extract full normalization parameters
including TFT model parameters and original data statistics
"""

import torch
import json
import pandas as pd
import numpy as np


def extract_tft_normalization_params(model_path):
    """extract GroupNormalizer parameters from TFT model"""
    print(f"loading model: {model_path}")
    checkpoint = torch.load(model_path, map_location='cpu')

    # extract normalizer parameters
    normalizers = {}

    # find normalizer parameters in state_dict
    state_dict = checkpoint['state_dict']

    for key, value in state_dict.items():
        if 'target_normalizer' in key and isinstance(value, dict):
            print(f"found target normalizer: {key}")
            normalizers.update(value)
        elif 'normalizer' in key:
            print(f"found normalizer parameters: {key}")

    # if not found in state_dict, check hyper parameters
    if not normalizers and 'hyper_parameters' in checkpoint:
        hparams = checkpoint['hyper_parameters']
        if 'target_normalizer' in hparams:
            normalizers = hparams['target_normalizer']

    return normalizers


def calculate_original_stats():
    """calculate original data statistics"""
    print("calculating original data statistics...")

    # read training data and calculate statistics
    train_file = "/data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/TFT_data/train_data.csv"
    print(f"reading training data: {train_file}")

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
            print(
                f"{target}: mean={original_stats[target]['mean']:.2f}, std={original_stats[target]['std']:.2f}")

    return original_stats


def main():
    print("=== extract full normalization parameters ===")

    # 1. extract TFT model normalization parameters
    model_path = "../train/models/best_multi.ckpt"
    tft_params = extract_tft_normalization_params(model_path)

    print(f"\nTFT normalization parameters structure:")
    if tft_params:
        for target, spaces in tft_params.items():
            print(f"{target}: {len(spaces)} rooms")
            for space_name in list(spaces.keys())[:3]:
                params = spaces[space_name]
                print(
                    f"{space_name}: center={params.get('center', 'N/A')}, scale={params.get('scale', 'N/A')}")
    else:
        print("no TFT normalization parameters found")

    # 2. calculate original data statistics
    original_stats = calculate_original_stats()

    # 3. merge all parameters
    full_params = {
        "tft_normalization": tft_params,
        "original_stats": original_stats,
        "metadata": {
            "model_path": model_path,
            "extraction_time": pd.Timestamp.now().isoformat(),
            "description": "full normalization parameters: TFT GroupNormalizer + original data normalization"
        }
    }

    # 4. save parameters
    output_file = "full_denormalization_params.json"
    with open(output_file, 'w') as f:
        json.dump(full_params, f, indent=2)

    print(f"\nfull normalization parameters saved to: {output_file}")
    print(f"contains TFT model parameters and original data statistics")

    # verify parameter completeness
    print("\n=== parameter verification ===")
    target_columns = ["Temp", "CO2", "Humidity", "Occupancy"]

    for target in target_columns:
        has_tft = target in tft_params
        has_original = target in original_stats
        print(
            f"{target}: TFT parameters={'yes' if has_tft else 'no'}, original statistics={'yes' if has_original else 'no'}")

        if has_tft:
            n_spaces = len(tft_params[target])
            print(f"TFT parameters cover {n_spaces} rooms")


if __name__ == "__main__":
    main()
