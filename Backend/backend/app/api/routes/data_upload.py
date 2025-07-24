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
from datetime import datetime
from decimal import Decimal
import decimal
from typing import List, Dict, Any
from preprocess.main import preprocess_excel
from sqlalchemy import func
import pytz

from model.chatbot_latest import get_answer

from app.api.deps import get_current_user, get_db
from app.models import User, IAQFact, IAQFactCreate, IAQFactV2, IAQFactV2Create
from app.crud import create_iaq_facts_batch, create_iaq_facts_v2_batch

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
    将处理后的长表数据转换为IAQFactV2对象列表
    长表格式: Timeslot, SpaceIdentifier, Level, Value, Metric
    """
    import pytz
    iaq_facts = []

    for _, row in df.iterrows():
        try:
            # 提取基本信息
            ts = pd.to_datetime(row['Timeslot'])
            # 如果没有时区，强制加上悉尼时区
            if ts.tzinfo is None:
                ts = ts.tz_localize('Australia/Sydney')
            # 如果有时区，直接用，不做任何转换
            space = row.get('SpaceIdentifier', '')
            metric = row.get('Metric', '')
            value = row.get('Value')
            
            # 提取新字段
            building = row.get('BuildingIdentifier', None)
            level = row.get('Level', None)
            
            # 如果building为空，尝试从SpaceIdentifier中提取
            if not building and space:
                building = extract_building_from_space_identifier(space)
            
            # 如果level为空，尝试从SpaceIdentifier中提取
            if not level and space:
                level = extract_level_from_space_identifier(space)

            # 检查必要字段
            if ts is None or space is None or metric is None or value is None:
                continue
            
            # 检查value是否为NaN
            if pd.isna(value) or np.isnan(value):
                print(f"跳过NaN值: {metric}={value}")
                continue

            # 转换为Decimal
            try:
                value_decimal = Decimal(str(value))
                # 检查是否为有限数字
                if not value_decimal.is_finite():
                    print(f"跳过无限值: {metric}={value}")
                    continue
            except (ValueError, TypeError, decimal.InvalidOperation):
                print(f"跳过无效值: {metric}={value}")
                continue

            iaq_fact = IAQFactV2Create(
                timeslot=ts,
                space_identifier=space,
                level=level,
                building_identifier=building,
                metric=metric,
                value=value_decimal,
                source="api_upload"
                # created_at和updated_at会自动设置
            )
            iaq_facts.append(iaq_fact)

        except Exception as e:
            print(f"跳过无效行: {row}, 错误: {e}")
            continue

    return iaq_facts


def batch_insert_iaq_facts_v2(db: Session, iaq_facts: List[IAQFactV2Create], batch_size: int = 1000) -> Dict[str, int]:
    """
    批量插入IAQFact数据到数据库
    """
    total_inserted = 0
    total_errors = 0

    try:
        # 分批插入
        for i in range(0, len(iaq_facts), batch_size):
            batch = iaq_facts[i:i + batch_size]

            try:
                # 使用CRUD函数批量插入
                result = create_iaq_facts_v2_batch(session=db, iaq_facts=batch)
                total_inserted += result["inserted"]
                total_errors += result["errors"]

                print(f"成功插入批次 {i//batch_size + 1}: {result['inserted']} 条记录")

            except Exception as e:
                print(f"批次 {i//batch_size + 1} 插入失败: {e}")
                total_errors += len(batch)
                continue

    except Exception as e:
        print(f"批量插入过程中发生错误: {e}")
        total_errors += len(iaq_facts) - total_inserted

    return {
        "inserted": total_inserted,
        "errors": total_errors
    }


@router.post("/upload/sensor-data")
async def upload_sensor_data(
        file: UploadFile = File(...),
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """上传建筑传感器数据（CO2、温度、湿度等）并存储到数据库"""

    # 验证文件类型
    if not file.filename.endswith(('.csv', '.xlsx')):
        raise HTTPException(status_code=400, detail="Only CSV or Excel files are supported")

    # 读取文件
    contents = await file.read()
    # 临时保存上传的 Excel 文件
    with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
        tmp.write(contents)
        tmp_path = tmp.name

    try:
        # 调用预处理函数
        df_clean = preprocess_excel(tmp_path)
        if df_clean is None or df_clean.empty:
            raise HTTPException(status_code=500, detail="Preprocessing failed, no valid data")

        # 转换为IAQFactV2对象
        print("开始转换数据为IAQFactV2格式...")
        iaq_facts = convert_processed_data_to_iaq_facts_v2(df_clean)

        if not iaq_facts:
            raise HTTPException(status_code=400, detail="No valid data to store")

        print(f"转换完成，共 {len(iaq_facts)} 条记录")

        # 批量插入数据库
        print("开始批量插入数据库...")
        insert_result = batch_insert_iaq_facts_v2(db, iaq_facts)

        # 生成唯一 file_id 并保存数据摘要
        data_summary = df_clean.head(10).to_csv(index=False)
        file_id = str(uuid.uuid4())
        os.makedirs("temp_data", exist_ok=True)
        with open(f"temp_data/{file_id}.txt", "w", encoding="utf-8") as f:
            f.write(data_summary)

        return {
            "message": "File uploaded and stored successfully",
            "filename": file.filename,
            "rows": len(df_clean),
            "columns": list(df_clean.columns),
            "preview": df_clean.head(5).to_dict(),
            "file_id": file_id,
            "database_insertion": {
                "total_records": len(iaq_facts),
                "inserted": insert_result["inserted"],
                "errors": insert_result["errors"],
                "success_rate": f"{(insert_result['inserted'] / len(iaq_facts) * 100):.1f}%" if len(iaq_facts) > 0 else "0%"
            }
        }

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"File processing failed: {str(e)}")
    finally:
        os.remove(tmp_path)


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
            data = get_iaq_facts_by_space(session=db, space=space, limit=limit)
        elif metric:
            data = get_iaq_facts_by_metric(
                session=db, metric=metric, limit=limit)
        elif start_time and end_time:
            data = get_iaq_facts_by_time_range(
                session=db, start_time=start_time, end_time=end_time, limit=limit)
        else:
            # 如果没有指定查询条件，返回最新的数据
            statement = select(IAQFact).order_by(
                IAQFact.ts.desc()).limit(limit)
            data = db.exec(statement).all()

        return {
            "message": "Query successful",
            "count": len(data),
            "data": [
                {
                    "id": item.id,
                    "ts": item.ts.isoformat() if item.ts else None,
                    "building": item.building,
                    "space": item.space,
                    "level": item.level,
                    "metric": item.metric,
                    "value": float(item.value) if item.value else None,
                    "kafka_offset": item.kafka_offset,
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
        # 总记录数
        total_count = len(db.exec(select(IAQFact)).all())

        # 按指标统计
        metric_stats = db.exec(
            select(IAQFact.metric, func.count(IAQFact.ts))
            .group_by(IAQFact.metric)
        ).all()

        # 按空间统计
        space_stats = db.exec(
            select(IAQFact.space, func.count(IAQFact.ts))
            .group_by(IAQFact.space)
            .order_by(func.count(IAQFact.ts).desc())
            .limit(10)
        ).all()

        # 时间范围
        time_range = db.exec(
            select(func.min(IAQFact.ts), func.max(IAQFact.ts))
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
