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
#include <unordered_map>
#include <numeric>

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
    
    AggregatedRecord() : co2(-999), temperature(-999), humidity(-999), occupancy(-999) {}
    
    bool isComplete() const {
        return co2 != -999 && temperature != -999 && humidity != -999 && occupancy != -999;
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

class OptimizedAggregationAnalyzer {
private:
    std::unordered_map<std::string, std::vector<AggregatedRecord>> aggregatedData30min;
    std::unordered_map<std::string, std::vector<AggregatedRecord>> aggregatedData60min;
    
public:
    std::string roundTimeToInterval(const std::string& timestamp, int intervalMinutes) {
        if (timestamp.length() < 19) return timestamp;
        
        std::string datePart = timestamp.substr(0, 11);
        std::string timePart = timestamp.substr(11, 8);
        
        int hour = std::stoi(timePart.substr(0, 2));
        int minute = std::stoi(timePart.substr(3, 2));
        
        int totalMinutes = hour * 60 + minute;
        int roundedMinutes = (totalMinutes / intervalMinutes) * intervalMinutes;
        
        int newHour = roundedMinutes / 60;
        int newMinute = roundedMinutes % 60;
        
        std::ostringstream oss;
        oss << datePart << std::setfill('0') << std::setw(2) << newHour 
            << ":" << std::setfill('0') << std::setw(2) << newMinute << ":00";
        
        return oss.str();
    }
    
    void aggregateData(const std::string& filename, int intervalMinutes) {
        std::cout << "\n=== Aggregating to " << intervalMinutes << " minute intervals ===" << std::endl;
        
        auto& targetMap = (intervalMinutes == 30) ? aggregatedData30min : aggregatedData60min;
        targetMap.clear();
        
        std::ifstream file(filename);
        if (!file.is_open()) {
            std::cerr << "Error: Cannot open file " << filename << std::endl;
            return;
        }
        
        std::string line;
        std::getline(file, line); // Skip header
        
        // temporary aggregation mapping: key = "room|timeInterval"
        std::unordered_map<std::string, std::vector<double>> tempCO2;
        std::unordered_map<std::string, std::vector<double>> tempTemp;
        std::unordered_map<std::string, std::vector<double>> tempHumidity;
        std::unordered_map<std::string, std::vector<double>> tempOccupancy;
        std::unordered_map<std::string, AggregatedRecord> tempMeta;
        
        int lineCount = 0;
        while (std::getline(file, line)) {
            Record record = parseRecord(line);
            std::string roundedTime = roundTimeToInterval(record.timeslot, intervalMinutes);
            std::string key = record.space + "|" + roundedTime;
            
            // create metadata record
            if (tempMeta.find(key) == tempMeta.end()) {
                AggregatedRecord meta;
                meta.timeslot = roundedTime;
                meta.building = record.building;
                meta.level = record.level;
                meta.space = record.space;
                meta.hour_of_day = record.hour_of_day;
                meta.day_of_week = record.day_of_week;
                meta.is_weekend = record.is_weekend;
                meta.month = record.month;
                tempMeta[key] = meta;
            }
            
            // collect valid values
            if (record.co2 != -999) tempCO2[key].push_back(record.co2);
            if (record.temperature != -999) tempTemp[key].push_back(record.temperature);
            if (record.humidity != -999) tempHumidity[key].push_back(record.humidity);
            if (record.occupancy != -999) tempOccupancy[key].push_back(record.occupancy);
            
            lineCount++;
            if (lineCount % 500000 == 0) {
                std::cout << "Processed " << lineCount << " records..." << std::endl;
            }
        }
        
        std::cout << "Computing averages and organizing by room..." << std::endl;
        
        // compute averages and organize data
        for (const auto& metaPair : tempMeta) {
            const std::string& key = metaPair.first;
            AggregatedRecord agg = metaPair.second;
            
            // compute averages
            agg.co2 = tempCO2[key].empty() ? -999 : 
                     std::accumulate(tempCO2[key].begin(), tempCO2[key].end(), 0.0) / tempCO2[key].size();
            agg.temperature = tempTemp[key].empty() ? -999 : 
                             std::accumulate(tempTemp[key].begin(), tempTemp[key].end(), 0.0) / tempTemp[key].size();
            agg.humidity = tempHumidity[key].empty() ? -999 : 
                          std::accumulate(tempHumidity[key].begin(), tempHumidity[key].end(), 0.0) / tempHumidity[key].size();
            agg.occupancy = tempOccupancy[key].empty() ? -999 : 
                           std::accumulate(tempOccupancy[key].begin(), tempOccupancy[key].end(), 0.0) / tempOccupancy[key].size();
            
            targetMap[agg.space].push_back(agg);
        }
        
        // sort records for each room
        for (auto& roomPair : targetMap) {
            std::sort(roomPair.second.begin(), roomPair.second.end(),
                      [](const AggregatedRecord& a, const AggregatedRecord& b) {
                          return a.timeslot < b.timeslot;
                      });
        }
        
        int totalRecords = 0;
        for (const auto& roomPair : targetMap) {
            totalRecords += roomPair.second.size();
        }
        
        std::cout << "Aggregation complete:" << std::endl;
        std::cout << "  Unique rooms: " << targetMap.size() << std::endl;
        std::cout << "  Total aggregated records: " << totalRecords << std::endl;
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
    
    std::vector<RoomStat> analyzeRoomCompleteness(const std::unordered_map<std::string, std::vector<AggregatedRecord>>& data, const std::string& intervalName) {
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
            
            // estimate time span
            if (stat.completeRecords > 0) {
                double hoursPerPoint = (intervalName.find("30") != std::string::npos) ? 0.5 : 1.0;
                stat.timeSpanDays = stat.completeRecords * hoursPerPoint / 24.0;
            } else {
                stat.timeSpanDays = 0;
            }
            
            roomStats.push_back(stat);
        }
        
        // sort by completeness percentage
        std::sort(roomStats.begin(), roomStats.end(),
                  [](const RoomStat& a, const RoomStat& b) {
                      return a.completePct > b.completePct;
                  });
        
        // display top 30 best rooms
        std::cout << std::left << std::setw(20) << "Room" 
                  << std::setw(10) << "Total" 
                  << std::setw(10) << "Complete" 
                  << std::setw(12) << "Complete%" 
                  << std::setw(15) << "Est.Days" << std::endl;
        std::cout << std::string(80, '-') << std::endl;
        
        for (size_t i = 0; i < std::min(roomStats.size(), size_t(30)); i++) {
            const auto& stat = roomStats[i];
            
            std::cout << std::left << std::setw(20) << stat.room
                      << std::setw(10) << stat.totalRecords
                      << std::setw(10) << stat.completeRecords
                      << std::setw(12) << std::fixed << std::setprecision(1) << stat.completePct
                      << std::setw(15) << std::fixed << std::setprecision(1) << stat.timeSpanDays << std::endl;
        }
        
        // count high quality rooms
        int highQualityRooms = 0;
        std::cout << "\nHigh quality rooms (≥50% complete & ≥30 days):" << std::endl;
        for (const auto& stat : roomStats) {
            if (stat.completePct >= 50 && stat.timeSpanDays >= 30) {
                highQualityRooms++;
                std::cout << "  " << stat.room << ": " << std::fixed << std::setprecision(1) 
                          << stat.completePct << "% complete, " << stat.timeSpanDays << " days" << std::endl;
            }
        }
        
        std::cout << "Total high quality rooms: " << highQualityRooms << std::endl;
        
        return roomStats;
    }
    
    void analyzeMultiRoomOverlap(const std::unordered_map<std::string, std::vector<AggregatedRecord>>& data, const std::vector<RoomStat>& roomStats, const std::string& intervalName) {
        std::cout << "\n=== " << intervalName << " Multi-Room Overlap Analysis ===" << std::endl;
        
        // select high quality rooms
        std::vector<std::string> goodRooms;
        for (const auto& stat : roomStats) {
            if (stat.completePct >= 30 && stat.completeRecords >= 100) {  // lower threshold
                goodRooms.push_back(stat.room);
                if (goodRooms.size() >= 25) break;  // analyze top 25 rooms
            }
        }
        
        std::cout << "Analyzing " << goodRooms.size() << " good rooms for overlap..." << std::endl;
        
        if (goodRooms.size() < 2) {
            std::cout << "Not enough good rooms for overlap analysis" << std::endl;
            return;
        }
        
        // build time-to-complete-rooms mapping
        std::unordered_map<std::string, std::set<std::string>> timeToCompleteRooms;
        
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
        
        std::cout << "Built time-to-rooms mapping with " << timeToCompleteRooms.size() << " time points" << std::endl;
        
        // count overlap cases
        std::map<int, int> overlapCounts;
        for (const auto& pair : timeToCompleteRooms) {
            int roomCount = pair.second.size();
            overlapCounts[roomCount]++;
        }
        
        std::cout << "\nMulti-room overlap statistics:" << std::endl;
        for (auto it = overlapCounts.rbegin(); it != overlapCounts.rend(); ++it) {
            if (it->second >= 10) {  // only display cases with enough time points
                std::cout << "  " << it->first << " rooms simultaneously: " << it->second << " time points" << std::endl;
            }
        }
        
        // find long-term multi-room overlap
        for (int minRooms = std::min(20, (int)goodRooms.size()); minRooms >= 5; minRooms--) {
            std::vector<std::string> qualifyingTimes;
            
            for (const auto& pair : timeToCompleteRooms) {
                if ((int)pair.second.size() >= minRooms) {
                    qualifyingTimes.push_back(pair.first);
                }
            }
            
            if (qualifyingTimes.size() >= 50) {  // at least 50 time points
                std::sort(qualifyingTimes.begin(), qualifyingTimes.end());
                
                // estimate longest continuous period
                if (!qualifyingTimes.empty()) {
                    double hoursPerPoint = (intervalName.find("30") != std::string::npos) ? 0.5 : 1.0;
                    double maxDays = qualifyingTimes.size() * hoursPerPoint / 24.0;
                    
                    std::cout << "\n" << minRooms << "+ rooms overlap period:" << std::endl;
                    std::cout << "  Time points: " << qualifyingTimes.size() << std::endl;
                    std::cout << "  Time range: " << qualifyingTimes.front().substr(0, 16) 
                              << " to " << qualifyingTimes.back().substr(0, 16) << std::endl;
                    std::cout << "  Max possible duration: " << std::fixed << std::setprecision(1) 
                              << maxDays << " days" << std::endl;
                    
                    if (maxDays >= 35) {
                        std::cout << "  *** FOUND POTENTIAL 35+ DAY PERIOD! ***" << std::endl;
                        
                        // display involved rooms
                        std::set<std::string> involvedRooms;
                        for (const auto& timeStr : qualifyingTimes) {
                            auto timeIt = timeToCompleteRooms.find(timeStr);
                            if (timeIt != timeToCompleteRooms.end()) {
                                for (const auto& room : timeIt->second) {
                                    involvedRooms.insert(room);
                                }
                            }
                        }
                        
                        std::cout << "  Involved rooms (" << involvedRooms.size() << "): ";
                        int count = 0;
                        for (const auto& room : involvedRooms) {
                            std::cout << room << " ";
                            if (++count >= 15) {
                                std::cout << "...";
                                break;
                            }
                        }
                        std::cout << std::endl;
                    }
                    
                    break;  // stop when first valid result is found
                }
            }
        }
    }
    
    void runFullAnalysis(const std::string& filename) {
        std::cout << "=== OPTIMIZED FULL AGGREGATION ANALYSIS ===" << std::endl;
        
        // 30-minute aggregation analysis
        aggregateData(filename, 30);
        auto roomStats30 = analyzeRoomCompleteness(aggregatedData30min, "30-minute");
        analyzeMultiRoomOverlap(aggregatedData30min, roomStats30, "30-minute");
        
        // 60-minute aggregation analysis
        aggregateData(filename, 60);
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
        
        std::cout << "High quality rooms summary:" << std::endl;
        std::cout << "  30-minute aggregation: " << highQuality30 << " rooms with ≥50% completeness & ≥30 days" << std::endl;
        std::cout << "  60-minute aggregation: " << highQuality60 << " rooms with ≥50% completeness & ≥30 days" << std::endl;
    }
};

int main() {
    auto start = std::chrono::high_resolution_clock::now();
    
    OptimizedAggregationAnalyzer analyzer;
    
    std::string filename = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_wide.csv";
    
    analyzer.runFullAnalysis(filename);
    
    auto end = std::chrono::high_resolution_clock::now();
    auto duration = std::chrono::duration_cast<std::chrono::seconds>(end - start);
    
    std::cout << "\n=== ANALYSIS COMPLETE ===" << std::endl;
    std::cout << "Total execution time: " << duration.count() << " seconds" << std::endl;
    
    return 0;
}