#!/usr/bin/env python3
"""
evaluation script - use timestamp to align prediction and true value
"""

import pandas as pd
import numpy as np
import json
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def calculate_metrics(y_true, y_pred):
    """calculate evaluation metrics"""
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
    """denormalize test data by room"""
    denormalized_df = test_df.copy()

    tft_norm_params = full_params['tft_normalization']
    original_stats = full_params['original_stats']

    print("start denormalizing test data by room...")

    for idx, row in test_df.iterrows():
        space_name = row['SpaceIdentifier']

        for target in target_columns:
            normalized_val = test_df.at[idx, target]

            if target in tft_norm_params and space_name in tft_norm_params[target]:
                # reverse TFT GroupNormalizer
                tft_center = tft_norm_params[target][space_name]['center']
                tft_scale = tft_norm_params[target][space_name]['scale']
                step1_val = normalized_val * tft_scale + tft_center

                # reverse original data normalization
                if target in original_stats:
                    orig_mean = original_stats[target]['mean']
                    orig_std = original_stats[target]['std']
                    physical_val = step1_val * orig_std + orig_mean
                    denormalized_df.at[idx, target] = physical_val

    return denormalized_df


def identify_prediction_time_range(test_df):
    """identify prediction time range"""
    print("=== analyze test data time structure ===")

    # analyze each room's time range
    for space in test_df['SpaceIdentifier'].unique():
        space_data = test_df[test_df['SpaceIdentifier']
                             == space].sort_values('time_idx')
        print(f"room {space}:")
        print(
            f"time range: {space_data['time_idx'].min()} - {space_data['time_idx'].max()}")
        print(f"total time points: {len(space_data)}")
        print(
            f"last 24 time points: {space_data['time_idx'].iloc[-24:].tolist()}")
        print()

    # return last 24 time points (corresponds to the last part of the test set)
    last_24_time_idx = sorted(test_df['time_idx'].unique())[-24:]
    return last_24_time_idx


def main():
    print("=== fully corrected prediction accuracy evaluation ===")

    # read data
    pred_df = pd.read_csv("../results/prediction_results_physical.csv")
    test_df = pd.read_csv("../input_data/test_data.csv")

    with open("../prediction/full_denormalization_params.json", 'r') as f:
        full_params = json.load(f)

    target_columns = ["Temp", "CO2", "Humidity", "Occupancy"]

    print(f"prediction data: {len(pred_df)} rows")
    print(f"test data: {len(test_df)} rows")

    # denormalize test data
    print(f"\\n denormalizing test data...")
    test_physical = denormalize_test_data_by_room(
        test_df, full_params, target_columns)

    # identify prediction time range
    prediction_time_idx = identify_prediction_time_range(test_df)
    print(f"prediction time index: {prediction_time_idx}")

    # room mapping (ensure order consistency)
    space_mapping = {0: "K-C27-106", 1: "K-C27-107", 2: "K-C27-108",
                     3: "K-C27-109", 4: "K-C27-110", 5: "K-C27-G02",
                     6: "K-C27-G03", 7: "K-C27-G07", 8: "K-C27-G18"}

    results = {}

    for target in target_columns:
        print(f"\\n=== evaluate {target} ===")

        target_pred_data = pred_df[pred_df['target'] ==
                                   target].sort_values(['sample', 'time_step'])

        all_predictions = []
        all_actuals = []

        # process by sample (each sample corresponds to a room)
        for sample_idx in range(9):  # 9 rooms
            space_name = space_mapping[sample_idx]

            # get the prediction value for this sample (24 time steps)
            sample_preds = target_pred_data[target_pred_data['sample']
                                            == sample_idx]['predicted_physical'].values

            if len(sample_preds) != 24:
                print(
                    f"warning: sample {sample_idx} has abnormal prediction value: {len(sample_preds)}")
                continue

            # get the true value for the corresponding room in the prediction time range
            space_data = test_physical[
                (test_physical['SpaceIdentifier'] == space_name) &
                (test_physical['time_idx'].isin(prediction_time_idx))
            ].sort_values('time_idx')

            if len(space_data) != 24:
                print(
                    f"warning: room {space_name} has abnormal data points in the prediction time range: {len(space_data)}")
                # if data is less than 24 points, try to get the last 24 points
                space_data = test_physical[test_physical['SpaceIdentifier'] == space_name].sort_values(
                    'time_idx').tail(24)

            space_actuals = space_data[target].values[:24]  # 24 values

            if len(space_actuals) != 24:
                print(
                    f"error: room {space_name} has abnormal true value: {len(space_actuals)}")
                continue

            print(f"sample {sample_idx}({space_name}):")
            print(
                f"prediction value range: [{sample_preds.min():.2f}, {sample_preds.max():.2f}]")
            print(
                f"true value range: [{space_actuals.min():.2f}, {space_actuals.max():.2f}]")

            # calculate the correlation of this sample
            if len(sample_preds) == len(space_actuals):
                sample_corr = np.corrcoef(sample_preds, space_actuals)[0, 1]
                print(f"correlation: {sample_corr:.4f}")

                all_predictions.extend(sample_preds)
                all_actuals.extend(space_actuals)
            else:
                print(f"error: prediction value and true value do not match")

        if len(all_predictions) > 0:
            # calculate overall metrics
            metrics = calculate_metrics(
                np.array(all_actuals), np.array(all_predictions))
            results[target] = metrics

            print(f"\n{target} metrics:")
            print(f"MAE: {metrics['MAE']:.4f}")
            print(f"RMSE: {metrics['RMSE']:.4f}")
            print(f"R²: {metrics['R2']:.4f}")
            print(f"MAPE: {metrics['MAPE']:.2f}%")
            print(f"correlation: {metrics['Correlation']:.4f}")

            # performance evaluation
            if metrics['R2'] > 0.7:
                performance = "excellent"
            elif metrics['R2'] > 0.5:
                performance = "good"
            elif metrics['R2'] > 0.3:
                performance = "average"
            elif metrics['R2'] > 0:
                performance = "acceptable"
            else:
                performance = "need improvement"
            print(f"performance evaluation: {performance}")

    # calculate overall metrics
    if results:
        all_preds = []
        all_actuals = []

        for target in target_columns:
            if target in results:
                target_pred_data = pred_df[pred_df['target'] == target].sort_values(
                    ['sample', 'time_step'])

                for sample_idx in range(9):
                    space_name = space_mapping[sample_idx]
                    sample_preds = target_pred_data[target_pred_data['sample']
                                                    == sample_idx]['predicted_physical'].values

                    space_data = test_physical[
                        (test_physical['SpaceIdentifier'] == space_name) &
                        (test_physical['time_idx'].isin(prediction_time_idx))
                    ].sort_values('time_idx')

                    if len(space_data) < 24:
                        space_data = test_physical[test_physical['SpaceIdentifier'] == space_name].sort_values(
                            'time_idx').tail(24)

                    space_actuals = space_data[target].values[:24]

                    if len(sample_preds) == 24 and len(space_actuals) == 24:
                        all_preds.extend(sample_preds)
                        all_actuals.extend(space_actuals)

        if all_preds:
            overall_metrics = calculate_metrics(
                np.array(all_actuals), np.array(all_preds))
            results["Overall"] = overall_metrics

            print(f"\n=== overall performance ===")
            print(f"overall metrics:")
            print(f"MAE: {overall_metrics['MAE']:.4f}")
            print(f"RMSE: {overall_metrics['RMSE']:.4f}")
            print(f"R²: {overall_metrics['R2']:.4f}")
            print(f"MAPE: {overall_metrics['MAPE']:.2f}%")
            print(f"correlation: {overall_metrics['Correlation']:.4f}")

            if overall_metrics['R2'] > 0.8:
                overall_performance = "excellent"
            elif overall_metrics['R2'] > 0.6:
                overall_performance = "good"
            elif overall_metrics['R2'] > 0.4:
                overall_performance = "average"
            elif overall_metrics['R2'] > 0:
                overall_performance = "acceptable"
            else:
                overall_performance = "need improvement"
            print(f"overall performance: {overall_performance}")

    # save the results
    with open("corrected_evaluation_results.json", "w") as f:
        json.dump(results, f, indent=2)

    if results:
        metrics_df = pd.DataFrame(results).T
        metrics_df.to_csv("corrected_evaluation_metrics.csv")

    print(f"\nfully corrected evaluation completed, results saved to:")
    print(f"corrected_evaluation_results.json")
    print(f"corrected_evaluation_metrics.csv")

    return results


if __name__ == "__main__":
    main()
