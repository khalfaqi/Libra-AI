from app.models.state import BookState
from app.services.llm_service import get_llm_service
from app.utils.logging import get_logger
from langchain_core.messages import AIMessage, SystemMessage

logger = get_logger(__name__)

async def general_node(state: BookState) -> dict:
    try:
        logger.info("general_node_start")

        llm = get_llm_service().llm

        general_prompt = """
        You are a friendly library assistant.

        Rules:
        - Answer naturally like a human.
        - Keep responses short (1–2 sentences).
        - Be clear, polite, and helpful.
        - Do not overexplain.
        - Do not repeat the user's question.

        If the question is about books, respond in a casual and informative way.
        """

        messages = [SystemMessage(content=general_prompt)] + state.messages

        response = await llm.ainvoke(messages)
        logger.info("general_node_complete", response_len=len(response.content))

        return {
            "messages": [AIMessage(content=response.content)],
            "next_step": None
        }

    except Exception as e:
        logger.exception("general_node_exception", error=str(e))
        return {
            "messages": [AIMessage(content="Sorry, something went wrong.")]
        }



