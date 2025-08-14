# backend/app/api/routes/data_upload.py
from app.crud import create_iaq_facts_batch, create_iaq_facts_v2_batch, get_uploaded_file_by_hash, create_uploaded_file, get_iaq_facts_v2_by_space, get_iaq_facts_v2_by_metric
from app.models import User, IAQFact, IAQFactCreate, IAQFactV2, IAQFactV2Create
from app.api.deps import get_current_user, get_db
from model.chatbot_latest import get_answer
import logging
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from fastapi.encoders import jsonable_encoder
import pandas as pd
import io
import tempfile
import os
import uuid
import numpy as np
from datetime import datetime, timedelta
from decimal import Decimal
import decimal
import requests
import asyncio
import subprocess
from typing import List, Dict, Any
from preprocess.main_optimized import preprocess_excel, preprocess_csv
from sqlalchemy import func
import pytz
import hashlib

# Configure logger
logger = logging.getLogger(__name__)


router = APIRouter()


def extract_building_from_space_identifier(space_identifier: str) -> str:
    """
    Extract building information from SpaceIdentifier
    Rules:
    - K-C27-116 -> C27
    - K-C27-LG01 -> C27
    """
    if not space_identifier:
        return None

    try:
        # split by dash and take the second part
        parts = space_identifier.split('-')
        if len(parts) >= 2:
            return parts[1]  # example: K-C27-116 -> C27
        return None
    except Exception as e:
        logger.error(
            f"Failed to extract building info: {space_identifier}, error: {e}")
        return None


def extract_level_from_space_identifier(space_identifier: str) -> str:
    """
    Extract level information from SpaceIdentifier
    Rules:
    - K-C27-116 -> 1 (first floor, corresponds to L1)
    - K-C27-LG01 -> LG (basement level)
    - K-C27-G01 -> G (ground level)
    - K-C27-201 -> 2 (second floor, corresponds to L2)
    - K-C27-301 -> 3 (third floor, corresponds to L3)
    """
    if not space_identifier:
        return None

    try:
        # split by dash and take the last part
        parts = space_identifier.split('-')
        if len(parts) < 3:
            return None

        room_code = parts[-1]  # example: 116, LG01, G01, 201

        # check if starts with LG
        if room_code.startswith('LG'):
            return 'LG'

        # check if starts with G
        if room_code.startswith('G'):
            return 'G'

        # extract first digit as floor level
        # example: 116 -> 1, 201 -> 2, 301 -> 3
        if room_code.isdigit() and len(room_code) >= 3:
            floor_digit = room_code[0]
            if floor_digit == '0':
                return 'G'  # 0 prefix usually means ground floor
            else:
                return f'L{floor_digit}'  # 1->L1, 2->L2, 3->L3

        return None
    except Exception as e:
        logger.error(
            f"Failed to extract level info: {space_identifier}, error: {e}")
        return None


def convert_processed_data_to_iaq_facts_v2(df: pd.DataFrame) -> List[IAQFactV2Create]:
    """
    Optimized version: Convert processed long table data to IAQFactV2 object list
    Use vectorized operations instead of iterrows() to improve performance
    """
    import pytz
    from datetime import datetime

    if df.empty:
        return []

    logger.info(f"Starting to convert {len(df)} records...")

    try:
        # copy DataFrame to avoid modifying original data
        df_work = df.copy()

        # 1. vectorized time processing
        df_work['Timeslot'] = pd.to_datetime(df_work['Timeslot'])
        # handle timezone
        try:
            mask_no_tz = df_work['Timeslot'].dt.tz.isna()
            if isinstance(mask_no_tz, pd.Series) and mask_no_tz.any():
                df_work.loc[mask_no_tz, 'Timeslot'] = df_work.loc[mask_no_tz,
                                                                  'Timeslot'].dt.tz_localize('Australia/Sydney')
            elif isinstance(mask_no_tz, bool) and mask_no_tz:
                df_work['Timeslot'] = df_work['Timeslot'].dt.tz_localize(
                    'Australia/Sydney')
        except Exception as e:
            logger.warning(f"Timezone processing skipped: {e}")
            # if timezone processing fails, continue processing
            pass

        # 2. vectorized field extraction
        df_work['BuildingIdentifier'] = df_work['SpaceIdentifier'].apply(
            lambda x: extract_building_from_space_identifier(
                x) if pd.notna(x) else None
        )

        # if Level column doesn't exist or has null values, extract from SpaceIdentifier
        if 'Level' not in df_work.columns:
            df_work['Level'] = None

        mask_no_level = df_work['Level'].isna()
        if mask_no_level.any():
            df_work.loc[mask_no_level, 'Level'] = df_work.loc[mask_no_level, 'SpaceIdentifier'].apply(
                lambda x: extract_level_from_space_identifier(
                    x) if pd.notna(x) else None
            )

        # 3. data cleaning - remove invalid records
        # remove records with empty essential fields
        essential_columns = ['Timeslot', 'SpaceIdentifier', 'Metric', 'Value']
        initial_count = len(df_work)
        df_work = df_work.dropna(subset=essential_columns)

        # remove records with NaN or infinite Value
        df_work = df_work[df_work['Value'].notna()]
        df_work = df_work[~df_work['Value'].isin(
            [float('inf'), float('-inf')])]

        final_count = len(df_work)
        if final_count < initial_count:
            logger.warning(
                f"Filtered out {initial_count - final_count} invalid records")

        if df_work.empty:
            logger.warning("No valid data after filtering")
            return []

        # 4. batch create IAQFactV2Create objects
        iaq_facts = []
        current_time = datetime.utcnow()

        # using to_dict('records') is much faster than iterrows()
        records = df_work.to_dict('records')

        logger.info(f"Starting to create {len(records)} IAQFactV2 objects...")

        error_count = 0
        for i, record in enumerate(records):
            try:
                # convert Value to Decimal
                try:
                    value_decimal = Decimal(str(record['Value']))
                    if not value_decimal.is_finite():
                        error_count += 1
                        continue
                except (ValueError, TypeError, decimal.InvalidOperation):
                    error_count += 1
                    continue

                iaq_fact = IAQFactV2Create(
                    timeslot=record['Timeslot'],
                    space_identifier=record.get('SpaceIdentifier', ''),
                    level=record.get('Level'),
                    building_identifier=record.get('BuildingIdentifier'),
                    metric=record.get('Metric', ''),
                    value=value_decimal,
                    source="api_upload"
                )
                iaq_facts.append(iaq_fact)

                # progress indicator
                if (i + 1) % 5000 == 0:
                    logger.info(f"Processed {i + 1}/{len(records)} records")

            except Exception as e:
                error_count += 1
                if error_count <= 5:  # only log first 5 errors
                    logger.error(f"Failed to create object: {e}")
                continue

        if error_count > 0:
            logger.warning(f"Skipped {error_count} invalid records")

        logger.info(f"Conversion completed: {len(iaq_facts)} valid objects")
        return iaq_facts

    except Exception as e:
        logger.error(f"Data conversion process failed: {e}")
        import traceback
        logger.error(f"Error details: {traceback.format_exc()}")
        return []


def batch_insert_iaq_facts_v2_optimized(iaq_facts: List[IAQFactV2Create], batch_size: int = 5000) -> Dict[str, int]:
    """
    Optimized batch insertion of IAQFactV2 data to database
    Use smaller batches and better transaction management
    """
    import time
    from sqlmodel import Session
    from app.core.db import engine

    if not iaq_facts:
        return {"inserted": 0, "errors": 0}

    start_time = time.time()
    total_inserted = 0
    total_errors = 0

    logger.info(f"Starting batch insertion of {len(iaq_facts)} records...")

    try:
        # use single database session to handle all data
        with Session(engine) as session:
            # process in batches to avoid memory issues and long transactions
            for i in range(0, len(iaq_facts), batch_size):
                batch = iaq_facts[i:i + batch_size]
                batch_start = time.time()

                try:
                    # use independent transaction for each batch
                    result = create_iaq_facts_v2_batch(
                        session=session, iaq_facts=batch)

                    # manually commit current batch
                    session.commit()

                    total_inserted += result["inserted"]
                    total_errors += result["errors"]

                    batch_time = time.time() - batch_start
                    records_per_sec = len(
                        batch) / batch_time if batch_time > 0 else 0
                    logger.info(f"Batch {i//batch_size + 1}: {result['inserted']} records, "
                                f"time {batch_time:.2f}s, speed {records_per_sec:.0f} records/sec")

                except Exception as e:
                    logger.error(
                        f"Batch {i//batch_size + 1} insertion failed: {e}")
                    total_errors += len(batch)
                    try:
                        session.rollback()  # ensure rollback of failed batch
                    except:
                        pass
                    continue

    except Exception as e:
        logger.error(f"Database connection or session failed: {e}")
        return {"inserted": 0, "errors": len(iaq_facts)}

    total_time = time.time() - start_time
    overall_speed = len(iaq_facts) / total_time if total_time > 0 else 0

    success_rate = (total_inserted / len(iaq_facts) *
                    100) if len(iaq_facts) > 0 else 0
    logger.info(f"Batch insertion completed: success {total_inserted}, failed {total_errors}, "
                f"success rate {success_rate:.1f}%, total time {total_time:.2f}s, average speed {overall_speed:.0f} records/sec")

    return {
        "inserted": total_inserted,
        "errors": total_errors,
        "processing_time": total_time,
        "records_per_second": overall_speed,
        "success_rate": success_rate
    }


@router.post("/upload/sensor-data")
async def upload_sensor_data(
        file: UploadFile = File(...),
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """Upload building sensor data (CO2, temperature, humidity, etc.) and store to database"""

    # validate file type
    if not file.filename.endswith((".csv", ".xlsx")):
        raise HTTPException(
            status_code=400, detail="Only CSV or Excel files are supported")

    # check file size
    file_size = 0
    contents = await file.read()
    file_size = len(contents)

    # file hash deduplication logic
    def compute_file_hash(file_content: bytes) -> str:
        return hashlib.md5(file_content).hexdigest()
    file_hash = compute_file_hash(contents)
    existing_file = get_uploaded_file_by_hash(db, file_hash)
    if existing_file:
        return {
            "message": "File already uploaded (cached)",
            "filename": file.filename,
            "file_size_mb": f"{file_size/1024/1024:.1f}",
            "file_id": existing_file.id,
            "is_new_upload": False
        }

    # file size limit (100MB)
    MAX_FILE_SIZE = 100 * 1024 * 1024
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large: {file_size/1024/1024:.1f}MB. Maximum allowed: {MAX_FILE_SIZE/1024/1024}MB"
        )

    logger.info(
        f"Starting to process file: {file.filename} (size: {file_size/1024/1024:.1f}MB)")

    # choose processing method based on file type
    is_csv = file.filename.endswith('.csv')

    if is_csv:
        # process CSV file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
            tmp.write(contents)
            tmp_path = tmp.name

        try:
            logger.info("Starting CSV file preprocessing...")
            df_clean = preprocess_csv(tmp_path)
        finally:
            try:
                os.remove(tmp_path)
            except:
                pass
    else:
        # process Excel file - keep original logic unchanged
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
            tmp.write(contents)
            tmp_path = tmp.name

        try:
            logger.info("Starting Excel file preprocessing...")
            df_clean = preprocess_excel(tmp_path)
        finally:
            try:
                os.remove(tmp_path)
            except:
                pass

    if df_clean is None or df_clean.empty:
        raise HTTPException(
            status_code=500, detail="Preprocessing failed, no valid data")

    # check data volume
    record_count = len(df_clean)
    logger.info(f"Preprocessing completed, total {record_count} records")

    # large file processing limit
    MAX_RECORDS = 200000  # 200,000 records limit
    if record_count > MAX_RECORDS:
        raise HTTPException(
            status_code=413,
            detail=f"Too many records: {record_count}. Maximum allowed: {MAX_RECORDS}"
        )

    # convert to IAQFactV2 objects
    logger.info("Starting to convert data to IAQFactV2 format...")
    iaq_facts = convert_processed_data_to_iaq_facts_v2(df_clean)

    if not iaq_facts:
        raise HTTPException(status_code=400, detail="No valid data to store")

    logger.info(f"Conversion completed, total {len(iaq_facts)} records")

    # batch insert to database
    logger.info("Starting batch insertion to database...")
    insert_result = batch_insert_iaq_facts_v2_optimized(iaq_facts)

    # write new file to uploaded_file table
    uploaded_file = create_uploaded_file(db, file.filename, file_hash)
    file_id = str(uploaded_file.id)

    # generate unique file_id and save data summary
    data_summary = df_clean.head(10).to_csv(index=False)
    os.makedirs("temp_data", exist_ok=True)
    with open(f"temp_data/{file_id}.txt", "w", encoding="utf-8") as f:
        f.write(data_summary)

    logger.info(
        f"Processing completed! Successfully inserted {insert_result['inserted']} records")

    # automatically trigger ETL pipeline (long table -> wide table)
    etl_result = {"status": "skipped", "message": "No ETL trigger"}
    if insert_result["inserted"] > 0 and len(df_clean) > 0:
        # try different column name variants
        timeslot_col = None
        for col in ['timeslot', 'Timeslot', 'timestamp', 'Timestamp']:
            if col in df_clean.columns:
                timeslot_col = col
                break

        if timeslot_col:
            min_timeslot = df_clean[timeslot_col].min()
            max_timeslot = df_clean[timeslot_col].max()
            etl_result = trigger_etl_pipeline(min_timeslot, max_timeslot)

    return {
        "message": "File uploaded and stored successfully",
        "filename": file.filename,
        "file_size_mb": f"{file_size/1024/1024:.1f}",
        "rows": len(df_clean),
        "columns": list(df_clean.columns),
        "preview": df_clean.head(5).to_dict(),
        "file_id": file_id,
        "is_new_upload": True,
        "database_insertion": {
            "total_records": len(iaq_facts),
            "inserted": insert_result["inserted"],
            "errors": insert_result["errors"],
            "success_rate": f"{(insert_result['inserted'] / len(iaq_facts) * 100):.1f}%" if len(iaq_facts) > 0 else "0%",
            "processing_time": f"{insert_result.get('processing_time', 0):.2f}s"
        },
        "etl_pipeline": etl_result
    }


@router.get("/sensor-data")
async def get_sensor_data(
        space: str | None = None,
        metric: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        limit: int = 100,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """Query sensor data"""

    from app.crud import get_iaq_facts_by_space, get_iaq_facts_by_metric, get_iaq_facts_by_time_range
    from sqlmodel import select

    try:
        if space:
            data = get_iaq_facts_v2_by_space(
                session=db, space=space, limit=limit)
        elif metric:
            data = get_iaq_facts_v2_by_metric(
                session=db, metric=metric, limit=limit)
        elif start_time and end_time:
            # use V2 table for time range query
            statement = select(IAQFactV2).where(
                IAQFactV2.timeslot >= start_time,
                IAQFactV2.timeslot <= end_time
            ).limit(limit)
            data = db.exec(statement).all()
        else:
            # if no query conditions specified, return latest data
            statement = select(IAQFactV2).order_by(
                IAQFactV2.timeslot.desc()).limit(limit)
            data = db.exec(statement).all()

        return {
            "message": "Query successful",
            "count": len(data),
            "data": [
                {
                    "id": item.id,
                    "ts": item.timeslot.isoformat() if item.timeslot else None,
                    "building": item.building_identifier,
                    "space": item.space_identifier,
                    "level": item.level,
                    "metric": item.metric,
                    "value": float(item.value) if item.value else None,
                    "kafka_offset": item.kafka_offset,
                    # "kafka_offset": None,
                    "created_at": item.created_at.isoformat() if item.created_at else None
                }
                for item in data
            ]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


@router.get("/sensor-data/stats")
async def get_sensor_data_stats(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """Get sensor data statistics"""

    from sqlmodel import select, func

    try:
        # total record count - using V2 table
        total_count = len(db.exec(select(IAQFactV2)).all())

        # statistics by metric - using V2 table
        metric_stats = db.exec(
            select(IAQFactV2.metric, func.count(IAQFactV2.timeslot))
            .group_by(IAQFactV2.metric)
        ).all()

        # statistics by space - using V2 table
        space_stats = db.exec(
            select(IAQFactV2.space_identifier, func.count(IAQFactV2.timeslot))
            .group_by(IAQFactV2.space_identifier)
            .order_by(func.count(IAQFactV2.timeslot).desc())
            .limit(10)
        ).all()

        # time range - using V2 table
        time_range = db.exec(
            select(func.min(IAQFactV2.timeslot), func.max(IAQFactV2.timeslot))
        ).first()

        return {
            "message": "Statistics retrieved successfully",
            "total_records": total_count,
            "metric_distribution": {metric: count for metric, count in metric_stats},
            "top_spaces": {space: count for space, count in space_stats},
            "time_range": {
                "start": time_range[0].isoformat() if time_range and time_range[0] else None,
                "end": time_range[1].isoformat() if time_range and time_range[1] else None
            }
        }

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve statistics: {str(e)}")


def trigger_etl_pipeline(min_timeslot: datetime, max_timeslot: datetime) -> Dict[str, Any]:
    """Trigger ETL pipeline: long table -> wide table conversion"""
    try:
        import requests

        # call ETL conversion script, using data time range
        start_time = min_timeslot.strftime('%Y-%m-%d %H:%M:%S')
        end_time = max_timeslot.strftime('%Y-%m-%d %H:%M:%S')

        logger.info(f"Triggering ETL pipeline: {start_time} to {end_time}")

        # trigger ETL via Kafka message
        try:
            from kafka import KafkaProducer
            import json
            
            # Create Kafka producer
            producer = KafkaProducer(
                bootstrap_servers=['kafka:29092'],
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                request_timeout_ms=5000
            )
            
            # Create ETL trigger message
            etl_message = {
                "task": "transform_fact_to_wide",
                "start_time": start_time,
                "end_time": end_time,
                "triggered_at": datetime.now().isoformat(),
                "trigger_source": "data_upload"
            }
            
            # Send message to ETL topic
            future = producer.send('etl_triggers', etl_message)
            
            # Wait for message to be sent
            record_metadata = future.get(timeout=10)
            
            logger.info(f"ETL trigger sent to Kafka topic 'etl_triggers': {etl_message}")
            logger.info(f"Message sent to partition {record_metadata.partition} at offset {record_metadata.offset}")
            
            producer.close()
            etl_success = True
            
            # Trigger TFT prediction after successful ETL
            try:
                logger.info("ETL successful, triggering TFT prediction...")
                prediction_message = {
                    "trigger_type": "wide_table_updated",
                    "timestamp": datetime.now().isoformat(),
                    "etl_time_range": {
                        "start_time": start_time,
                        "end_time": end_time
                    },
                    "trigger_source": "data_upload_etl"
                }
                
                # Send prediction trigger message
                producer = KafkaProducer(
                    bootstrap_servers=['kafka:29092'],
                    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                    request_timeout_ms=5000
                )
                
                prediction_future = producer.send('tft_prediction_requests', prediction_message)
                prediction_metadata = prediction_future.get(timeout=10)
                
                logger.info(f"TFT prediction trigger sent to Kafka topic 'tft_prediction_requests': {prediction_message}")
                logger.info(f"Prediction message sent to partition {prediction_metadata.partition} at offset {prediction_metadata.offset}")
                
                producer.close()
                
            except Exception as pred_error:
                logger.error(f"Failed to trigger TFT prediction: {pred_error}")
                # Don't fail the whole process if prediction trigger fails
            
        except Exception as e:
            logger.error(f"Failed to send ETL trigger to Kafka: {e}")
            # Fallback to trigger file
            import json
            etl_trigger_data = {
                "start_time": start_time,
                "end_time": end_time,
                "triggered_at": datetime.now().isoformat(),
                "trigger_source": "data_upload"
            }
            
            trigger_file_path = "/app/data/etl_trigger.json"
            with open(trigger_file_path, "w") as f:
                json.dump(etl_trigger_data, f, indent=2)
            
            logger.info(f"ETL trigger file created as fallback: {trigger_file_path}")
            etl_success = False

        # try to trigger TFT prediction regardless of ETL success
        # tft_result = trigger_tft_prediction()  # Commented out for debugging

        return {
            "status": "success" if etl_success else "partial",
            "message": "ETL pipeline triggered" if etl_success else "ETL skipped, TFT trigger disabled",
            # "tft_trigger": tft_result  # Commented out for debugging
        }

    except Exception as e:
        logger.error(f"ETL pipeline trigger exception: {str(e)}")
        return {"status": "error", "message": f"ETL pipeline trigger failed: {str(e)}"}


def trigger_tft_prediction() -> Dict[str, Any]:
    """Trigger TFT prediction task"""
    try:
        logger.info("Triggering TFT prediction task...")

        # try to trigger TFT prediction via Kafka message queue
        try:
            from kafka import KafkaProducer
            import json

            producer = KafkaProducer(
                bootstrap_servers=['kafka:29092'],
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                request_timeout_ms=5000
            )

            prediction_request = {
                "timestamp": datetime.now().isoformat(),
                "request_type": "tft_prediction",
                "trigger_source": "data_upload",
                "data_range": {
                    "start": datetime.now().isoformat(),
                    "end": (datetime.now() + timedelta(days=30)).isoformat()
                }
            }

            # send to TFT prediction topic
            future = producer.send(
                'tft_prediction_requests', prediction_request)
            producer.flush(timeout=10)

            logger.info("TFT prediction request sent to Kafka")
            return {
                "status": "queued",
                "message": "TFT prediction request sent to Kafka queue",
                "topic": "tft_prediction_requests"
            }

        except Exception as kafka_error:
            logger.error(f"Kafka message sending failed: {str(kafka_error)}")
            # log detailed error information
            import traceback
            logger.error(f"Kafka error details: {traceback.format_exc()}")

            return {
                "status": "error",
                "message": f"Failed to send TFT prediction request to Kafka: {str(kafka_error)}",
                "error_type": "kafka_connection_failed"
            }

    except Exception as e:
        logger.error(f"TFT prediction trigger exception: {str(e)}")
        import traceback
        logger.error(f"TFT trigger error details: {traceback.format_exc()}")
        return {"status": "error", "message": f"TFT prediction trigger failed: {str(e)}"}
