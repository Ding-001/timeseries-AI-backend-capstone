import pandas as pd

# === 配置 ===
EXCEL_PATH = "data/data_preprocessing/data_set/C27 2025 IAQ data.xlsx"   # 源文件
OUTPUT_CSV = "data/data_preprocessing/data_set/C27_2025_IAQ_data_long.csv"         # 目标 CSV
TIME_COL   = "Timeslot"                 # 时间列统一名称

# === 1. 读取 Excel 所有工作表名 ===
xls = pd.ExcelFile(EXCEL_PATH)
all_sheets = xls.sheet_names            # ['CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy']

frames = []

# === 2. 遍历每个工作表 ===
for sheet in all_sheets:
    df = pd.read_excel(EXCEL_PATH, sheet_name=sheet)
    
    print(f"处理工作表: {sheet}, 列: {', '.join(df.columns)}")

    # 2.1 部分工作表数值列名不同，统一命名为 "Value"
    # 假设数值列是最后一列
    value_col = df.columns[-1]
    df = df.rename(columns={value_col: "Value"})

    # 2.2 添加 Metric 字段
    df["Metric"] = sheet

    # 2.3 确保所有必要的列都存在
    keep_cols = ["BuildingIdentifier", "SpaceIdentifier", "Level", TIME_COL, "Metric", "Value"]
    for col in keep_cols:
        if col not in df.columns and col != "Metric":  # Metric 已添加
            print(f"  - 工作表 {sheet} 缺少列 '{col}'，添加空列")
            df[col] = None  # 添加空列

    # 2.4 仅保留目标列
    df = df[keep_cols]

    # 2.5 时间列转 ISO 格式字符串（统一转为UTC时间）
    df[TIME_COL] = (
        pd.to_datetime(df[TIME_COL], utc=True, errors="coerce")  # 解析为 UTC；解析失败的变 NaT
            .dt.tz_convert(None)                                 # 去掉时区信息，变成 naive datetime
            .dt.strftime("%Y-%m-%dT%H:%M:%S")                    # 按 ISO 格式输出
    )

    frames.append(df)

# === 3. 合并所有工作表数据 ===
full_df = pd.concat(frames, ignore_index=True)

# === 4. 按时间、空间排序（可选）===
full_df = full_df.sort_values(by=[TIME_COL, "SpaceIdentifier"])

# === 5. 输出 CSV ===
full_df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")

print(f"✅ 完成！已生成 {OUTPUT_CSV}，总行数：{len(full_df)}")