from app.prompts.book_available_prompts import BOOK_AVAILABLE_PROMPT
from app.prompts.book_not_available_prompts import BOOK_NOT_AVAILABLE_PROMPT
from app.prompts.recommendation_prompts import RECOMMENDATION_PROMPT
from app.prompts.recommendation_filter_prompts import RECOMMENDATION_FILTER_PROMPT, BOOK_CATEGORIES
from app.models.state import BookState
from app.services.llm_service import get_llm_service
from app.services.embedding_service import get_embedding_service
from app.utils.logging import get_logger
import json
from typing import List

logger = get_logger(__name__)

async def chat_node(state: BookState) -> BookState:
    """
    Simple chat node dengan 2 fungsi utama
    """
    question = state.question.lower().strip()
    
    # Handle recommendation (priority)
    if _is_recommendation_request(question):
        return await handle_recommendation(state)
    
    # Pilih fungsi berdasarkan ketersediaan buku
    if state.book_available and state.current_book:
        return await handle_book_available(state)
    else:
        return await handle_book_not_available(state)

async def handle_book_available(state: BookState) -> BookState:
    """
    Fungsi 1: Buku tersedia - jawab general + retrieval natural
    """
    llm_service = get_llm_service()
    book = state.current_book
    
    # Gunakan format() bukan substitute()
    prompt = BOOK_AVAILABLE_PROMPT.format(
        title=book.get('title', 'Unknown'),
        author=book.get('author', 'Unknown'),
        category=book.get('category', 'Unknown'),
        isbn=book.get('isbn', 'Unknown'),
        format=book.get('format', 'Unknown'),
        rating=book.get('book_depository_stars', 'Unknown'),
        location=book.get('location', 'Unknown'),
        question=state.question
    )
    
    answer = await llm_service.generate_async(prompt)
    state.answer = answer
    return state

async def handle_book_not_available(state: BookState) -> BookState:
    """
    Fungsi 2: Buku tidak tersedia - jawab general saja
    """
    llm_service = get_llm_service()
    question = state.question.lower().strip()
    
    # Deteksi pertanyaan spesifik
    if _is_specific_question(question):
        state.answer = "Unfortunately that book is not available in our library."
        return state
    
    # Untuk pertanyaan general, gunakan LLM
    prompt = BOOK_NOT_AVAILABLE_PROMPT.format(question=state.question)
    answer = await llm_service.generate_async(prompt)
    state.answer = answer
    return state

async def handle_recommendation(state: BookState) -> BookState:
    """
    Rekomendasi hanya dari buku yang tersedia di vector DB
    """
    try:
        # Extract filters
        filter_prompt = RECOMMENDATION_FILTER_PROMPT.format(
            categories=', '.join(BOOK_CATEGORIES),
            question=state.question
        )
        
        llm_service = get_llm_service()
        resp = await llm_service.generate_async(filter_prompt)
        filters = json.loads(resp)
    except Exception as e:
        logger.error(f"Failed to parse recommendation filters: {e}")
        filters = {"category": None, "min_rating": 4.0, "limit": 5}

    # Dapatkan rekomendasi
    recommendations = await _get_recommendations_from_db(state.question, filters)
    
    if not recommendations:
        state.answer = "Sorry, no suitable recommendations were found in our library."
        return state

    # Format response
    book_list = "\n".join([
        f"- {r.metadata.get('title', 'Unknown')} by {r.metadata.get('author', 'Unknown')} "
        f"(Rating: {r.metadata.get('book_depository_stars', 'N/A')})"
        for r in recommendations[:filters.get('limit', 5)]
    ])
    
    prompt = RECOMMENDATION_PROMPT.format(
        available_books=book_list,
        question=state.question
    )
    
    answer = await llm_service.generate_async(prompt)
    state.answer = answer
    return state

# Helper functions
def _is_recommendation_request(question: str) -> bool:
    keywords = ["recommend", "suggest", "recomendation", "suggestion", "similar"]
    return any(keyword in question for keyword in keywords)

def _is_specific_question(question: str) -> bool:
    specific_keywords = [
        "location", "isbn", "ratings", "rating", "locations", "shelf",
        "where is", "available", "stock", "format", "category"
    ]
    return any(keyword in question for keyword in specific_keywords)

async def _get_recommendations_from_db(question: str, filters: dict) -> List:
    """Dapatkan rekomendasi dari vector DB"""
    try:
        vector_store = get_embedding_service().get_vector_store()
        
        filter_query = {}
        if filters.get("category"):
            filter_query["category"] = filters["category"]
        if filters.get("min_rating"):
            filter_query["book_depository_stars"] = {"$gte": filters["min_rating"]}

        results = vector_store.similarity_search(
            query=question,
            k=50,
            filter=filter_query
        )

        return sorted(
            results,
            key=lambda x: float(x.metadata.get("book_depository_stars", 0)),
            reverse=True
        )
    except Exception as e:
        logger.error(f"Vector search failed: {e}")
        return []