#!/usr/bin/env python3
"""
IAQ prediction
directly process raw CSV format data and output denormalized prediction results
usage: python iaq_prediction_service.py input_csv_path [output_csv_path]

input format: C27_2025_IAQ_data_wide_merged.csv
columns: BuildingIdentifier,SpaceIdentifier,Level,Timeslot,CO2,Humidity,Occupancy,Temp
output: denormalized prediction results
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
    print(f"error: missing dependency package {e}")
    print("please install: pip install pytorch-forecasting scikit-learn")
    sys.exit(1)


class IAQPredictionService:
    def __init__(self, model_path="best_multi.ckpt", params_path="full_denormalization_params.json"):
        """
        initialize IAQ prediction service
        """
        self.script_dir = Path(__file__).parent
        self.model_path = self.script_dir / model_path
        self.params_path = self.script_dir / params_path

        # check file existence
        if not self.model_path.exists():
            raise FileNotFoundError(f"model file not found: {self.model_path}")
        if not self.params_path.exists():
            raise FileNotFoundError(
                f"parameter file not found: {self.params_path}")

        # load denormalization parameters
        with open(self.params_path, 'r') as f:
            self.full_params = json.load(f)

        self.target_columns = ["Temp", "CO2", "Humidity", "Occupancy"]

        # dynamically build room mapping, based on actual rooms in parameter file
        tft_norm_params = self.full_params['tft_normalization']
        available_spaces = set()
        for target in self.target_columns:
            if target in tft_norm_params:
                available_spaces.update(tft_norm_params[target].keys())

        # create dynamic mapping
        self.available_spaces = sorted(list(available_spaces))
        self.space_mapping = {i: space for i,
                              space in enumerate(self.available_spaces)}
        self.reverse_space_mapping = {
            v: k for k, v in self.space_mapping.items()}

        print(f"IAQ prediction service initialized")
        print(f"model: {self.model_path}")
        print(f"parameters: {self.params_path}")

    def preprocess_data(self, df):
        """
        preprocess raw CSV data, convert to TFT required format
        """
        print("starting data preprocessing...")

        # copy data to avoid modifying original data
        processed_df = df.copy()

        # convert time format
        processed_df['Timeslot'] = pd.to_datetime(processed_df['Timeslot'])

        # filter known rooms
        processed_df = processed_df[processed_df['SpaceIdentifier'].isin(
            self.available_spaces)]

        if len(processed_df) == 0:
            raise ValueError(
                f"no data found for known rooms: {self.available_spaces}")

        # sort
        processed_df = processed_df.sort_values(
            ['SpaceIdentifier', 'Timeslot']).reset_index(drop=True)

        # create time index
        min_time = processed_df['Timeslot'].min()
        processed_df['time_idx'] = (
            (processed_df['Timeslot'] - min_time).dt.total_seconds() / 3600).astype(int)

        # create time features
        processed_df['hour'] = processed_df['Timeslot'].dt.hour
        processed_df['weekday'] = processed_df['Timeslot'].dt.weekday
        processed_df['month'] = processed_df['Timeslot'].dt.month

        # create Australian public holidays
        aus_holidays = holidays.Australia(years=range(2024, 2026))
        processed_df['is_public_holiday'] = processed_df['Timeslot'].dt.date.isin(
            aus_holidays).astype(int)

        # create UNSW term
        processed_df['unsw_term'] = 'term1'

        # map room ID
        processed_df['SpaceIdentifier_num'] = processed_df['SpaceIdentifier'].map(
            self.reverse_space_mapping)
        processed_df = processed_df.dropna(subset=['SpaceIdentifier_num'])
        processed_df['SpaceIdentifier'] = processed_df['SpaceIdentifier_num'].astype(
            str)

        # process target variables
        for col in self.target_columns:
            if col not in processed_df.columns:
                processed_df[col] = np.nan
            else:
                # ensure data type is numeric
                processed_df[col] = pd.to_numeric(
                    processed_df[col], errors='coerce')
            # create mask column
            processed_df[f"{col}_mask"] = processed_df[col].isna().astype(int)

        # data normalization (using original statistics)
        original_stats = self.full_params['original_stats']
        for col in self.target_columns:
            if col in original_stats:
                mean_val = original_stats[col]['mean']
                std_val = original_stats[col]['std']
                processed_df[col] = (processed_df[col] - mean_val) / std_val

        # fill missing values with 0 (after normalization)
        for col in self.target_columns:
            processed_df[col] = processed_df[col].fillna(0.0)

        print(f"processed data shape: {processed_df.shape}")
        print(
            f"time range: {processed_df['Timeslot'].min()} to {processed_df['Timeslot'].max()}")
        print(f"room count: {processed_df['SpaceIdentifier'].nunique()}")

        return processed_df

    def create_dataset(self, processed_df):
        """
        create TFT dataset
        """
        print("creating TFT dataset...")

        # check data length
        min_required_length = 84 + 24  # encoder_length + prediction_length
        space_counts = processed_df.groupby('SpaceIdentifier').size()
        valid_spaces = space_counts[space_counts >= min_required_length].index

        if len(valid_spaces) == 0:
            raise ValueError(
                f"no room has enough data (at least {min_required_length} time points)")

        processed_df = processed_df[processed_df['SpaceIdentifier'].isin(
            valid_spaces)]

        # create target variable normalizer
        target_normalizer = MultiNormalizer(
            [GroupNormalizer(groups=["SpaceIdentifier"]) for _ in self.target_columns])

        # create training dataset (for building normalizer)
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
            time_varying_unknown_reals=self.target_columns +
            [f"{col}_mask" for col in self.target_columns],
            static_categoricals=["SpaceIdentifier"],
            time_varying_known_categoricals=["unsw_term"],
            add_relative_time_idx=True,
            add_target_scales=True,
            target_normalizer=target_normalizer,
            allow_missing_timesteps=True
        )

        # create prediction dataset
        prediction_dataset = TimeSeriesDataSet.from_dataset(
            training, processed_df, predict=True, stop_randomization=True)

        print(f"training set sample count: {len(training)}")
        print(f"prediction set sample count: {len(prediction_dataset)}")

        return training, prediction_dataset

    def load_model_and_predict(self, prediction_dataset):
        """
        load model and execute prediction
        """
        print("loading model and executing prediction...")

        # ===== default: automatic mode (recommended for Windows, supports GPU/CPU auto-switching) =====
        model = TemporalFusionTransformer.load_from_checkpoint(
            str(self.model_path))
        # =========================================================
        # ===== if you need to force CPU usage on Docker/Linux, uncomment the following =====
        # import os
        # os.environ["CUDA_VISIBLE_DEVICES"] = ""
        # model = TemporalFusionTransformer.load_from_checkpoint(str(self.model_path), map_location='cpu')
        # model.to('cpu')
        # =========================================================
        model.eval()

        # execute prediction
        predictions = model.predict(
            prediction_dataset, mode="prediction", return_index=True)
        pred_list = predictions[0]  # prediction values
        index_df = predictions[1]   # index information

        # stack prediction tensors
        pred_values_tft_normalized = torch.stack(
            [tensor.cpu() for tensor in pred_list], dim=-1)

        print(f"prediction result shape: {pred_values_tft_normalized.shape}")

        return pred_values_tft_normalized, index_df

    def denormalize_predictions(self, pred_values_tft_normalized, index_df):
        """
        execute two-step denormalization, get physical quantities
        """
        print("executing two-step denormalization...")

        tft_norm_params = self.full_params['tft_normalization']
        original_stats = self.full_params['original_stats']

        pred_values_physical = pred_values_tft_normalized.clone()

        for sample_idx in range(pred_values_tft_normalized.shape[0]):
            # get room ID
            space_id = index_df.iloc[sample_idx]['SpaceIdentifier']
            if isinstance(space_id, str):
                space_id_int = int(space_id)
                space_name = self.space_mapping.get(
                    space_id_int, self.available_spaces[0] if self.available_spaces else "Unknown")
            else:
                space_name = self.space_mapping.get(
                    int(space_id), self.available_spaces[0] if self.available_spaces else "Unknown")

            for target_idx, target in enumerate(self.target_columns):
                if target in tft_norm_params and space_name in tft_norm_params[target]:
                    # reverse TFT GroupNormalizer
                    tft_center = tft_norm_params[target][space_name]['center']
                    tft_scale = tft_norm_params[target][space_name]['scale']

                    step1_values = pred_values_tft_normalized[sample_idx,
                                                              :, target_idx] * tft_scale + tft_center

                    # reverse original data normalization
                    if target in original_stats:
                        orig_mean = original_stats[target]['mean']
                        orig_std = original_stats[target]['std']

                        step2_values = step1_values * orig_std + orig_mean
                        pred_values_physical[sample_idx,
                                             :, target_idx] = step2_values
                    else:
                        print(
                            f"warning: original statistics not found for {target}")
                        pred_values_physical[sample_idx,
                                             :, target_idx] = step1_values
                else:
                    print(
                        f"warning: TFT normalization parameters not found for {target} in {space_name}")

        pred_values = pred_values_physical.numpy()

        print("denormalization completed!")
        print("physical quantity prediction statistics:")
        for i, target in enumerate(self.target_columns):
            target_data = pred_values[:, :, i]
            print(
                f"{target}: mean={target_data.mean():.2f}, range=[{target_data.min():.2f}, {target_data.max():.2f}]")

            # sanity check
            if target == 'Temp':
                reasonable = 15 <= target_data.mean(
                ) <= 30 and 10 <= target_data.min() and target_data.max() <= 35
            elif target == 'CO2':
                reasonable = 300 <= target_data.mean() <= 800 and target_data.min(
                ) >= 250 and target_data.max() <= 2000
            elif target == 'Humidity':
                reasonable = 20 <= target_data.mean(
                ) <= 80 and target_data.min() >= 0 and target_data.max() <= 100
            elif target == 'Occupancy':
                reasonable = 0 <= target_data.mean(
                ) <= 50 and target_data.min() >= 0 and target_data.max() <= 100
            else:
                reasonable = True

            print(f"sanity check: {'YES' if reasonable else 'NO'}")

        return pred_values, index_df

    def format_results(self, pred_values, index_df, input_df):
        """
        format prediction results to the same CSV format as input
        """
        print("formatting prediction results...")

        results = []
        for i in range(pred_values.shape[0]):
            space_id = index_df.iloc[i]['SpaceIdentifier']
            space_name = self.space_mapping.get(
                int(space_id), f"Room_{space_id}")

            # get basic information of the room in input data
            room_data = input_df[input_df['SpaceIdentifier']
                                 == space_name].iloc[0]

            for t in range(pred_values.shape[1]):
                # calculate prediction time (based on the last time point)
                last_time = pd.to_datetime(
                    input_df[input_df['SpaceIdentifier'] == space_name]['Timeslot']).max()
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

        print(f"result count: {len(results_df)}")
        return results_df

    def predict(self, input_csv_path, output_csv_path=None):
        """
        main prediction method
        """
        print(f"=== IAQ prediction service ===")
        print(f"input file: {input_csv_path}")

        # check input file
        if not os.path.exists(input_csv_path):
            raise FileNotFoundError(f"input file not found: {input_csv_path}")

        # read data
        print("reading raw data...")
        df = pd.read_csv(input_csv_path)
        print(f"raw data shape: {df.shape}")
        print(f"columns: {list(df.columns)}")

        # preprocess data
        processed_df = self.preprocess_data(df)

        # create dataset
        training, prediction_dataset = self.create_dataset(processed_df)

        # prediction
        pred_values_tft_normalized, index_df = self.load_model_and_predict(
            prediction_dataset)

        # denormalization
        pred_values, index_df = self.denormalize_predictions(
            pred_values_tft_normalized, index_df)

        # format results
        results_df = self.format_results(pred_values, index_df, df)

        # save results
        if output_csv_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_csv_path = f"iaq_predictions_{timestamp}.csv"

        results_df.to_csv(output_csv_path, index=False)

        print(f"\nprediction completed!")
        print(f"output file: {output_csv_path}")
        print(f"prediction record count: {len(results_df)}")
        print(f"involved rooms: {results_df['SpaceIdentifier'].nunique()}")
        print(
            f"time range: {results_df['Timeslot'].min()} to {results_df['Timeslot'].max()}")

        return results_df


def main():
    if len(sys.argv) < 2:
        print(
            "usage: python iaq_prediction_service.py input_csv_path [output_csv_path]")
        print("input format: C27_2025_IAQ_data_wide_merged.csv")
        sys.exit(1)

    input_csv_path = sys.argv[1]
    output_csv_path = sys.argv[2] if len(sys.argv) > 2 else None

    # create service instance
    service = IAQPredictionService()

    # execute prediction
    results = service.predict(input_csv_path, output_csv_path)

    print("\n=== prediction summary ===")
    for target in ["Temp", "CO2", "Humidity", "Occupancy"]:
        if target in results.columns:
            data = results[target]
            print(
                f"{target}: mean={data.mean():.2f}, range=[{data.min():.2f}, {data.max():.2f}]")


if __name__ == "__main__":
    main()
