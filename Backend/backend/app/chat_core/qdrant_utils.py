from qdrant_client import QdrantClient
from qdrant_client.http.models import VectorParams


def get_qdrant_client(host="qdrant", port=6333):
    """
    get Qdrant client
    host="qdrant" is for docker-compose environment
    """
    return QdrantClient(host=host, port=port)


def create_collection(client, collection_name="iaq_data", vector_size=1536):
    """
    create Qdrant collection (vector database)
    """
    client.recreate_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(size=vector_size, distance="Cosine")
    )
