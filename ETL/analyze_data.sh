#!/bin/bash

# data analysis
DATA_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_final_long.csv"
OUTPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_cleaned.csv"

echo "=== IAQ data analysis ==="
echo "data file: $DATA_FILE"

# check if file exists
if [ ! -f "$DATA_FILE" ]; then
    echo "error: data file not found"
    exit 1
fi

# basic statistics
echo "total rows: $(wc -l < "$DATA_FILE")"
echo "file size: $(du -h "$DATA_FILE" | cut -f1)"

# view file header
echo -e "\n=== data format ==="
head -5 "$DATA_FILE"

# building statistics
echo -e "\n=== building statistics ==="
cut -d',' -f1 "$DATA_FILE" | sort | uniq -c | sort -nr

# metric statistics
echo -e "\n=== metric statistics ==="
cut -d',' -f5 "$DATA_FILE" | sort | uniq -c | sort -nr

# analyze C27 building data
echo -e "\n=== C27 building data analysis ==="
C27_DATA=$(mktemp)
grep "^C27," "$DATA_FILE" > "$C27_DATA"
echo "C27 record count: $(wc -l < "$C27_DATA")"

# C27 room statistics
echo -e "\n=== C27 room statistics (top 20) ==="
cut -d',' -f2 "$C27_DATA" | sort | uniq -c | sort -nr | head -20

# C27 metric statistics
echo -e "\n=== C27 metric statistics ==="
cut -d',' -f5 "$C27_DATA" | sort | uniq -c | sort -nr

# time range analysis
echo -e "\n=== time range analysis ==="
echo "earliest time: $(cut -d',' -f4 "$C27_DATA" | sort | head -1)"
echo "latest time: $(cut -d',' -f4 "$C27_DATA" | sort | tail -1)"

# find rooms with complete data
echo -e "\n=== find rooms with complete data ==="
TEMP_DIR=$(mktemp -d)

# get all C27 rooms
cut -d',' -f2 "$C27_DATA" | sort | uniq > "$TEMP_DIR/spaces.txt"

# check each room's metric completeness
echo "room,CO2,Humidity,Occupancy,Temp1,Temp2,Temp3,total metrics" > "$TEMP_DIR/room_metrics.csv"

while IFS= read -r space; do
    # count the metrics of this room
    room_data=$(grep "^C27,$space," "$C27_DATA")
    
    co2_count=$(echo "$room_data" | grep ",CO2," | wc -l)
    humidity_count=$(echo "$room_data" | grep ",Humidity," | wc -l)
    occupancy_count=$(echo "$room_data" | grep ",Occupancy," | wc -l)
    temp1_count=$(echo "$room_data" | grep ",Temp1," | wc -l)
    temp2_count=$(echo "$room_data" | grep ",Temp2," | wc -l)
    temp3_count=$(echo "$room_data" | grep ",Temp3," | wc -l)
    
    # count total metrics
    total_metrics=0
    [ $co2_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $humidity_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $occupancy_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $temp1_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $temp2_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    [ $temp3_count -gt 0 ] && total_metrics=$((total_metrics + 1))
    
    echo "$space,$co2_count,$humidity_count,$occupancy_count,$temp1_count,$temp2_count,$temp3_count,$total_metrics" >> "$TEMP_DIR/room_metrics.csv"
done < "$TEMP_DIR/spaces.txt"

# show the top 10 rooms with complete data
echo "top 10 rooms with complete data:"
sort -t',' -k8,8nr "$TEMP_DIR/room_metrics.csv" | head -11

# select the top 5 rooms with complete data to create cleaned data
echo -e "\n=== create cleaned data set ==="
SELECTED_ROOMS=$(sort -t',' -k8,8nr "$TEMP_DIR/room_metrics.csv" | head -6 | tail -5 | cut -d',' -f1)
echo "selected rooms:"
echo "$SELECTED_ROOMS"

# create cleaned data file
echo "BuildingIdentifier,SpaceIdentifier,Level,Timeslot,Metric,Value" > "$OUTPUT_FILE"

# extract the data of selected rooms, and merge the temperature metrics
for room in $SELECTED_ROOMS; do
    echo "processing room: $room"
    
    # get all data of this room
    room_data=$(grep "^C27,$room," "$C27_DATA")
    
    # extract non-temperature metrics
    echo "$room_data" | grep -E ",(CO2|Humidity|Occupancy)," >> "$OUTPUT_FILE"
    
    # process temperature metrics - here we simplify the process, only take Temp1
    echo "$room_data" | grep ",Temp1," | sed 's/,Temp1,/,Temperature,/' >> "$OUTPUT_FILE"
done

# sort by time
TEMP_OUTPUT=$(mktemp)
head -1 "$OUTPUT_FILE" > "$TEMP_OUTPUT"
tail -n +2 "$OUTPUT_FILE" | sort -t',' -k4,4 >> "$TEMP_OUTPUT"
mv "$TEMP_OUTPUT" "$OUTPUT_FILE"

echo -e "\n=== cleaned data completed ==="
echo "output file: $OUTPUT_FILE"
echo "cleaned data rows: $(wc -l < "$OUTPUT_FILE")"

# show the statistics of cleaned data
echo -e "\n=== cleaned data statistics ==="
echo "room count: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f2 | sort | uniq | wc -l)"
echo "metric distribution:"
tail -n +2 "$OUTPUT_FILE" | cut -d',' -f5 | sort | uniq -c | sort -nr

echo "time range:"
echo "earliest: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f4 | sort | head -1)"
echo "latest: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f4 | sort | tail -1)"

# show sample data
echo -e "\n=== sample data ==="
head -10 "$OUTPUT_FILE"

# clean temporary files
rm -f "$C27_DATA"
rm -rf "$TEMP_DIR"

echo -e "\ndata cleaning completed!"