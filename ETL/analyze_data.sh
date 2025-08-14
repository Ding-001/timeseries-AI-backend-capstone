#!/bin/bash

# Data analysis script
DATA_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_final_long.csv"
OUTPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_cleaned.csv"

echo "=== IAQ Data Analysis ==="
echo "Data file: $DATA_FILE"

# Check if file exists
if [ ! -f "$DATA_FILE" ]; then
    echo "Error: Data file does not exist"
    exit 1
fi

# Basic statistics
echo "Total lines: $(wc -l < "$DATA_FILE")"
echo "File size: $(du -h "$DATA_FILE" | cut -f1)"

# View file header
echo -e "\n=== Data Format ==="
head -5 "$DATA_FILE"

# Building Statistics
echo -e "\n=== Building Statistics ==="
cut -d',' -f1 "$DATA_FILE" | sort | uniq -c | sort -nr

# Metrics Statistics
echo -e "\n=== Metrics Statistics ==="
cut -d',' -f5 "$DATA_FILE" | sort | uniq -c | sort -nr

# Analyze C27 Building Data
echo -e "\n=== C27 Building Data Analysis ==="
C27_DATA=$(mktemp)
grep "^C27," "$DATA_FILE" > "$C27_DATA"
echo "C27 record count: $(wc -l < "$C27_DATA")"

# C27 Room Statistics
echo -e "\n=== C27 Room Statistics (Top 20) ==="
cut -d',' -f2 "$C27_DATA" | sort | uniq -c | sort -nr | head -20

# C27 Metrics Statistics
echo -e "\n=== C27 Metrics Statistics ==="
cut -d',' -f5 "$C27_DATA" | sort | uniq -c | sort -nr

# Time range analysis
echo -e "\n=== Time range analysis ==="
echo "Earliest time: $(cut -d',' -f4 "$C27_DATA" | sort | head -1)"
echo "Latest time: $(cut -d',' -f4 "$C27_DATA" | sort | tail -1)"

# Find rooms with complete data
echo -e "\n=== Finding Rooms with Complete Data ==="
TEMP_DIR=$(mktemp -d)

# Get all C27 rooms
cut -d',' -f2 "$C27_DATA" | sort | uniq > "$TEMP_DIR/spaces.txt"

# Check metric completeness for each room
echo "Room,CO2,Humidity,Occupancy,Temp1,Temp2,Temp3,TotalMetrics" > "$TEMP_DIR/room_metrics.csv"

while IFS= read -r space; do
    # Count metrics for this room
    room_data=$(grep "^C27,$space," "$C27_DATA")
    
    co2_count=$(echo "$room_data" | grep ",CO2," | wc -l)
    humidity_count=$(echo "$room_data" | grep ",Humidity," | wc -l)
    occupancy_count=$(echo "$room_data" | grep ",Occupancy," | wc -l)
    temp1_count=$(echo "$room_data" | grep ",Temp1," | wc -l)
    temp2_count=$(echo "$room_data" | grep ",Temp2," | wc -l)
    temp3_count=$(echo "$room_data" | grep ",Temp3," | wc -l)
    
    # Calculate total metrics count
    total_metrics=0
    [ $co2_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $humidity_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $occupancy_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $temp1_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $temp2_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $temp3_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    
    echo "$space,$co2_count,$humidity_count,$occupancy_count,$temp1_count,$temp2_count,$temp3_count,$total_metrics" >> "$TEMP_DIR/room_metrics.csv"
done < "$TEMP_DIR/spaces.txt"

# Display top 10 rooms with most complete data
echo "Top 10 rooms with most complete data:"
sort -t',' -k8,8nr "$TEMP_DIR/room_metrics.csv" | head -11

# Select top 5 most complete rooms to create cleaned data
echo -e "\n=== Create Cleaned Dataset ==="
SELECTED_ROOMS=$(sort -t',' -k8,8nr "$TEMP_DIR/room_metrics.csv" | head -6 | tail -5 | cut -d',' -f1)
echo "Selected rooms:"
echo "$SELECTED_ROOMS"

# Create cleaned data file
echo "BuildingIdentifier,SpaceIdentifier,Level,Timeslot,Metric,Value" > "$OUTPUT_FILE"

# Extract selected rooms data and merge temperature metrics
for room in $SELECTED_ROOMS; do
    echo "Processing room: $room"
    
    # Get all data for this room
    room_data=$(grep "^C27,$room," "$C27_DATA")
    
    # Extract non-temperature metrics
    echo "$room_data" | grep -E ",(CO2|Humidity|Occupancy)," >> "$OUTPUT_FILE"
    
    # Process temperature metrics - simplified, only take Temp1
    echo "$room_data" | grep ",Temp1," | sed 's/,Temp1,/,Temperature,/' >> "$OUTPUT_FILE"
done

# Sort by time
TEMP_OUTPUT=$(mktemp)
head -1 "$OUTPUT_FILE" > "$TEMP_OUTPUT"
tail -n +2 "$OUTPUT_FILE" | sort -t',' -k4,4 >> "$TEMP_OUTPUT"
mv "$TEMP_OUTPUT" "$OUTPUT_FILE"

echo -e "\n=== Cleaning Complete ==="
echo "Output file: $OUTPUT_FILE"
echo "Cleaned data line count: $(wc -l < "$OUTPUT_FILE")"

# Display cleaned data statistics
echo -e "\n=== Cleaned Data Statistics ==="
echo "Room count: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f2 | sort | uniq | wc -l)"
echo "Metrics distribution:"
tail -n +2 "$OUTPUT_FILE" | cut -d',' -f5 | sort | uniq -c | sort -nr

echo "Time range:"
echo "Earliest: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f4 | sort | head -1)"
echo "Latest: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f4 | sort | tail -1)"

# Display sample data
echo -e "\n=== Sample Data ==="
head -10 "$OUTPUT_FILE"

# Clean up temporary files
rm -f "$C27_DATA"
rm -rf "$TEMP_DIR"

echo -e "\nData cleaning complete!"