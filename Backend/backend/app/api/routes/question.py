from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
import logging
from app.api.deps import get_current_user, get_db
from app.models import User
import json

logger = logging.getLogger(__name__)

# 导入各功能模块（假设已在chat_core目录下实现）
from app.chat_core.rag_retrieve import rag_retrieve
from app.chat_core.classify_intent import classify_intent
from app.chat_core.generate_sql import generate_sql
from app.chat_core.generate_visualization import generate_visualization
from app.chat_core.execute_sql import execute_sql_async
from app.chat_core.timezone_utils import process_sql_result_timezone
from app.chat_core.build_prompt import build_prompt
from app.chat_core.get_final_answer import get_final_answer
from app.chat_core.normalize_with_llm import normalize_metrics_with_llm
from app.chat_core.enhance_question_with_history import enhance_question_with_history
from app.chat_core.qa_storage import store_qa_pair, create_qa_collection

router = APIRouter()

# 全局对话历史列表（限制大小避免内存泄漏）
conversation_history = []
MAX_HISTORY_SIZE = 20  # 最多保留20轮对话

# 初始化QA存储collection（启动时执行一次）
try:
    create_qa_collection()
    logger.info("QA pairs collection initialized successfully")
except Exception as e:
    logger.warning(f"Failed to initialize QA collection: {e}")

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

# 全局统一管理当前OpenAI模型
OPENAI_CHAT_MODEL = "gpt-4o"
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"


def _generate_conversation_summary(history: list) -> str:
    """生成对话历史摘要"""
    if not history:
        return "No previous conversation history."
    
    # 取最近的5轮对话
    recent_history = history[-5:] if len(history) > 5 else history
    
    summary_parts = ["Previous conversation summary:"]
    for i, conv in enumerate(recent_history, 1):
        question = conv.get("question", "")
        answer = conv.get("answer", "")[:150] + "..." if len(conv.get("answer", "")) > 150 else conv.get("answer", "")
        timestamp = conv.get("timestamp", "")
        
        summary_parts.append(f"{i}. Q: {question}")
        summary_parts.append(f"   A: {answer}")
        if conv.get("sql_result"):
            summary_parts.append(f"   Data: {len(conv['sql_result'])} records found")
        summary_parts.append("")
    
    return "\n".join(summary_parts)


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

    """
    智能问答主流程：
    1. 用户提问，前端ask
    2. 后端ask处理
        - 2.0 对话历史增强（根据历史Q&A增强当前问题上下文）
        - 2.1 意图分类，识别问题类型（查询/分析/预测）
        - 2.2 问题embedding
    3. rag检索（Qdrant向量数据库）
    4. sql查询分析数据（如需要）
    5. prompt拼装给OpenAI llm
    6. 调用chat completion接口生成自然语言回答
    7. 记录本轮Q&A到对话历史
    8. 返回前端
    """
    try:
        # 0. 结合对话历史增强问题上下文
        enhanced_question = enhance_question_with_history(request.question, conversation_history)
        
        # 1. 用OpenAI LLM标准化指标名
        normalized_question = normalize_metrics_with_llm(enhanced_question, model=OPENAI_CHAT_MODEL)

        # 1. 意图分类，识别问题类型（查询/分析/预测/可视化）
        intent = classify_intent(normalized_question, conversation_history=conversation_history, model=OPENAI_CHAT_MODEL)
        print(intent)

        # 2.2 问题embedding & 3. rag检索（Qdrant向量数据库）
        rag_results = rag_retrieve(normalized_question, model=OPENAI_EMBEDDING_MODEL)

        # 4. 结构化分析/预测/可视化/普通聊天分支
        sql_result = None
        predict_result = None  # type: Any
        data_context = ""
        option = None  # 新增

        # visualize分支
        if intent == "visualize":
            def is_query_like(question: str) -> bool:
                keywords = [
                    "room", "space", "building", "co2", "humidity", "temperature", "last week", "today", "yesterday", "value", "average", "max", "min"
                ]
                return any(k in question.lower() for k in keywords)

            data_for_visual = None
            # 1. 当前问题包含查询条件，自动查数据
            if is_query_like(normalized_question):
                schema = IAQ_FACT_SCHEMA
                sql = generate_sql(normalized_question, schema, model=OPENAI_CHAT_MODEL)
                raw_sql_result = await execute_sql_async(sql)
                data_for_visual = process_sql_result_timezone(raw_sql_result) if raw_sql_result else None
                print(f"Raw SQL result: {raw_sql_result}")
            else:
                # 2. 没有查询条件，回溯历史
                for conv in reversed(conversation_history):
                    if conv.get("sql_result"):
                        data_for_visual = conv["sql_result"]
                        break
            # 3. 可视化
            if data_for_visual:
                option = generate_visualization(data_for_visual, user_instruction=normalized_question)
            else:
                option = None
            print(f"Visualization option: {option}")
            data_context = ""
        # sql查询分析数据（如需要）
        elif intent == "sql":
            print("sql begin...")
            schema = IAQ_FACT_SCHEMA
            sql = generate_sql(normalized_question, schema, model=OPENAI_CHAT_MODEL)
            raw_sql_result = await execute_sql_async(sql)  # 异步调用
            # 处理时区转换
            sql_result = process_sql_result_timezone(raw_sql_result) if raw_sql_result else None
            print(f"Raw SQL result: {raw_sql_result}")
            print(f"Processed SQL result: {sql_result}")
        elif intent == "predict":
            # 预测分支，调用IAQ预测服务
            predict_result = {
                "predictions": {
                    "Temp": {"values": [23.05, 20.27, 25.98]},
                    "CO2": {"values": [428.14, 408.95, 605.33]},
                    "Humidity": {"values": [73.29, 63.10, 107.67]},
                    "Occupancy": {"values": [2.55, 0.70, 23.49]}
                }
            }
        # 新增：可视化分支
        else:  # chat分支，处理聊天、对话摘要、知识问答等
            # 检查是否是对话摘要类请求
            summary_keywords = ['summary', 'summarize', 'recap', 'previous', 'before', 'discussed', 'talked']
            is_summary_request = any(keyword in normalized_question.lower() for keyword in summary_keywords)
            
            if is_summary_request and conversation_history:
                # 生成对话摘要上下文
                data_context = _generate_conversation_summary(conversation_history)
            else:
                # 一般聊天，不需要特殊处理
                data_context = ""

        # 5. prompt拼装给OpenAI llm
        # data_context已在上面的分支中设置，这里不重复设置
        has_chart = option is not None
        prompt = build_prompt(normalized_question, rag_results,
                              sql_result, predict_result, data_context, has_chart=has_chart)
        
        # 调试：打印完整prompt（需要时可启用）
        # print("=== FULL PROMPT DEBUG ===")
        # print(prompt)
        # print("=== END PROMPT DEBUG ===\n")

        # 6. 调用chat completion接口生成自然语言回答
        answer = get_final_answer(prompt, model=OPENAI_CHAT_MODEL)

        # 7. 将问答对embedding并存储到Qdrant（异步进行，不影响响应速度）
        try:
            store_qa_pair(
                question=request.question,
                answer=answer,
                intent=intent,
                sql_result=sql_result,
                embedding_model=OPENAI_EMBEDDING_MODEL
            )
        except Exception as e:
            logger.warning(f"Failed to store QA pair to Qdrant: {e}")

        # 8. 记录当前对话到历史中（限制历史大小）
        conversation_history.append({
            "question": request.question,  # 保存原始问题
            "answer": answer,
            "sql_result": sql_result,  # 保存SQL查询结果
            "intent": intent,  # 保存意图分类
            "timestamp": datetime.now().isoformat(),
            "option": option  # 新增
        })
        
        # 保持历史记录在合理范围内
        if len(conversation_history) > MAX_HISTORY_SIZE:
            conversation_history.pop(0)  # 移除最早的记录
        
        # 8. 返回前端
        # 如果option不为None，转为JSON字符串（None会变成null）
        option_json = json.dumps(option) if option is not None else None
        return QuestionResponse(
            answer=answer,
            question=request.question,  # 返回原始问题
            timestamp=datetime.now().isoformat(),
            model_used=OPENAI_CHAT_MODEL,
            option=option_json
        )
    except Exception as e:
        logger.error(f"Ask question failed: {str(e)}")
        # 更详细的错误处理
        if "OpenAI" in str(e) or "API" in str(e):
            raise HTTPException(status_code=503, detail="AI service temporarily unavailable")
        elif "database" in str(e).lower() or "sql" in str(e).lower():
            raise HTTPException(status_code=500, detail="Database query failed")
        else:
            raise HTTPException(status_code=500, detail=f"Request processing failed: {str(e)}")
