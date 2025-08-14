#!/usr/bin/env python3
"""
filter out the optimal data set based on the analysis result
- 9 rooms: K-C27-106, K-C27-107, K-C27-108, K-C27-109, K-C27-110, K-C27-G02, K-C27-G03, K-C27-G07, K-C27-G18
- time range: 2025-01-04 13:00:00 to 2025-04-14 13:30:00
- filter from the unified temperature long table data
"""

import pandas as pd
import numpy as np
from datetime import datetime
import sys

# file path
INPUT_FILE = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_unified_temp.csv"
OUTPUT_FILE = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days.csv"

# target rooms and time range
TARGET_ROOMS = [
    'K-C27-106', 'K-C27-107', 'K-C27-108', 'K-C27-109', 'K-C27-110',
    'K-C27-G02', 'K-C27-G03', 'K-C27-G07', 'K-C27-G18'
]

START_TIME = '2025-01-04 13:00:00'
END_TIME = '2025-04-14 13:30:00'

def filter_optimal_dataset():
    """filter the optimal data set"""
    print("=== filter the optimal 9 rooms 84 days data set ===")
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
            print(f"   filtered rows: {len(filtered_chunk):,} rows")
        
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
    final_data = pd.concat(filtered_data, ignore_index=True)
    
    # sort by time, room
    print("sort by time, room...")
    final_data = final_data.sort_values(['Timeslot', 'SpaceIdentifier'])
    
    # data statistics
    print(f"\n=== filtered data statistics ===")
    print(f"total records: {len(final_data):,} rows")
    print(f"time range: {final_data['Timeslot'].min()} to {final_data['Timeslot'].max()}")
    print(f"number of rooms: {final_data['SpaceIdentifier'].nunique()}")
    print(f"metric distribution:")
    metric_counts = final_data['Metric'].value_counts()
    for metric, count in metric_counts.items():
        print(f"  {metric}: {count:,} rows")
    
    # check the room data amount
    print(f"\ncheck the room data amount:")
    room_counts = final_data['SpaceIdentifier'].value_counts()
    for room, count in room_counts.items():
        print(f"  {room}: {count:,} rows")
    
    # check the time completeness
    print(f"\ncheck the time completeness:")
    unique_times = final_data['Timeslot'].nunique()
    expected_intervals = (pd.to_datetime(END_TIME) - pd.to_datetime(START_TIME)).total_seconds() / (15 * 60) + 1
    print(f"unique time points: {unique_times}")
    print(f"expected time points: {expected_intervals:.0f} (15 minutes interval)")
    print(f"time completeness rate: {unique_times/expected_intervals*100:.1f}%")
    
    # check the data quality
    print(f"\ncheck the data quality:")
    
    # check the missing values
    missing_values = final_data['Value'].isna().sum()
    print(f"missing values: {missing_values:,} ({missing_values/len(final_data)*100:.2f}%)")
    
    # check the outliers (simple check)
    numeric_data = pd.to_numeric(final_data['Value'], errors='coerce')
    outliers = (numeric_data < -100) | (numeric_data > 10000)
    print(f"potential outliers: {outliers.sum():,} ({outliers.sum()/len(final_data)*100:.2f}%)")
    
    # check the metric value range
    print(f"\ncheck the metric value range:")
    for metric in final_data['Metric'].unique():
        metric_data = final_data[final_data['Metric'] == metric]['Value']
        numeric_metric = pd.to_numeric(metric_data, errors='coerce').dropna()
        if len(numeric_metric) > 0:
            print(f"  {metric}: {numeric_metric.min():.2f} ~ {numeric_metric.max():.2f} (mean: {numeric_metric.mean():.2f})")
    
    # save the filtered data
    print(f"\nsave the filtered data to: {OUTPUT_FILE}")
    final_data.to_csv(OUTPUT_FILE, index=False)
    
    # check the saved file
    print(f"\ncheck the saved file...")
    saved_data = pd.read_csv(OUTPUT_FILE)
    print(f"saved file rows: {len(saved_data):,}")
    print(f"saved file columns: {len(saved_data.columns)}")
    print(f"file size: {round(saved_data.memory_usage(deep=True).sum() / 1024 / 1024, 2)} MB")
    
    # show the sample data
    print(f"\nsample data (first 10 rows):")
    print(final_data.head(10)[['BuildingIdentifier', 'SpaceIdentifier', 'Level', 'Timeslot', 'Metric', 'Value']])
    
    print(f"\ndata filtering completed")
    print(f"the optimal data set has been saved to: {OUTPUT_FILE}")
    print(f"contains {len(TARGET_ROOMS)} rooms, 84 days time range")
    
    return final_data

def verify_completeness():
    """verify the completeness of the filtered data"""
    print(f"\n=== verify the completeness of the filtered data ===")
    
    # read the filtered data
    data = pd.read_csv(OUTPUT_FILE)
    data['Timeslot'] = pd.to_datetime(data['Timeslot'])
    
    # check the data completeness of each room at each time point
    print("check the data completeness of each room at each time point...")
    
    expected_metrics = ['CO2', 'Temperature', 'Humidity', 'Occupancy']
    
    for room in TARGET_ROOMS:
        room_data = data[data['SpaceIdentifier'] == room]
        print(f"\nroom {room}:")
        print(f"  total records: {len(room_data):,}")
        
        for metric in expected_metrics:
            metric_count = len(room_data[room_data['Metric'] == metric])
            print(f"  {metric}: {metric_count:,} rows")
        
        # time range
        if len(room_data) > 0:
            print(f"  time range: {room_data['Timeslot'].min()} to {room_data['Timeslot'].max()}")
    
    # check the time point coverage
    print(f"\ncheck the time point coverage:")
    all_times = data['Timeslot'].unique()
    print(f"total time points: {len(all_times)}")
    
    # check the number of rooms covered at each time point
    time_room_coverage = data.groupby('Timeslot')['SpaceIdentifier'].nunique()
    print(f"average rooms covered at each time point: {time_room_coverage.mean():.1f}")
    print(f"maximum rooms covered at each time point: {time_room_coverage.max()}")
    print(f"minimum rooms covered at each time point: {time_room_coverage.min()}")
    
    # time points with data from all 9 rooms
    full_coverage_times = time_room_coverage[time_room_coverage == 9]
    print(f"time points with data from all 9 rooms: {len(full_coverage_times)}")

def main():
    """main function"""
    try:
        # filter data
        filtered_data = filter_optimal_dataset()
        
        # verify the completeness
        verify_completeness()
        
    except Exception as e:
        print(f"error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()