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
from typing import List, Dict, Any
from preprocess.main import preprocess_excel
from sqlalchemy import func

from model.chatbot_latest import get_answer

from app.api.deps import get_current_user, get_db
from app.models import User, IAQFact, IAQFactCreate
from app.crud import create_iaq_facts_batch

router = APIRouter()


def convert_processed_data_to_iaq_facts(df: pd.DataFrame) -> List[IAQFactCreate]:
    """
    将处理后的长表数据转换为IAQFact对象列表
    长表格式: Timeslot, SpaceIdentifier, Level, Value, Metric
    """
    iaq_facts = []

    for _, row in df.iterrows():
        try:
            # 提取基本信息
            ts = pd.to_datetime(row['Timeslot'])
            space = row.get('SpaceIdentifier', '')
            metric = row.get('Metric', '')
            value = row.get('Value')

            # 检查必要字段
            if ts is None or space is None or metric is None or value is None:
                continue

            # 转换为Decimal
            try:
                value_decimal = Decimal(str(value))
            except (ValueError, TypeError):
                print(f"跳过无效值: {metric}={value}")
                continue

            iaq_fact = IAQFactCreate(
                ts=ts,
                space=space,
                metric=metric,
                value=value_decimal
            )
            iaq_facts.append(iaq_fact)

        except Exception as e:
            print(f"跳过无效行: {row}, 错误: {e}")
            continue

    return iaq_facts


def batch_insert_iaq_facts(db: Session, iaq_facts: List[IAQFactCreate], batch_size: int = 1000) -> Dict[str, int]:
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
                result = create_iaq_facts_batch(session=db, iaq_facts=batch)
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
        raise HTTPException(status_code=400, detail="只支持 CSV 或 Excel 文件")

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
            raise HTTPException(status_code=500, detail="预处理失败，没有有效数据")

        # 转换为IAQFact对象
        print("开始转换数据为IAQFact格式...")
        iaq_facts = convert_processed_data_to_iaq_facts(df_clean)

        if not iaq_facts:
            raise HTTPException(status_code=400, detail="没有有效的数据可以存储")

        print(f"转换完成，共 {len(iaq_facts)} 条记录")

        # 批量插入数据库
        print("开始批量插入数据库...")
        insert_result = batch_insert_iaq_facts(db, iaq_facts)

        # 生成唯一 file_id 并保存数据摘要
        data_summary = df_clean.head(10).to_csv(index=False)
        file_id = str(uuid.uuid4())
        os.makedirs("temp_data", exist_ok=True)
        with open(f"temp_data/{file_id}.txt", "w", encoding="utf-8") as f:
            f.write(data_summary)

        return {
            "message": "文件上传并存储成功",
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
        raise HTTPException(status_code=400, detail=f"文件处理失败: {str(e)}")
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
            "message": "查询成功",
            "count": len(data),
            "data": [
                {
                    "ts": item.ts.isoformat() if item.ts else None,
                    "space": item.space,
                    "metric": item.metric,
                    "value": float(item.value) if item.value else None
                }
                for item in data
            ]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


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
            "message": "统计信息获取成功",
            "total_records": total_count,
            "metric_distribution": {metric: count for metric, count in metric_stats},
            "top_spaces": {space: count for space, count in space_stats},
            "time_range": {
                "start": time_range[0].isoformat() if time_range and time_range[0] else None,
                "end": time_range[1].isoformat() if time_range and time_range[1] else None
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"统计信息获取失败: {str(e)}")
