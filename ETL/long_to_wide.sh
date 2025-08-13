#!/bin/bash

# convert IAQ long table data to wide table format
# input: long table data with unified temperature column name
# output: wide table data suitable for TFT training

INPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_unified_temp.csv"
OUTPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_wide.csv"
TEMP_DIR=$(mktemp -d)

echo "=== IAQ long table to wide table ==="
echo "input file: $INPUT_FILE"
echo "output file: $OUTPUT_FILE"
echo "temporary directory: $TEMP_DIR"

# check input file
if [ ! -f "$INPUT_FILE" ]; then
    echo "error: input file does not exist"
    exit 1
fi

# extract C27 building data
echo -e "\n1. filter C27 building data..."
C27_DATA="$TEMP_DIR/c27_data.csv"
head -1 "$INPUT_FILE" > "$C27_DATA"
grep "^C27," "$INPUT_FILE" >> "$C27_DATA"
echo "C27 data rows: $(wc -l < "$C27_DATA")"

# analyze time range and unique combinations
echo -e "\n2. analyze data structure..."
UNIQUE_COMBINATIONS="$TEMP_DIR/unique_combinations.csv"

# get unique timestamp, building, level, room combinations
tail -n +2 "$C27_DATA" | cut -d',' -f1,2,3,4 | sort | uniq > "$UNIQUE_COMBINATIONS"
echo "unique timestamp-room combinations: $(wc -l < "$UNIQUE_COMBINATIONS")"

# show time range
echo "time range:"
tail -n +2 "$C27_DATA" | cut -d',' -f4 | sort | head -1 | echo "最早: $(cat)"
tail -n +2 "$C27_DATA" | cut -d',' -f4 | sort | tail -1 | echo "最晚: $(cat)"

# show room count
echo "room count: $(tail -n +2 "$C27_DATA" | cut -d',' -f2 | sort | uniq | wc -l)"

# extract time features
extract_time_features() {
    local timestamp="$1"
    
    # parse timestamp 2024-12-31T13:00:00
    local date_part="${timestamp%T*}"
    local time_part="${timestamp#*T}"
    local hour="${time_part%%:*}"
    
    # calculate day of week (using date command)
    local day_of_week=$(date -d "$date_part" +%u)  # 1=Monday, 7=Sunday
    day_of_week=$((day_of_week - 1))  # convert to 0=Monday, 6=Sunday
    
    # check if it's weekend
    local is_weekend=0
    if [ $day_of_week -ge 5 ]; then
        is_weekend=1
    fi
    
    # extract month
    local month=$(date -d "$date_part" +%m)
    # remove leading zero
    month=$((10#$month))
    
    echo "$hour,$day_of_week,$is_weekend,$month"
}

# create wide table
echo -e "\n3. create wide table..."

# create output file header
echo "Timeslot,BuildingIdentifier,Level,SpaceIdentifier,CO2,Temperature,Humidity,Occupancy,hour_of_day,day_of_week,is_weekend,month" > "$OUTPUT_FILE"

# process each unique timestamp-room combination
total_combinations=$(wc -l < "$UNIQUE_COMBINATIONS")
processed=0

echo "start converting $total_combinations timestamp-room combinations..."

while IFS=',' read -r building space level timeslot; do
    processed=$((processed + 1))
    
    # show progress every 1000 rows
    if [ $((processed % 1000)) -eq 0 ]; then
        echo "processed: $processed / $total_combinations ($(echo "scale=1; $processed * 100 / $total_combinations" | bc)%)"
    fi
    
    # limit processing count (for example)
    if [ $processed -gt 5000 ]; then
        echo "[example mode] only process first 5000 combinations"
        break
    fi
    
    # extract all metrics for this timestamp-room combination
    co2=""
    temperature=""
    humidity=""
    occupancy=""
    
    # extract all metrics for this combination from original data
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
    
    # extract time features
    time_features=$(extract_time_features "$timeslot")
    
    # output to wide table (empty values are represented by empty strings)
    echo "$timeslot,$building,$level,$space,$co2,$temperature,$humidity,$occupancy,$time_features" >> "$OUTPUT_FILE"
    
done < "$UNIQUE_COMBINATIONS"

echo -e "\n4. analyze output results..."

# count output file rows
output_rows=$(wc -l < "$OUTPUT_FILE")
echo "output file rows: $((output_rows - 1)) (excluding header)"

# analyze missing values
echo -e "\nmissing values analysis:"
echo "CO2 missing: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f5 | grep -c '^$')"
echo "Temperature missing: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f6 | grep -c '^$')"
echo "Humidity missing: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f7 | grep -c '^$')"
echo "Occupancy missing: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f8 | grep -c '^$')"

# count room count
echo "room count: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f4 | sort | uniq | wc -l)"

# time range
echo "time range:"
echo "earliest: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f1 | sort | head -1)"
echo "latest: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f1 | sort | tail -1)"

# show sample data
echo -e "\n=== sample data ==="
echo "header:"
head -1 "$OUTPUT_FILE"

echo -e "\nfirst 5 rows:"
head -6 "$OUTPUT_FILE" | tail -5

echo -e "\nrandom 5 rows:"
tail -n +2 "$OUTPUT_FILE" | shuf | head -5

# analyze room data completeness
echo -e "\n=== room data completeness (top 5 rooms) ==="
rooms=($(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f4 | sort | uniq | head -5))

for room in "${rooms[@]}"; do
    room_data=$(grep ",$room," "$OUTPUT_FILE")
    total_records=$(echo "$room_data" | wc -l)
    co2_complete=$(echo "$room_data" | cut -d',' -f5 | grep -v '^$' | wc -l)
    temp_complete=$(echo "$room_data" | cut -d',' -f6 | grep -v '^$' | wc -l)
    humidity_complete=$(echo "$room_data" | cut -d',' -f7 | grep -v '^$' | wc -l)
    occupancy_complete=$(echo "$room_data" | cut -d',' -f8 | grep -v '^$' | wc -l)
    
    echo -e "\nroom $room:"
    echo "  total records: $total_records"
    echo "  CO2 complete: $co2_complete ($(echo "scale=1; $co2_complete * 100 / $total_records" | bc 2>/dev/null || echo "0")%)"
    echo "  Temperature complete: $temp_complete ($(echo "scale=1; $temp_complete * 100 / $total_records" | bc 2>/dev/null || echo "0")%)"
    echo "  Humidity complete: $humidity_complete ($(echo "scale=1; $humidity_complete * 100 / $total_records" | bc 2>/dev/null || echo "0")%)"
    echo "  Occupancy complete: $occupancy_complete ($(echo "scale=1; $occupancy_complete * 100 / $total_records" | bc 2>/dev/null || echo "0")%)"
done

# clean temporary files
rm -rf "$TEMP_DIR"

echo -e "\n=== conversion completed ==="
echo "output file: $OUTPUT_FILE"
echo "wide table data suitable for TFT training has been generated"