from qdrant_client import QdrantClient
from qdrant_client.http.models import VectorParams


def get_qdrant_client(host="qdrant", port=6333):
    """
    获取Qdrant客户端。host="qdrant" 适用于docker-compose环境。
    """
    return QdrantClient(host=host, port=port)


def create_collection(client, collection_name="iaq_data", vector_size=1536):
    """
    创建Qdrant的collection（向量库）。
    """
    client.recreate_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(size=vector_size, distance="Cosine")
    )
