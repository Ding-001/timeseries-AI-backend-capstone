import pandas as pd
import numpy as np


def clean_sheet(df: pd.DataFrame, sheet_name: str) -> pd.DataFrame:
    """
    clean sheet according to its type
    args: df, the dataframe to be cleaned, sheet_name, the name of the sheet
    returns: df (cleaned)
    """
    df = df.copy()

    if sheet_name == "CO2":
        min_val = 300
        max_val = 1200
        df = fill_with_median(df, min_val, max_val)

    elif sheet_name == "Humidity":
        min_val = 5
        max_val = 95
        df = fill_with_median(df, min_val, max_val)

    elif sheet_name in ["Temp1", "Temp2"]:
        min_val = 0
        max_val = 40
        df = fill_with_median(df, min_val, max_val)

    elif sheet_name == "Occupancy":
        # Occupancy is discrete value, only type conversion, no outlier cleaning
        df["Percentage Full"] = pd.to_numeric(
            df["Percentage Full"], errors="coerce")
        # for values that cannot be converted, fill with 0 (indicating no one)
        df["Percentage Full"] = df["Percentage Full"].fillna(0)

    return df


def fill_with_median(df: pd.DataFrame, min_val: int, max_val: int) -> pd.DataFrame:
    """
    set error values to nan, then fill with median
    args: df, the dataframe to be filled, min_val, the minimum value, max_val, the maximum value
    returns: df (filled)
    """
    df = df.copy()

    df["PropertyValue"] = df["PropertyValue"].where(
        (df["PropertyValue"] >= min_val) & (df["PropertyValue"] <= max_val), np.nan)
    df["PropertyValue"] = df.groupby("SpaceIdentifier")[
        "PropertyValue"].transform(lambda x: x.fillna(x.median()))

    return df
