# Superset IAQ Dashboard Setup Guide

## Overview

This directory contains scripts to automatically set up IAQ monitoring dashboards in Apache Superset. The system includes pre-configured charts for historical data analysis and forecasting visualization.

## Quick Setup

### Prerequisites

1. Superset container must be running:
   ```bash
   docker-compose up -d superset
   ```

2. Wait for Superset to be fully initialized (about 2-3 minutes after container start)

### Method 1: Simple Setup (Recommended)

```bash
# Navigate to superset directory
cd superset/

# Run setup script
./setup_dashboards.sh
```

This will:
- Check if Superset is running
- Verify dashboard configuration
- Provide access information

### Method 2: Full Dashboard Creation

If you need to recreate dashboards from scratch:

```bash
# Run inside superset container
docker exec superset_app python /app/superset_home/create_dashboards.py
```

## Dashboard Components

### Main Dashboard: "UNSW IAQ Monitoring Dashboard"

**Historical Data Charts:**
- Daily IAQ Trend CO₂
- Daily IAQ Trend Temperature  
- Daily IAQ Trend Humidity
- Daily IAQ Trend Occupancy

**Forecasting Charts:**
- 7-Day Temperature Forecast
- 7-Day CO₂ Forecast
- 7-Day Humidity Forecast

### Data Sources

**Historical Data:** `iaq_wide_v2` table
- Contains actual sensor readings
- Supports filtering by room, date, metric type
- Data granularity: 30-minute intervals

**Prediction Data:** `iaq_predictions_v2` table
- Contains ML model forecasts
- 7-day prediction horizon
- Updated automatically by TFT system

## Access Information

**URL:** http://localhost:8088
**Username:** admin
**Password:** admin

## File Structure

```
superset/
├── setup_dashboards.sh      # Quick setup script
├── create_dashboards.py     # Full dashboard creation
├── init_superset.sh         # Superset initialization
├── superset_config.py       # Superset configuration
├── quick_setup.md           # Database connection guide
├── DEPLOYMENT_GUIDE.md      # Docker deployment guide
└── data/
    ├── dashboards.zip       # Dashboard export (backup)
    └── superset.log         # Runtime logs
```

## Troubleshooting

### Dashboard Not Appearing

1. **Check container status:**
   ```bash
   docker ps | grep superset
   ```

2. **Verify Superset logs:**
   ```bash
   docker logs superset_app
   ```

3. **Check database connection:**
   ```bash
   docker exec superset_app python -c "
   from sqlalchemy import create_engine
   engine = create_engine('postgresql://postgres:changethis@db:5432/app')
   print('Database connection:', 'OK' if engine.connect() else 'Failed')
   "
   ```

### Data Not Loading

1. **Verify data tables exist:**
   ```bash
   docker exec superset_app python -c "
   from sqlalchemy import create_engine, text
   engine = create_engine('postgresql://postgres:changethis@db:5432/app')
   conn = engine.connect()
   result = conn.execute(text('SELECT COUNT(*) FROM iaq_wide_v2'))
   print('Historical records:', result.fetchone()[0])
   "
   ```

2. **Check data freshness:**
   ```bash
   docker exec superset_app python -c "
   from sqlalchemy import create_engine, text
   engine = create_engine('postgresql://postgres:changethis@db:5432/app')
   conn = engine.connect()
   result = conn.execute(text('SELECT MAX(timeslot) FROM iaq_wide_v2'))
   print('Latest data:', result.fetchone()[0])
   "
   ```

### Permission Issues

1. **Reset admin password:**
   ```bash
   docker exec superset_app superset fab create-admin \
     --username admin \
     --firstname Admin \
     --lastname User \
     --email admin@example.com \
     --password admin
   ```

2. **Refresh permissions:**
   ```bash
   docker exec superset_app superset init
   ```

## Technical Details

### Database Schema

**Dashboards Table:**
- `dashboard_title`: Dashboard name
- `position_json`: Layout configuration
- `json_metadata`: Chart relationships and filters

**Slices Table:**
- `slice_name`: Chart name
- `viz_type`: Visualization type (echarts_timeseries_smooth, etc.)
- `params`: Chart configuration JSON

**Dashboard-Chart Relationships:**
- `dashboard_slices`: Links dashboards to their charts

### Chart Configuration

Each chart includes:
- **Data source**: Table and column mappings
- **Visualization**: Chart type and styling
- **Filters**: Metric-specific filtering (CO2, Temperature, etc.)
- **Time grouping**: Daily aggregation for trends
- **Cross-filtering**: Interactive dashboard filtering

## Maintenance

### Backup Current Configuration

```bash
# Export current dashboards
docker exec superset_app superset export-dashboards \
  -f /app/superset_home/dashboards_backup.zip
```

### Update Dashboard Configuration

1. Make changes in Superset UI
2. Export updated configuration
3. Update hardcoded data in `create_dashboards.py`
4. Test in clean environment

### Log Monitoring

```bash
# View recent logs
tail -f superset/data/superset.log

# Check error logs
docker logs superset_app --since 1h
```

## Security Notes

- Default credentials (admin/admin) are for development only
- Change passwords before production deployment
- Restrict network access to port 8088 in production
- Regular backup of dashboard configurations recommended

---

**Last Updated:** August 2025  
**Superset Version:** 3.1.0  
**Status:** Production Ready