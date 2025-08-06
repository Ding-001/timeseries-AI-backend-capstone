# backend/app/api/routes/data_upload.py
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

from model.chatbot_latest import get_answer

from app.api.deps import get_current_user, get_db
from app.models import User, IAQFact, IAQFactCreate, IAQFactV2, IAQFactV2Create
from app.crud import create_iaq_facts_batch, create_iaq_facts_v2_batch, get_uploaded_file_by_hash, create_uploaded_file, get_iaq_facts_v2_by_space, get_iaq_facts_v2_by_metric

router = APIRouter()


def extract_building_from_space_identifier(space_identifier: str) -> str:
    """
    从SpaceIdentifier中提取建筑信息
    规则：
    - K-C27-116 -> C27
    - K-C27-LG01 -> C27
    """
    if not space_identifier:
        return None
    
    try:
        # 以-分割，取第二部分
        parts = space_identifier.split('-')
        if len(parts) >= 2:
            return parts[1]  # 例如：K-C27-116 -> C27
        return None
    except Exception as e:
        print(f"提取建筑信息失败: {space_identifier}, 错误: {e}")
        return None


def extract_level_from_space_identifier(space_identifier: str) -> str:
    """
    从SpaceIdentifier中提取层级信息
    规则：
    - K-C27-116 -> 1 (第一层，对应L1)
    - K-C27-LG01 -> LG (地下层)
    - K-C27-G01 -> G (地面层)
    - K-C27-201 -> 2 (第二层，对应L2)
    - K-C27-301 -> 3 (第三层，对应L3)
    """
    if not space_identifier:
        return None
    
    try:
        # 以-分割，取最后一部分
        parts = space_identifier.split('-')
        if len(parts) < 3:
            return None
        
        room_code = parts[-1]  # 例如：116, LG01, G01, 201
        
        # 检查是否以LG开头
        if room_code.startswith('LG'):
            return 'LG'
        
        # 检查是否以G开头
        if room_code.startswith('G'):
            return 'G'
        
        # 提取数字部分的第一位作为层级
        # 例如：116 -> 1, 201 -> 2, 301 -> 3
        if room_code.isdigit() and len(room_code) >= 3:
            floor_digit = room_code[0]
            if floor_digit == '0':
                return 'G'  # 0开头通常是地面层
            else:
                return f'L{floor_digit}'  # 1->L1, 2->L2, 3->L3...
        
        return None
    except Exception as e:
        print(f"提取层级信息失败: {space_identifier}, 错误: {e}")
        return None


def convert_processed_data_to_iaq_facts_v2(df: pd.DataFrame) -> List[IAQFactV2Create]:
    """
    优化版本：将处理后的长表数据转换为IAQFactV2对象列表
    使用向量化操作替代iterrows()提升性能
    """
    import pytz
    from datetime import datetime
    
    if df.empty:
        return []
    
    print(f"🔄 开始转换 {len(df)} 条记录...")
    
    try:
        # 复制DataFrame避免修改原始数据
        df_work = df.copy()
        
        # 1. 向量化时间处理
        df_work['Timeslot'] = pd.to_datetime(df_work['Timeslot'])
        # 处理时区
        try:
            mask_no_tz = df_work['Timeslot'].dt.tz.isna()
            if isinstance(mask_no_tz, pd.Series) and mask_no_tz.any():
                df_work.loc[mask_no_tz, 'Timeslot'] = df_work.loc[mask_no_tz, 'Timeslot'].dt.tz_localize('Australia/Sydney')
            elif isinstance(mask_no_tz, bool) and mask_no_tz:
                df_work['Timeslot'] = df_work['Timeslot'].dt.tz_localize('Australia/Sydney')
        except Exception as e:
            print(f"⚠️ 时区处理跳过: {e}")
            # 如果时区处理失败，继续处理
            pass
        
        # 2. 向量化字段提取
        df_work['BuildingIdentifier'] = df_work['SpaceIdentifier'].apply(
            lambda x: extract_building_from_space_identifier(x) if pd.notna(x) else None
        )
        
        # 如果Level列不存在或有空值，从SpaceIdentifier提取
        if 'Level' not in df_work.columns:
            df_work['Level'] = None
        
        mask_no_level = df_work['Level'].isna()
        if mask_no_level.any():
            df_work.loc[mask_no_level, 'Level'] = df_work.loc[mask_no_level, 'SpaceIdentifier'].apply(
                lambda x: extract_level_from_space_identifier(x) if pd.notna(x) else None
            )
        
        # 3. 数据清洗 - 移除无效记录
        # 移除必要字段为空的记录
        essential_columns = ['Timeslot', 'SpaceIdentifier', 'Metric', 'Value']
        initial_count = len(df_work)
        df_work = df_work.dropna(subset=essential_columns)
        
        # 移除Value为NaN或无穷大的记录
        df_work = df_work[df_work['Value'].notna()]
        df_work = df_work[~df_work['Value'].isin([float('inf'), float('-inf')])]
        
        final_count = len(df_work)
        if final_count < initial_count:
            print(f"⚠️ 过滤掉 {initial_count - final_count} 条无效记录")
        
        if df_work.empty:
            print("❌ 过滤后没有有效数据")
            return []
        
        # 4. 批量创建IAQFactV2Create对象
        iaq_facts = []
        current_time = datetime.utcnow()
        
        # 使用to_dict('records')比iterrows()快得多
        records = df_work.to_dict('records')
        
        print(f"🔄 开始创建 {len(records)} 个IAQFactV2对象...")
        
        error_count = 0
        for i, record in enumerate(records):
            try:
                # 转换Value为Decimal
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
                
                # 进度提示
                if (i + 1) % 5000 == 0:
                    print(f"📊 已处理 {i + 1}/{len(records)} 条记录")
                    
            except Exception as e:
                error_count += 1
                if error_count <= 5:  # 只打印前5个错误
                    print(f"❌ 创建对象失败: {e}")
                continue
        
        if error_count > 0:
            print(f"⚠️ 跳过 {error_count} 条无效记录")
        
        print(f"✅ 转换完成: {len(iaq_facts)} 个有效对象")
        return iaq_facts
        
    except Exception as e:
        print(f"❌ 数据转换过程失败: {e}")
        import traceback
        print(f"错误详情: {traceback.format_exc()}")
        return []


def batch_insert_iaq_facts_v2_optimized(iaq_facts: List[IAQFactV2Create], batch_size: int = 5000) -> Dict[str, int]:
    """
    优化的批量插入IAQFactV2数据到数据库
    使用更小的批次和更好的事务管理
    """
    import time
    from sqlmodel import Session
    from app.core.db import engine
    
    if not iaq_facts:
        return {"inserted": 0, "errors": 0}
    
    start_time = time.time()
    total_inserted = 0
    total_errors = 0
    
    print(f"开始批量插入 {len(iaq_facts)} 条记录...")
    
    try:
        # 使用单一数据库会话处理所有数据
        with Session(engine) as session:
            # 分批处理以避免内存问题和长事务
            for i in range(0, len(iaq_facts), batch_size):
                batch = iaq_facts[i:i + batch_size]
                batch_start = time.time()
                
                try:
                    # 每个批次使用独立的事务
                    result = create_iaq_facts_v2_batch(session=session, iaq_facts=batch)
                    
                    # 手动提交当前批次
                    session.commit()
                    
                    total_inserted += result["inserted"]
                    total_errors += result["errors"]
                    
                    batch_time = time.time() - batch_start
                    records_per_sec = len(batch) / batch_time if batch_time > 0 else 0
                    print(f"✅ 批次 {i//batch_size + 1}: {result['inserted']} 条记录, "
                          f"用时 {batch_time:.2f}s, 速度 {records_per_sec:.0f} 记录/秒")
                    
                except Exception as e:
                    print(f"❌ 批次 {i//batch_size + 1} 插入失败: {e}")
                    total_errors += len(batch)
                    try:
                        session.rollback()  # 确保回滚失败的批次
                    except:
                        pass
                    continue
    
    except Exception as e:
        print(f"❌ 数据库连接或会话失败: {e}")
        return {"inserted": 0, "errors": len(iaq_facts)}
    
    total_time = time.time() - start_time
    overall_speed = len(iaq_facts) / total_time if total_time > 0 else 0
    
    success_rate = (total_inserted / len(iaq_facts) * 100) if len(iaq_facts) > 0 else 0
    print(f"🎉 批量插入完成: 成功 {total_inserted}, 失败 {total_errors}, "
          f"成功率 {success_rate:.1f}%, 总用时 {total_time:.2f}s, 平均速度 {overall_speed:.0f} 记录/秒")

    return {
        "inserted": total_inserted,
        "errors": total_errors,
        "processing_time": total_time,
        "records_per_second": overall_speed,
        "success_rate": success_rate
    }


# 移除复杂的并行处理函数，简化为单一高效的批量插入


@router.post("/upload/sensor-data")
async def upload_sensor_data(
        file: UploadFile = File(...),
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """上传建筑传感器数据（CO2、温度、湿度等）并存储到数据库"""

    # 验证文件类型
    if not file.filename.endswith((".csv", ".xlsx")):
        raise HTTPException(status_code=400, detail="Only CSV or Excel files are supported")

    # 检查文件大小
    file_size = 0
    contents = await file.read()
    file_size = len(contents)

    # 文件哈希查重逻辑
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

    # 文件大小限制 (50MB)
    MAX_FILE_SIZE = 50 * 1024 * 1024
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413, 
            detail=f"File too large: {file_size/1024/1024:.1f}MB. Maximum allowed: {MAX_FILE_SIZE/1024/1024}MB"
        )

    print(f"📁 开始处理文件: {file.filename} (大小: {file_size/1024/1024:.1f}MB)")

    # 根据文件类型选择处理方式
    is_csv = file.filename.endswith('.csv')
    
    if is_csv:
        # 处理CSV文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
            tmp.write(contents)
            tmp_path = tmp.name

        try:
            print("🔄 开始预处理CSV文件...")
            df_clean = preprocess_csv(tmp_path)
        finally:
            try:
                os.remove(tmp_path)
            except:
                pass
    else:
        # 处理Excel文件 - 保持原有逻辑不变
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
            tmp.write(contents)
            tmp_path = tmp.name

        try:
            print("🔄 开始预处理Excel文件...")
            df_clean = preprocess_excel(tmp_path)
        finally:
            try:
                os.remove(tmp_path)
            except:
                pass

    if df_clean is None or df_clean.empty:
        raise HTTPException(status_code=500, detail="Preprocessing failed, no valid data")

    # 检查数据量
    record_count = len(df_clean)
    print(f"📊 预处理完成，共 {record_count} 条记录")
    
    # 大文件处理限制
    MAX_RECORDS = 100000  # 10万条记录限制
    if record_count > MAX_RECORDS:
        raise HTTPException(
            status_code=413,
            detail=f"Too many records: {record_count}. Maximum allowed: {MAX_RECORDS}"
        )

    # 转换为IAQFactV2对象
    print("🔄 开始转换数据为IAQFactV2格式...")
    iaq_facts = convert_processed_data_to_iaq_facts_v2(df_clean)

    if not iaq_facts:
        raise HTTPException(status_code=400, detail="No valid data to store")

    print(f"✅ 转换完成，共 {len(iaq_facts)} 条记录")

    # 批量插入数据库
    print("💾 开始批量插入数据库...")
    insert_result = batch_insert_iaq_facts_v2_optimized(iaq_facts)

    # 新文件写入uploaded_file表
    uploaded_file = create_uploaded_file(db, file.filename, file_hash)
    file_id = str(uploaded_file.id)

    # 生成唯一 file_id 并保存数据摘要
    data_summary = df_clean.head(10).to_csv(index=False)
    os.makedirs("temp_data", exist_ok=True)
    with open(f"temp_data/{file_id}.txt", "w", encoding="utf-8") as f:
        f.write(data_summary)

    print(f"🎉 处理完成! 成功插入 {insert_result['inserted']} 条记录")

    # 自动触发ETL管道（长表→宽表）
    etl_result = {"status": "skipped", "message": "No ETL trigger"}
    if insert_result["inserted"] > 0 and len(df_clean) > 0:
        # 尝试不同的列名变体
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
    """查询传感器数据"""

    from app.crud import get_iaq_facts_by_space, get_iaq_facts_by_metric, get_iaq_facts_by_time_range
    from sqlmodel import select

    try:
        if space:
            data = get_iaq_facts_v2_by_space(session=db, space=space, limit=limit)
        elif metric:
            data = get_iaq_facts_v2_by_metric(
                session=db, metric=metric, limit=limit)
        elif start_time and end_time:
            # 使用V2表进行时间范围查询
            statement = select(IAQFactV2).where(
                IAQFactV2.timeslot >= start_time,
                IAQFactV2.timeslot <= end_time
            ).limit(limit)
            data = db.exec(statement).all()
        else:
            # 如果没有指定查询条件，返回最新的数据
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
    """获取传感器数据统计信息"""

    from sqlmodel import select, func

    try:
        # 总记录数 - 使用V2表
        total_count = len(db.exec(select(IAQFactV2)).all())

        # 按指标统计 - 使用V2表
        metric_stats = db.exec(
            select(IAQFactV2.metric, func.count(IAQFactV2.timeslot))
            .group_by(IAQFactV2.metric)
        ).all()

        # 按空间统计 - 使用V2表
        space_stats = db.exec(
            select(IAQFactV2.space_identifier, func.count(IAQFactV2.timeslot))
            .group_by(IAQFactV2.space_identifier)
            .order_by(func.count(IAQFactV2.timeslot).desc())
            .limit(10)
        ).all()

        # 时间范围 - 使用V2表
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
        raise HTTPException(status_code=500, detail=f"Failed to retrieve statistics: {str(e)}")


def trigger_etl_pipeline(min_timeslot: datetime, max_timeslot: datetime) -> Dict[str, Any]:
    """触发ETL管道：长表→宽表转换"""
    try:
        import requests
        
        # 调用ETL转换脚本，使用数据的时间范围
        start_time = min_timeslot.strftime('%Y-%m-%d %H:%M:%S')
        end_time = max_timeslot.strftime('%Y-%m-%d %H:%M:%S')
        
        print(f"🔄 触发ETL管道: {start_time} 到 {end_time}")
        
        # 尝试通过HTTP请求触发ETL容器内的脚本
        # 由于容器间网络通信限制，使用消息队列或其他方式
        try:
            # 发送HTTP请求到ETL服务（如果ETL提供HTTP API）
            etl_url = "http://9900-iaq-etl-1:8000/transform"  # 假设ETL有HTTP API
            response = requests.post(etl_url, json={
                "start_time": start_time,
                "end_time": end_time
            }, timeout=30)
            
            if response.status_code == 200:
                print("✅ ETL管道通过HTTP触发成功")
                etl_success = True
            else:
                print(f"⚠️ ETL HTTP调用失败: {response.status_code}")
                etl_success = False
        except Exception as e:
            print(f"⚠️ ETL HTTP调用异常: {e}")
            etl_success = False
        
        # 无论ETL是否成功，都尝试触发TFT预测
        tft_result = trigger_tft_prediction()
        
        return {
            "status": "success" if etl_success else "partial", 
            "message": "ETL pipeline triggered" if etl_success else "ETL skipped, proceeding with prediction",
            "tft_trigger": tft_result
        }
            
    except Exception as e:
        print(f"❌ ETL管道触发异常: {str(e)}")
        return {"status": "error", "message": f"ETL pipeline trigger failed: {str(e)}"}


def trigger_tft_prediction() -> Dict[str, Any]:
    """触发TFT预测任务"""
    try:
        print("🔄 触发TFT预测任务...")
        
        # 尝试通过Kafka消息队列触发TFT预测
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
            
            # 发送到TFT预测topic
            future = producer.send('tft_prediction_requests', prediction_request)
            producer.flush(timeout=10)
            
            print("✅ TFT预测请求已发送到Kafka")
            return {
                "status": "queued",
                "message": "TFT prediction request sent to Kafka queue",
                "topic": "tft_prediction_requests"
            }
            
        except Exception as kafka_error:
            print(f"❌ Kafka消息发送失败: {str(kafka_error)}")
            # 记录详细错误日志
            import traceback
            print(f"Kafka错误详情: {traceback.format_exc()}")
            
            return {
                "status": "error",
                "message": f"Failed to send TFT prediction request to Kafka: {str(kafka_error)}",
                "error_type": "kafka_connection_failed"
            }
            
    except Exception as e:
        print(f"❌ TFT预测触发异常: {str(e)}")
        import traceback
        print(f"TFT触发错误详情: {traceback.format_exc()}")
        return {"status": "error", "message": f"TFT prediction trigger failed: {str(e)}"}
