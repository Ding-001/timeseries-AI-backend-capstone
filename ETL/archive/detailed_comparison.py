#!/usr/bin/env python3
"""
compare between optimal data set and exported wide table
"""
import pandas as pd
import numpy as np


def main():
    print("data matching analysis")
    print("="*60)

    # load data
    optimal_path = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"
    export_path = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL/iaq_wide_v2_export_20250718_154832.csv"

    print("loading data...")
    optimal_df = pd.read_csv(optimal_path)
    export_df = pd.read_csv(export_path)

    # show the basic information of the optimal data set
    print(f"\noptimal data set (C27_optimal_9rooms_84days_30min.csv):")
    print(f"- total rows: {len(optimal_df):,}")
    print(f"- columns: {list(optimal_df.columns)}")
    print(
        f"- time range: {optimal_df['Timeslot'].min()} to {optimal_df['Timeslot'].max()}")
    print(f"- number of rooms: {optimal_df['SpaceIdentifier'].nunique()}")
    print(f"- room list: {sorted(optimal_df['SpaceIdentifier'].unique())}")
    print(f"- metric types: {sorted(optimal_df['Metric'].unique())}")

    # convert the optimal data set to wide table format for comparison
    print(f"\nconverting optimal data set to wide table format...")
    optimal_wide = optimal_df.pivot_table(
        index=['Timeslot', 'SpaceIdentifier', 'Level', 'BuildingIdentifier'],
        columns='Metric',
        values='Value',
        aggfunc='first'
    ).reset_index()

    # rename columns to match the exported data format
    optimal_wide.columns.name = None
    optimal_wide = optimal_wide.rename(columns={
        'Timeslot': 'timeslot',
        'SpaceIdentifier': 'space_identifier',
        'Level': 'level',
        'BuildingIdentifier': 'building_identifier'
    })

    print(
        f"number of rows in the wide table after conversion: {len(optimal_wide):,}")
    print(
        f"columns in the wide table after conversion: {list(optimal_wide.columns)}")

    # standardize the time format
    optimal_wide['timeslot'] = pd.to_datetime(optimal_wide['timeslot'])
    export_df['timeslot'] = pd.to_datetime(export_df['timeslot'])

    # create matching keys
    optimal_wide['match_key'] = (
        optimal_wide['timeslot'].dt.strftime('%Y-%m-%d %H:%M:%S') + "_" +
        optimal_wide['space_identifier'].astype(str)
    )
    export_df['match_key'] = (
        export_df['timeslot'].dt.strftime('%Y-%m-%d %H:%M:%S') + "_" +
        export_df['space_identifier'].astype(str)
    )

    # analyze the matching situation
    optimal_keys = set(optimal_wide['match_key'])
    export_keys = set(export_df['match_key'])

    matched_keys = optimal_keys.intersection(export_keys)
    missing_from_export = optimal_keys - export_keys
    extra_in_export = export_keys - optimal_keys

    print(f"\ndata matching statistics:")
    print(
        f"- number of records in the optimal data set: {len(optimal_keys):,}")
    print(
        f"- number of records in the exported wide table: {len(export_keys):,}")
    print(f"- number of completely matched records: {len(matched_keys):,}")
    print(f"- coverage: {len(matched_keys)/len(optimal_keys)*100:.2f}%")

    if missing_from_export:
        print(f"\nrecords missing in the exported wide table:")
        print(f"    missing count: {len(missing_from_export):,}")

        # analyze the reason for the missing records
        missing_samples = list(missing_from_export)[:10]
        print(f"    missing samples: {missing_samples}")

        # analyze the missing time pattern
        missing_times = []
        missing_rooms = []
        for key in missing_samples:
            time_str, room = key.split("_", 1)
            missing_times.append(time_str)
            missing_rooms.append(room)

        print(f"    missing time samples: {missing_times[:5]}")
        print(f"    missing room samples: {missing_rooms[:5]}")

    else:
        print(f"\nmatch: all records in the optimal data set are found in the exported wide table!")

    if extra_in_export:
        print(f"\nextra records in the exported wide table:")
        print(f"extra count: {len(extra_in_export):,}")
        extra_samples = list(extra_in_export)[:10]
        print(f"extra samples: {extra_samples}")

        # analyze the time range of the extra data
        extra_times = []
        for key in extra_samples:
            time_str, room = key.split("_", 1)
            extra_times.append(time_str)
        print(f"extra time samples: {extra_times[:5]}")

    # analyze the matching situation of the metric values
    if matched_keys:
        print(f"\nmetric value matching analysis:")

        # select some matched records for value comparison
        sample_keys = list(matched_keys)[:100]  # first 100 samples

        metrics_to_check = ['co2', 'humidity', 'temperature']

        for metric in metrics_to_check:
            if metric in optimal_wide.columns and metric in export_df.columns:
                # get the sample data
                opt_sample = optimal_wide[optimal_wide['match_key'].isin(
                    sample_keys)].set_index('match_key')[metric]
                exp_sample = export_df[export_df['match_key'].isin(
                    sample_keys)].set_index('match_key')[metric]

                # ensure the index is aligned
                common_keys = opt_sample.index.intersection(exp_sample.index)
                opt_values = opt_sample.loc[common_keys]
                exp_values = exp_sample.loc[common_keys]

                # calculate the differences
                differences = np.abs(opt_values - exp_values)
                max_diff = differences.max()
                mean_diff = differences.mean()

                print(f"{metric}:")
                print(f"max difference: {max_diff:.3f}")
                print(f"mean difference: {mean_diff:.3f}")

                if mean_diff < 0.01:
                    print(f"excellent")
                elif mean_diff < 0.1:
                    print(f"good")
                else:
                    print(f"need to check")

    # summary evaluation
    print(f"\nevaluation:")
    coverage_rate = len(matched_keys)/len(optimal_keys) * \
        100 if optimal_keys else 0

    if coverage_rate >= 99:
        print(f"data completeness: {coverage_rate:.1f}% - perfect")
    elif coverage_rate >= 95:
        print(f"data completeness: {coverage_rate:.1f}% - excellent")
    elif coverage_rate >= 90:
        print(f"data completeness: {coverage_rate:.1f}% - good")
    else:
        print(f"data completeness: {coverage_rate:.1f}% - need to improve")

    # extra features value evaluation
    extra_features = len(export_df.columns) - 6  # subtract the basic 6 columns
    print(f"number of extra features: {extra_features}")

    if coverage_rate >= 95 and extra_features >= 20:
        print(f"\nconclusion: the exported wide table data can be used for TFT training!")
        print(f"- contains all the key data from the optimal data set")
        print(f"- provides rich extra features")
        print(f"- excellent data quality")
    elif coverage_rate >= 90:
        print(f"\nconclusion: the exported wide table data can be used for TFT training")
    else:
        print(f"\nconclusion: it is recommended to fill in the missing data first before training")


if __name__ == "__main__":
    main()
