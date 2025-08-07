# 🚀 Superset IAQ Dashboard 快速设置

## 当前数据分析结果

我已经分析了ETL数据库，发现了丰富的IAQ(室内空气质量)数据：

### 📊 数据概览
- **IAQ宽表**: 43,191条记录 (2025年1月-7月)
- **IAQ窄表**: 172,900条记录
- **监控房间**: 9个房间 (K-C27系列)
- **监控指标**: CO2, 温度, 湿度, 占用率
- **时间维度**: 包含学术日历、节假日、天气等

## ⚡ 快速设置步骤

### 🚀 现在你可以在 Superset Web 界面中：

1. **访问 Superset**: http://localhost:8088 (admin/admin)
2. **添加数据库连接时使用**：
   ```
   HOST: 172.18.0.1
   PORT: 5433
   DATABASE: app
   USERNAME: postgres
   PASSWORD: changethis
   ```
3. **或直接复制粘贴完整 URI**：
   ```
   postgresql://postgres:changethis@172.18.0.1:5433/app
   ```

### 1. 访问Superset
```
URL: http://localhost:8088
用户名: admin
密码: admin
```

### 2. 添加数据库连接

✅ **已测试连接配置** - 使用主机网关连接ETL数据库：

```
数据库类型: PostgreSQL
主机: 172.18.0.1 (Docker网关)
端口: 5433
数据库名: app
用户名: postgres
密码: changethis
```

**完整SQLAlchemy URI:**
```
postgresql://postgres:changethis@172.18.0.1:5433/app
```

💡 **说明**: 此连接已验证可用，可直接复制粘贴使用

### 3. 创建第一个图表 - 实时环境监控

选择 **Time-series Chart**，粘贴以下SQL：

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

### 4. 创建房间对比图表

选择 **Bar Chart**，使用以下SQL：

```sql
SELECT 
    space_identifier as "房间",
    ROUND(AVG(co2), 1) as "平均CO2",
    ROUND(AVG(temperature), 1) as "平均温度",
    ROUND(AVG(humidity), 1) as "平均湿度"
FROM iaq_wide_v2
WHERE timeslot >= CURRENT_DATE
  AND co2 IS NOT NULL
GROUP BY space_identifier
ORDER BY AVG(co2) DESC
```

### 5. 创建热力图 - 每日模式

选择 **Heatmap**：

```sql
SELECT 
    EXTRACT(hour FROM timeslot) as "小时",
    space_identifier as "房间",
    AVG(co2) as "CO2浓度"
FROM iaq_wide_v2
WHERE timeslot >= CURRENT_DATE - INTERVAL '7 days'
  AND co2 IS NOT NULL
GROUP BY EXTRACT(hour FROM timeslot), space_identifier
```

## 📈 推荐的Dashboard布局

创建名为 "UNSW C27 IAQ Monitor" 的仪表板：

```
┌─────────────────────────────────────────────────────────────┐
│                    24小时环境趋势                            │
│                  (时间序列图)                               │
├─────────────────────────┬───────────────────────────────────┤
│      房间环境对比         │        每日使用模式              │
│      (柱状图)           │        (热力图)                  │
├─────────────────────────┼───────────────────────────────────┤
│           当前环境状态                                      │
│           (数据表格)                                       │
└─────────────────────────────────────────────────────────────┘
```

## 🎯 关键监控指标

### CO2监控阈值
- **良好**: < 800 ppm (绿色)
- **一般**: 800-1000 ppm (黄色) 
- **警告**: > 1000 ppm (红色)

### 温度监控范围
- **舒适**: 20-24°C
- **可接受**: 18-26°C

### 湿度监控范围
- **舒适**: 40-60%
- **可接受**: 30-70%

## 🔧 故障排除

### 如果连接失败
1. 检查ETL数据库是否运行：
   ```bash
   docker ps | grep etl_db
   ```

2. 测试端口连接：
   ```bash
   telnet localhost 5433
   ```

3. 使用Docker内部网络（如果上述方法失败）：
   ```
   postgresql://postgres:postgres@etl_db_1:5432/app
   ```

### 网络连接问题解决方案

如果遇到网络问题，可以将Superset加入ETL网络：

```bash
docker network connect etl_default superset_app
```

## 💡 高级功能建议

### 1. 告警设置
为CO2超标设置告警：
```sql
SELECT 
    space_identifier,
    co2,
    timeslot
FROM iaq_wide_v2
WHERE co2 > 1000
  AND timeslot >= NOW() - INTERVAL '1 hour'
```

### 2. 学术日历关联分析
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

### 3. 节假日影响分析
```sql
SELECT 
    CASE 
        WHEN is_public_holiday THEN '公共节假日'
        WHEN is_weekend THEN '周末'
        ELSE '工作日'
    END as day_type,
    AVG(occupancy) as avg_occupancy,
    COUNT(*) as hours_count
FROM iaq_wide_v2
GROUP BY 
    CASE 
        WHEN is_public_holiday THEN '公共节假日'
        WHEN is_weekend THEN '周末'
        ELSE '工作日'
    END
```

## 🎨 美化建议

1. **使用颜色编码**：
   - CO2: 绿色(良好) → 黄色(一般) → 红色(警告)
   - 温度: 蓝色(冷) → 绿色(适宜) → 红色(热)

2. **添加标注**：
   - 在图表上标注健康阈值线
   - 添加房间功能说明

3. **交互过滤器**：
   - 时间范围选择器
   - 房间多选过滤器
   - 指标类型选择器

现在你可以按照这个指南在Superset中创建你的IAQ监控仪表板了！