#!/usr/bin/env python3
"""
filter out the optimal data set and aggregate to 30 minutes
- 9 rooms: K-C27-106, K-C27-107, K-C27-108, K-C27-109, K-C27-110, K-C27-G02, K-C27-G03, K-C27-G07, K-C27-G18
- time range: 2025-01-04 13:00:00 to 2025-04-14 13:30:00
- filter and aggregate from the unified temperature long table data to 30 minutes interval
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys

# file path
INPUT_FILE = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_unified_temp.csv"
OUTPUT_FILE = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"

# target rooms and time range
TARGET_ROOMS = [
    'K-C27-106', 'K-C27-107', 'K-C27-108', 'K-C27-109', 'K-C27-110',
    'K-C27-G02', 'K-C27-G03', 'K-C27-G07', 'K-C27-G18'
]

START_TIME = '2025-01-04 13:00:00'
END_TIME = '2025-04-14 13:30:00'

def round_time_to_30min(dt):
    """round the time down to 30 minutes interval"""
    minutes = dt.minute
    rounded_minutes = (minutes // 30) * 30
    return dt.replace(minute=rounded_minutes, second=0, microsecond=0)

def filter_and_aggregate_dataset():
    """filter and aggregate the optimal data set to 30 minutes interval"""
    print("=== filter and aggregate the optimal 9 rooms 84 days data set to 30 minutes interval ===")
    print(f"input file: {INPUT_FILE}")
    print(f"output file: {OUTPUT_FILE}")
    print(f"target rooms: {TARGET_ROOMS}")
    print(f"time range: {START_TIME} to {END_TIME}")
    
    # read in chunks to save memory
    chunk_size = 500000
    filtered_data = []
    total_processed = 0
    total_filtered = 0
    
    print(f"\nstart processing in chunks...")
    
    for chunk_num, chunk in enumerate(pd.read_csv(INPUT_FILE, chunksize=chunk_size)):
        print(f"processing chunk {chunk_num + 1} ({len(chunk):,} rows)...")
        
        # convert the time column
        chunk['Timeslot'] = pd.to_datetime(chunk['Timeslot'])
        
        # filter conditions
        room_filter = chunk['SpaceIdentifier'].isin(TARGET_ROOMS)
        time_filter = (chunk['Timeslot'] >= START_TIME) & (chunk['Timeslot'] <= END_TIME)
        
        # apply the filter conditions
        filtered_chunk = chunk[room_filter & time_filter]
        
        if len(filtered_chunk) > 0:
            filtered_data.append(filtered_chunk)
            total_filtered += len(filtered_chunk)
            print(f"   filtered rows: {len(filtered_chunk):,}")
        
        total_processed += len(chunk)
        print(f"   total processed: {total_processed:,} rows, total filtered: {total_filtered:,} rows")
        
        # optional: limit the number of chunks to avoid memory issues
        if chunk_num >= 20:  # should be enough to process the first 21 chunks
            print("enough data processed, stop reading")
            break
    
    if not filtered_data:
        print("no data found")
        return
    
    # merge all the filtered data
    print(f"\nmerge {len(filtered_data)} chunks...")
    raw_data = pd.concat(filtered_data, ignore_index=True)
    
    print(f"filtered data statistics:")
    print(f"   total records: {len(raw_data):,}")
    print(f"   time range: {raw_data['Timeslot'].min()} to {raw_data['Timeslot'].max()}")
    print(f"   number of rooms: {raw_data['SpaceIdentifier'].nunique()}")
    print(f"   metric distribution: {dict(raw_data['Metric'].value_counts())}")
    
    # start 30 minutes aggregation
    print(f"\nstart 30 minutes aggregation...")
    
    # create 30 minutes time interval
    raw_data['TimeInterval'] = raw_data['Timeslot'].apply(round_time_to_30min)
    
    # convert the value column
    raw_data['Value'] = pd.to_numeric(raw_data['Value'], errors='coerce')
    
    # aggregate by time interval, room, metric
    print("aggregate by 30 minutes interval...")
    aggregated = raw_data.groupby(['TimeInterval', 'SpaceIdentifier', 'Level', 'BuildingIdentifier', 'Metric']).agg({
        'Value': 'mean'  # use the mean value to aggregate
    }).reset_index()
    
    # rename the time column
    aggregated = aggregated.rename(columns={'TimeInterval': 'Timeslot'})
    
    # sort by time, room, metric
    aggregated = aggregated.sort_values(['Timeslot', 'SpaceIdentifier', 'Metric'])
    
    print(f"\naggregated data statistics:")
    print(f"aggregated data statistics:")
    print(f"   total records: {len(aggregated):,}")
    print(f"   time range: {aggregated['Timeslot'].min()} to {aggregated['Timeslot'].max()}")
    print(f"   number of rooms: {aggregated['SpaceIdentifier'].nunique()}")
    print(f"   metric distribution: {dict(aggregated['Metric'].value_counts())}")
    
    # calculate the expected data amount
    time_span = aggregated['Timeslot'].max() - aggregated['Timeslot'].min()
    expected_intervals = int(time_span.total_seconds() / (30 * 60)) + 1
    expected_total = expected_intervals * len(TARGET_ROOMS) * 4  # 4 metrics
    
    print(f"\ndata completeness check:")
    print(f"   time intervals: {aggregated['Timeslot'].nunique()}")
    print(f"   expected intervals: {expected_intervals}")
    print(f"   actual records: {len(aggregated):,}")
    print(f"   expected records: {expected_total:,}")
    print(f"   data completeness rate: {len(aggregated)/expected_total*100:.1f}%")
    
    # check the missing values
    print(f"\ndata quality check:")
    missing_values = aggregated['Value'].isna().sum()
    print(f"   missing values: {missing_values:,} ({missing_values/len(aggregated)*100:.2f}%)")
    
    # remove the missing values rows
    if missing_values > 0:
        print("remove the missing values...")
        aggregated = aggregated.dropna(subset=['Value'])
        print(f"after removing the missing values: {len(aggregated):,} rows")
    
    # check the metric value range
    print(f"\nmetric value range check:")
    for metric in aggregated['Metric'].unique():
        metric_data = aggregated[aggregated['Metric'] == metric]['Value']
        if len(metric_data) > 0:
            print(f"  {metric}: {metric_data.min():.2f} ~ {metric_data.max():.2f} (mean: {metric_data.mean():.2f})")
    
    # check the room data amount
    print(f"\nroom data amount check:")
    room_counts = aggregated['SpaceIdentifier'].value_counts()
    for room, count in room_counts.items():
        print(f"  {room}: {count:,} rows")
    
    # check the data completeness of each room at each time point
    print(f"\ncheck the data completeness of each room at each time point:")
    for room in TARGET_ROOMS:
        room_data = aggregated[aggregated['SpaceIdentifier'] == room]
        room_metrics = room_data['Metric'].value_counts()
        
        print(f"  {room}: {len(room_data):,} rows")
        for metric in ['CO2', 'Temperature', 'Humidity', 'Occupancy']:
            count = room_metrics.get(metric, 0)
            print(f"    {metric}: {count}")
    
    # save the aggregated data
    print(f"\nsave the aggregated data to: {OUTPUT_FILE}")
    aggregated.to_csv(OUTPUT_FILE, index=False)
    
    # check the saved file
    print(f"\ncheck the saved file...")
    saved_data = pd.read_csv(OUTPUT_FILE)
    print(f"   saved file rows: {len(saved_data):,}")
    print(f"   saved file columns: {len(saved_data.columns)}")
    
    file_size_mb = os.path.getsize(OUTPUT_FILE) / (1024 * 1024)
    print(f"   file size: {file_size_mb:.2f} MB")
    
    # show the sample data
    print(f"\nsample data (first 10 rows):")
    print(aggregated.head(10)[['BuildingIdentifier', 'SpaceIdentifier', 'Level', 'Timeslot', 'Metric', 'Value']])
    
    # show the time distribution sample
    print(f"\ntime distribution sample (first 10 time points):")
    unique_times = sorted(aggregated['Timeslot'].unique())[:10]
    for time_point in unique_times:
        time_data = aggregated[aggregated['Timeslot'] == time_point]
        rooms_at_time = time_data['SpaceIdentifier'].nunique()
        metrics_at_time = time_data['Metric'].nunique()
        print(f"  {time_point}: {rooms_at_time} rooms, {metrics_at_time} metrics, {len(time_data)} rows")
    
    print(f"\n30 minutes aggregation completed")
    print(f"the aggregated data set has been saved to: {OUTPUT_FILE}")
    print(f"contains {len(TARGET_ROOMS)} rooms, 84 days time range, 30 minutes interval")
    
    return aggregated

def main():
    """main function"""
    try:
        import os
        
        # filter and aggregate data
        aggregated_data = filter_and_aggregate_dataset()
        
        print(f"\nfinal statistics:")
        print(f"30 minutes aggregation data prepared, ready for ETL pipeline test")
        
    except Exception as e:
        print(f"error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()