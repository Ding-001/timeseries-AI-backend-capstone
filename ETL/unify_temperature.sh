#!/bin/bash

# 统一温度列名脚本
INPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_final_long.csv"
OUTPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_unified_temp.csv"

echo "=== 统一温度列名 ==="
echo "输入文件: $INPUT_FILE"
echo "输出文件: $OUTPUT_FILE"

# 检查输入文件是否存在
if [ ! -f "$INPUT_FILE" ]; then
    echo "错误: 输入文件不存在"
    exit 1
fi

# 显示原始温度指标统计
echo -e "\n=== 原始温度指标统计 ==="
cut -d',' -f5 "$INPUT_FILE" | grep -i temp | sort | uniq -c

# 统一温度列名：将 Temp1, Temp2, Temp3 都改为 Temperature
echo -e "\n=== 开始处理 ==="

# 复制表头
head -1 "$INPUT_FILE" > "$OUTPUT_FILE"

# 处理数据行，将所有温度指标统一为 Temperature
tail -n +2 "$INPUT_FILE" | sed 's/,Temp1,/,Temperature,/g; s/,Temp2,/,Temperature,/g; s/,Temp3,/,Temperature,/g' >> "$OUTPUT_FILE"

echo "温度列名统一完成"

# 显示处理后的统计
echo -e "\n=== 处理后温度指标统计 ==="
cut -d',' -f5 "$OUTPUT_FILE" | grep -i temp | sort | uniq -c

echo -e "\n=== 处理后所有指标统计 ==="
cut -d',' -f5 "$OUTPUT_FILE" | sort | uniq -c | sort -nr

# 显示文件信息
echo -e "\n=== 文件信息 ==="
echo "原始文件行数: $(wc -l < "$INPUT_FILE")"
echo "处理后文件行数: $(wc -l < "$OUTPUT_FILE")"
echo "文件大小: $(du -h "$OUTPUT_FILE" | cut -f1)"

# 显示样本数据
echo -e "\n=== 样本数据 ==="
echo "表头:"
head -1 "$OUTPUT_FILE"
echo -e "\n温度数据样本:"
grep ",Temperature," "$OUTPUT_FILE" | head -5
echo -e "\n其他指标样本:"
grep -v ",Temperature," "$OUTPUT_FILE" | head -5

echo -e "\n温度列名统一完成！"