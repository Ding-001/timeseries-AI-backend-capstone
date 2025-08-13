#!/bin/bash

# 将IAQ长表数据转换为宽表格式的Bash脚本
# 输入：统一温度列名后的长表数据
# 输出：适合TFT训练的宽表数据

INPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_unified_temp.csv"
OUTPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_wide.csv"
TEMP_DIR=$(mktemp -d)

echo "=== IAQ长表转宽表 ==="
echo "输入文件: $INPUT_FILE"
echo "输出文件: $OUTPUT_FILE"
echo "临时目录: $TEMP_DIR"

# 检查输入文件
if [ ! -f "$INPUT_FILE" ]; then
    echo "错误: 输入文件不存在"
    exit 1
fi

# 提取C27建筑的数据
echo -e "\n1. 筛选C27建筑数据..."
C27_DATA="$TEMP_DIR/c27_data.csv"
head -1 "$INPUT_FILE" > "$C27_DATA"
grep "^C27," "$INPUT_FILE" >> "$C27_DATA"
echo "C27数据行数: $(wc -l < "$C27_DATA")"

# 分析时间范围和唯一组合
echo -e "\n2. 分析数据结构..."
UNIQUE_COMBINATIONS="$TEMP_DIR/unique_combinations.csv"

# 获取唯一的时间戳、建筑、楼层、房间组合
tail -n +2 "$C27_DATA" | cut -d',' -f1,2,3,4 | sort | uniq > "$UNIQUE_COMBINATIONS"
echo "唯一时间-房间组合数: $(wc -l < "$UNIQUE_COMBINATIONS")"

# 显示时间范围
echo "时间范围："
tail -n +2 "$C27_DATA" | cut -d',' -f4 | sort | head -1 | echo "最早: $(cat)"
tail -n +2 "$C27_DATA" | cut -d',' -f4 | sort | tail -1 | echo "最晚: $(cat)"

# 显示房间数量
echo "房间数量: $(tail -n +2 "$C27_DATA" | cut -d',' -f2 | sort | uniq | wc -l)"

# 提取时间特征的函数
extract_time_features() {
    local timestamp="$1"
    
    # 解析时间戳 2024-12-31T13:00:00
    local date_part="${timestamp%T*}"
    local time_part="${timestamp#*T}"
    local hour="${time_part%%:*}"
    
    # 计算星期几（使用date命令）
    local day_of_week=$(date -d "$date_part" +%u)  # 1=Monday, 7=Sunday
    day_of_week=$((day_of_week - 1))  # 转换为0=Monday, 6=Sunday
    
    # 判断是否周末
    local is_weekend=0
    if [ $day_of_week -ge 5 ]; then
        is_weekend=1
    fi
    
    # 提取月份
    local month=$(date -d "$date_part" +%m)
    # 去掉前导零
    month=$((10#$month))
    
    echo "$hour,$day_of_week,$is_weekend,$month"
}

# 创建宽表
echo -e "\n3. 创建宽表..."

# 创建输出文件的表头
echo "Timeslot,BuildingIdentifier,Level,SpaceIdentifier,CO2,Temperature,Humidity,Occupancy,hour_of_day,day_of_week,is_weekend,month" > "$OUTPUT_FILE"

# 处理每个唯一的时间-房间组合
total_combinations=$(wc -l < "$UNIQUE_COMBINATIONS")
processed=0

echo "开始转换 $total_combinations 个时间-房间组合..."

while IFS=',' read -r building space level timeslot; do
    processed=$((processed + 1))
    
    # 每1000行显示一次进度
    if [ $((processed % 1000)) -eq 0 ]; then
        echo "已处理: $processed / $total_combinations ($(echo "scale=1; $processed * 100 / $total_combinations" | bc)%)"
    fi
    
    # 限制处理数量（作为示例）
    if [ $processed -gt 5000 ]; then
        echo "[示例模式] 只处理前5000个组合"
        break
    fi
    
    # 提取这个时间-房间组合的所有指标
    co2=""
    temperature=""
    humidity=""
    occupancy=""
    
    # 从原数据中提取该组合的所有指标
    while IFS=',' read -r b s l t metric value; do
        case "$metric" in
            "CO2")
                co2="$value"
                ;;
            "Temperature")
                temperature="$value"
                ;;
            "Humidity")
                humidity="$value"
                ;;
            "Occupancy")
                occupancy="$value"
                ;;
        esac
    done < <(grep "^$building,$space,$level,$timeslot," "$C27_DATA")
    
    # 提取时间特征
    time_features=$(extract_time_features "$timeslot")
    
    # 输出到宽表（空值用空字符串表示）
    echo "$timeslot,$building,$level,$space,$co2,$temperature,$humidity,$occupancy,$time_features" >> "$OUTPUT_FILE"
    
done < "$UNIQUE_COMBINATIONS"

echo -e "\n4. 分析输出结果..."

# 统计输出文件
output_rows=$(wc -l < "$OUTPUT_FILE")
echo "输出文件行数: $((output_rows - 1)) (不含表头)"

# 分析缺失值
echo -e "\n缺失值统计："
echo "CO2 缺失: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f5 | grep -c '^$')"
echo "Temperature 缺失: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f6 | grep -c '^$')"
echo "Humidity 缺失: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f7 | grep -c '^$')"
echo "Occupancy 缺失: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f8 | grep -c '^$')"

# 统计房间数
echo "房间数量: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f4 | sort | uniq | wc -l)"

# 时间范围
echo "时间范围:"
echo "最早: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f1 | sort | head -1)"
echo "最晚: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f1 | sort | tail -1)"

# 显示样本数据
echo -e "\n=== 样本数据 ==="
echo "表头:"
head -1 "$OUTPUT_FILE"

echo -e "\n前5行数据:"
head -6 "$OUTPUT_FILE" | tail -5

echo -e "\n随机5行数据:"
tail -n +2 "$OUTPUT_FILE" | shuf | head -5

# 按房间统计数据完整性
echo -e "\n=== 按房间数据完整性（前5个房间） ==="
rooms=($(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f4 | sort | uniq | head -5))

for room in "${rooms[@]}"; do
    room_data=$(grep ",$room," "$OUTPUT_FILE")
    total_records=$(echo "$room_data" | wc -l)
    co2_complete=$(echo "$room_data" | cut -d',' -f5 | grep -v '^$' | wc -l)
    temp_complete=$(echo "$room_data" | cut -d',' -f6 | grep -v '^$' | wc -l)
    humidity_complete=$(echo "$room_data" | cut -d',' -f7 | grep -v '^$' | wc -l)
    occupancy_complete=$(echo "$room_data" | cut -d',' -f8 | grep -v '^$' | wc -l)
    
    echo -e "\n房间 $room:"
    echo "  总记录数: $total_records"
    echo "  CO2完整: $co2_complete ($(echo "scale=1; $co2_complete * 100 / $total_records" | bc 2>/dev/null || echo "0")%)"
    echo "  温度完整: $temp_complete ($(echo "scale=1; $temp_complete * 100 / $total_records" | bc 2>/dev/null || echo "0")%)"
    echo "  湿度完整: $humidity_complete ($(echo "scale=1; $humidity_complete * 100 / $total_records" | bc 2>/dev/null || echo "0")%)"
    echo "  占用完整: $occupancy_complete ($(echo "scale=1; $occupancy_complete * 100 / $total_records" | bc 2>/dev/null || echo "0")%)"
done

# 清理临时文件
rm -rf "$TEMP_DIR"

echo -e "\n=== 转换完成 ==="
echo "输出文件: $OUTPUT_FILE"
echo "可以用于TFT训练的宽表数据已生成"