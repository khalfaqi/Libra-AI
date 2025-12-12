from app.models.state import BookState
from app.services.llm_service import get_llm_service
from app.utils.logging import get_logger
from langchain_core.prompts import ChatPromptTemplate
import re
import json

logger = get_logger(__name__)

async def correction_node(state: BookState) -> BookState:
    ocr_text = state.ocr_text
    
    # Jika tidak ada OCR text, lewati
    if not ocr_text.strip():
        logger.warning("No OCR text to correct")
        state.corrected = {"title": "", "author": "Unknown"}
        return state

    llm_service = get_llm_service()

    examples = [
        {"ocr": "to kil a mokin bird harper lee",
         "json": {"title": "To Kill a Mockingbird", "author": "Harper Lee"}},
        {"ocr": "the grat gatsbi f scot fitzgerld",
         "json": {"title": "The Great Gatsby", "author": "F. Scott Fitzgerald"}},
        {"ocr": "the haunt of hill hou shirly jacksn",
         "json": {"title": "The Haunting of Hill House", "author": "Shirley Jackson"}},
        {"ocr": "this is to hu adam going",
         "json": {"title": "This Is Going to Hurt", "author": "Adam Kay"}},
        {"ocr": "harry pott an th phi stone jk rowlin",
         "json": {"title": "Harry Potter and the Philosopher's Stone", "author": "J.K. Rowling"}},
        {"ocr": "pride an prejuce jane asten",
         "json": {"title": "Pride and Prejudice", "author": "Jane Austen"}},
        {"ocr": "198 for g orwell",
         "json": {"title": "1984", "author": "George Orwell"}},
        {"ocr": "the cath in the hat dr seus",
         "json": {"title": "The Cat in the Hat", "author": "Dr. Seuss"}},
        {"ocr": "lord of th flies william goldn",
         "json": {"title": "Lord of the Flies", "author": "William Golding"}},
        {"ocr": "the cronicl of narna cs lews",
         "json": {"title": "The Chronicles of Narnia", "author": "C.S. Lewis"}},
    ]
    
    examples_str = "\n".join([f"OCR: {ex['ocr']} -> JSON: {ex['json']}" for ex in examples])

    prompt = ChatPromptTemplate.from_template("""
    You are a text correction assistant specialized in fixing OCR errors for book titles and authors.

    Examples:
    {examples}

    OCR text: {ocr_text}

    Return ONLY JSON:
    {{ "title": "...", "author": "..." }}
    """)

    try:
        # Format prompt
        formatted_prompt = prompt.format(examples=examples_str, ocr_text=ocr_text)
        
        # Generate response
        response_content = await llm_service.generate_async(formatted_prompt)
        
        # Extract JSON from response
        json_match = re.search(r"\{.*\}", response_content.strip(), re.DOTALL)
        if json_match:
            corrected = json.loads(json_match.group(0))
        else:
            # Fallback jika tidak ada JSON
            corrected = {"title": ocr_text, "author": "Unknown"}
            
        state.corrected = corrected
        logger.info(f"Correction completed: {corrected}")

    except Exception as e:
        logger.error(f"Correction failed: {str(e)}")
        state.corrected = {"title": ocr_text, "author": "Unknown"}

    return state