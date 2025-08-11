# embedding and storing qa pairs to Qdrant
# for building dynamic qa knowledge base, support similar question retrieval

import os
from typing import Optional
from datetime import datetime
from openai import OpenAI
from qdrant_client.http import models
from app.chat_core.qdrant_utils import get_qdrant_client
import logging

logger = logging.getLogger(__name__)


def store_qa_pair(question: str, answer: str, intent: str = None, sql_result: list = None,
                  embedding_model: str = "text-embedding-3-small") -> bool:
    """
    embedding and storing qa pairs to Qdrant

    Args:
        question: user question
        answer: system answer
        intent: intent classification result
        sql_result: SQL query result (if any)
        embedding_model: embedding model

    Returns:
        bool: whether storing is successful
    """
    try:
        # 1. create OpenAI client
        openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

        # 2. prepare text to be embedded (question + answer)
        qa_text = f"Question: {question}\nAnswer: {answer}"

        # 3. generate embedding
        response = openai_client.embeddings.create(
            input=[qa_text],
            model=embedding_model
        )
        embedding = response.data[0].embedding

        # 4. prepare metadata
        metadata = {
            "type": "qa_pair",  # identify this is a qa pair, different from static document
            "question": question,
            "answer": answer,
            "intent": intent or "unknown",
            "timestamp": datetime.now().isoformat(),
            "has_sql_data": bool(sql_result),
            "sql_result_count": len(sql_result) if sql_result else 0
        }

        # 5. connect Qdrant and store
        client = get_qdrant_client()

        # use timestamp as unique ID
        point_id = int(datetime.now().timestamp() * 1000000)

        point = models.PointStruct(
            id=point_id,
            vector=embedding,
            payload=metadata
        )

        # 6. store to Qdrant (use qa_pairs collection)
        client.upsert(
            collection_name="qa_pairs",
            points=[point]
        )

        return True

    except Exception as e:
        logger.error(f"Error storing QA pair: {e}")

        return False


def create_qa_collection(vector_size: int = 1536) -> bool:
    """
    create collection for storing qa pairs

    Args:
        vector_size: vector dimension, text-embedding-3-small is 1536

    Returns:
        bool: whether creating is successful
    """
    try:
        client = get_qdrant_client()
        from qdrant_client.http.models import VectorParams

        client.recreate_collection(
            collection_name="qa_pairs",
            vectors_config=VectorParams(size=vector_size, distance="Cosine")
        )
        logger.info("QA pairs collection created successfully!")

        return True

    except Exception as e:
        logger.error(f"Error creating QA collection: {e}")

        return False


def retrieve_similar_qa(question: str, top_k: int = 3,
                        embedding_model: str = "text-embedding-3-small") -> list:
    """
    retrieve similar historical qa pairs

    Args:
        question: current question
        top_k: return top k similar qa pairs
        embedding_model: embedding model

    Returns:
        list: similar qa pairs list
    """
    try:
        # 1. generate question embedding
        openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        response = openai_client.embeddings.create(
            input=[question],
            model=embedding_model
        )
        query_vector = response.data[0].embedding

        # 2. retrieve from qa_pairs collection
        client = get_qdrant_client()
        hits = client.search(
            collection_name="qa_pairs",
            query_vector=query_vector,
            limit=top_k,
            score_threshold=0.7  # only return results with high similarity
        )

        # 3. format result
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
        logger.error(f"Error retrieving similar QA: {e}")

        return []
