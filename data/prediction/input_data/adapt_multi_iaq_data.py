#!/usr/bin/env python3
"""
multi-dimensional IAQ data to the format expected by the existing training script
"""

import pandas as pd
import numpy as np
from pathlib import Path
import os
import holidays
import json


def create_time_features(df):
    """
    create time features, adapt to the expected format of the existing training script
    """
    # rebuild datetime from hour_of_day and day_of_week
    base_time = pd.Timestamp('2024-12-31 13:00:00')

    # calculate actual time based on time_idx
    df['Timeslot'] = base_time + pd.to_timedelta(df['time_idx'], unit='h')

    # extract time features
    df['hour'] = df['hour_of_day']
    df['weekday'] = df['day_of_week']
    df['month'] = df['month']

    # create Australian public holiday marker
    aus_holidays = holidays.Australia(years=range(2024, 2026))
    df['is_public_holiday'] = df['Timeslot'].dt.date.isin(
        aus_holidays).astype(int)

    # create UNSW term marker (simplified version)
    df['unsw_term'] = 'term1'  # can be adjusted based on actual situation

    return df


def map_entity_to_space(df, room_mapping_path):
    """
    map entity_id back to SpaceIdentifier
    """
    room_mapping = pd.read_csv(room_mapping_path)
    df = df.merge(room_mapping, on='entity_id', how='left')
    df = df.rename(columns={'room_name': 'SpaceIdentifier'})
    return df


def prepare_multi_target_data(input_file, room_mapping_file):
    """
    prepare multi-target prediction data - include all IAQ dimensions
    """
    print(f"processing file: {input_file}")

    # read data
    df = pd.read_csv(input_file)
    print(f"original data shape: {df.shape}")
    print(f"original data columns: {df.columns.tolist()}")

    # map entity_id to SpaceIdentifier
    df = map_entity_to_space(df, room_mapping_file)

    # create time features
    df = create_time_features(df)

    # rename target columns to keep consistency
    target_columns = ['Temp', 'CO2', 'Humidity', 'Occupancy']
    renamed_columns = {}

    for col in target_columns:
        if col in df.columns:
            if col == 'Temp':
                renamed_columns[col] = 'Temp'
            else:
                renamed_columns[col] = col

    df = df.rename(columns=renamed_columns)

    # create mask column for handling missing values
    for col in ['Temp', 'CO2', 'Humidity', 'Occupancy']:
        if col in df.columns:
            df[f'{col}_mask'] = df[col].notna().astype(int)

    # select final columns
    final_columns = [
        'SpaceIdentifier', 'time_idx', 'Timeslot',
        'hour', 'weekday', 'month', 'is_public_holiday', 'unsw_term'
    ]

    # add target columns and mask columns
    for col in ['Temp', 'CO2', 'Humidity', 'Occupancy']:
        if col in df.columns:
            final_columns.append(col)
            final_columns.append(f'{col}_mask')

    df_final = df[final_columns].copy()

    # handle missing values
    for col in ['Temp', 'CO2', 'Humidity', 'Occupancy']:
        if col in df_final.columns:
            # use forward fill and backward fill to handle missing values
            df_final[col] = df_final.groupby('SpaceIdentifier')[col].fillna(
                method='ffill').fillna(method='bfill')
            # if there are still missing values, fill with 0
            df_final[col] = df_final[col].fillna(0)

    print(f"processed data shape: {df_final.shape}")
    print(f"processed data columns: {df_final.columns.tolist()}")

    # data quality check
    print(f"target columns statistics:")
    for col in ['Temp', 'CO2', 'Humidity', 'Occupancy']:
        if col in df_final.columns:
            print(f"{col}:")
            print(f"mean: {df_final[col].mean():.3f}")
            print(f"standard deviation: {df_final[col].std():.3f}")
            print(
                f"range: [{df_final[col].min():.3f}, {df_final[col].max():.3f}]")

    print(f"number of rooms: {df_final['SpaceIdentifier'].nunique()}")
    print(
        f"time range: {df_final['time_idx'].min()} - {df_final['time_idx'].max()}")

    return df_final


def main():
    print("=== multi-dimensional IAQ data adaptation started ===")

    # set path
    script_dir = Path(__file__).parent  # current directory is input_data
    tft_data_dir = Path(
        "/data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/TFT_data")
    output_dir = script_dir  # output to current directory (input_data)

    print(f"TFT data directory: {tft_data_dir}")
    print(f"output directory: {output_dir}")

    # create output directory
    output_dir.mkdir(exist_ok=True)

    # check input files
    input_files = {
        "train": tft_data_dir / "tft_data_temp_improved_train.csv",
        "val": tft_data_dir / "tft_data_temp_improved_val.csv",
        "test": tft_data_dir / "tft_data_temp_improved_test.csv"
    }

    room_mapping_file = tft_data_dir / "tft_data_temp_improved_room_mapping.csv"

    # check if all files exist
    all_files_exist = all(f.exists()
                          for f in input_files.values()) and room_mapping_file.exists()

    if not all_files_exist:
        print("missing required input files")
        for name, file in input_files.items():
            print(f"{name}: {file.exists()} - {file}")
        print(
            f"room_mapping: {room_mapping_file.exists()} - {room_mapping_file}")
        return

    print("all input files exist, start processing...")

    # process each dataset
    datasets = {}

    for name, input_file in input_files.items():
        print(f"processing {name} dataset...")
        df = prepare_multi_target_data(input_file, room_mapping_file)
        datasets[name] = df

        # save processed data
        output_file = output_dir / f"{name}_data.csv"
        df.to_csv(output_file, index=False)
        print(f"{name} dataset saved to: {output_file}")

    print(f"saving data to {output_dir}...")

    # create data info file
    target_columns = []
    for col in ['Temp', 'CO2', 'Humidity', 'Occupancy']:
        if col in datasets['train'].columns:
            target_columns.append(col)

    data_info = {
        "target_columns": target_columns,
        "time_features": ["hour", "weekday", "is_public_holiday"],
        "categorical_features": ["unsw_term"],
        "static_features": ["SpaceIdentifier"],
        "data_shape": {
            "train": list(datasets['train'].shape),
            "val": list(datasets['val'].shape),
            "test": list(datasets['test'].shape)
        },
        "time_range": {
            "min_time_idx": int(datasets['train']['time_idx'].min()),
            "max_time_idx": int(datasets['test']['time_idx'].max())
        },
        "rooms": list(datasets['train']['SpaceIdentifier'].unique())
    }

    with open(output_dir / "data_info.json", "w") as f:
        json.dump(data_info, f, indent=2)

    print("data adaptation completed!")

    print(f"=== data quality check ===")

    for name, df in datasets.items():
        print(f"{name} dataset:")
        print(f"shape: {df.shape}")
        print(f"missing values:")
        missing_counts = df.isnull().sum()
        for col, count in missing_counts[missing_counts > 0].items():
            print(f"{col}: {count}")
        if missing_counts.sum() == 0:
            print("no missing values")

        # target column statistics
        for col in target_columns:
            if col in df.columns:
                print(f"{col} statistics:")
                print(f"mean: {df[col].mean():.3f}")
                print(f"standard deviation: {df[col].std():.3f}")
                print(f"range: [{df[col].min():.3f}, {df[col].max():.3f}]")

    print(f"data info saved to {output_dir / 'data_info.json'}")
    print("=== multi-dimensional data adaptation completed ===")


if __name__ == "__main__":
    main()
