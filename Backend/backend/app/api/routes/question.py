from app.chat_core.conversation_utils import generate_conversation_summary
from app import crud
from app.crud import create_chat_history
from app.chat_core.qa_storage import store_qa_pair, create_qa_collection
from app.chat_core.enhance_question_with_history import enhance_question_with_history
from app.chat_core.normalize_with_llm import normalize_metrics_with_llm
from app.chat_core.get_final_answer import get_final_answer
from app.chat_core.build_prompt import build_prompt
from app.chat_core.timezone_utils import process_sql_result_timezone
from app.chat_core.execute_sql import execute_sql_async
from app.chat_core.generate_visualization import generate_visualization
from app.chat_core.generate_sql import generate_sql
from app.chat_core.classify_intent import classify_intent
from app.chat_core.rag_retrieve import rag_retrieve
from app.chat_core.predict_with_data import predict_iaq_with_historical_data
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
import logging
from app.api.deps import get_current_user, get_db
from app.models import User
import json
from app.core.db import SessionLocal

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_HISTORY_SIZE = 10  # at most store 10 turns' conversations

# init qa collection
try:
    create_qa_collection()
    logger.info("QA pairs collection initialized successfully")
except Exception as e:
    logger.warning(f"Failed to initialize QA collection: {e}")

# table schema
IAQ_FACT_SCHEMA = '''
Table name: iaq_fact_v2

Fields:
- id: SERIAL (primary key, auto‑increment)
- timeslot: TIMESTAMP NOT NULL (UTC time, timezone‑naive, accurate to the second; indexed)
- space_identifier: VARCHAR(50) NOT NULL (space identifier like 'K-C27-101' or 'K-C27-G01'; indexed)
- level: VARCHAR(10) (level identifier: LG=lower ground, G=ground, L1=1st floor, L2=2nd floor, etc.)
- building_identifier: VARCHAR(50) (building identifier; can be NULL)
- metric: VARCHAR(50) NOT NULL (exact values: 'CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy'; indexed)
- value: DECIMAL(10,2) (measurement value)
- kafka_offset: BIGINT (Kafka message offset; can be NULL)
- source: VARCHAR(50) DEFAULT 'kafka' (data source)
- created_at: TIMESTAMP DEFAULT CURRENT_TIMESTAMP (insertion timestamp)
- updated_at: TIMESTAMP DEFAULT CURRENT_TIMESTAMP (update timestamp)

Primary key:
- id

Indexes:
- idx_timeslot (timeslot)
- idx_space_metric (space_identifier, metric)
- idx_timeslot_space (timeslot, space_identifier)

Common room pattern:
- space_identifier follows 'K-C27-XXX', where XXX is the room number
'''

# current openai models
OPENAI_CHAT_MODEL = "gpt-4o"  # default model is gpt-4o
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"


class QuestionRequest(BaseModel):
    question: str = Field(..., description="user's question")
    file_id: int = Field(..., description="file id after uploading data")
    model: Optional[str] = Field(None, description="model to use (optional)")


class QuestionResponse(BaseModel):
    answer: str
    question: str
    timestamp: str
    model_used: str
    option: Optional[str] = None  # for visualization


@router.post("/ask", response_model=QuestionResponse)
async def ask_question(
    request: QuestionRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Q&A:
    1. user ask a question (frontend)
    2. backend ask router
        2.1 enhance question with history (history q&a, qdrant)
        2.2 classify intent (analysis, prediction, visualization, chat)
        2.3 question embedding
    3. rad retrieve (qdrant)
    4. sql query (if needed)
    5. build prompt to openai llm
    6. generate answer with openai llm
    7. record q&a to history
    8. return answer to frontend
    """
    try:
        # get history q&a from database
        history_list = crud.get_chat_history_by_user(
            session=db,
            user_id=current_user.id,
            skip=0,
            limit=MAX_HISTORY_SIZE
        )
        conversation_history = [
            {
                "question": h.question,
                "answer": h.answer,
                "timestamp": h.created_at.isoformat()
            }
            for h in history_list
        ]
        # get model from frontend, if not provided, use default model
        selected_model = request.model if request.model else OPENAI_CHAT_MODEL
        # log the model
        logger.info(
            f"provided model: {request.model}, actual used model: {selected_model}")

        # enhance question with history
        enhanced_question = enhance_question_with_history(
            request.question, current_user.id, db)

        # normalize metrics with openai
        normalized_question = normalize_metrics_with_llm(
            enhanced_question, model=selected_model)

        # classify intent (analysis, prediction, visualization, chat)
        intent = classify_intent(normalized_question, model=selected_model)
        logger.info(f"intent: {intent}")

        # question embedding and rag retrieve (qdrant)
        rag_results = rag_retrieve(
            normalized_question, model=OPENAI_EMBEDDING_MODEL)

        # init
        data_context = ""
        sql_result = None
        predict_result = None  # type: Any
        option = None

        # visualize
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
                try:
                    sql = generate_sql(normalized_question,
                                       schema, model=selected_model)
                    raw_sql_result = await execute_sql_async(sql)
                    data_for_visual = process_sql_result_timezone(
                        raw_sql_result) if raw_sql_result else None
                    print(f"Raw SQL result: {raw_sql_result}")
                except Exception as e:
                    print(
                        f"SQL for visualization failed: {e}, fallback to history.")
            # fallback: 没有查到数据或SQL失败，回溯历史
            if not data_for_visual:
                for conv in reversed(conversation_history):
                    if conv.get("sql_result"):
                        data_for_visual = conv["sql_result"]
                        break
            # 3. 可视化
            if data_for_visual:
                option = generate_visualization(
                    data_for_visual, user_instruction=normalized_question)
            else:
                option = None
            print(f"Visualization option: {option}")
            data_context = ""
        # sql查询分析数据（如需要）
        elif intent == "sql":
            print("sql begin...")
            schema = IAQ_FACT_SCHEMA
            sql = generate_sql(normalized_question, schema,
                               model=selected_model)
            print(f"SQL: {sql}")
            raw_sql_result = await execute_sql_async(sql)  # 异步调用
            # 处理时区转换
            sql_result = process_sql_result_timezone(
                raw_sql_result) if raw_sql_result else None
            print(f"Raw SQL result: {raw_sql_result}")
            print(f"Processed SQL result: {sql_result}")
        elif intent == "predict":
            # 预测分支，使用基于历史数据的预测
            try:
                predict_result = await predict_iaq_with_historical_data(
                    question=normalized_question,
                    model=selected_model
                )
                logger.info(
                    f"预测完成: {predict_result.get('predictions', {}).keys()}")
            except Exception as e:
                logger.error(f"预测失败: {e}")
                # 降级到默认预测
                predict_result = {
                    "predictions": {
                        "Temp": {"values": [22.5, 23.1, 22.8, 23.5]},
                        "CO2": {"values": [450, 480, 520, 490]},
                        "Humidity": {"values": [55, 58, 62, 59]},
                        "Occupancy": {"values": [12, 15, 18, 14]}
                    },
                    "error": f"预测服务暂时不可用，使用默认预测: {str(e)}"
                }
        else:  # chat分支，处理聊天、对话摘要、知识问答等
            # 检查是否是对话摘要类请求
            summary_keywords = ['summary', 'summarize', 'recap',
                                'previous', 'before', 'discussed', 'talked']
            is_summary_request = any(
                keyword in normalized_question.lower() for keyword in summary_keywords)
            if is_summary_request and conversation_history:
                # 生成对话摘要上下文
                data_context = generate_conversation_summary(
                    conversation_history)
            else:
                # 一般聊天，不需要特殊处理
                data_context = ""
        # 5. prompt拼装给OpenAI llm
        # data_context已在上面的分支中设置，这里不重复设置
        has_chart = option is not None
        prompt = build_prompt(normalized_question, sql_result,
                              predict_result, data_context, has_chart=has_chart)

        # 6. 调用chat completion接口生成详细自然语言回答
        detailed_answer = get_final_answer(prompt, model=selected_model)

        # 7. 如果option不为None，转为JSON字符串（None会变成null）
        option_json = json.dumps(option) if option is not None else None

        # 8. 立即返回给前端
        response = QuestionResponse(
            answer=detailed_answer,
            question=request.question,  # 返回原始问题
            timestamp=datetime.now().isoformat(),
            model_used=selected_model,
            option=option_json
        )

        # 9. 添加后台任务处理 short_answer 生成和存储
        # 创建新的数据库session用于后台任务
        background_db = SessionLocal()
        background_tasks.add_task(
            process_and_store_qa,
            request.question,
            detailed_answer,
            intent,
            sql_result,
            current_user.id,
            background_db
        )

        return response
    except Exception as e:
        logger.error(f"Ask question failed: {str(e)}")
        # 更详细的错误处理
        if "OpenAI" in str(e) or "API" in str(e):
            raise HTTPException(
                status_code=503, detail="AI service temporarily unavailable")
        elif "database" in str(e).lower() or "sql" in str(e).lower():
            raise HTTPException(
                status_code=500, detail="Database query failed")
        else:
            raise HTTPException(
                status_code=500, detail=f"Request processing failed: {str(e)}")


def process_and_store_qa(
    question: str,
    detailed_answer: str,
    intent: str,
    sql_result: Optional[list],
    user_id: str,
    db_session: Session
):
    """
    后台处理：生成short_answer并存储到Qdrant和数据库
    """
    try:
        # 6.1 生成英文简略版答案
        summary_prompt = f"Please summarize the following answer in one concise English sentence, focusing on the core conclusion.\n\nAnswer:\n{detailed_answer}"
        short_answer = get_final_answer(
            summary_prompt, model=OPENAI_CHAT_MODEL)

        # 7. 存储问答对到Qdrant（异步进行，不影响响应速度）
        try:
            store_qa_pair(
                question=question,
                answer=short_answer,  # 用简略版
                intent=intent,
                sql_result=sql_result,
                embedding_model=OPENAI_EMBEDDING_MODEL
            )
        except Exception as e:
            logger.warning(f"Failed to store QA pair to Qdrant: {e}")

        # 7.1 存储详细问答历史到chat_history表
        try:
            create_chat_history(
                session=db_session,
                user_id=user_id,
                question=question,
                answer=detailed_answer,  # 用详细版
                short_answer=short_answer  # 新增，存简略版
            )
        except Exception as e:
            logger.warning(
                f"Failed to store QA pair to chat_history table: {e}")

        logger.info(f"Background processing completed for user {user_id}")

    except Exception as e:
        logger.error(f"Background processing failed: {str(e)}")
    finally:
        # 确保数据库session被正确关闭
        db_session.close()
