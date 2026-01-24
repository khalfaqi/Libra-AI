from app.config.settings import settings
from sentence_transformers import SentenceTransformer
from typing import List

class EmbeddingService:
    def __init__(self):
        # Load sentence-transformer model (pooling already included)
        self.model = SentenceTransformer(settings.EMBEDDING_MODEL)

    async def embed_query(self, text: str) -> List[float]:
        """
        Generate a sentence embedding for a single input text.

        Args:
            text (str): Input text to be embedded.

        Returns:
            List[float]: Sentence-level embedding vector.
        """
        embedding = self.model.encode(
            text,
            normalize_embeddings=True  # recommended for cosine similarity
        )
        return embedding.tolist()

_embedding_service = None

def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
