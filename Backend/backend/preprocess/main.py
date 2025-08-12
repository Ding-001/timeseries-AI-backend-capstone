import os
import sys
import subprocess
import warnings
import multiprocessing as mp
import logging
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed

import pandas as pd

from .timeslot import process_time
from .clean import clean_sheet
# from .split import split_by_level

# configure logger
logger = logging.getLogger(__name__)

warnings.filterwarnings("ignore")


def preprocess_excel(file_path: str) -> pd.DataFrame:
    """
    Only do excel→csv→cleaning→time standardization→merge to long table DataFrame
    args: file_path, the path of the excel file
    returns: cleaned long table DataFrame, returns None if failed
    """
    try:
        real_sheets = pd.ExcelFile(file_path).sheet_names
        logger.info("Actual sheet list: %s", real_sheets)
    except Exception as e:
        logger.error("Failed to open Excel file: %s", e)
        return None
    sheet_names = ["CO2", "Humidity", "Occupancy", "Temp1", "Temp2"]

    if not os.path.exists("temp_csv"):
        success = convert_excel_to_csv_parallel(file_path, sheet_names)
        logger.info("Excel conversion result: %s", success)
        if not success:
            return None

    processed_data = {}
    with ThreadPoolExecutor(max_workers=3) as executor:
        future_to_sheet = {}
        for name in sheet_names:
            future = executor.submit(process_sheet_parallel, name)
            future_to_sheet[future] = name
        for future in as_completed(future_to_sheet):
            try:
                result = future.result()
                sheet_name = result[0]
                df = result[1]
                processed_data[sheet_name] = df
            except Exception as e:
                logger.error("Failed to process sheet: %s", e)
                return None

    # merge all sheets to long table
    long_df = []
    for sheet_name, df in processed_data.items():
        if sheet_name == "Occupancy":
            value_col = "Percentage Full"
        else:
            value_col = "PropertyValue"

        # check if Level column exists, if not then add it
        if "Level" not in df.columns:
            from .split import extract_level
            df["Level"] = extract_level(df["SpaceIdentifier"])

        temp = df[["Timeslot", "SpaceIdentifier", "Level", value_col]].copy()
        temp = temp.rename(columns={value_col: "Value"})
        temp["Metric"] = sheet_name
        long_df.append(temp)
    merged_long = pd.concat(long_df, ignore_index=True)
    # standardize time format
    merged_long = merged_long.dropna(
        subset=["Timeslot", "SpaceIdentifier"]).reset_index(drop=True)
    merged_long = merged_long.sort_values(
        ["Timeslot", "SpaceIdentifier", "Metric"]).reset_index(drop=True)
    return merged_long


def convert_excel_to_csv_parallel(file_path: str, sheet_names: list[str]) -> bool:
    """
    Use xlsx2csv to read excel (faster than pandas and openpyxl)
    args: file_path, the path of the excel file, sheet_names, the names of the sheets
    """
    output_dir = "temp_csv"
    os.makedirs(output_dir, exist_ok=True)

    all_success = True
    future_to_sheet = {}

    # use with statement to automatically manage process pool
    with ProcessPoolExecutor(max_workers=min(5, len(sheet_names))) as executor:
        for name in sheet_names:
            future = executor.submit(
                read_sheet_to_csv, file_path, name, output_dir)
            future_to_sheet[future] = name

        for future in as_completed(future_to_sheet):
            sheet = future_to_sheet[future]
            try:
                success = future.result()
                if not success:
                    all_success = False
            except Exception:
                all_success = False

    return all_success


def read_sheet_to_csv(file_path: str, sheet_name: str, output_dir: str) -> bool:
    """
    Single sheet reading function, used for multi-process parallel processing
    uses xlsx2csv (C implementation) to directly read Excel, faster than openpyxl
    """
    csv_path = os.path.join(output_dir, f"{sheet_name}.csv")

    if os.path.exists(csv_path):
        return True  # file already exists, skip conversion

    try:
        # use xlsx2csv command line tool for conversion
        cmd = [
            sys.executable, '-m', 'xlsx2csv',
            '-n', sheet_name,
            '-d', 'tab',
            file_path,
            csv_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)

        return result.returncode == 0

    except Exception:
        return False


def process_sheet_parallel(sheet_name: str) -> tuple:
    """
    Parallel process single sheet
    args: sheet_name, the name of the sheet
    returns: (sheet_name, processed_dataframe)
    """
    # read data from csv
    df = pd.read_csv(f"temp_csv/{sheet_name}.csv", delimiter='\t')
    if "BuildingIdentifier" in df.columns:
        # drop unnecessary column C27
        df = df.drop(columns=["BuildingIdentifier"])
    else:
        # print once for debugging convenience, can also use logging
        logger.warning(
            "No BuildingIdentifier column in %s, skipping deletion", sheet_name)
    # format time
    df = process_time(df)

    # clean error data
    df = clean_sheet(df, sheet_name)

    return sheet_name, df
