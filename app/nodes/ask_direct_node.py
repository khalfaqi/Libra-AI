from app.models.state import BookState
from app.utils.logging import get_logger
from langgraph.graph import END

logger = get_logger(__name__)

async def ask_direct_node(state: BookState):
    if state.question:
        logger.info(f"Direct Question received: {state.question[:50]}...")
    else:
        logger.warning("Direct Question is empty")
        state.answer = "I didn't receive any question"
    return state
