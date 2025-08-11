# rag retrieval, qdrant vector database
# question embedding, text-embedding-3-small
# vector query similar historical document fragment top-k
# add metadata filter (room, time)
# return related context for the question

import os
from typing import Optional
from openai import OpenAI
from qdrant_client.http.models import Filter, FieldCondition, MatchValue
from qdrant_client import QdrantClient
from app.chat_core.qdrant_utils import get_qdrant_client
import logging

logger = logging.getLogger(__name__)


def get_question_embedding(question: str, model: str = "text-embedding-3-small") -> list:
    """
    generate question embedding with OpenAI
    """
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    response = openai_client.embeddings.create(
        input=[question],
        model=model
    )

    return response.data[0].embedding


def ensure_collection_exists(client: QdrantClient, collection_name: str, vector_size: int = 1536):
    """
    ensure collection exists, if not create it
    """
    try:
        # try to get collection info
        client.get_collection(collection_name)
    except Exception:
        # if collection not exists, create it
        from qdrant_client.http.models import VectorParams
        client.recreate_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=vector_size, distance="Cosine")
        )
        logger.info(f"Created collection: {collection_name}")


def rag_retrieve(question: str, metadata: Optional[dict] = None, top_k: int = 5, model: str = "text-embedding-3-small", include_qa_pairs: bool = True) -> list:
    """
    input: user question, optional metadata (room, ts), return count, model name, whether include historical qa pairs
    output: Qdrant retrieved most relevant fragment list
    """
    # 1. generate question embedding
    query_vector = get_question_embedding(question, model=model)

    # 2. connect Qdrant
    client = get_qdrant_client()

    # 3. build optional metadata filter
    qdrant_filter = None
    if metadata:
        qdrant_filter = Filter(
            must=[
                FieldCondition(key=k, match=MatchValue(value=v))
                for k, v in metadata.items()
            ]
        )

    all_results = []

    # 4. retrieve from static document collection
    try:
        # ensure iaq_data collection exists
        ensure_collection_exists(client, "iaq_data")

        hits = client.search(
            collection_name="iaq_data",
            query_vector=query_vector,
            limit=max(1, top_k // 2),
            query_filter=qdrant_filter
        )

        for hit in hits:
            all_results.append({
                "score": hit.score,
                "payload": hit.payload,
                "source": "static_doc"
            })
    except Exception as e:
        # do nothing
        pass

    # 5. retrieve from qa pairs collection (if enabled)
    if include_qa_pairs:
        try:
            # ensure qa_pairs collection exists
            ensure_collection_exists(client, "qa_pairs")

            qa_hits = client.search(
                collection_name="qa_pairs",
                query_vector=query_vector,
                limit=max(1, top_k // 2),
                score_threshold=0.7
            )

            for hit in qa_hits:
                # reformat qa pair payload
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
            logger.error(
                f"Error searching QA pairs (collection may not exist): {e}")

    # 6. sort by score and return top_k results
    all_results.sort(key=lambda x: x["score"], reverse=True)

    return all_results[:top_k]
