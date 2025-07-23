from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
from app.api.deps import get_current_user, get_db
from app.models import User

# 导入各功能模块（假设已在vectorstore目录下实现）
from app.vectorstore.rag_retrieve import rag_retrieve
from app.vectorstore.classify_intent import classify_intent
from app.vectorstore.generate_sql import generate_sql
from app.vectorstore.execute_sql import execute_sql_async  # 修改为异步版本
from app.vectorstore.build_prompt import build_prompt
from app.vectorstore.get_final_answer import get_final_answer
from app.vectorstore.normalize_with_llm import normalize_metrics_with_llm

router = APIRouter()

# 全局表结构常量
IAQ_FACT_SCHEMA = '''
Table name: iaq_fact
Fields:
- id: INTEGER (primary key, auto-increment)
- ts: TIMESTAMPTZ, UTC time (timezone-naive, accurate to the second), e.g. '2024-12-31 13:00:00' (indexed)
- building: TEXT (building identifier, can be NULL)
- space: TEXT (space identifier like 'K-C27-101', 'K-C27-G01', indexed)
- level: TEXT (level identifier: LG=lower ground, G=ground, L1=1st floor, L2=2nd floor, etc.) 
- metric: TEXT (exact values: 'CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy', indexed)
- value: NUMERIC (measurement value)
- kafka_offset: INTEGER (kafka message offset, can be NULL)
- created_at: TIMESTAMPTZ (data insertion time)

Primary key: id
Indexes: ts, space, metric
Common room pattern: K-C27-XXX (where XXX is room number)
'''


class QuestionRequest(BaseModel):
    question: str = Field(..., description="用户要提问的问题")
    file_id: str = Field(..., description="上传数据后返回的唯一文件ID")
    model: Optional[str] = Field(None, description="要使用的AI模型 (可选)")
    

class QuestionResponse(BaseModel):
    answer: str
    question: str
    timestamp: str
    model_used: str

@router.post("/ask", response_model=QuestionResponse)
async def ask_question(
    request: QuestionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        file_path = f"temp_data/{request.file_id}.txt"
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data_context = f.read()
        except FileNotFoundError:
            raise HTTPException(status_code=404, detail="file_id 不存在或数据已被清理")

        # 调用 get_answer 函数，传递模型选择参数
        answer = get_answer(request.question, data_context, request.model)
        
        # 获取实际使用的模型
        from model.chatbot_latest import AVAILABLE_MODELS, MODEL_NAME
        selected_model = request.model if request.model and request.model in AVAILABLE_MODELS else MODEL_NAME
        
        return QuestionResponse(
            answer=answer,
            question=request.question,
            timestamp=datetime.now().isoformat(),
            model_used=selected_model
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Question failed: {str(e)}")
