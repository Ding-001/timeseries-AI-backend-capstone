import pandas as pd
import numpy as np
<<<<<<< HEAD
=======
import os
from typing import Dict
from functools import reduce


def split_by_level(data: Dict[str, pd.DataFrame]) -> None:
    """
    1. aggregate data by hour and rename columns in one pass
    2. merge all sheets
    3. split and save to parquet files
    args: data, the data to be split
    """
    processed_data = aggregate_and_rename(data)
    merged = merge_sheets(processed_data)
    split_and_save(merged)


def aggregate_and_rename(data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """
    aggregate data by hour and rename columns in one pass
    args: data, the data to be aggregated
    returns: processed_data, the aggregated and renamed data
    """
    processed_data = {}

    # 定义重命名映射
    rename_mapping = {
        "CO2": {"PropertyValue": "CO2"},
        "Humidity": {"PropertyValue": "Humidity"},
        "Temp1": {"PropertyValue": "Temp1"},
        "Temp2": {"PropertyValue": "Temp2"},
        "Occupancy": {"Percentage Full": "Occupancy"}
    }

    for sheet_name, df in data.items():
        df_copy = df.copy()

        # 根据sheet类型选择正确的列名进行聚合
        if sheet_name == "Occupancy":
            value_column = "Percentage Full"
            # add level column to occupancy
            space_ids_series = pd.Series(
                df_copy["SpaceIdentifier"].astype(str))
            df_copy["Level"] = extract_level(space_ids_series)
        else:
            value_column = "PropertyValue"

        df_copy = df_copy.set_index("Timeslot")

        # 聚合数据 - 按SpaceIdentifier、Level和时间分组
        aggregated = df_copy.groupby(["SpaceIdentifier", "Level", pd.Grouper(freq="1H")])[
            value_column].mean().reset_index()

        # 重命名列（向量化操作）
        aggregated = aggregated.rename(columns=rename_mapping[sheet_name])

        processed_data[sheet_name] = aggregated

    return processed_data


def merge_sheets(data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    merge sheets together, including CO2, Humidity, Temp, Occupancy
    args: data, the data to be merged
    returns: merged, the merged data
    """
    # 按数据框大小排序，优化合并顺序（小数据框先合并）
    sorted_items = sorted(data.items(), key=lambda x: len(x[1]))
    dfs = [df for _, df in sorted_items]

    # merge all sheets on room/time/level
    merged = reduce(
        lambda left, right: pd.merge(
            left, right, on=["SpaceIdentifier", "Level", "Timeslot"], how="outer"),
        dfs
    )

    # merge temp1 and temp2 into one column temp
    if "Temp1" in merged.columns and "Temp2" in merged.columns:
        merged["Temp"] = merged["Temp1"].fillna(merged["Temp2"])
        merged.drop(columns=["Temp1", "Temp2"], inplace=True)
    elif "Temp1" in merged.columns:
        merged.rename(columns={"Temp1": "Temp"}, inplace=True)
    elif "Temp2" in merged.columns:
        merged.rename(columns={"Temp2": "Temp"}, inplace=True)

    return merged.sort_values(["Level", "SpaceIdentifier", "Timeslot"]).reset_index(drop=True)


def split_and_save(df: pd.DataFrame) -> None:
    """
    split data by level and room, save to parquet files
    /data/
    ├── Level_X/
    │   ├── Room_1.parquet
    │   ├── Room_2.parquet
    args: df, the data to be split
    """
    output_dir = "data"

    # 使用更明确的迭代方式
    for name, group in df.groupby(["Level", "SpaceIdentifier"]):
        # 直接构建路径
        level, room = name  # type: ignore
        level_path = os.path.join(output_dir, f"Level_{level}")
        os.makedirs(level_path, exist_ok=True)

        file_path = os.path.join(level_path, f"{room}.parquet")
        group.to_parquet(file_path, index=False, compression="snappy")
>>>>>>> df7893568a3783385962cc2165beea205e1a4685


def extract_level(space_ids: pd.Series) -> pd.Series:
    """
    优化的Level提取函数 - 使用向量化操作
    """
    # 使用str方法进行向量化操作
    # split room name by '-' (K-C27-116)
    split_columns = space_ids.str.split("-", expand=True)

    # get level from room name
    level = split_columns[2]

    # 使用numpy.where进行向量化条件判断
    result = np.where(
        level.str.startswith("G") & ~level.str.startswith("LG"),
        "G",
        np.where(
            level.str.startswith("LG"),
            "LG",
            np.where(
                level.str.startswith("L") & (level.str.len() > 1),
                level,
                np.where(
                    level.str[0].str.isdigit(),
                    level.str[0].apply(
                        lambda x: f"L{x}" if x.isdigit() and 1 <= int(
                            x) <= 6 else "Unknown"
                    ),
                    "Unknown"
                )
            )
        )
    )

    return pd.Series(result, index=space_ids.index)
