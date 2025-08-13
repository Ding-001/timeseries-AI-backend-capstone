#!/usr/bin/env python3
"""
convert electricity data from Excel to CSV
convert F21_C27_K17 Electricity data 2023_2025.xlsx to standardized sensor data CSV format
for simulating sensor data sending
"""

import pandas as pd
import re
from datetime import datetime
import numpy as np


def extract_sensor_info(column_name):
    """extract sensor information from column name"""
    if column_name == 'Timestamp':
        return None, None, None

    # parse column name format: "C27.ID1304_C27#Real Energy Into the Load#kWh"
    # or "SUB11.ID0450_SUB11#Real Energy Into the Load#kWh"
    pattern = r'([^.]+)\.([^_]+)_([^#]+)#([^#]+)#(.+)'
    match = re.match(pattern, column_name)

    if match:
        prefix = match.group(1)
        sensor_id = match.group(2)
        location = match.group(3)
        sensor_type = match.group(4)
        unit = match.group(5)

        # build full sensor identifier
        full_sensor_id = f"{prefix}.{sensor_id}"

        return full_sensor_id, sensor_type, unit
    else:
        # handle special format or unknown format
        return column_name, "Unknown Sensor Type", "Unknown Unit"


def determine_building_from_sheet(sheet_name):
    """determine building identifier from sheet name"""
    if 'F21' in sheet_name:
        return 'F21'
    elif 'C27' in sheet_name:
        return 'C27'
    elif 'K17' in sheet_name:
        return 'K17'
    else:
        return 'Unknown'


def convert_electricity_excel_to_csv():
    """main conversion function"""
    excel_path = 'F21_C27_K17 Electricity data 2023_2025.xlsx'
    output_path = 'Electricity_Sensor_Data_2023_2025.csv'

    print("start converting electricity data...")
    print(f"input file: {excel_path}")
    print(f"output file: {output_path}")

    # read Excel file
    excel_file = pd.ExcelFile(excel_path)
    all_sheets = excel_file.sheet_names
    print(f"found {len(all_sheets)} sheets: {all_sheets}")

    all_data = []
    total_records = 0

    # process each sheet
    for i, sheet_name in enumerate(all_sheets):
        print(f"\nprocessing sheet {i+1}/{len(all_sheets)}: {sheet_name}")

        # read sheet data
        df = pd.read_excel(excel_path, sheet_name=sheet_name)

        # determine building identifier
        building_id = determine_building_from_sheet(sheet_name)

        # get timestamp and sensor columns
        timestamp_col = 'Timestamp'
        sensor_columns = [col for col in df.columns if col != timestamp_col]

        print(f"  building: {building_id}")
        print(f"  records: {len(df)}")
        print(f"  sensors: {len(sensor_columns)}")

        # convert to long format
        for sensor_col in sensor_columns:
            # extract sensor information
            sensor_id, sensor_type, unit = extract_sensor_info(sensor_col)

            if sensor_id is None:
                continue

            # create sensor data record
            sensor_data = pd.DataFrame({
                'BuildingIdentifier': building_id,
                'SensorIdentifier': sensor_id,
                'SensorType': sensor_type,
                'Timestamp': df[timestamp_col],
                'Value': df[sensor_col],
                'Unit': unit
            })

            # filter out empty values
            sensor_data = sensor_data.dropna(subset=['Value'])

            all_data.append(sensor_data)
            total_records += len(sensor_data)

            print(f"sensor {sensor_id}: {len(sensor_data)} valid records")

    # merge all data
    print(f"\nmerging all data...")
    final_df = pd.concat(all_data, ignore_index=True)

    # standardize timestamp format
    print("standardizing timestamp format...")
    final_df['Timestamp'] = pd.to_datetime(
        final_df['Timestamp']).dt.strftime('%Y-%m-%dT%H:%M:%S')

    # sort by timestamp and building
    final_df = final_df.sort_values(
        ['Timestamp', 'BuildingIdentifier', 'SensorIdentifier'])

    # save CSV file
    print(f"saving CSV file: {output_path}")
    final_df.to_csv(output_path, index=False, encoding='utf-8')

    # generate statistics report
    print(f"\n=== conversion completed statistics ===")
    print(f"total records: {len(final_df):,}")
    print(
        f"time range: {final_df['Timestamp'].min()} to {final_df['Timestamp'].max()}")
    print(f"buildings: {final_df['BuildingIdentifier'].nunique()}")
    print(f"sensors: {final_df['SensorIdentifier'].nunique()}")

    print(f"\n=== building statistics ===")
    for building in final_df['BuildingIdentifier'].unique():
        building_data = final_df[final_df['BuildingIdentifier'] == building]
        print(
            f"{building}: {len(building_data):,} records, {building_data['SensorIdentifier'].nunique()} sensors")

    print(f"\n=== sensor type statistics ===")
    type_counts = final_df['SensorType'].value_counts()
    for sensor_type, count in type_counts.items():
        print(f"{sensor_type}: {count:,} records")

    # data quality check
    print(f"\n=== data quality check ===")
    null_values = final_df['Value'].isnull().sum()
    print(f"null values: {null_values}")
    print(
        f"value range: {final_df['Value'].min():.2f} - {final_df['Value'].max():.2f}")

    print(f"\nconversion completed! CSV file saved to: {output_path}")
    return output_path


if __name__ == "__main__":
    convert_electricity_excel_to_csv()
