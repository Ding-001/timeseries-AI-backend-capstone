# 本文件负责将问答对embedding并存储到Qdrant
# 用于构建动态的问答知识库，支持相似问题检索

import os
from typing import Optional
from datetime import datetime
from openai import OpenAI
from qdrant_client.http import models
from app.chat_core.qdrant_utils import get_qdrant_client


def store_qa_pair(question: str, answer: str, intent: str = None, sql_result: list = None, 
                  embedding_model: str = "text-embedding-3-small") -> bool:
    """
    将问答对embedding并存储到Qdrant
    
    Args:
        question: 用户问题
        answer: 系统回答
        intent: 意图分类结果
        sql_result: SQL查询结果（如有）
        embedding_model: embedding模型
        
    Returns:
        bool: 存储是否成功
    """
    try:
        # 1. 创建OpenAI客户端
        openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # 2. 准备要embedding的文本（问题+答案组合）
        qa_text = f"Question: {question}\nAnswer: {answer}"
        
        # 3. 生成embedding
        response = openai_client.embeddings.create(
            input=[qa_text],
            model=embedding_model
        )
        embedding = response.data[0].embedding
        
        # 4. 准备metadata
        metadata = {
            "type": "qa_pair",  # 标识这是问答对，区别于静态文档
            "question": question,
            "answer": answer,
            "intent": intent or "unknown",
            "timestamp": datetime.now().isoformat(),
            "has_sql_data": bool(sql_result),
            "sql_result_count": len(sql_result) if sql_result else 0
        }
        
        # 5. 连接Qdrant并存储
        client = get_qdrant_client()
        
        # 使用timestamp作为唯一ID
        point_id = int(datetime.now().timestamp() * 1000000)  # 微秒级时间戳
        
        point = models.PointStruct(
            id=point_id,
            vector=embedding,
            payload=metadata
        )
        
        # 6. 存储到Qdrant（使用qa_pairs collection）
        client.upsert(
            collection_name="qa_pairs",
            points=[point]
        )
        
        return True
        
    except Exception as e:
        print(f"Error storing QA pair: {e}")
        return False


def create_qa_collection(vector_size: int = 1536) -> bool:
    """
    创建专门用于存储问答对的collection
    
    Args:
        vector_size: 向量维度，text-embedding-3-small为1536
        
    Returns:
        bool: 创建是否成功
    """
    try:
        client = get_qdrant_client()
        from qdrant_client.http.models import VectorParams
        
        client.recreate_collection(
            collection_name="qa_pairs",
            vectors_config=VectorParams(size=vector_size, distance="Cosine")
        )
        
        print("✅ QA pairs collection created successfully!")
        return True
        
    except Exception as e:
        print(f"Error creating QA collection: {e}")
        return False


def retrieve_similar_qa(question: str, top_k: int = 3, 
                       embedding_model: str = "text-embedding-3-small") -> list:
    """
    检索相似的历史问答对
    
    Args:
        question: 当前问题
        top_k: 返回最相似的k个问答对
        embedding_model: embedding模型
        
    Returns:
        list: 相似问答对列表
    """
    try:
        # 1. 生成问题embedding
        openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        response = openai_client.embeddings.create(
            input=[question],
            model=embedding_model
        )
        query_vector = response.data[0].embedding
        
        # 2. 从qa_pairs collection中检索
        client = get_qdrant_client()
        hits = client.search(
            collection_name="qa_pairs",
            query_vector=query_vector,
            limit=top_k,
            score_threshold=0.7  # 只返回相似度较高的结果
        )
        
        # 3. 格式化结果
        similar_qa = []
        for hit in hits:
            similar_qa.append({
                "score": hit.score,
                "question": hit.payload.get("question"),
                "answer": hit.payload.get("answer"),
                "intent": hit.payload.get("intent"),
                "timestamp": hit.payload.get("timestamp")
            })
        
        return similar_qa
        
    except Exception as e:
        print(f"Error retrieving similar QA: {e}")
        return []


# 示例用法
if __name__ == "__main__":
    # 创建QA collection
    create_qa_collection()
    
    # 存储问答对
    success = store_qa_pair(
        question="What is the CO2 level in room A101?",
        answer="The CO2 level in room A101 is currently 450 ppm, which is within the good range.",
        intent="sql"
    )
    print(f"Storage success: {success}")
    
    # 检索相似问答
    similar = retrieve_similar_qa("CO2 level in A101?")
    print(f"Found {len(similar)} similar QA pairs")