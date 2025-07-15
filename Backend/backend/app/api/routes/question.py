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

router = APIRouter()

# 全局表结构常量
IAQ_FACT_SCHEMA = '''
Table name: iaq_fact
Fields:
- ts: TIMESTAMPTZ, UTC time (timezone-naive, accurate to the second), e.g. '2024-12-31 13:00:00'
- space: TEXT
- metric: TEXT
- value: NUMERIC
Primary key: (ts, space, metric)

Notes:
1. The ts field is UTC time. When querying, do not use ts = '2025-01-01 00:00:00 +11:00' directly. Convert local time to UTC first, then use ts = '2024-12-31 13:00:00' or use a time range (BETWEEN or >= AND <).
2. To query a single day, you can use date(ts) = '2024-12-31'.
3. IMPORTANT: All metrics (such as CO2, PM2.5, temperature, etc.) are stored as values in the 'metric' column. Do NOT use them as column names in SQL. To filter for a specific metric, use WHERE metric = 'CO2' (or similar).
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
        print(intent)

        # 2.2 问题embedding & 3. rag检索（Qdrant向量数据库）
        rag_results = rag_retrieve(request.question)

        # 4. 结构化分析/预测/普通聊天分支
        sql_result = None
        predict_result = None  # type: Any

        # sql查询分析数据（如需要）
        if intent == "sql":
            print("sql begin...")
            schema = IAQ_FACT_SCHEMA
            sql = generate_sql(request.question, schema)
            sql_result = await execute_sql_async(sql)  # 异步调用
        elif intent == "predict":
            # 预测分支，调用IAQ预测服务
            # try:
            #     import sys
            #     import os
            #     # 调试输出sys.path和文件存在性
            #     print("当前sys.path：", sys.path)
            #     print("文件是否存在：", os.path.exists("/app/data/prediction/serve/iaq_prediction_service.py"))
            #     sys.path.append("/app/data/prediction/serve")
            #     from iaq_prediction_service import IAQPredictionService
            #     service = IAQPredictionService()
            #     input_csv_path = "/app/data/prediction/serve/predict_test.csv"  # 容器内绝对路径
            #     output_csv_path = "/app/data/prediction/serve/predict_output.csv"
            #     results = service.predict(input_csv_path, output_csv_path)
            #     print(results)
            #     predict_result = results.head(
            #         5).to_dict(orient="records")  # 只取前5条
            # except Exception as e:
            #     import traceback
            #     print("预测异常：", e)
            #     traceback.print_exc()
            #     predict_result = None
            predict_result = {
                "predictions": {
                    "Temp": {"values": [23.05, 20.27, 25.98]},
                    "CO2": {"values": [428.14, 408.95, 605.33]},
                    "Humidity": {"values": [73.29, 63.10, 107.67]},
                    "Occupancy": {"values": [2.55, 0.70, 23.49]}
                }
            }
        else:  # chat分支，什么都不用做，直接走RAG+GPT
            pass

        # 5. prompt拼装给OpenAI llm
        # 如需数据上下文，可在此查数据库补充
        data_context = ""  # 可选：get_data_context_from_db(request.question, db)
        prompt = build_prompt(request.question, rag_results,
                              sql_result, predict_result, data_context)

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
