import pandas as pd


def process_time(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert Timeslot to datetime type
    args: df, the dataframe to be processed
    returns: df (unified datetime)
    """
    df = df.copy()
    timezone = "Australia/Sydney"
    df["Timeslot"] = pd.to_datetime(
        df["Timeslot"], utc=True).dt.tz_convert(timezone)

    return df
