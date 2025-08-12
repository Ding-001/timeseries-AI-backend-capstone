"""
Application startup initialization
"""
from app.vectorstore.qdrant_utils import get_qdrant_client, create_collection
from qdrant_client.http.exceptions import UnexpectedResponse
import logging

logger = logging.getLogger(__name__)


def init_qdrant_collections():
    """
    Initialize Qdrant vector database collections on startup
    """
    try:
        client = get_qdrant_client()

        # Check if collection exists
        try:
            collection_info = client.get_collection("iaq_data")
            logger.info(
                f"Qdrant collection 'iaq_data' already exists with {collection_info.points_count} points")
        except UnexpectedResponse as e:
            if "doesn't exist" in str(e):
                # Create collection if it doesn't exist
                logger.info("Creating Qdrant collection 'iaq_data'...")
                create_collection(
                    client, collection_name="iaq_data", vector_size=1536)
                logger.info(
                    "Qdrant collection 'iaq_data' created successfully")
            else:
                raise e

    except Exception as e:
        logger.error(f"Failed to initialize Qdrant collections: {e}")
        # Don't fail startup if Qdrant is not available
        # The application can still work without RAG functionality
