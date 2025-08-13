#!/usr/bin/env python3
"""
verify the quality of the 30-minute aggregated dataset
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# data file path
DATA_FILE = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"


def load_and_basic_check():
    """load data and perform basic checks"""
    print("=== 30-minute aggregated data quality verification ===")
    print(f"data file: {DATA_FILE}")

    # load data
    df = pd.read_csv(DATA_FILE)
    df['Timeslot'] = pd.to_datetime(df['Timeslot'])

    print(f"\n=== basic information ===")
    print(f"data shape: {df.shape}")
    print(
        f"memory usage: {df.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")
    print(f"time range: {df['Timeslot'].min()} to {df['Timeslot'].max()}")

    # column information
    print(f"\n=== column information ===")
    print(df.dtypes)
    print(f"\ncolumn names: {list(df.columns)}")

    return df


def check_time_consistency(df):
    """check the time consistency"""
    print(f"\n=== time consistency check ===")

    # check the time interval
    unique_times = sorted(df['Timeslot'].unique())
    print(f"number of unique time points: {len(unique_times)}")

    # check the 30-minute interval
    print(f"first 10 time points:")
    for i, time_point in enumerate(unique_times[:10]):
        print(f"  {i+1}: {time_point}")

    # verify the time interval
    time_diffs = []
    for i in range(1, min(100, len(unique_times))):  # check the first 100 intervals
        diff = (unique_times[i] - unique_times[i-1]).total_seconds() / 60
        time_diffs.append(diff)

    print(f"\ninterval statistics (minutes):")
    print(f"average interval: {np.mean(time_diffs):.1f} minutes")
    print(f"minimum interval: {np.min(time_diffs):.1f} minutes")
    print(f"maximum interval: {np.max(time_diffs):.1f} minutes")
    print(f"standard deviation: {np.std(time_diffs):.1f} minutes")

    # check if all are 30-minute intervals
    non_30min = [diff for diff in time_diffs if abs(diff - 30) > 1]
    print(f"number of non-30-minute intervals: {len(non_30min)}")

    return unique_times


def check_data_completeness(df):
    """check the data completeness"""
    print(f"\n=== data completeness check ===")

    # check the missing values
    print(f"missing value statistics:")
    missing_stats = df.isnull().sum()
    for col, missing in missing_stats.items():
        pct = missing / len(df) * 100
        print(f"  {col}: {missing} ({pct:.2f}%)")

    # check the distribution of each metric
    print(f"\ndistribution of each metric:")
    metric_counts = df['Metric'].value_counts()
    total_records = len(df)
    for metric, count in metric_counts.items():
        pct = count / total_records * 100
        print(f"  {metric}: {count:,} ({pct:.1f}%)")

    # check the distribution of each room
    print(f"\ndistribution of each room:")
    room_counts = df['SpaceIdentifier'].value_counts()
    for room, count in room_counts.items():
        pct = count / total_records * 100
        print(f"  {room}: {count:,} ({pct:.1f}%)")

    # check the number of data for each room and each metric
    print(f"\nnumber of data for each room and each metric:")
    for room in df['SpaceIdentifier'].unique():
        room_data = df[df['SpaceIdentifier'] == room]
        print(f"  {room}:")
        for metric in df['Metric'].unique():
            metric_count = len(room_data[room_data['Metric'] == metric])
            print(f"    {metric}: {metric_count}")


def check_data_quality(df):
    """check the data quality"""
    print(f"\n=== data quality check ===")

    # check the value range of each metric
    print(f"value range of each metric:")
    for metric in df['Metric'].unique():
        metric_data = df[df['Metric'] == metric]['Value']
        print(f"\n{metric}:")
        print(f"number: {len(metric_data):,}")
        print(f"minimum value: {metric_data.min():.2f}")
        print(f"maximum value: {metric_data.max():.2f}")
        print(f"mean value: {metric_data.mean():.2f}")
        print(f"median value: {metric_data.median():.2f}")
        print(f"standard deviation: {metric_data.std():.2f}")

        # check the outliers
        Q1 = metric_data.quantile(0.25)
        Q3 = metric_data.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR

        outliers = metric_data[(metric_data < lower_bound)
                               | (metric_data > upper_bound)]
        print(
            f"number of outliers: {len(outliers)} ({len(outliers)/len(metric_data)*100:.2f}%)")

    # check the duplicates
    print(f"\nduplicates check:")
    duplicates = df.duplicated(
        subset=['Timeslot', 'SpaceIdentifier', 'Metric'])
    print(f"number of duplicates: {duplicates.sum()}")

    # check the data consistency
    print(f"\ndata consistency check:")

    # each time point should have 4 metrics for each room
    time_room_metrics = df.groupby(['Timeslot', 'SpaceIdentifier'])[
        'Metric'].count()
    incomplete_time_rooms = time_room_metrics[time_room_metrics < 4]
    print(
        f"number of incomplete time-room combinations: {len(incomplete_time_rooms)}")

    if len(incomplete_time_rooms) > 0:
        print(f"5 incomplete combinations:")
        for (time, room), metric_count in incomplete_time_rooms.head().items():
            print(f"{time} - {room}: {metric_count} metrics")


def check_temporal_patterns(df):
    """check the temporal patterns"""
    print(f"\n=== temporal patterns check ===")

    # add time features
    df_temp = df.copy()
    df_temp['hour'] = df_temp['Timeslot'].dt.hour
    df_temp['day_of_week'] = df_temp['Timeslot'].dt.dayofweek
    df_temp['date'] = df_temp['Timeslot'].dt.date

    # count by hour
    print(f"data distribution by hour:")
    hourly_counts = df_temp['hour'].value_counts().sort_index()
    print(
        f"hour range: {hourly_counts.index.min()} - {hourly_counts.index.max()}")
    print(
        f"hour with most data: {hourly_counts.idxmax()} ({hourly_counts.max():,} rows)")
    print(
        f"hour with least data: {hourly_counts.idxmin()} ({hourly_counts.min():,} rows)")

    # check if only whole hours and 30 minutes
    minutes = df_temp['Timeslot'].dt.minute.unique()
    print(f"minute values: {sorted(minutes)}")

    # count by date
    daily_counts = df_temp.groupby('date').size()
    print(f"\ndata distribution by date:")
    print(f"total number of days: {len(daily_counts)}")
    print(f"average number of records per day: {daily_counts.mean():.1f}")
    print(
        f"standard deviation of number of records per day: {daily_counts.std():.1f}")
    print(
        f"date with most data: {daily_counts.idxmax()} ({daily_counts.max():,} rows)")
    print(
        f"date with least data: {daily_counts.idxmin()} ({daily_counts.min():,} rows)")


def check_cross_room_consistency(df):
    """check the consistency of data between rooms"""
    print(f"\n=== room consistency check ===")

    # check the number of rooms with data at each time point
    time_room_counts = df.groupby('Timeslot')['SpaceIdentifier'].nunique()

    print(f"number of rooms covered at each time point:")
    print(f"average number of rooms covered: {time_room_counts.mean():.1f}")
    print(f"maximum number of rooms covered: {time_room_counts.max()}")
    print(f"minimum number of rooms covered: {time_room_counts.min()}")

    # time points with data for all 9 rooms
    full_coverage_times = time_room_counts[time_room_counts == 9]
    print(
        f"time points with data for all 9 rooms: {len(full_coverage_times)} / {len(time_room_counts)} ({len(full_coverage_times)/len(time_room_counts)*100:.1f}%)")

    # check the pattern of missing rooms
    incomplete_times = time_room_counts[time_room_counts < 9]
    if len(incomplete_times) > 0:
        print(f"\nincomplete time points analysis:")
        print(f"number of incomplete time points: {len(incomplete_times)}")
        print(f"5 incomplete time points:")
        for time_point, room_count in incomplete_times.head().items():
            missing_rooms = 9 - room_count
            print(f"{time_point}: {room_count} rooms (missing {missing_rooms})")


def sample_data_inspection(df):
    """sample data inspection"""
    print(f"\n=== sample data inspection ===")

    # randomly select a time point to view detailed data
    sample_time = df['Timeslot'].unique()[100]  # the 100th time point
    sample_data = df[df['Timeslot'] == sample_time].sort_values(
        ['SpaceIdentifier', 'Metric'])

    print(f"sample time point: {sample_time}")
    print(f"data at this time point:")
    print(sample_data[['SpaceIdentifier', 'Metric', 'Value']
                      ].to_string(index=False))

    # check the time series of a room
    sample_room = 'K-C27-106'
    sample_metric = 'Temperature'
    room_series = df[(df['SpaceIdentifier'] == sample_room) & (
        df['Metric'] == sample_metric)].sort_values('Timeslot')

    print(f"\nsample room time series: {sample_room} - {sample_metric}")
    print(f"number of records: {len(room_series)}")
    print(f"first 10 records:")
    for _, row in room_series.head(10).iterrows():
        print(f"  {row['Timeslot']}: {row['Value']:.2f}")


def main():
    """main function"""
    # load data
    df = load_and_basic_check()

    # check the quality of each metric
    unique_times = check_time_consistency(df)
    check_data_completeness(df)
    check_data_quality(df)
    check_temporal_patterns(df)
    check_cross_room_consistency(df)
    sample_data_inspection(df)

    # summary
    print(f"\n=== quality verification summary ===")
    print(f"basic information: {df.shape[0]:,} rows, {df.shape[1]} columns")
    print(f"time range: {df['Timeslot'].min()} to {df['Timeslot'].max()}")
    print(f"time interval: 30 minutes")
    print(f"number of rooms: {df['SpaceIdentifier'].nunique()}")
    print(f"number of metrics: {df['Metric'].nunique()}")
    print(f"number of missing values: {df.isnull().sum().sum()}")
    print(f"number of duplicates: {df.duplicated().sum()}")

    # data completeness score
    total_expected = len(unique_times) * 9 * 4  # time points × rooms × metrics
    completeness_score = len(df) / total_expected * 100
    print(f"data completeness score: {completeness_score:.1f}%")

    print(f"\nquality verification completed!")


if __name__ == "__main__":
    main()
