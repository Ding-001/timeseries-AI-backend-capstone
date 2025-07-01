# backend/app/api/routes/data_upload.py
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
import pandas as pd
import io

from app.api.deps import get_current_user, get_db
from app.models import User

router = APIRouter(prefix="/data", tags=["data"])

print("data_upload 路由已加载")

@router.post("/upload/sensor-data")
async def upload_sensor_data(
        file: UploadFile = File(...),
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """上传建筑传感器数据（CO2、温度、湿度等）"""

    # 验证文件类型
    if not file.filename.endswith(('.csv', '.xlsx')):
        raise HTTPException(status_code=400, detail="只支持 CSV 或 Excel 文件")

    # 读取文件
    contents = await file.read()

    try:
        if file.filename.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(contents))
        else:
            df = pd.read_excel(io.BytesIO(contents))

        # TODO: 数据验证和预处理
        # - 检查必需的列
        # - 处理异常值
        # - 数据类型转换

        return {
            "message": "文件上传成功",
            "filename": file.filename,
            "rows": len(df),
            "columns": list(df.columns),
            "preview": df.head(5).to_dict()
        }

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"文件处理失败: {str(e)}")