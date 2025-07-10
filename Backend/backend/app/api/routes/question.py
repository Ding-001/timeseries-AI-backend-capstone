from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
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

router = APIRouter()

# 全局表结构常量
IAQ_FACT_SCHEMA = '''
表名: iaq_fact
字段:
- ts: TIMESTAMPTZ
- space: TEXT
- metric: TEXT
- value: NUMERIC
主键: (ts, space, metric)
'''

class QuestionRequest(BaseModel):
    question: str = Field(..., description="用户要提问的问题")
    # 可以根据需要添加更多字段，如room、时间等

class QuestionResponse(BaseModel):
    answer: str
    question: str
    timestamp: str

@router.post("/ask", response_model=QuestionResponse)
async def ask_question(
    request: QuestionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    智能问答主流程：
    1. 用户提问，前端ask
    2. 后端ask处理
        - 2.1 意图分类，识别问题类型（查询/分析/预测）
        - 2.2 问题embedding
    3. rag检索（Qdrant向量数据库）
    4. sql查询分析数据（如需要）
    5. prompt拼装给OpenAI llm
    6. 调用chat completion接口生成自然语言回答
    7. 返回前端
    """
    try:
        # 1. 意图分类，识别问题类型（查询/分析/预测）
        intent = classify_intent(request.question)

        # 2.2 问题embedding & 3. rag检索（Qdrant向量数据库）
        rag_results = rag_retrieve(request.question)

        # 4. 结构化分析/预测/普通聊天分支
        sql_result = None
        predict_result = None

        # sql查询分析数据（如需要）
        if intent == "sql":
            schema = IAQ_FACT_SCHEMA
            sql = generate_sql(request.question, schema)
            sql_result = await execute_sql_async(sql)  # 异步调用
        elif intent == "predict":
            # 预测分支，在这里调用自己的模型
            # 例如：predict_result = my_predict_model.predict(相关数据)
            pass
        else:  # chat分支，什么都不用做，直接走RAG+GPT
            pass

        # 5. prompt拼装给OpenAI llm
        # 如需数据上下文，可在此查数据库补充
        data_context = ""  # 可选：get_data_context_from_db(request.question, db)
        prompt = build_prompt(request.question, rag_results,
                              sql_result, data_context)

        # 6. 调用chat completion接口生成自然语言回答
        answer = get_final_answer(prompt)

        # 7. 返回前端
        return QuestionResponse(
            answer=answer,
            question=request.question,
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"提问失败: {str(e)}")
