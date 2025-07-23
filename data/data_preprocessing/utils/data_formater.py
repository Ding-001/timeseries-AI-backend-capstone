import re
import pandas as pd
import os
from typing import Optional

# === 配置 ===
EXCEL_PATH = "/data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27 2025 IAQ data.xlsx"   # 源文件
OUTPUT_CSV = "/data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set//C27_2025_IAQ_data_long_v2.csv"  # 目标 CSV
TIME_COL   = "Timeslot"                 # 时间列统一名称

# 输出列的统一顺序
KEEP_COLS = ["BuildingIdentifier", "SpaceIdentifier", "Level",
             TIME_COL, "Metric", "Value"]

# === 1. 读取所有工作表 ===
xls = pd.ExcelFile(EXCEL_PATH, engine='openpyxl')
all_sheets = xls.sheet_names            # ['CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy']

sheet_dfs = {}

# === 2. 遍历工作表做基础清洗 ===
for sheet in all_sheets:
    df = pd.read_excel(EXCEL_PATH, sheet_name=sheet, engine='openpyxl')

    print(f"处理工作表: {sheet}, 列: {', '.join(df.columns)}")

    # 2.1 统一数值列名为 Value（默认最后一列）
    value_col = df.columns[-1]
    df = df.rename(columns={value_col: "Value"})

    # 2.2 添加 Metric 字段
    df["Metric"] = sheet

    # 2.3 确保所有列都在，缺的补空列
    for col in KEEP_COLS:
        if col not in df.columns and col != "Metric":   # Metric 已添加
            print(f"  - 工作表 {sheet} 缺少列 '{col}'，已添加空列")
            df[col] = None

    # 2.4 仅保留并按统一顺序排列
    df = df[KEEP_COLS]

    # 2.5 时间列统一为 ISO 字符串（先转 UTC，再去 tzinfo）
    df[TIME_COL] = (
        pd.to_datetime(df[TIME_COL], utc=True, errors="coerce")
          .dt.tz_convert(None)
          .dt.strftime("%Y-%m-%dT%H:%M:%S")
    )

    sheet_dfs[sheet] = df

# === 3. 用前 4 张传感器表建立 (Building, Space) → Level 映射 ===
mapping_cols = ["BuildingIdentifier", "SpaceIdentifier", "Level"]
mapping_df = (
    pd.concat([sheet_dfs[s][mapping_cols] for s in all_sheets if s != "Occupancy"])
      .dropna(subset=["Level"])
      .drop_duplicates()
)

# 冲突检测（同一空间映射到多个 Level）
dupes = mapping_df.duplicated(["BuildingIdentifier", "SpaceIdentifier"], keep=False)
conflicts = mapping_df[dupes]
if not conflicts.empty:
    print("⚠️ 发现空间与楼层映射冲突，请人工核对 ↓")
    print(conflicts)

# === 4. 补齐 Occupancy 缺失的 Level ===
occ_df = sheet_dfs["Occupancy"]

# 4.1 先用映射字典补
occ_df = occ_df.merge(mapping_df,
                      on=["BuildingIdentifier", "SpaceIdentifier"],
                      how="left",
                      suffixes=("", "_map"))
occ_df["Level"] = occ_df["Level"].fillna(occ_df["Level_map"])
occ_df = occ_df.drop(columns=["Level_map"])

# 4.2 仍为空的，用 SpaceIdentifier 推断
def infer_level_from_space(space_id: Optional[str]) -> Optional[str]:
    """根据空间编号末段推断楼层：LG03→LG, G24→G, 14F17→14"""
    if not isinstance(space_id, str):
        return None
    seg = space_id.split("-")[-1]        # 取最后片段
    lvl = re.sub(r"\d+$", "", seg)       # 去掉尾部数字
    return lvl.upper() if lvl else None

mask = occ_df["Level"].isna()
occ_df.loc[mask, "Level"] = (
    occ_df.loc[mask, "SpaceIdentifier"].apply(infer_level_from_space)
)

print(f"Occupancy 补完 Level 后仍缺失 {occ_df['Level'].isna().sum()} 行")

sheet_dfs["Occupancy"] = occ_df  # 放回字典

# === 5. 汇总所有工作表数据 ===
full_df = pd.concat([sheet_dfs[s] for s in all_sheets], ignore_index=True)

# === 6. 按时间、空间排序（可选）===
full_df = full_df.sort_values(by=[TIME_COL, "SpaceIdentifier"])

# === 7. 导出 CSV ===
full_df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
print(f"✅ 完成！已生成 {OUTPUT_CSV}，总行数：{len(full_df)}")