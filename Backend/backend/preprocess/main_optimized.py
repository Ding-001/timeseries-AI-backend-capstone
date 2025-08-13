import os
import sys
import subprocess
import warnings
import tempfile
import pandas as pd
import logging
from typing import Optional

# configure logger
logger = logging.getLogger(__name__)

warnings.filterwarnings("ignore")


def preprocess_excel_optimized(file_path: str) -> Optional[pd.DataFrame]:
    """
    Optimized Excel preprocessing function
    - reduce multi-process overhead
    - simplify process
    - add error handling and timeout
    """
    logger.info(f"Starting Excel file processing: {file_path}")

    try:
        # directly read Excel file, no multi-process
        excel_file = pd.ExcelFile(file_path)
        sheet_names = ["CO2", "Humidity", "Occupancy", "Temp1", "Temp2"]

        logger.info(f"Available sheets: {excel_file.sheet_names}")

        processed_data = {}

        # process sheets one by one, avoid multi-process overhead
        for sheet_name in sheet_names:
            if sheet_name not in excel_file.sheet_names:
                logger.warning(
                    f"Sheet '{sheet_name}' does not exist, skipping")
                continue

            logger.info(f"Processing sheet: {sheet_name}")

            try:
                # directly read sheet
                df = pd.read_excel(file_path, sheet_name=sheet_name)

                if df.empty:
                    logger.warning(f"Sheet '{sheet_name}' is empty, skipping")
                    continue

                # simplified cleaning process
                df = process_sheet_optimized(df, sheet_name)

                if df is not None and not df.empty:
                    processed_data[sheet_name] = df
                    logger.info(
                        f"Sheet '{sheet_name}' processing completed: {len(df)} records")
                else:
                    logger.warning(
                        f"Sheet '{sheet_name}' is empty after processing")

            except Exception as e:
                logger.error(f"Failed to process sheet '{sheet_name}': {e}")
                continue

        if not processed_data:
            logger.error("No successfully processed sheets")
            return None

        # merge to long table format
        logger.info("Merging data to long table format...")
        long_df = merge_to_long_format(processed_data)

        if long_df is not None and not long_df.empty:
            logger.info(f"Preprocessing completed: {len(long_df)} records")
            return long_df
        else:
            logger.error("Data is empty after merging")
            return None

    except Exception as e:
        logger.error(f"Excel file processing failed: {e}")
        return None


def process_sheet_optimized(df: pd.DataFrame, sheet_name: str) -> Optional[pd.DataFrame]:
    """Optimized single sheet processing function"""
    try:
        df = df.copy()

        # remove unnecessary columns
        if "BuildingIdentifier" in df.columns:
            df = df.drop(columns=["BuildingIdentifier"])

        # time processing - simplified version
        if "Timeslot" in df.columns:
            try:
                df["Timeslot"] = pd.to_datetime(df["Timeslot"], utc=True)
                df["Timeslot"] = df["Timeslot"].dt.tz_convert(
                    "Australia/Sydney")
            except Exception as e:
                logger.warning(f"Time conversion failed: {e}")
                return None

        # data cleaning - simplified version
        df = clean_sheet_optimized(df, sheet_name)

        # level extraction - optimized version
        if "SpaceIdentifier" in df.columns and "Level" not in df.columns:
            df["Level"] = extract_level_optimized(df["SpaceIdentifier"])

        # filter null values
        essential_columns = ["Timeslot", "SpaceIdentifier"]
        df = df.dropna(subset=essential_columns)

        return df

    except Exception as e:
        logger.error(f"Sheet processing exception: {e}")
        return None


def clean_sheet_optimized(df: pd.DataFrame, sheet_name: str) -> pd.DataFrame:
    """Optimized data cleaning function"""
    df = df.copy()

    try:
        if sheet_name == "CO2":
            value_col = "PropertyValue"
            df[value_col] = pd.to_numeric(df[value_col], errors='coerce')
            # simple range filtering, no complex median filling
            df[value_col] = df[value_col].where(
                (df[value_col] >= 300) & (df[value_col] <= 1200))

        elif sheet_name == "Humidity":
            value_col = "PropertyValue"
            df[value_col] = pd.to_numeric(df[value_col], errors='coerce')
            df[value_col] = df[value_col].where(
                (df[value_col] >= 5) & (df[value_col] <= 95))

        elif sheet_name in ["Temp1", "Temp2"]:
            value_col = "PropertyValue"
            df[value_col] = pd.to_numeric(df[value_col], errors='coerce')
            df[value_col] = df[value_col].where(
                (df[value_col] >= 0) & (df[value_col] <= 40))

        elif sheet_name == "Occupancy":
            value_col = "Percentage Full"
            df[value_col] = pd.to_numeric(df[value_col], errors='coerce')
            df[value_col] = df[value_col].fillna(0)

    except Exception as e:
        logger.warning(f"Error cleaning sheet '{sheet_name}': {e}")

    return df


def extract_level_optimized(space_ids: pd.Series) -> pd.Series:
    """Optimized level extraction function - fully vectorized"""
    try:
        # split string
        split_result = space_ids.str.split("-", expand=True)

        if split_result.shape[1] < 3:
            # if split result has less than 3 columns, return Unknown
            return pd.Series(["Unknown"] * len(space_ids), index=space_ids.index)

        # get third part (room number part)
        room_part = split_result[2].fillna("")

        # vectorized conditional judgment
        conditions = [
            room_part.str.startswith("LG"),
            room_part.str.startswith("G") & ~room_part.str.startswith("LG"),
            room_part.str.startswith("L") & (room_part.str.len() > 1),
            room_part.str[0].str.isdigit()
        ]

        choices = [
            "LG",
            "G",
            room_part,
            "L" + room_part.str[0]
        ]

        result = pd.Series(["Unknown"] * len(space_ids), index=space_ids.index)

        # apply conditions one by one, avoid complex nested np.where
        for condition, choice in zip(conditions, choices):
            result = result.where(~condition, choice)

        return result

    except Exception as e:
        logger.warning(f"Level extraction failed: {e}")
        return pd.Series(["Unknown"] * len(space_ids), index=space_ids.index)


def merge_to_long_format(processed_data: dict) -> Optional[pd.DataFrame]:
    """Merge to long table format"""
    try:
        long_df_list = []

        for sheet_name, df in processed_data.items():
            if df.empty:
                continue

            # determine value column name
            if sheet_name == "Occupancy":
                value_col = "Percentage Full"
            else:
                value_col = "PropertyValue"

            if value_col not in df.columns:
                logger.warning(
                    f"Sheet '{sheet_name}' missing value column '{value_col}'")
                continue

            # select necessary columns
            required_cols = ["Timeslot", "SpaceIdentifier", "Level", value_col]
            available_cols = [
                col for col in required_cols if col in df.columns]

            if len(available_cols) < 3:  # at least need time, space, value
                logger.warning(
                    f"Sheet '{sheet_name}' missing necessary columns")
                continue

            temp_df = df[available_cols].copy()
            temp_df = temp_df.rename(columns={value_col: "Value"})
            
            # Merge Temp1 and Temp2 into unified Temperature metric
            if sheet_name in ["Temp1", "Temp2"]:
                temp_df["Metric"] = "Temperature"
            else:
                temp_df["Metric"] = sheet_name

            # filter null values
            temp_df = temp_df.dropna(
                subset=["Timeslot", "SpaceIdentifier", "Value"])

            if not temp_df.empty:
                long_df_list.append(temp_df)

        if not long_df_list:
            return None

        # merge all DataFrames
        merged_df = pd.concat(long_df_list, ignore_index=True)

        # sort
        merged_df = merged_df.sort_values(
            ["Timeslot", "SpaceIdentifier", "Metric"]
        ).reset_index(drop=True)

        return merged_df

    except Exception as e:
        logger.error(f"Failed to merge long table: {e}")
        return None

# backward compatible interface


def preprocess_excel(file_path: str) -> pd.DataFrame:
    """Backward compatible interface, calls optimized version"""
    return preprocess_excel_optimized(file_path)


def preprocess_csv(file_path: str) -> pd.DataFrame:
    """CSV file preprocessing function, uses same logic as Excel"""
    return preprocess_csv_optimized(file_path)


def preprocess_csv_optimized(file_path: str) -> Optional[pd.DataFrame]:
    """
    Optimized version CSV preprocessing function
    - uses same processing logic as Excel
    - supports multiple encoding formats
    - data cleaning and validation
    """
    logger.info(f"Starting CSV file processing: {file_path}")

    try:
        # try different encoding formats to read CSV
        encodings = ['utf-8', 'gbk', 'latin-1']
        df = None

        for encoding in encodings:
            try:
                df = pd.read_csv(file_path, encoding=encoding)
                logger.info(
                    f"Successfully read CSV file using {encoding} encoding")
                break
            except UnicodeDecodeError:
                continue
            except Exception as e:
                logger.warning(
                    f"Failed to read using {encoding} encoding: {e}")
                continue

        if df is None:
            logger.error("Unable to read CSV file, tried all encoding formats")
            return None

        if df.empty:
            logger.error("CSV file is empty")
            return None

        logger.info(
            f"Original CSV data: {len(df)} rows, {len(df.columns)} columns")
        logger.info(f"Column names: {list(df.columns)}")

        # data cleaning - use same logic as Excel
        df_clean = clean_csv_data_optimized(df)

        if df_clean is None or df_clean.empty:
            logger.error("Data is empty after cleaning")
            return None

        logger.info(f"CSV preprocessing completed: {len(df_clean)} records")
        return df_clean

    except Exception as e:
        logger.error(f"CSV file processing failed: {e}")
        return None


def clean_csv_data_optimized(df: pd.DataFrame) -> Optional[pd.DataFrame]:
    """CSV data cleaning, uses same logic as Excel"""
    try:
        df = df.copy()

        # 1. remove completely blank rows and columns
        df = df.dropna(how='all')
        df = df.dropna(axis=1, how='all')

        # 2. standardize column names (keep consistent with Excel processing)
        df.columns = df.columns.str.strip()

        # 3. time column processing - keep consistent with Excel processing
        if "Timeslot" in df.columns:
            try:
                df["Timeslot"] = pd.to_datetime(df["Timeslot"], utc=True)
                df["Timeslot"] = df["Timeslot"].dt.tz_convert(
                    "Australia/Sydney")
            except Exception as e:
                logger.warning(f"Time conversion failed: {e}")
                return None

        # 4. data cleaning - use same logic as Excel
        df = clean_sheet_optimized(df, "CSV_Data")

        # 5. level extraction - use same logic as Excel
        if "SpaceIdentifier" in df.columns and "Level" not in df.columns:
            df["Level"] = extract_level_optimized(df["SpaceIdentifier"])

        # 6. column name standardization - ensure consistent with conversion function expected format
        if "PropertyValue" in df.columns:
            df = df.rename(columns={"PropertyValue": "Value"})
        elif "Percentage Full" in df.columns:
            df = df.rename(columns={"Percentage Full": "Value"})

        # 7. if no Metric column, try to infer from other columns or add default value
        if "Metric" not in df.columns:
            # infer Metric type based on data content
            # can adjust based on actual requirements, or let user specify during upload
            df["Metric"] = "Unknown"

        # 8. remove completely duplicate rows
        df.drop_duplicates(inplace=True)

        return df

    except Exception as e:
        logger.error(f"CSV data cleaning failed: {e}")
        return None
