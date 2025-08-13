import re
import pandas as pd
import os
from typing import Optional

# configuration
EXCEL_PATH = "/data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27 2025 IAQ data.xlsx"   # Source file
OUTPUT_CSV = "/data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set//C27_2025_IAQ_data_long_v2.csv"  # Target CSV
TIME_COL = "Timeslot"

# Unified output column order
KEEP_COLS = ["BuildingIdentifier", "SpaceIdentifier", "Level",
             TIME_COL, "Metric", "Value"]

# 1. read all sheets
xls = pd.ExcelFile(EXCEL_PATH, engine='openpyxl')
# ['CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy']
all_sheets = xls.sheet_names

sheet_dfs = {}

# 2. iterate through sheets for basic cleaning
for sheet in all_sheets:
    df = pd.read_excel(EXCEL_PATH, sheet_name=sheet, engine='openpyxl')

    print(f"processing sheet: {sheet}, columns: {', '.join(df.columns)}")

    # 2.1 unify value column name to Value (default last column)
    value_col = df.columns[-1]
    df = df.rename(columns={value_col: "Value"})

    # 2.2 add Metric field
    df["Metric"] = sheet

    # 2.3 ensure all columns are present, missing columns are filled with None
    for col in KEEP_COLS:
        if col not in df.columns and col != "Metric":
            print(
                f"  - sheet {sheet} missing column '{col}', added empty column")
            df[col] = None

    # 2.4 keep only and arrange in uniform order
    df = df[KEEP_COLS]

    # 2.5 time column unified to ISO string (first convert to UTC, then remove tzinfo)
    df[TIME_COL] = (
        pd.to_datetime(df[TIME_COL], utc=True, errors="coerce")
          .dt.tz_convert(None)
          .dt.strftime("%Y-%m-%dT%H:%M:%S")
    )

    sheet_dfs[sheet] = df

# 3. use the first 4 sensor sheets to build (Building, Space) → Level mapping
mapping_cols = ["BuildingIdentifier", "SpaceIdentifier", "Level"]
mapping_df = (
    pd.concat([sheet_dfs[s][mapping_cols]
              for s in all_sheets if s != "Occupancy"])
      .dropna(subset=["Level"])
      .drop_duplicates()
)

# conflict detection (multiple levels mapped to the same space)
dupes = mapping_df.duplicated(
    ["BuildingIdentifier", "SpaceIdentifier"], keep=False)
conflicts = mapping_df[dupes]
if not conflicts.empty:
    print("found space-level mapping conflicts, please manually check")
    print(conflicts)

# 4. fill in missing Level for Occupancy
occ_df = sheet_dfs["Occupancy"]

# 4.1 use mapping dictionary to fill in missing Level
occ_df = occ_df.merge(mapping_df,
                      on=["BuildingIdentifier", "SpaceIdentifier"],
                      how="left",
                      suffixes=("", "_map"))
occ_df["Level"] = occ_df["Level"].fillna(occ_df["Level_map"])
occ_df = occ_df.drop(columns=["Level_map"])

# 4.2 for those still missing, infer Level from SpaceIdentifier


def infer_level_from_space(space_id: Optional[str]) -> Optional[str]:
    """infer Level from SpaceIdentifier: LG03→LG, G24→G, 14F17→14"""
    if not isinstance(space_id, str):
        return None
    seg = space_id.split("-")[-1]        # get last segment
    lvl = re.sub(r"\d+$", "", seg)       # remove trailing digits
    return lvl.upper() if lvl else None


mask = occ_df["Level"].isna()
occ_df.loc[mask, "Level"] = (
    occ_df.loc[mask, "SpaceIdentifier"].apply(infer_level_from_space)
)

print(
    f"Occupancy still missing {occ_df['Level'].isna().sum()} rows after filling Level")

sheet_dfs["Occupancy"] = occ_df  # put back to dictionary

# 5. concatenate all sheets
full_df = pd.concat([sheet_dfs[s] for s in all_sheets], ignore_index=True)

# 6. sort by time and space (optional)
full_df = full_df.sort_values(by=[TIME_COL, "SpaceIdentifier"])

# 7. export CSV
full_df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
print(f"completed! generated {OUTPUT_CSV}, total rows: {len(full_df)}")
