from pymongo import MongoClient
from app.config.settings import settings

class VectorStoreService:
    def __init__(self):
        client = MongoClient(settings.MONGO_URI)
        db = client[settings.MONGO_DATABASE]
        self.collection = db[settings.MONGO_COLLECTION]

    async def search_book(self, embedding, top_k=3):
        pipeline = [
            {
                "$vectorSearch": {
                    "index": "vector_index",
                    "path": "embedding",
                    "queryVector": embedding,
                    "numCandidates": 50,
                    "limit": top_k
                }
            }
        ]

        results = list(self.collection.aggregate(pipeline))
        return results

_vector_service = None

def get_vector_service():
    global _vector_service
    if _vector_service is None:
        _vector_service = VectorStoreService()
    return _vector_service



