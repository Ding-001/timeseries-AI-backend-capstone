#!/bin/bash

# 数据分析脚本
DATA_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_final_long.csv"
OUTPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_cleaned.csv"

echo "=== IAQ数据分析 ==="
echo "数据文件: $DATA_FILE"

# 检查文件是否存在
if [ ! -f "$DATA_FILE" ]; then
    echo "错误: 数据文件不存在"
    exit 1
fi

# 基本统计
echo "总行数: $(wc -l < "$DATA_FILE")"
echo "文件大小: $(du -h "$DATA_FILE" | cut -f1)"

# 查看文件头
echo -e "\n=== 数据格式 ==="
head -5 "$DATA_FILE"

# 建筑物统计
echo -e "\n=== 建筑物统计 ==="
cut -d',' -f1 "$DATA_FILE" | sort | uniq -c | sort -nr

# 指标统计
echo -e "\n=== 指标统计 ==="
cut -d',' -f5 "$DATA_FILE" | sort | uniq -c | sort -nr

# 分析C27建筑数据
echo -e "\n=== C27建筑数据分析 ==="
C27_DATA=$(mktemp)
grep "^C27," "$DATA_FILE" > "$C27_DATA"
echo "C27记录数: $(wc -l < "$C27_DATA")"

# C27房间统计
echo -e "\n=== C27房间统计 (前20个) ==="
cut -d',' -f2 "$C27_DATA" | sort | uniq -c | sort -nr | head -20

# C27指标统计
echo -e "\n=== C27指标统计 ==="
cut -d',' -f5 "$C27_DATA" | sort | uniq -c | sort -nr

# 时间范围分析
echo -e "\n=== 时间范围分析 ==="
echo "最早时间: $(cut -d',' -f4 "$C27_DATA" | sort | head -1)"
echo "最晚时间: $(cut -d',' -f4 "$C27_DATA" | sort | tail -1)"

# 找到有完整数据的房间
echo -e "\n=== 寻找完整数据房间 ==="
TEMP_DIR=$(mktemp -d)

# 获取所有C27房间
cut -d',' -f2 "$C27_DATA" | sort | uniq > "$TEMP_DIR/spaces.txt"

# 检查每个房间的指标完整性
echo "房间,CO2,Humidity,Occupancy,Temp1,Temp2,Temp3,总指标数" > "$TEMP_DIR/room_metrics.csv"

while IFS= read -r space; do
    # 统计这个房间的指标
    room_data=$(grep "^C27,$space," "$C27_DATA")
    
    co2_count=$(echo "$room_data" | grep ",CO2," | wc -l)
    humidity_count=$(echo "$room_data" | grep ",Humidity," | wc -l)
    occupancy_count=$(echo "$room_data" | grep ",Occupancy," | wc -l)
    temp1_count=$(echo "$room_data" | grep ",Temp1," | wc -l)
    temp2_count=$(echo "$room_data" | grep ",Temp2," | wc -l)
    temp3_count=$(echo "$room_data" | grep ",Temp3," | wc -l)
    
    # 计算总指标数
    total_metrics=0
    [ $co2_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $humidity_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $occupancy_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $temp1_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $temp2_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $temp3_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    
    echo "$space,$co2_count,$humidity_count,$occupancy_count,$temp1_count,$temp2_count,$temp3_count,$total_metrics" >> "$TEMP_DIR/room_metrics.csv"
done < "$TEMP_DIR/spaces.txt"

# 显示前10个最完整的房间
echo "前10个数据最完整的房间:"
sort -t',' -k8,8nr "$TEMP_DIR/room_metrics.csv" | head -11

# 选择前5个最完整的房间创建清洗数据
echo -e "\n=== 创建清洗数据集 ==="
SELECTED_ROOMS=$(sort -t',' -k8,8nr "$TEMP_DIR/room_metrics.csv" | head -6 | tail -5 | cut -d',' -f1)
echo "选择的房间:"
echo "$SELECTED_ROOMS"

# 创建清洗后的数据文件
echo "BuildingIdentifier,SpaceIdentifier,Level,Timeslot,Metric,Value" > "$OUTPUT_FILE"

# 提取选择房间的数据，并合并温度指标
for room in $SELECTED_ROOMS; do
    echo "处理房间: $room"
    
    # 获取这个房间的所有数据
    room_data=$(grep "^C27,$room," "$C27_DATA")
    
    # 提取非温度指标
    echo "$room_data" | grep -E ",(CO2|Humidity|Occupancy)," >> "$OUTPUT_FILE"
    
    # 处理温度指标 - 这里简化处理，只取Temp1
    echo "$room_data" | grep ",Temp1," | sed 's/,Temp1,/,Temperature,/' >> "$OUTPUT_FILE"
done

# 按时间排序
TEMP_OUTPUT=$(mktemp)
head -1 "$OUTPUT_FILE" > "$TEMP_OUTPUT"
tail -n +2 "$OUTPUT_FILE" | sort -t',' -k4,4 >> "$TEMP_OUTPUT"
mv "$TEMP_OUTPUT" "$OUTPUT_FILE"

echo -e "\n=== 清洗完成 ==="
echo "输出文件: $OUTPUT_FILE"
echo "清洗后数据行数: $(wc -l < "$OUTPUT_FILE")"

# 显示清洗后的数据统计
echo -e "\n=== 清洗后数据统计 ==="
echo "房间数: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f2 | sort | uniq | wc -l)"
echo "指标分布:"
tail -n +2 "$OUTPUT_FILE" | cut -d',' -f5 | sort | uniq -c | sort -nr

echo "时间范围:"
echo "最早: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f4 | sort | head -1)"
echo "最晚: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f4 | sort | tail -1)"

# 显示样本数据
echo -e "\n=== 样本数据 ==="
head -10 "$OUTPUT_FILE"

# 清理临时文件
rm -f "$C27_DATA"
rm -rf "$TEMP_DIR"

echo -e "\n数据清洗完成！"