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
from preprocess.main import preprocess_excel
 
from model.chatbot_latest import get_answer

from app.api.deps import get_current_user, get_db
from app.models import User

router = APIRouter()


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
   
   
    # try:
    #     if file.filename.endswith('.csv'):
    #         df = pd.read_csv(io.BytesIO(contents))
    #     else:
    #         df = pd.read_excel(io.BytesIO(contents))
    # #except Exception as e:
    # #    return {"error": f"数据解析失败: {str(e)}"}
    
    
    # 临时保存上传的 Excel 文件
    with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
        tmp.write(contents)
        tmp_path = tmp.name

    try:
        # 调用你自己的完整清洗函数
        success = preprocess_excel(tmp_path)
        if not success:
            raise HTTPException(status_code=500, detail="预处理失败")

        df = pd.read_csv("temp_csv/Temp1.csv")  # 读取清洗后的数据
        df.replace([np.inf, -np.inf], np.nan, inplace=True)
        df_clean = df.where(pd.notnull(df), None)
        df_clean.to_csv("temp_csv/Temp1.csv", index=False)
        
        data_summary = df.head(10).to_csv(index=False)
        # 生成唯一 file_id
        file_id = str(uuid.uuid4())
        os.makedirs("temp_data", exist_ok=True)
        with open(f"temp_data/{file_id}.txt", "w", encoding="utf-8") as f:
            f.write(data_summary)
    
    
   

        return {
            "message": "文件上传成功",
            "filename": file.filename,
            "rows": len(df),
            "columns": list(df.columns),
            "preview": df.head(5).to_dict(),
            "file_id": file_id
        }

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"文件处理失败: {str(e)}")
    finally:
        os.remove(tmp_path)