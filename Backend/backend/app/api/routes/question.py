from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field
from app.api.deps import get_current_user, get_db
from app.models import User
from model.chatbot_latest import get_answer

router = APIRouter()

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
        raise HTTPException(status_code=500, detail=f"提问失败: {str(e)}")