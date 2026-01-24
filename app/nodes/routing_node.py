from typing import Literal
from app.models.state import BookState
from app.utils.logging import get_logger
from app.services.llm_service import get_llm_service
from app.prompts.internt_classifier import INTENT_CLASSIFIER_PROMPT
from langchain.schema import HumanMessage, SystemMessage
from app.utils.logging import get_logger
from app.models.state import BookState
from pydantic import BaseModel, Field

logger = get_logger(__name__)

class _RouteDecision(BaseModel):
    """Determine the user's intent to route to the correct worker node."""
    target_node: Literal["recommendation_node", "general_node", "specific_node"] = Field(
        description="The node that should handle the user's request."
    )
    reasoning: str = Field(
        description="Brief explanation of why this route was chosen"
    )  

async def router_node(state: BookState) -> dict:
    """
    Routes based on:
    - Last HumanMessage (intent)
    - Optional OCR context from SystemMessage
    """
    try:
        messages = state.messages or []
        logger.info(f"router_start | messages_count={len(messages)}")
        print(f"\n📝 router_node: Total messages in state: {len(messages)}")
        for i, m in enumerate(messages):
            print(f"  Message {i}: {type(m).__name__} | {getattr(m, 'content', None)}")

        # Valid last HumanMessage 
        last_human = next(
            (m for m in reversed(messages) if isinstance(m, HumanMessage) and m.content.strip()),
            None
        )
        print(f"💬 router_node: last_human = {getattr(last_human, 'content', None)}")
        if not last_human:
            logger.warning("router_no_human_message")
            return {"next_step": "general_node"}

        # take OCR context if exists
        ocr_context = next(
            (m.content for m in messages if isinstance(m, SystemMessage) and "OCR Book Info:" in m.content),
            None
        )
        print(f"📷 router_node: OCR context = {ocr_context}")

       
        classifier_messages = [SystemMessage(content=INTENT_CLASSIFIER_PROMPT)]
        if ocr_context:
            classifier_messages.append(SystemMessage(content=f"Context from image: {ocr_context}"))
        classifier_messages.append(last_human)

        
        print(f"🧠 router_node: classifier_messages to LLM:")
        for i, m in enumerate(classifier_messages):
            print(f"  Msg {i}: {type(m).__name__} | {getattr(m, 'content', None)}")

        
        llm = get_llm_service().llm.with_structured_output(_RouteDecision)
        decision: _RouteDecision = await llm.ainvoke(classifier_messages)

        print(f"✅ router_node: LLM decision -> target_node: {decision.target_node}, reasoning: {decision.reasoning}")
        logger.info(f"router_decision | target_node={decision.target_node} | reasoning={decision.reasoning}")

        return {"next_step": decision.target_node}

    except Exception as e:
        logger.exception("router_exception", error=str(e))
        print(f"❌ router_node: Exception occurred: {e}")
        return {"next_step": "general_node"}


