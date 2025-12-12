from app.models.state import BookState
from app.services.embedding_service import get_embedding_service
from app.services.vector_service import get_vector_service
from app.utils.logging import get_logger

logger = get_logger(__name__)

async def search_node(state: BookState) -> BookState:
    search_query = state.corrected.get("title") or state.question
    if not search_query:
        logger
    
