#!/bin/bash

# Script to unify temperature column names
INPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_final_long.csv"
OUTPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_unified_temp.csv"

echo "=== Unifying Temperature Column Names ==="
echo "Input file: $INPUT_FILE"
echo "Output file: $OUTPUT_FILE"

# Check if input file exists
if [ ! -f "$INPUT_FILE" ]; then
    echo "Error: Input file does not exist"
    exit 1
fi

# Display original temperature metric statistics
echo -e "\n=== Original Temperature Metric Statistics ==="
cut -d',' -f5 "$INPUT_FILE" | grep -i temp | sort | uniq -c

# Unify temperature column names: Change Temp1, Temp2, Temp3 to Temperature
echo -e "\n=== Starting Processing ==="

# Copy header
head -1 "$INPUT_FILE" > "$OUTPUT_FILE"

# Process data rows, unify all temperature metrics to Temperature
tail -n +2 "$INPUT_FILE" | sed 's/,Temp1,/,Temperature,/g; s/,Temp2,/,Temperature,/g; s/,Temp3,/,Temperature,/g' >> "$OUTPUT_FILE"

echo "Temperature column names unified successfully"

# Display post-processing statistics
echo -e "\n=== Post-Processing Temperature Metric Statistics ==="
cut -d',' -f5 "$OUTPUT_FILE" | grep -i temp | sort | uniq -c

echo -e "\n=== All Metrics Statistics After Processing ==="
cut -d',' -f5 "$OUTPUT_FILE" | sort | uniq -c | sort -nr

# Display file information
echo -e "\n=== File Information ==="
echo "Original file line count: $(wc -l < "$INPUT_FILE")"
echo "Processed file line count: $(wc -l < "$OUTPUT_FILE")"
echo "File size: $(du -h "$OUTPUT_FILE" | cut -f1)"

# Display sample data
echo -e "\n=== Sample Data ==="
echo "Header:"
head -1 "$OUTPUT_FILE"
echo -e "\nTemperature data sample:"
grep ",Temperature," "$OUTPUT_FILE" | head -5
echo -e "\nOther metrics sample:"
grep -v ",Temperature," "$OUTPUT_FILE" | head -5

echo -e "\nTemperature column unification complete!"