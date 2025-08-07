# 本文件对应需求：
# 3. rag检索，qdrant向量数据库
# - 问题embedding，text-embedding-3-small
# - 向量查询最近似的历史文档片段top-k
# - 可加metadata过滤（room，time）
# - 返回与问题相关的上下文资料

import os
from typing import Optional
from openai import OpenAI
from qdrant_client.http.models import Filter, FieldCondition, MatchValue
from qdrant_client import QdrantClient
from app.chat_core.qdrant_utils import get_qdrant_client


def get_question_embedding(question: str, model: str = "gpt-3.5-turbo") -> list:
    """
    用OpenAI生成问题的embedding
    """
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    response = openai_client.embeddings.create(
        input=[question],
        model=model
    )
    return response.data[0].embedding


def ensure_collection_exists(client: QdrantClient, collection_name: str, vector_size: int = 1536):
    """
    确保collection存在，如果不存在则创建
    """
    try:
        # 尝试获取collection信息
        client.get_collection(collection_name)
    except Exception:
        # 如果collection不存在，创建它
        from qdrant_client.http.models import VectorParams
        client.recreate_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=vector_size, distance="Cosine")
        )
        print(f"Created collection: {collection_name}")


def rag_retrieve(question: str, metadata: Optional[dict] = None, top_k: int = 5, model: str = "text-embedding-3-small", include_qa_pairs: bool = True) -> list:
    """
    输入：用户问题、可选metadata（如room、ts）、返回条数、模型名、是否包含历史问答对
    输出：Qdrant检索到的最相关片段列表
    """
    # 1. 生成问题embedding
    query_vector = get_question_embedding(question, model=model)

    # 2. 连接Qdrant
    client = get_qdrant_client()

    # 3. 构建可选的metadata过滤条件
    qdrant_filter = None
    if metadata:
        qdrant_filter = Filter(
            must=[
                FieldCondition(key=k, match=MatchValue(value=v))
                for k, v in metadata.items()
            ]
        )

    all_results = []
    
    # 4a. 从静态文档collection检索
    try:
        # 确保iaq_data集合存在
        ensure_collection_exists(client, "iaq_data")
        
        hits = client.search(
            collection_name="iaq_data",
            query_vector=query_vector,
            limit=max(1, top_k // 2),  # 分配一半给静态文档
            query_filter=qdrant_filter
        )
        
        for hit in hits:
            all_results.append({
                "score": hit.score,
                "payload": hit.payload,
                "source": "static_doc"
            })
    except Exception as e:
        # 静默处理，不影响主要功能
        pass

    # 4b. 从问答对collection检索（如果启用）
    if include_qa_pairs:
        try:
            # 确保qa_pairs集合存在
            ensure_collection_exists(client, "qa_pairs")
            
            qa_hits = client.search(
                collection_name="qa_pairs",
                query_vector=query_vector,
                limit=max(1, top_k // 2),  # 分配一半给问答对
                score_threshold=0.7  # 只返回高相似度的历史问答
            )
            
            for hit in qa_hits:
                # 重新格式化问答对的payload
                qa_payload = {
                    "content": f"Previous Q&A: Q: {hit.payload.get('question', '')} A: {hit.payload.get('answer', '')}",
                    "type": "qa_pair",
                    "intent": hit.payload.get("intent"),
                    "timestamp": hit.payload.get("timestamp")
                }
                
                all_results.append({
                    "score": hit.score,
                    "payload": qa_payload,
                    "source": "qa_pair"
                })
        except Exception as e:
            print(f"Error searching QA pairs (collection may not exist): {e}")

    # 5. 按分数排序并返回top_k个结果
    all_results.sort(key=lambda x: x["score"], reverse=True)
    return all_results[:top_k]


# 示例用法
if __name__ == "__main__":
    question = "A101最近的空气质量怎么样？"
    results = rag_retrieve(question, metadata={"room": "A101"}, top_k=3)
    for idx, item in enumerate(results, 1):
        print(f"Top{idx} | 分数: {item['score']:.4f} | 元数据: {item['payload']}")
