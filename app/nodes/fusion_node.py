from app.models.state import BookState
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from app.utils.logging import get_logger

logger = get_logger(__name__)

async def fusion_node(state: BookState) -> dict:
    """
    Fusion node responsibility:
    - Detect whether OCR output exists in the conversation
    - Check if the user already asked a question
    - If only OCR exists, inject an implicit human question
    """

    # Safely copy messages from state
    messages = list(state.messages) if state.messages else []

    logger.info("Fusion node started")

    #  Check if OCR information exists (stored as SystemMessage)
    has_ocr = any(
        isinstance(m, SystemMessage) and "OCR Book Info:" in m.content
        for m in messages
    )

    #  Check if user already provided a question
    has_human_question = any(
        isinstance(m, HumanMessage)
        and isinstance(m.content, str)
        and m.content.strip()
        for m in messages
    )

    # If OCR exists but no user question, add an implicit question
    if has_ocr and not has_human_question:
        implicit_question = "Provide a short description about this book."

        last_message = messages[-1] if messages else None
        is_duplicate = (
            isinstance(last_message, HumanMessage)
            and last_message.content.strip() == implicit_question
        )

        if not is_duplicate:
            messages.append(HumanMessage(content=implicit_question))
            logger.info("Fusion: OCR detected without user question → implicit question added")
        else:
            logger.warning("Fusion: Implicit question already exists, skipped")
    else:
        logger.info(
            "Fusion: No action needed "
            f"(has_ocr={has_ocr}, has_human_question={has_human_question})"
        )

    # Minimal debug summary (no verbose printing)
    logger.debug(f"Fusion: Total messages after processing = {len(messages)}")

    # Optional: lightweight message flow overview
    message_flow = [
        "System" if isinstance(m, SystemMessage)
        else "Human" if isinstance(m, HumanMessage)
        else "AI" if isinstance(m, AIMessage)
        else "Other"
        for m in messages
    ]
    logger.debug(f"Fusion: Message flow = {' -> '.join(message_flow)}")

    logger.info("Fusion node completed")

    return {"messages": messages}