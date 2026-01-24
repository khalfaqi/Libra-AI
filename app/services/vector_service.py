from pymongo import MongoClient
from app.utils.logging import get_logger
from app.config.settings import settings
from langchain_huggingface import HuggingFaceEmbeddings
from langchain.schema import Document
from langchain_community.vectorstores import MongoDBAtlasVectorSearch

logger = get_logger(__name__)

class VectorStoreService:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name=settings.EMBEDDING_MODEL
        )

        client = MongoClient(settings.MONGO_URI)
        self.collection = client[settings.MONGO_DATABASE][settings.MONGO_COLLECTION]

        self.vectorstore = MongoDBAtlasVectorSearch(
            collection=self.collection,
            embedding=self.embeddings,
            index_name=settings.VECTOR_INDEX_NAME  
        )

    async def asimilarity_search(self, query_text: str, top_k: int = 5):
        """
        Async wrapper for vector similarity search.
        """
        if not query_text:
            return []
            
        # Use LangChain's async implementation
        results = await self.vectorstore.asimilarity_search(query_text, k=top_k)
        return results

    async def search_books_keyword(self, keyword: str, limit: int = 3):
        if not keyword:
            return []

        pipeline = [
            {
                "$search": {
                    "index": settings.SEARCH_INDEX_NAME,
                    "compound": {
                        "should": [
                            {
                                "text": {
                                    "query": keyword,
                                    "path": "title",
                                    "score": {"boost": {"value": 3}}
                                }
                            },
                            {
                                "text": {
                                    "query": keyword,
                                    "path": "author"
                                }
                            },
                            {
                                "text": {
                                    "query": keyword,
                                    "path": "category"
                                }
                            }
                        ],
                        "minimumShouldMatch": 1
                    }
                }
            },
            { "$limit": limit }
        ]

        results = list(self.collection.aggregate(pipeline))

        documents = []
        for doc in results:
            documents.append(
                Document(
                    page_content=doc.get("title", ""),
                    metadata={
                        "author": doc.get("author"),
                        "location": doc.get("location"),
                        "score": doc.get("score")
                    }
                )
            )

        return documents

# Singleton instance management
_vector_service = None

def get_vector_service():
    global _vector_service
    if _vector_service is None:
        _vector_service = VectorStoreService()
    return _vector_service
