# TFT prediction system

## overview

TFT prediction system for indoor air quality (IAQ) data. supports reading historical data, AI prediction, and writing results to database.

## quick start

```bash
# start system
docker-compose up -d

# run prediction
docker-compose exec tft-prediction python3 main.py
```

results are saved to `iaq_predictions_v2` table.

## configuration

configure via `prediction_config.yml`:

```yaml
prediction:
  time_mode: "manual" # "current" or "manual"
  manual_start_time: "2025-04-10 00:00:00"
  time_interval_minutes: 30
  
  batch_prediction:
    enabled: true
    target_hours: 168
  
  data:
    history_days: 14
    history_end_time: "2025-04-10 00:00:00"
```

**time modes:**
- **current**: real-time prediction from now
- **manual**: prediction from specified time

## architecture

```
prediction_dev/
├── main.py              # entry point
├── predictor.py         # core predictor
├── data/                # data processing
├── config/              # configurations
├── db_writer.py         # database writer
└── checkpoints/         # model files
```

**flow:** database → load → preprocess → predict → save

## features

- **smart data selection**: auto-select optimal 14-day window
- **batch prediction**: support long-term predictions beyond 84 hours
- **flexible timing**: real-time or manual time specification
- **data processing**: outlier handling, missing values, feature engineering

## output

**targets:** CO2, temperature, humidity, occupancy

**table:** `iaq_predictions_v2` with columns: timeslot, space_identifier, co2, temperature, humidity, occupancy, prediction_date, source

## operations

**change prediction duration:**
```yaml
batch_prediction:
  target_hours: 168  # 7 days
```

**switch to real-time:**
```yaml
prediction:
  time_mode: "current"
```

**set custom time:**
```yaml
prediction:
  manual_start_time: "2025-05-01 00:00:00"
```

## troubleshooting

**package install fails:**
```bash
docker-compose down
docker-compose up --build -d
```

**database connection fails:** check POSTGRES_PORT=5433 (ETL database)

**missing model files:** ensure `checkpoints/best_model.ckpt` exists

**time range error:** ensure `history_end_time >= manual_start_time`

## performance

**recommended settings:**
- `target_hours: 168` (max 336)
- `history_days: 14`
- `time_interval_minutes: 30`

## integration

**API call:**
```python
import subprocess
result = subprocess.run(['docker-compose', 'exec', '-T', 'tft-prediction', 'python3', 'main.py'])
```

**query results:**
```sql
SELECT * FROM iaq_predictions_v2 
WHERE prediction_date = (SELECT MAX(prediction_date) FROM iaq_predictions_v2)
```

## support

**check status:**
```bash
docker-compose ps
docker-compose logs tft-prediction
```

**logs include:** data loading, preprocessing, inference, database writes

---

## version

**v1.0.0:** complete workflow, batch prediction, flexible timing, docker deployment

---

**note:** designed for IAQ prediction. test thoroughly before production use.
