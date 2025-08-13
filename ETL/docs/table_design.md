# ETL 数据库表结构设计方案

## 1. 长表设计（iaq_fact_v2）- 完全匹配CSV

长表与原始CSV数据保持100%一致，每行CSV数据对应长表中的一行记录。

```sql
CREATE TABLE iaq_fact_v2 (
    id SERIAL PRIMARY KEY,
    -- CSV原始字段（完全一致）
    timeslot TIMESTAMP NOT NULL,                    -- 对应CSV的Timeslot
    space_identifier VARCHAR(50) NOT NULL,          -- 对应CSV的SpaceIdentifier  
    level VARCHAR(10),                              -- 对应CSV的Level
    building_identifier VARCHAR(50),                -- 对应CSV的BuildingIdentifier
    metric VARCHAR(50) NOT NULL,                    -- 对应CSV的Metric
    value DECIMAL(10,2),                           -- 对应CSV的Value
    
    -- ETL元数据字段
    kafka_offset BIGINT,                           -- Kafka消息偏移量
    source VARCHAR(50) DEFAULT 'kafka',            -- 数据来源
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- 入库时间
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- 更新时间
    
    -- 索引优化
    INDEX idx_timeslot (timeslot),
    INDEX idx_space_metric (space_identifier, metric),
    INDEX idx_timeslot_space (timeslot, space_identifier)
);
```

## 2. 宽表设计（iaq_wide_v2）- 增强信息

宽表将同一时间、同一空间的所有指标合并为一行，并增加丰富的上下文信息。

```sql
CREATE TABLE iaq_wide_v2 (
    id SERIAL PRIMARY KEY,
    
    -- 基础维度（来自CSV）
    timeslot TIMESTAMP NOT NULL,
    space_identifier VARCHAR(50) NOT NULL,
    level VARCHAR(10),
    building_identifier VARCHAR(50),
    
    -- IAQ指标（从长表转换）
    co2 DECIMAL(10,2),                             -- CO2浓度(ppm)
    humidity DECIMAL(10,2),                        -- 湿度(%)
    temperature DECIMAL(10,2),                     -- 室内温度(°C)
    occupancy DECIMAL(10,2),                       -- 占用率
    
    -- 时间维度扩展
    year INT,                                      -- 年份
    month INT,                                     -- 月份
    day INT,                                       -- 日期
    hour INT,                                      -- 小时
    minute INT,                                    -- 分钟
    day_of_week INT,                              -- 星期几(1-7)
    is_weekend BOOLEAN,                           -- 是否周末
    
    -- UNSW校历信息
    academic_term VARCHAR(20),                     -- Term1/Term2/Term3/Summer
    academic_week INT,                             -- 第几周(1-10)
    is_study_break BOOLEAN,                       -- 是否study break
    is_exam_period BOOLEAN,                       -- 是否考试周
    academic_event VARCHAR(200),                   -- 重大学校事件(如O-Week)
    
    -- 澳洲节假日信息
    is_public_holiday BOOLEAN,                    -- 是否公共假期
    holiday_name VARCHAR(100),                     -- 假期名称
    is_nsw_school_holiday BOOLEAN,               -- 是否NSW学校假期
    
    -- 天气信息（从外部API获取）
    outdoor_temperature DECIMAL(5,2),              -- 室外温度(°C)
    outdoor_humidity DECIMAL(5,2),                 -- 室外湿度(%)
    outdoor_co2 DECIMAL(10,2),                     -- 室外CO2浓度(ppm)
    weather_condition VARCHAR(50),                 -- 天气状况(晴/雨/阴等)
    wind_speed DECIMAL(5,2),                      -- 风速(km/h)
    atmospheric_pressure DECIMAL(6,2),             -- 大气压(hPa)
    uv_index DECIMAL(3,1),                        -- UV指数
    
    -- 衍生特征
    temp_indoor_outdoor_diff DECIMAL(5,2),         -- 室内外温差
    humidity_indoor_outdoor_diff DECIMAL(5,2),     -- 室内外湿度差
    co2_indoor_outdoor_diff DECIMAL(10,2),         -- 室内外CO2浓度差
    time_of_day_category VARCHAR(20),             -- 时段分类(早晨/上午/下午/晚上)
    occupancy_category VARCHAR(20),                -- 占用分类(空闲/低/中/高)
    
    -- ETL元数据
    source VARCHAR(50) DEFAULT 'etl',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- 唯一约束和索引
    UNIQUE KEY uk_timeslot_space (timeslot, space_identifier),
    INDEX idx_timeslot (timeslot),
    INDEX idx_academic_term (academic_term),
    INDEX idx_is_public_holiday (is_public_holiday)
);
```

## 3. 辅助表设计

### 3.1 UNSW校历表
```sql
CREATE TABLE unsw_academic_calendar (
    id SERIAL PRIMARY KEY,
    date DATE NOT NULL,
    academic_year INT,
    term VARCHAR(20),
    week_number INT,
    is_study_break BOOLEAN DEFAULT FALSE,
    is_exam_period BOOLEAN DEFAULT FALSE,
    event_name VARCHAR(200),
    event_type VARCHAR(50),
    UNIQUE KEY uk_date (date)
);
```

### 3.2 澳洲节假日表
```sql
CREATE TABLE australia_public_holidays (
    id SERIAL PRIMARY KEY,
    date DATE NOT NULL,
    holiday_name VARCHAR(100),
    holiday_type VARCHAR(50),              -- National/NSW State
    is_bank_holiday BOOLEAN,
    UNIQUE KEY uk_date (date)
);
```

## 4. 长表到宽表的更新逻辑

### 4.1 转换步骤
1. **数据聚合**：将长表中同一timeslot和space_identifier的记录聚合
2. **指标转置**：将metric列的值转置为宽表的列（co2, humidity等）
3. **时间维度计算**：从timeslot提取年月日时分等信息
4. **外部数据关联**：
   - 查询UNSW校历表获取学期信息
   - 查询节假日表获取假期信息
   - 调用天气API获取室外天气数据（包括室外CO2浓度）
5. **衍生特征计算**：计算温差、湿度差、CO2浓度差、时段分类等

### 4.2 更新策略
- **增量更新**：只处理新增或修改的数据
- **批量处理**：每30分钟处理一批数据
- **幂等性**：使用UPSERT确保重复执行不会产生重复数据

### 4.3 SQL示例
```sql
INSERT INTO iaq_wide_v2 (
    timeslot, space_identifier, level, building_identifier,
    co2, humidity, temperature, occupancy,
    year, month, day, hour, minute, day_of_week, is_weekend,
    outdoor_co2, co2_indoor_outdoor_diff,
    -- 其他字段...
)
SELECT 
    f.timeslot,
    f.space_identifier,
    f.level,
    f.building_identifier,
    MAX(CASE WHEN f.metric = 'CO2' THEN f.value END) as co2,
    MAX(CASE WHEN f.metric = 'Humidity' THEN f.value END) as humidity,
    MAX(CASE WHEN f.metric = 'Temperature' THEN f.value END) as temperature,
    MAX(CASE WHEN f.metric = 'Occupancy' THEN f.value END) as occupancy,
    EXTRACT(YEAR FROM f.timeslot) as year,
    EXTRACT(MONTH FROM f.timeslot) as month,
    EXTRACT(DAY FROM f.timeslot) as day,
    EXTRACT(HOUR FROM f.timeslot) as hour,
    EXTRACT(MINUTE FROM f.timeslot) as minute,
    EXTRACT(DOW FROM f.timeslot) + 1 as day_of_week,
    EXTRACT(DOW FROM f.timeslot) IN (0, 6) as is_weekend,
    w.outdoor_co2,
    MAX(CASE WHEN f.metric = 'CO2' THEN f.value END) - w.outdoor_co2 as co2_indoor_outdoor_diff
FROM iaq_fact_v2 f
LEFT JOIN weather_data w ON DATE_TRUNC('hour', f.timeslot) = w.timestamp
WHERE f.timeslot >= :last_processed_time
GROUP BY f.timeslot, f.space_identifier, f.level, f.building_identifier, w.outdoor_co2
ON CONFLICT (timeslot, space_identifier) 
DO UPDATE SET
    co2 = EXCLUDED.co2,
    humidity = EXCLUDED.humidity,
    temperature = EXCLUDED.temperature,
    occupancy = EXCLUDED.occupancy,
    outdoor_co2 = EXCLUDED.outdoor_co2,
    co2_indoor_outdoor_diff = EXCLUDED.co2_indoor_outdoor_diff,
    updated_at = CURRENT_TIMESTAMP;
```

## 5. Airflow调度设计

### 5.1 DAG结构
```
iaq_etl_pipeline (每30分钟运行)
├── 1. check_new_data_task
├── 2. extract_from_kafka_task
├── 3. transform_to_wide_table_task
│   ├── 3.1 aggregate_metrics
│   ├── 3.2 fetch_weather_data (包括室外CO2)
│   ├── 3.3 fetch_academic_calendar
│   └── 3.4 fetch_public_holidays
├── 4. calculate_derived_features_task (包括CO2室内外差值)
├── 5. data_quality_check_task
└── 6. update_etl_job_log_task
```

### 5.2 调度频率
- **主ETL流程**：每30分钟（与数据采集频率一致）
- **校历更新**：每天凌晨1次
- **节假日更新**：每月1次
- **天气数据**：每30分钟（与主流程同步）

### 5.3 数据源集成
- **天气API**：使用OpenWeatherMap API或BOM(澳洲气象局)
- **室外CO2数据**：可从环境监测站API获取，或使用全球平均值（约420ppm）作为基准
- **UNSW校历**：定期从UNSW官网爬取或使用API
- **澳洲节假日**：使用政府开放数据API

## 6. 数据质量保证
1. **完整性检查**：确保所有必需字段都有值
2. **范围检查**：
   - 温度(-10到50°C)
   - 湿度(0-100%)
   - CO2(300-5000ppm)
3. **一致性检查**：
   - 室内CO2应该高于或接近室外CO2
   - CO2差值应在合理范围内
4. **时效性检查**：数据延迟不超过1小时