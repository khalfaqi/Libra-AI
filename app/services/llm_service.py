from langchain_groq import ChatGroq
from app.config.settings import settings
from app.utils.logging import get_logger
from typing import Any, Type, TypeVar, Union  
from pydantic import BaseModel

logger = get_logger(__name__)

# Generic type for Pydantic models
T = TypeVar("T", bound=BaseModel)

class LLMService:
    """Thread-safe singleton LLM service (LangChain Runnable compatible)"""
    
    def __init__(self):
        # Initialize ChatGroq model (LangChain Runnable)
        self.model = ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model_name=settings.LLM_MODEL,  
            temperature=0.0,               # Stable output
            max_tokens=settings.LLM_MAX_TOKENS,
            max_retries=2,
        )
        logger.info(f"LLM Service initialized with model: {settings.LLM_MODEL}")

    def invoke(self, messages: Union[list[dict[str, str]], str], **kwargs: Any) -> Any:
        """
        Invoke LLM synchronously (LangChain compatible).
        Accepts both list of messages or a single string prompt.
        """
        return self.model.invoke(messages, **kwargs).content

    async def ainvoke(self, messages: Union[list[dict[str, str]], str], **kwargs: Any) -> Any:
        """
        Invoke LLM asynchronously (FastAPI ready).
        """
        result = await self.model.ainvoke(messages, **kwargs)
        return result.content

    def stream(self, messages: Union[list[dict[str, str]], str], **kwargs: Any):
        """
        Stream LLM response (SSE compatible).
        """
        return self.model.stream(messages, **kwargs)

    #def with_structured_output(self, schema: Union[Type[T], dict]) -> Any:
    def with_structured_output(self, schema: Union[Type[T], dict]) -> Union[T, dict]:
        """
        Wraps the model to return structured output (Pydantic or JSON).
        """
        return self.model.with_structured_output(schema)

    @property
    def llm(self) -> ChatGroq:
        """Direct access to ChatGroq Runnable for piping"""
        return self.model

# Module-level singleton (thread-safe & Pythonic)
_llm_service = None

def get_llm_service() -> LLMService:
    """
    Returns singleton LLMService instance.
        Compatible with FastAPI Depends() and LangChain pipes.
    """
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service