#!/bin/bash

# script to unify temperature column names
INPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_final_long.csv"
OUTPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_unified_temp.csv"

echo "=== unify temperature column names ==="
echo "input file: $INPUT_FILE"
echo "output file: $OUTPUT_FILE"

# check if input file exists
if [ ! -f "$INPUT_FILE" ]; then
    echo "error: input file does not exist"
    exit 1
fi

# show original temperature metric statistics
echo -e "\n=== original temperature metric statistics ==="
cut -d',' -f5 "$INPUT_FILE" | grep -i temp | sort | uniq -c

# unify temperature column names: change Temp1, Temp2, Temp3 to Temperature
echo -e "\n=== start processing ==="

# copy header
head -1 "$INPUT_FILE" > "$OUTPUT_FILE"

# process data rows, unify all temperature metrics to Temperature
tail -n +2 "$INPUT_FILE" | sed 's/,Temp1,/,Temperature,/g; s/,Temp2,/,Temperature,/g; s/,Temp3,/,Temperature,/g' >> "$OUTPUT_FILE"

echo "temperature column names unified"

# show processed temperature metric statistics
echo -e "\n=== processed temperature metric statistics ==="
cut -d',' -f5 "$OUTPUT_FILE" | grep -i temp | sort | uniq -c

echo -e "\n=== processed all metrics statistics ==="
cut -d',' -f5 "$OUTPUT_FILE" | sort | uniq -c | sort -nr

# show file information
echo -e "\n=== file information ==="
echo "original file rows: $(wc -l < "$INPUT_FILE")"
echo "processed file rows: $(wc -l < "$OUTPUT_FILE")"
echo "file size: $(du -h "$OUTPUT_FILE" | cut -f1)"

# show sample data
echo -e "\n=== sample data ==="
echo "header:"
head -1 "$OUTPUT_FILE"
echo -e "\ntemperature data sample:"
grep ",Temperature," "$OUTPUT_FILE" | head -5
echo -e "\nother metrics sample:"
grep -v ",Temperature," "$OUTPUT_FILE" | head -5

echo -e "\ntemperature column names unified!"