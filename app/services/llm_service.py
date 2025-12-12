# llm_service.py
import backoff
from groq import AsyncGroq
from app.config.settings import settings
from app.utils.logging import get_logger

logger = get_logger(__name__)

class LLMService:
    def __init__(self):
        self.client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        self.model = settings.LLM_MODEL  

    @backoff.on_exception(backoff.expo, Exception, max_tries=3)
    async def generate_async(self, prompt: str) -> str:
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=settings.LLM_MAX_TOKENS
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise

# Singleton
_llm_service = None
def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service