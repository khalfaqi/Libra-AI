from app.models.state import BookState
from app.services.image_service import get_image_service
from app.services.llm_service import get_llm_service
from app.utils.logging import get_logger
from langchain_core.prompts import ChatPromptTemplate
from app.prompts.ocr_corrector import OCR_CORRECTION_PROMPT
from pydantic import BaseModel, Field
from typing import Optional
from langchain_core.messages import HumanMessage, SystemMessage

logger = get_logger(__name__)

class _OCRResult(BaseModel):
    """Structured OCR extraction result from LLM"""
    title: Optional[str] = Field(None, description="Book title")
    author: Optional[str] = Field(None, description="Author name")

async def input_node(state: BookState) -> dict:
    """
    Input node responsibility:
    - Handle raw user input (text or image)
    - Perform OCR if an image is provided
    - Normalize OCR output into a SystemMessage
    - Forward user message into the conversation
    """

    messages = list(state.messages) if state.messages else []
    logger.info("Input node started")

    #  Handle image-based input (OCR)
    if state.image_path:
        logger.info(f"Image detected: {state.image_path}")

        ocr_result = await get_image_service().ocr_from_path(state.image_path)
        raw_text = ocr_result.text

        if raw_text:
            logger.debug(f"OCR raw text length: {len(raw_text)}")

            # Process OCR text using LLM for structured correction
            prompt = ChatPromptTemplate.from_template(OCR_CORRECTION_PROMPT)
            chain = prompt | get_llm_service().llm.with_structured_output(_OCRResult)
            result = await chain.ainvoke({"input_text": raw_text})

            logger.info(
                "OCR processed | "
                f"Title={result.title or 'N/A'}, "
                f"Author={result.author or 'N/A'}"
            )

            # Build OCR system message
            ocr_parts = []
            if result.title:
                ocr_parts.append(f"Title: '{result.title}'")
            if result.author:
                ocr_parts.append(f"Author: '{result.author}'")

            if ocr_parts:
                ocr_message = " | ".join(ocr_parts)

                # Prevent duplicate OCR system messages
                has_existing_ocr = any(
                    isinstance(m, SystemMessage) and "OCR Book Info:" in m.content
                    for m in messages
                )

                if not has_existing_ocr:
                    messages.append(
                        SystemMessage(content=f"OCR Book Info: {ocr_message}")
                    )
                    logger.info("OCR system message added to conversation")
                else:
                    logger.warning("OCR system message already exists, skipped")
        else:
            logger.warning("OCR returned empty text")
    else:
        logger.debug("No image path provided")

    #  Forward user message into the conversation
    if state.messages:
        last_message = state.messages[-1]

        user_text = (
            last_message.content
            if isinstance(last_message, HumanMessage)
            else str(last_message.content)
        )

        messages.append(HumanMessage(content=user_text))
        logger.debug(f"User message forwarded: {user_text[:100]}")

    logger.info(f"Input node completed | Total messages: {len(messages)}")

    return {
        "messages": messages
    }
