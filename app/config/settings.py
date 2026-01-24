from pydantic_settings import BaseSettings
from pathlib import Path

ROOT_DIR = Path(__file__).parent.parent.parent  
ENV_FILE = ROOT_DIR / ".env"

class Settings(BaseSettings):
    # LLM
    GROQ_API_KEY: str
    LLM_MODEL: str = "llama-3.3-70b-versatile"
    LLM_MAX_TOKENS: int = 200

    # MongoDB
    MONGO_URI: str  
    MONGO_DATABASE: str = "library"  
    MONGO_COLLECTION: str = "book_library"  
    VECTOR_INDEX_NAME: str = "vector_index"
    SEARCH_INDEX_NAME: str = "library_index"  #search index 

    # Embeddings
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"

    # OCR
    OCR_LANGUAGES: list = ["en"]

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    DEBUG: bool = False

    # Telegram
    TELEGRAM_BOT_TOKEN: str 

    class Config:
        env_file = ENV_FILE

settings = Settings()