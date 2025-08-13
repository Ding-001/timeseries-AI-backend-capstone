# Superset IAQ Dashboard Quick Setup

## Data Overview

IAQ (Indoor Air Quality) data available:

- **IAQ Wide Table**: 43,191 records (Jan-July 2025)
- **IAQ Narrow Table**: 172,900 records
- **Monitored Rooms**: 9 rooms (K-C27 series)
- **Metrics**: CO2, temperature, humidity, occupancy
- **Time Dimensions**: Academic calendar, holidays, weather

## Quick Setup

### 1. Access Superset

URL: http://localhost:8088 (admin/admin)

### 2. Database Connection

**Tested Configuration**:

```
Host: 172.18.0.1
Port: 5433
Database: app
Username: postgres
Password: changethis
```

**SQLAlchemy URI**:
```
postgresql://postgres:changethis@172.18.0.1:5433/app
```

### 3. Chart Examples

**Time-series Chart** - Real-time monitoring:

```sql
SELECT 
    timeslot as "__timestamp",
    space_identifier,
    co2,
    temperature,
    humidity
FROM iaq_wide_v2
WHERE timeslot >= NOW() - INTERVAL '24 hours'
  AND co2 IS NOT NULL
ORDER BY timeslot
```

**Bar Chart** - Room comparison:

```sql
SELECT 
    space_identifier as "Room",
    ROUND(AVG(co2), 1) as "Avg CO2",
    ROUND(AVG(temperature), 1) as "Avg Temperature",
    ROUND(AVG(humidity), 1) as "Avg Humidity"
FROM iaq_wide_v2
WHERE timeslot >= CURRENT_DATE
  AND co2 IS NOT NULL
GROUP BY space_identifier
ORDER BY AVG(co2) DESC
```

**Heatmap** - Daily patterns:

```sql
SELECT 
    EXTRACT(hour FROM timeslot) as "Hour",
    space_identifier as "Room",
    AVG(co2) as "CO2 Level"
FROM iaq_wide_v2
WHERE timeslot >= CURRENT_DATE - INTERVAL '7 days'
  AND co2 IS NOT NULL
GROUP BY EXTRACT(hour FROM timeslot), space_identifier
```

## Dashboard Layout

Create "UNSW C27 IAQ Monitor" dashboard:

```
┌─────────────────────────────────────────────────────────────┐
│                    24-Hour Trends                           │
│                  (Time Series)                             │
├─────────────────────────┬───────────────────────────────────┤
│    Room Comparison      │        Daily Patterns            │
│    (Bar Chart)         │        (Heatmap)                 │
├─────────────────────────┼───────────────────────────────────┤
│           Current Status                                    │
│           (Table)                                          │
└─────────────────────────────────────────────────────────────┘
```

## Monitoring Thresholds

**CO2 Levels**:
- Good: < 800 ppm
- Fair: 800-1000 ppm
- Poor: > 1000 ppm

**Temperature**:
- Comfortable: 20-24°C
- Acceptable: 18-26°C

**Humidity**:
- Comfortable: 40-60%
- Acceptable: 30-70%

## Troubleshooting

**Connection Issues**:

```bash
# Check ETL database
docker ps | grep etl_db

# Test port connection
telnet localhost 5433

# Alternative connection
postgresql://postgres:postgres@etl_db_1:5432/app
```

**Network Issues**:

```bash
docker network connect etl_default superset_app
```

## Advanced Features

**Alerts** - CO2 threshold monitoring:

```sql
SELECT space_identifier, co2, timeslot
FROM iaq_wide_v2
WHERE co2 > 1000
  AND timeslot >= NOW() - INTERVAL '1 hour'
```

**Academic Calendar Analysis**:

```sql
SELECT 
    academic_term,
    is_exam_period,
    AVG(occupancy) as avg_occupancy,
    AVG(co2) as avg_co2
FROM iaq_wide_v2
WHERE academic_term IS NOT NULL
GROUP BY academic_term, is_exam_period
```

**Day Type Analysis**:

```sql
SELECT 
    CASE 
        WHEN is_public_holiday THEN 'Holiday'
        WHEN is_weekend THEN 'Weekend'
        ELSE 'Weekday'
    END as day_type,
    AVG(occupancy) as avg_occupancy,
    COUNT(*) as hours_count
FROM iaq_wide_v2
GROUP BY 
    CASE 
        WHEN is_public_holiday THEN 'Holiday'
        WHEN is_weekend THEN 'Weekend'
        ELSE 'Weekday'
    END
```