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
from app.vectorstore.qdrant_utils import get_qdrant_client


def get_question_embedding(question: str, model: str = "text-embedding-3-small") -> list:
    """
    用OpenAI生成问题的embedding
    """
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    response = openai_client.embeddings.create(
        input=[question],
        model=model
    )
    return response.data[0].embedding


def rag_retrieve(question: str, metadata: Optional[dict] = None, top_k: int = 5) -> list:
    """
    输入：用户问题、可选metadata（如room、ts）、返回条数
    输出：Qdrant检索到的最相关片段列表
    """
    # 1. 生成问题embedding
    query_vector = get_question_embedding(question)

    # 2. 连接Qdrant
    client = get_qdrant_client()  # 用你自己的qdrant_utils.py里的方法

    # 3. 构建可选的metadata过滤条件
    qdrant_filter = None
    if metadata:
        qdrant_filter = Filter(
            must=[
                FieldCondition(key=k, match=MatchValue(value=v))
                for k, v in metadata.items()
            ]
        )

    # 4. Qdrant向量检索
    hits = client.search(
        collection_name="iaq_data",
        query_vector=query_vector,
        limit=top_k,
        query_filter=qdrant_filter
    )

    # 5. 返回检索结果（包含payload和分数）
    results = [
        {
            "score": hit.score,
            "payload": hit.payload
        }
        for hit in hits
    ]
    return results


# 示例用法
if __name__ == "__main__":
    question = "A101最近的空气质量怎么样？"
    results = rag_retrieve(question, metadata={"room": "A101"}, top_k=3)
    for idx, item in enumerate(results, 1):
        print(f"Top{idx} | 分数: {item['score']:.4f} | 元数据: {item['payload']}")
