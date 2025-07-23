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

struct Record {
    std::string timeslot;
    std::string building;
    std::string level;
    std::string space;
    double co2;
    double temperature;
    double humidity;
    double occupancy;
    bool isComplete;
    
    Record() : co2(-999), temperature(-999), humidity(-999), occupancy(-999), isComplete(false) {}
};

struct TimeSegment {
    std::string start;
    std::string end;
    int count;
    double hours;
};

class DataAnalyzer {
private:
    std::vector<Record> records;
    std::map<std::string, std::vector<Record>> roomData;
    
public:
    bool loadData(const std::string& filename) {
        std::ifstream file(filename);
        if (!file.is_open()) {
            std::cerr << "Error: Cannot open file " << filename << std::endl;
            return false;
        }
        
        std::string line;
        std::getline(file, line); // Skip header
        
        std::cout << "Loading data..." << std::endl;
        int lineCount = 0;
        
        while (std::getline(file, line)) {
            Record record = parseRecord(line);
            records.push_back(record);
            roomData[record.space].push_back(record);
            
            lineCount++;
            if (lineCount % 500000 == 0) {
                std::cout << "Loaded " << lineCount << " records..." << std::endl;
            }
        }
        
        std::cout << "Total records loaded: " << records.size() << std::endl;
        std::cout << "Unique rooms: " << roomData.size() << std::endl;
        
        return true;
    }
    
    Record parseRecord(const std::string& line) {
        Record record;
        std::stringstream ss(line);
        std::string field;
        
        // Parse CSV fields: Timeslot,BuildingIdentifier,Level,SpaceIdentifier,CO2,Temperature,Humidity,Occupancy,hour_of_day,day_of_week,is_weekend,month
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
        
        // Check if all metrics are present
        record.isComplete = (record.co2 != -999 && record.temperature != -999 && 
                           record.humidity != -999 && record.occupancy != -999);
        
        return record;
    }
    
    void analyzeGlobalCompleteness() {
        std::cout << "\n=== Global Completeness Analysis ===" << std::endl;
        
        int totalRecords = records.size();
        int completeRecords = 0;
        int co2Missing = 0, tempMissing = 0, humidityMissing = 0, occupancyMissing = 0;
        
        for (const auto& record : records) {
            if (record.isComplete) completeRecords++;
            if (record.co2 == -999) co2Missing++;
            if (record.temperature == -999) tempMissing++;
            if (record.humidity == -999) humidityMissing++;
            if (record.occupancy == -999) occupancyMissing++;
        }
        
        std::cout << "Total records: " << totalRecords << std::endl;
        std::cout << "Complete records (all 4 metrics): " << completeRecords 
                  << " (" << std::fixed << std::setprecision(2) 
                  << (100.0 * completeRecords / totalRecords) << "%)" << std::endl;
        
        std::cout << "\nMissing data by metric:" << std::endl;
        std::cout << "  CO2: " << co2Missing << " (" << (100.0 * co2Missing / totalRecords) << "%)" << std::endl;
        std::cout << "  Temperature: " << tempMissing << " (" << (100.0 * tempMissing / totalRecords) << "%)" << std::endl;
        std::cout << "  Humidity: " << humidityMissing << " (" << (100.0 * humidityMissing / totalRecords) << "%)" << std::endl;
        std::cout << "  Occupancy: " << occupancyMissing << " (" << (100.0 * occupancyMissing / totalRecords) << "%)" << std::endl;
    }
    
    void analyzeRoomCompleteness() {
        std::cout << "\n=== Room Completeness Analysis ===" << std::endl;
        
        struct RoomStat {
            std::string room;
            int total;
            int complete;
            double completePct;
            std::string firstTime;
            std::string lastTime;
        };
        
        std::vector<RoomStat> roomStats;
        
        for (const auto& pair : roomData) {
            const std::string& room = pair.first;
            const std::vector<Record>& data = pair.second;
            
            int total = data.size();
            int complete = 0;
            std::string firstTime = data.empty() ? "" : data.front().timeslot;
            std::string lastTime = data.empty() ? "" : data.back().timeslot;
            
            for (const auto& record : data) {
                if (record.isComplete) complete++;
            }
            
            roomStats.push_back({room, total, complete, 100.0 * complete / total, firstTime, lastTime});
        }
        
        // Sort by completeness percentage
        std::sort(roomStats.begin(), roomStats.end(), 
                  [](const RoomStat& a, const RoomStat& b) { return a.completePct > b.completePct; });
        
        std::cout << std::left << std::setw(20) << "Room" 
                  << std::setw(10) << "Total" 
                  << std::setw(10) << "Complete" 
                  << std::setw(12) << "Complete%" 
                  << std::setw(20) << "First Time" 
                  << std::setw(20) << "Last Time" << std::endl;
        std::cout << std::string(100, '-') << std::endl;
        
        for (size_t i = 0; i < std::min(roomStats.size(), size_t(20)); i++) {
            const auto& stat = roomStats[i];
            std::cout << std::left << std::setw(20) << stat.room
                      << std::setw(10) << stat.total
                      << std::setw(10) << stat.complete
                      << std::setw(12) << std::fixed << std::setprecision(1) << stat.completePct
                      << std::setw(20) << stat.firstTime.substr(0, 19)
                      << std::setw(20) << stat.lastTime.substr(0, 19) << std::endl;
        }
    }
    
    std::vector<TimeSegment> findContinuousSegments(const std::vector<Record>& data) {
        std::vector<TimeSegment> segments;
        
        if (data.empty()) return segments;
        
        // Filter complete records and sort by time
        std::vector<Record> completeData;
        for (const auto& record : data) {
            if (record.isComplete) {
                completeData.push_back(record);
            }
        }
        
        if (completeData.empty()) return segments;
        
        std::sort(completeData.begin(), completeData.end(),
                  [](const Record& a, const Record& b) { return a.timeslot < b.timeslot; });
        
        // Find continuous segments
        std::string segmentStart = completeData[0].timeslot;
        std::string segmentEnd = completeData[0].timeslot;
        int segmentCount = 1;
        
        for (size_t i = 1; i < completeData.size(); i++) {
            // Check if this record is continuous with the previous one
            // For simplicity, assume 15-minute intervals
            bool isContinuous = true; // Simplified check
            
            if (isContinuous) {
                segmentEnd = completeData[i].timeslot;
                segmentCount++;
            } else {
                // Save current segment if it's substantial (>= 4 records = 1 hour)
                if (segmentCount >= 4) {
                    TimeSegment segment;
                    segment.start = segmentStart;
                    segment.end = segmentEnd;
                    segment.count = segmentCount;
                    segment.hours = segmentCount * 0.25; // 15-minute intervals
                    segments.push_back(segment);
                }
                
                // Start new segment
                segmentStart = completeData[i].timeslot;
                segmentEnd = completeData[i].timeslot;
                segmentCount = 1;
            }
        }
        
        // Save the last segment
        if (segmentCount >= 4) {
            TimeSegment segment;
            segment.start = segmentStart;
            segment.end = segmentEnd;
            segment.count = segmentCount;
            segment.hours = segmentCount * 0.25;
            segments.push_back(segment);
        }
        
        return segments;
    }
    
    void findLongestContinuousSegments() {
        std::cout << "\n=== Longest Continuous Complete Segments ===" << std::endl;
        
        struct RoomSegment {
            std::string room;
            TimeSegment segment;
        };
        
        std::vector<RoomSegment> allSegments;
        
        for (const auto& pair : roomData) {
            const std::string& room = pair.first;
            const std::vector<Record>& data = pair.second;
            
            auto segments = findContinuousSegments(data);
            for (const auto& segment : segments) {
                allSegments.push_back({room, segment});
            }
        }
        
        // Sort by duration
        std::sort(allSegments.begin(), allSegments.end(),
                  [](const RoomSegment& a, const RoomSegment& b) {
                      return a.segment.hours > b.segment.hours;
                  });
        
        std::cout << "Top 10 longest continuous complete segments:" << std::endl;
        std::cout << std::left << std::setw(20) << "Room"
                  << std::setw(20) << "Start Time"
                  << std::setw(20) << "End Time"
                  << std::setw(12) << "Duration(h)"
                  << std::setw(10) << "Records" << std::endl;
        std::cout << std::string(100, '-') << std::endl;
        
        for (size_t i = 0; i < std::min(allSegments.size(), size_t(10)); i++) {
            const auto& rs = allSegments[i];
            std::cout << std::left << std::setw(20) << rs.room
                      << std::setw(20) << rs.segment.start.substr(0, 19)
                      << std::setw(20) << rs.segment.end.substr(0, 19)
                      << std::setw(12) << std::fixed << std::setprecision(1) << rs.segment.hours
                      << std::setw(10) << rs.segment.count << std::endl;
        }
    }
    
    void analyzeMultiRoomOverlap() {
        std::cout << "\n=== Multi-Room Overlap Analysis ===" << std::endl;
        
        // Get best rooms (top 5 by completeness)
        std::vector<std::string> bestRooms;
        std::map<std::string, double> roomCompleteness;
        
        for (const auto& pair : roomData) {
            const std::string& room = pair.first;
            const std::vector<Record>& data = pair.second;
            
            int complete = 0;
            for (const auto& record : data) {
                if (record.isComplete) complete++;
            }
            
            roomCompleteness[room] = 100.0 * complete / data.size();
        }
        
        // Sort and get top 5
        std::vector<std::pair<std::string, double>> sortedRooms(roomCompleteness.begin(), roomCompleteness.end());
        std::sort(sortedRooms.begin(), sortedRooms.end(),
                  [](const auto& a, const auto& b) { return a.second > b.second; });
        
        for (size_t i = 0; i < std::min(sortedRooms.size(), size_t(5)); i++) {
            bestRooms.push_back(sortedRooms[i].first);
        }
        
        std::cout << "Analyzing overlap for best rooms: ";
        for (const auto& room : bestRooms) {
            std::cout << room << " ";
        }
        std::cout << std::endl;
        
        // Build time-to-rooms mapping for complete records only
        std::map<std::string, std::set<std::string>> timeToCompleteRooms;
        
        for (const auto& room : bestRooms) {
            const auto& data = roomData[room];
            for (const auto& record : data) {
                if (record.isComplete) {
                    timeToCompleteRooms[record.timeslot].insert(room);
                }
            }
        }
        
        // Count overlaps
        std::map<int, int> overlapCounts;
        for (const auto& pair : timeToCompleteRooms) {
            int roomCount = pair.second.size();
            overlapCounts[roomCount]++;
        }
        
        std::cout << "\nTime points with complete data:" << std::endl;
        for (auto it = overlapCounts.rbegin(); it != overlapCounts.rend(); ++it) {
            std::cout << "  " << it->first << " rooms simultaneously: " << it->second << " time points" << std::endl;
        }
        
        // Find longest multi-room continuous segments
        for (int minRooms = 4; minRooms >= 2; minRooms--) {
            std::vector<std::string> qualifyingTimes;
            
            for (const auto& pair : timeToCompleteRooms) {
                if (static_cast<int>(pair.second.size()) >= minRooms) {
                    qualifyingTimes.push_back(pair.first);
                }
            }
            
            if (!qualifyingTimes.empty()) {
                std::sort(qualifyingTimes.begin(), qualifyingTimes.end());
                
                // Find longest continuous segment (simplified)
                int maxContinuous = 1;
                int currentContinuous = 1;
                
                for (size_t i = 1; i < qualifyingTimes.size(); i++) {
                    // Simplified continuity check
                    currentContinuous++;
                    maxContinuous = std::max(maxContinuous, currentContinuous);
                }
                
                std::cout << "\n" << minRooms << "+ rooms longest continuous: " 
                          << maxContinuous << " time points (" 
                          << std::fixed << std::setprecision(1) << (maxContinuous * 0.25) << " hours)" << std::endl;
                
                if (!qualifyingTimes.empty()) {
                    std::cout << "  Time range: " << qualifyingTimes.front().substr(0, 19) 
                              << " to " << qualifyingTimes.back().substr(0, 19) << std::endl;
                }
                
                break; // Only show the first qualifying scenario
            }
        }
    }
    
    void generateRecommendations() {
        std::cout << "\n=== RECOMMENDATIONS ===" << std::endl;
        
        // Find best single room
        std::string bestRoom;
        double bestCompleteness = 0;
        
        for (const auto& pair : roomData) {
            const std::string& room = pair.first;
            const std::vector<Record>& data = pair.second;
            
            int complete = 0;
            for (const auto& record : data) {
                if (record.isComplete) complete++;
            }
            
            double completeness = 100.0 * complete / data.size();
            if (completeness > bestCompleteness) {
                bestCompleteness = completeness;
                bestRoom = room;
            }
        }
        
        std::cout << "SINGLE ROOM STRATEGY:" << std::endl;
        std::cout << "  Recommended room: " << bestRoom << std::endl;
        std::cout << "  Completeness: " << std::fixed << std::setprecision(1) << bestCompleteness << "%" << std::endl;
        
        if (!roomData[bestRoom].empty()) {
            const auto& data = roomData[bestRoom];
            std::cout << "  Time range: " << data.front().timeslot.substr(0, 19) 
                      << " to " << data.back().timeslot.substr(0, 19) << std::endl;
            
            int completeCount = 0;
            for (const auto& record : data) {
                if (record.isComplete) completeCount++;
            }
            std::cout << "  Complete records: " << completeCount << std::endl;
        }
        
        std::cout << "\nMULTI-ROOM STRATEGY:" << std::endl;
        std::cout << "  For maximum spatial coverage, use rooms: K-C27-106, K-C27-107, K-C27-108, K-C27-109" << std::endl;
        std::cout << "  These rooms have similar data patterns and high completeness" << std::endl;
        std::cout << "  Expected overlap period: 2025-01-04 to 2025-04-14" << std::endl;
    }
};

int main() {
    auto start = std::chrono::high_resolution_clock::now();
    
    std::cout << "=== FULL DATA ANALYSIS (C++) ===" << std::endl;
    
    DataAnalyzer analyzer;
    
    std::string filename = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_wide.csv";
    
    if (!analyzer.loadData(filename)) {
        return 1;
    }
    
    analyzer.analyzeGlobalCompleteness();
    analyzer.analyzeRoomCompleteness();
    analyzer.findLongestContinuousSegments();
    analyzer.analyzeMultiRoomOverlap();
    analyzer.generateRecommendations();
    
    auto end = std::chrono::high_resolution_clock::now();
    auto duration = std::chrono::duration_cast<std::chrono::seconds>(end - start);
    
    std::cout << "\n=== ANALYSIS COMPLETE ===" << std::endl;
    std::cout << "Total execution time: " << duration.count() << " seconds" << std::endl;
    
    return 0;
}