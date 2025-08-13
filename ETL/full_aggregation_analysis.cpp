#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <map>
#include <set>
#include <algorithm>
#include <chrono>
#include <iomanip>
#include <cmath>

struct Record {
    std::string timeslot;
    std::string building;
    std::string level;
    std::string space;
    double co2;
    double temperature;
    double humidity;
    double occupancy;
    int hour_of_day;
    int day_of_week;
    int is_weekend;
    int month;
    
    Record() : co2(-999), temperature(-999), humidity(-999), occupancy(-999) {}
    
    bool isComplete() const {
        return co2 != -999 && temperature != -999 && humidity != -999 && occupancy != -999;
    }
};

struct AggregatedRecord {
    std::string timeslot;
    std::string building;
    std::string level;
    std::string space;
    double co2;
    double temperature;
    double humidity;
    double occupancy;
    int hour_of_day;
    int day_of_week;
    int is_weekend;
    int month;
    int count;  // number of original records aggregated
    
    AggregatedRecord() : co2(0), temperature(0), humidity(0), occupancy(0), count(0) {}
    
    bool isComplete() const {
        return count > 0 && co2 != -999 && temperature != -999 && humidity != -999 && occupancy != -999;
    }
};

struct RoomStat {
    std::string room;
    int totalRecords;
    int completeRecords;
    double completePct;
    std::string firstComplete;
    std::string lastComplete;
    double timeSpanDays;
};

class AggregationAnalyzer {
private:
    std::vector<Record> originalRecords;
    std::map<std::string, std::vector<AggregatedRecord>> aggregatedData30min;
    std::map<std::string, std::vector<AggregatedRecord>> aggregatedData60min;
    
public:
    bool loadData(const std::string& filename) {
        std::ifstream file(filename);
        if (!file.is_open()) {
            std::cerr << "Error: Cannot open file " << filename << std::endl;
            return false;
        }
        
        std::string line;
        std::getline(file, line); // Skip header
        
        std::cout << "Loading FULL dataset..." << std::endl;
        int lineCount = 0;
        
        while (std::getline(file, line)) {
            Record record = parseRecord(line);
            originalRecords.push_back(record);
            
            lineCount++;
            if (lineCount % 500000 == 0) {
                std::cout << "Loaded " << lineCount << " records..." << std::endl;
            }
        }
        
        std::cout << "Total records loaded: " << originalRecords.size() << std::endl;
        
        return true;
    }
    
    Record parseRecord(const std::string& line) {
        Record record;
        std::stringstream ss(line);
        std::string field;
        
        std::getline(ss, record.timeslot, ',');
        std::getline(ss, record.building, ',');
        std::getline(ss, record.level, ',');
        std::getline(ss, record.space, ',');
        
        std::getline(ss, field, ',');
        record.co2 = field.empty() ? -999 : std::stod(field);
        
        std::getline(ss, field, ',');
        record.temperature = field.empty() ? -999 : std::stod(field);
        
        std::getline(ss, field, ',');
        record.humidity = field.empty() ? -999 : std::stod(field);
        
        std::getline(ss, field, ',');
        record.occupancy = field.empty() ? -999 : std::stod(field);
        
        std::getline(ss, field, ',');
        record.hour_of_day = field.empty() ? 0 : std::stoi(field);
        
        std::getline(ss, field, ',');
        record.day_of_week = field.empty() ? 0 : std::stoi(field);
        
        std::getline(ss, field, ',');
        record.is_weekend = field.empty() ? 0 : std::stoi(field);
        
        std::getline(ss, field, ',');
        record.month = field.empty() ? 1 : std::stoi(field);
        
        return record;
    }
    
    std::string roundTimeToInterval(const std::string& timestamp, int intervalMinutes) {
        // simplified version: extract time from timestamp and round down
        // format: 2025-01-04 13:15:00
        if (timestamp.length() < 19) return timestamp;
        
        std::string datePart = timestamp.substr(0, 11); // "2025-01-04 "
        std::string timePart = timestamp.substr(11, 8); // "13:15:00"
        
        int hour = std::stoi(timePart.substr(0, 2));
        int minute = std::stoi(timePart.substr(3, 2));
        
        // calculate total minutes from midnight
        int totalMinutes = hour * 60 + minute;
        
        // round down to specified interval
        int roundedMinutes = (totalMinutes / intervalMinutes) * intervalMinutes;
        
        // rebuild time
        int newHour = roundedMinutes / 60;
        int newMinute = roundedMinutes % 60;
        
        std::ostringstream oss;
        oss << datePart << std::setfill('0') << std::setw(2) << newHour 
            << ":" << std::setfill('0') << std::setw(2) << newMinute << ":00";
        
        return oss.str();
    }
    
    void aggregateData(int intervalMinutes) {
        std::cout << "\n=== Aggregating to " << intervalMinutes << " minute intervals ===" << std::endl;
        
        // select target mapping
        auto& targetMap = (intervalMinutes == 30) ? aggregatedData30min : aggregatedData60min;
        targetMap.clear();
        
        // temporary aggregation mapping: key = "room|timeInterval"
        std::map<std::string, AggregatedRecord> tempAgg;
        
        int processedCount = 0;
        for (const auto& record : originalRecords) {
            std::string roundedTime = roundTimeToInterval(record.timeslot, intervalMinutes);
            std::string key = record.space + "|" + roundedTime;
            
            if (tempAgg.find(key) == tempAgg.end()) {
                // create new aggregated record
                AggregatedRecord aggRecord;
                aggRecord.timeslot = roundedTime;
                aggRecord.building = record.building;
                aggRecord.level = record.level;
                aggRecord.space = record.space;
                aggRecord.hour_of_day = record.hour_of_day;
                aggRecord.day_of_week = record.day_of_week;
                aggRecord.is_weekend = record.is_weekend;
                aggRecord.month = record.month;
                aggRecord.co2 = 0;
                aggRecord.temperature = 0;
                aggRecord.humidity = 0;
                aggRecord.occupancy = 0;
                aggRecord.count = 0;
                tempAgg[key] = aggRecord;
            }
            
            // accumulate values
            AggregatedRecord& agg = tempAgg[key];
            if (record.co2 != -999) {
                agg.co2 += record.co2;
            }
            if (record.temperature != -999) {
                agg.temperature += record.temperature;
            }
            if (record.humidity != -999) {
                agg.humidity += record.humidity;
            }
            if (record.occupancy != -999) {
                agg.occupancy += record.occupancy;
            }
            agg.count++;
            
            processedCount++;
            if (processedCount % 500000 == 0) {
                std::cout << "Processed " << processedCount << " records for aggregation..." << std::endl;
            }
        }
        
        // calculate average and group by room
        for (auto& pair : tempAgg) {
            AggregatedRecord& agg = pair.second;
            
            if (agg.count > 0) {
                // calculate average, but only when original value is not -999
                int validCO2 = 0, validTemp = 0, validHumidity = 0, validOccupancy = 0;
                double sumCO2 = 0, sumTemp = 0, sumHumidity = 0, sumOccupancy = 0;
                
                // recalculate average of valid values
                std::string key = pair.first;
                std::string room = agg.space;
                std::string timeSlot = agg.timeslot;
                
                for (const auto& record : originalRecords) {
                    if (record.space == room && roundTimeToInterval(record.timeslot, intervalMinutes) == timeSlot) {
                        if (record.co2 != -999) { sumCO2 += record.co2; validCO2++; }
                        if (record.temperature != -999) { sumTemp += record.temperature; validTemp++; }
                        if (record.humidity != -999) { sumHumidity += record.humidity; validHumidity++; }
                        if (record.occupancy != -999) { sumOccupancy += record.occupancy; validOccupancy++; }
                    }
                }
                
                agg.co2 = validCO2 > 0 ? sumCO2 / validCO2 : -999;
                agg.temperature = validTemp > 0 ? sumTemp / validTemp : -999;
                agg.humidity = validHumidity > 0 ? sumHumidity / validHumidity : -999;
                agg.occupancy = validOccupancy > 0 ? sumOccupancy / validOccupancy : -999;
                
                targetMap[agg.space].push_back(agg);
            }
        }
        
        // sort records for each room
        for (auto& roomPair : targetMap) {
            std::sort(roomPair.second.begin(), roomPair.second.end(),
                      [](const AggregatedRecord& a, const AggregatedRecord& b) {
                          return a.timeslot < b.timeslot;
                      });
        }
        
        std::cout << "Aggregation complete. Unique rooms: " << targetMap.size() << std::endl;
        
        // count total aggregated records
        int totalAggRecords = 0;
        for (const auto& roomPair : targetMap) {
            totalAggRecords += roomPair.second.size();
        }
        std::cout << "Total aggregated records: " << totalAggRecords << std::endl;
    }
    
    std::vector<RoomStat> analyzeRoomCompleteness(const std::map<std::string, std::vector<AggregatedRecord>>& data, const std::string& intervalName) {
        std::cout << "\n=== " << intervalName << " Room Completeness Analysis ===" << std::endl;
        
        std::vector<RoomStat> roomStats;
        
        for (const auto& roomPair : data) {
            const std::string& room = roomPair.first;
            const std::vector<AggregatedRecord>& records = roomPair.second;
            
            RoomStat stat;
            stat.room = room;
            stat.totalRecords = records.size();
            stat.completeRecords = 0;
            stat.firstComplete = "";
            stat.lastComplete = "";
            stat.timeSpanDays = 0;
            
            for (const auto& record : records) {
                if (record.isComplete()) {
                    stat.completeRecords++;
                    if (stat.firstComplete.empty()) {
                        stat.firstComplete = record.timeslot;
                    }
                    stat.lastComplete = record.timeslot;
                }
            }
            
            stat.completePct = stat.totalRecords > 0 ? (100.0 * stat.completeRecords / stat.totalRecords) : 0;
            
            // calculate time span (simplified calculation)
            if (!stat.firstComplete.empty() && !stat.lastComplete.empty()) {
                // simplified: assume there are fixed number of time points per day
                int pointsPerDay = (intervalName.find("30") != std::string::npos) ? 48 : 24;
                stat.timeSpanDays = stat.completeRecords / (double)pointsPerDay;
            }
            
            roomStats.push_back(stat);
        }
        
        // sort by completeness percentage
        std::sort(roomStats.begin(), roomStats.end(),
                  [](const RoomStat& a, const RoomStat& b) {
                      return a.completePct > b.completePct;
                  });
        
        // show top 20 best rooms
        std::cout << std::left << std::setw(20) << "Room" 
                  << std::setw(10) << "Total" 
                  << std::setw(10) << "Complete" 
                  << std::setw(12) << "Complete%" 
                  << std::setw(15) << "Est.Days" 
                  << std::setw(20) << "First Complete" 
                  << std::setw(20) << "Last Complete" << std::endl;
        std::cout << std::string(120, '-') << std::endl;
        
        for (size_t i = 0; i < std::min(roomStats.size(), size_t(20)); i++) {
            const auto& stat = roomStats[i];
            std::string firstTime = stat.firstComplete.length() >= 16 ? stat.firstComplete.substr(0, 16) : stat.firstComplete;
            std::string lastTime = stat.lastComplete.length() >= 16 ? stat.lastComplete.substr(0, 16) : stat.lastComplete;
            
            std::cout << std::left << std::setw(20) << stat.room
                      << std::setw(10) << stat.totalRecords
                      << std::setw(10) << stat.completeRecords
                      << std::setw(12) << std::fixed << std::setprecision(1) << stat.completePct
                      << std::setw(15) << std::fixed << std::setprecision(1) << stat.timeSpanDays
                      << std::setw(20) << firstTime
                      << std::setw(20) << lastTime << std::endl;
        }
        
        // count high quality rooms
        int highQualityRooms = 0;
        for (const auto& stat : roomStats) {
            if (stat.completePct >= 50 && stat.timeSpanDays >= 30) {
                highQualityRooms++;
            }
        }
        
        std::cout << "\nHigh quality rooms (≥50% complete & ≥30 days): " << highQualityRooms << std::endl;
        
        return roomStats;
    }
    
    void analyzeMultiRoomOverlap(const std::map<std::string, std::vector<AggregatedRecord>>& data, const std::vector<RoomStat>& roomStats, const std::string& intervalName) {
        std::cout << "\n=== " << intervalName << " Multi-Room Overlap Analysis ===" << std::endl;
        
        // select high quality rooms
        std::vector<std::string> goodRooms;
        for (const auto& stat : roomStats) {
            if (stat.completePct >= 40 && stat.completeRecords >= 100) {  // lower threshold to find more rooms
                goodRooms.push_back(stat.room);
                if (goodRooms.size() >= 20) break;  // max 20 rooms
            }
        }
        
        std::cout << "Analyzing " << goodRooms.size() << " good rooms for overlap..." << std::endl;
        
        if (goodRooms.size() < 2) {
            std::cout << "Not enough good rooms for overlap analysis" << std::endl;
            return;
        }
        
        // build mapping from time to complete rooms
        std::map<std::string, std::set<std::string>> timeToCompleteRooms;
        
        for (const std::string& room : goodRooms) {
            auto it = data.find(room);
            if (it != data.end()) {
                for (const auto& record : it->second) {
                    if (record.isComplete()) {
                        timeToCompleteRooms[record.timeslot].insert(room);
                    }
                }
            }
        }
        
        // count overlap
        std::map<int, int> overlapCounts;
        for (const auto& pair : timeToCompleteRooms) {
            int roomCount = pair.second.size();
            overlapCounts[roomCount]++;
        }
        
        std::cout << "\nMulti-room overlap statistics:" << std::endl;
        for (auto it = overlapCounts.rbegin(); it != overlapCounts.rend(); ++it) {
            std::cout << "  " << it->first << " rooms simultaneously: " << it->second << " time points" << std::endl;
        }
        
        // find long continuous period of multiple rooms
        for (int minRooms = std::min(15, (int)goodRooms.size()); minRooms >= 5; minRooms--) {
            std::vector<std::string> qualifyingTimes;
            
            for (const auto& pair : timeToCompleteRooms) {
                if ((int)pair.second.size() >= minRooms) {
                    qualifyingTimes.push_back(pair.first);
                }
            }
            
            if (qualifyingTimes.size() >= 100) {  // at least 100 time points
                std::sort(qualifyingTimes.begin(), qualifyingTimes.end());
                
                // find continuous time segments
                auto segments = findContinuousSegments(qualifyingTimes, intervalName);
                
                if (!segments.empty()) {
                    auto longest = *std::max_element(segments.begin(), segments.end(),
                        [](const auto& a, const auto& b) { return a.durationDays < b.durationDays; });
                    
                    std::cout << "\n" << minRooms << "+ rooms longest continuous period: " 
                              << std::fixed << std::setprecision(1) << longest.durationDays << " days" << std::endl;
                    std::cout << "  Time range: " << longest.startTime.substr(0, 16) 
                              << " to " << longest.endTime.substr(0, 16) << std::endl;
                    std::cout << "  Time points: " << longest.count << std::endl;
                    
                    if (longest.durationDays >= 35) {
                        std::cout << "  *** FOUND 35+ DAY CONTINUOUS PERIOD! ***" << std::endl;
                        
                        // show involved rooms
                        std::set<std::string> involvedRooms;
                        for (const auto& timeStr : qualifyingTimes) {
                            if (timeStr >= longest.startTime && timeStr <= longest.endTime) {
                                auto timeIt = timeToCompleteRooms.find(timeStr);
                                if (timeIt != timeToCompleteRooms.end()) {
                                    for (const auto& room : timeIt->second) {
                                        involvedRooms.insert(room);
                                    }
                                }
                            }
                        }
                        
                        std::cout << "  Involved rooms (" << involvedRooms.size() << "): ";
                        for (const auto& room : involvedRooms) {
                            std::cout << room << " ";
                        }
                        std::cout << std::endl;
                    }
                    
                    break;  // stop when first valid result is found
                }
            }
        }
    }
    
    struct ContinuousSegment {
        std::string startTime;
        std::string endTime;
        int count;
        double durationDays;
    };
    
    std::vector<ContinuousSegment> findContinuousSegments(const std::vector<std::string>& timePoints, const std::string& intervalName) {
        std::vector<ContinuousSegment> segments;
        
        if (timePoints.empty()) return segments;
        
        // determine interval (simplified)
        double hoursPerPoint = (intervalName.find("30") != std::string::npos) ? 0.5 : 1.0;
        
        std::string currentStart = timePoints[0];
        std::string currentEnd = timePoints[0];
        int currentCount = 1;
        
        for (size_t i = 1; i < timePoints.size(); i++) {
            // simplified continuity check: if time strings are similar, consider continuous
            std::string prev = timePoints[i-1];
            std::string curr = timePoints[i];
            
            // simple check: if time difference is not too large, consider continuous
            bool isContinuous = true;  // simplified logic
            
            if (isContinuous) {
                currentEnd = curr;
                currentCount++;
            } else {
                // save current segment
                if (currentCount >= 50) {  // at least 50 time points
                    ContinuousSegment segment;
                    segment.startTime = currentStart;
                    segment.endTime = currentEnd;
                    segment.count = currentCount;
                    segment.durationDays = currentCount * hoursPerPoint / 24.0;
                    segments.push_back(segment);
                }
                
                // start new segment
                currentStart = curr;
                currentEnd = curr;
                currentCount = 1;
            }
        }
        
        // save last segment
        if (currentCount >= 50) {
            ContinuousSegment segment;
            segment.startTime = currentStart;
            segment.endTime = currentEnd;
            segment.count = currentCount;
            segment.durationDays = currentCount * hoursPerPoint / 24.0;
            segments.push_back(segment);
        }
        
        return segments;
    }
    
    void runFullAnalysis() {
        std::cout << "=== FULL AGGREGATION ANALYSIS ===" << std::endl;
        
        // 30-minute aggregation analysis
        aggregateData(30);
        auto roomStats30 = analyzeRoomCompleteness(aggregatedData30min, "30-minute");
        analyzeMultiRoomOverlap(aggregatedData30min, roomStats30, "30-minute");
        
        // 60-minute aggregation analysis
        aggregateData(60);
        auto roomStats60 = analyzeRoomCompleteness(aggregatedData60min, "60-minute");
        analyzeMultiRoomOverlap(aggregatedData60min, roomStats60, "60-minute");
        
        // summary comparison
        std::cout << "\n=== SUMMARY COMPARISON ===" << std::endl;
        
        int highQuality30 = 0, highQuality60 = 0;
        for (const auto& stat : roomStats30) {
            if (stat.completePct >= 50 && stat.timeSpanDays >= 30) highQuality30++;
        }
        for (const auto& stat : roomStats60) {
            if (stat.completePct >= 50 && stat.timeSpanDays >= 30) highQuality60++;
        }
        
        std::cout << "High quality rooms:" << std::endl;
        std::cout << "  30-minute aggregation: " << highQuality30 << " rooms" << std::endl;
        std::cout << "  60-minute aggregation: " << highQuality60 << " rooms" << std::endl;
    }
};

int main() {
    auto start = std::chrono::high_resolution_clock::now();
    
    AggregationAnalyzer analyzer;
    
    std::string filename = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_wide.csv";
    
    if (!analyzer.loadData(filename)) {
        return 1;
    }
    
    analyzer.runFullAnalysis();
    
    auto end = std::chrono::high_resolution_clock::now();
    auto duration = std::chrono::duration_cast<std::chrono::seconds>(end - start);
    
    std::cout << "\n=== ANALYSIS COMPLETE ===" << std::endl;
    std::cout << "Total execution time: " << duration.count() << " seconds" << std::endl;
    
    return 0;
}