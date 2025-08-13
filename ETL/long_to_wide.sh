#!/bin/bash

# Bash script to convert IAQ long table data to wide table format
# Input: Long table data with unified temperature column names
# Output: Wide table data suitable for TFT training

INPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_unified_temp.csv"
OUTPUT_FILE="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_wide.csv"
TEMP_DIR=$(mktemp -d)

echo "=== IAQ Long to Wide Table ==="
echo "Input file: $INPUT_FILE"
echo "Output file: $OUTPUT_FILE"
echo "Temp directory: $TEMP_DIR"

# Check input file
if [ ! -f "$INPUT_FILE" ]; then
    echo "Error: Input file does not exist"
    exit 1
fi

# Extract C27 building data
echo -e "\n1. Filtering C27 building data..."
C27_DATA="$TEMP_DIR/c27_data.csv"
head -1 "$INPUT_FILE" > "$C27_DATA"
grep "^C27," "$INPUT_FILE" >> "$C27_DATA"
echo "C27 data rows: $(wc -l < "$C27_DATA")"

# Analyze time range and unique combinations
echo -e "\n2. Analyzing data structure..."
UNIQUE_COMBINATIONS="$TEMP_DIR/unique_combinations.csv"

# Get unique timestamp, building, level, room combinations
tail -n +2 "$C27_DATA" | cut -d',' -f1,2,3,4 | sort | uniq > "$UNIQUE_COMBINATIONS"
echo "Unique time-room combinations: $(wc -l < "$UNIQUE_COMBINATIONS")"

# Show time range
echo "Time range:"
tail -n +2 "$C27_DATA" | cut -d',' -f4 | sort | head -1 | echo "Earliest: $(cat)"
tail -n +2 "$C27_DATA" | cut -d',' -f4 | sort | tail -1 | echo "Latest: $(cat)"

# Show room count
echo "Room count: $(tail -n +2 "$C27_DATA" | cut -d',' -f2 | sort | uniq | wc -l)"

# Function to extract time features
extract_time_features() {
    local timestamp="$1"
    
    # Parse timestamp 2024-12-31T13:00:00
    local date_part="${timestamp%T*}"
    local time_part="${timestamp#*T}"
    local hour="${time_part%%:*}"
    
    # Calculate day of week (using date command)
    local day_of_week=$(date -d "$date_part" +%u)  # 1=Monday, 7=Sunday
    day_of_week=$((day_of_week - 1))  # Convert to 0=Monday, 6=Sunday
    
    # Check if weekend
    local is_weekend=0
    if [ $day_of_week -ge 5 ]; then
        is_weekend=1
    fi
    
    # Extract month
    local month=$(date -d "$date_part" +%m)
    # Remove leading zero
    month=$((10#$month))
    
    echo "$hour,$day_of_week,$is_weekend,$month"
}

# Create wide table
echo -e "\n3. Creating wide table..."

# Create output file header
echo "Timeslot,BuildingIdentifier,Level,SpaceIdentifier,CO2,Temperature,Humidity,Occupancy,hour_of_day,day_of_week,is_weekend,month" > "$OUTPUT_FILE"

# Process each unique time-room combination
total_combinations=$(wc -l < "$UNIQUE_COMBINATIONS")
processed=0

echo "Starting conversion of $total_combinations time-room combinations..."

while IFS=',' read -r building space level timeslot; do
    processed=$((processed + 1))
    
    # Show progress every 1000 rows
    if [ $((processed % 1000)) -eq 0 ]; then
        echo "Processed: $processed / $total_combinations ($(echo "scale=1; $processed * 100 / $total_combinations" | bc)%)"
    fi
    
    # Limit processing count (as example)
    if [ $processed -gt 5000 ]; then
        echo "[Example mode] Processing only first 5000 combinations"
        break
    fi
    
    # Extract all metrics for this time-room combination
    co2=""
    temperature=""
    humidity=""
    occupancy=""
    
    # Extract all metrics for this combination from original data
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
    
    # Extract time features
    time_features=$(extract_time_features "$timeslot")
    
    # Output to wide table (empty values represented as empty strings)
    echo "$timeslot,$building,$level,$space,$co2,$temperature,$humidity,$occupancy,$time_features" >> "$OUTPUT_FILE"
    
done < "$UNIQUE_COMBINATIONS"

echo -e "\n4. Analyzing output results..."

# Count output file
output_rows=$(wc -l < "$OUTPUT_FILE")
echo "Output file rows: $((output_rows - 1)) (excluding header)"

# Analyze missing values
echo -e "\nMissing values statistics:"
echo "CO2 missing: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f5 | grep -c '^$')"
echo "Temperature missing: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f6 | grep -c '^$')"
echo "Humidity missing: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f7 | grep -c '^$')"
echo "Occupancy missing: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f8 | grep -c '^$')"

# Count rooms
echo "Room count: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f4 | sort | uniq | wc -l)"

# Time range
echo "Time range:"
echo "Earliest: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f1 | sort | head -1)"
echo "Latest: $(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f1 | sort | tail -1)"

# Show sample data
echo -e "\n=== Sample Data ==="
echo "Header:"
head -1 "$OUTPUT_FILE"

echo -e "\nFirst 5 rows:"
head -6 "$OUTPUT_FILE" | tail -5

echo -e "\nRandom 5 rows:"
tail -n +2 "$OUTPUT_FILE" | shuf | head -5

# Statistics by room data completeness
echo -e "\n=== Data Completeness by Room (First 5 Rooms) ==="
rooms=($(tail -n +2 "$OUTPUT_FILE" | cut -d',' -f4 | sort | uniq | head -5))

for room in "${rooms[@]}"; do
    room_data=$(grep ",$room," "$OUTPUT_FILE")
    total_records=$(echo "$room_data" | wc -l)
    co2_complete=$(echo "$room_data" | cut -d',' -f5 | grep -v '^$' | wc -l)
    temp_complete=$(echo "$room_data" | cut -d',' -f6 | grep -v '^$' | wc -l)
    humidity_complete=$(echo "$room_data" | cut -d',' -f7 | grep -v '^$' | wc -l)
    occupancy_complete=$(echo "$room_data" | cut -d',' -f8 | grep -v '^$' | wc -l)
    
    echo -e "\nRoom $room:"
    echo "  Total records: $total_records"
    echo "  CO2 complete: $co2_complete ($(echo "scale=1; $co2_complete * 100 / $total_records" | bc 2>/dev/null || echo "0")%)"
    echo "  Temperature complete: $temp_complete ($(echo "scale=1; $temp_complete * 100 / $total_records" | bc 2>/dev/null || echo "0")%)"
    echo "  Humidity complete: $humidity_complete ($(echo "scale=1; $humidity_complete * 100 / $total_records" | bc 2>/dev/null || echo "0")%)"
    echo "  Occupancy complete: $occupancy_complete ($(echo "scale=1; $occupancy_complete * 100 / $total_records" | bc 2>/dev/null || echo "0")%)"
done

# Clean up temporary files
rm -rf "$TEMP_DIR"

echo -e "\n=== Conversion Complete ==="
echo "Output file: $OUTPUT_FILE"
echo "Wide table data suitable for TFT training has been generated"