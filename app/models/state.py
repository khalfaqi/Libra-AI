#state.py
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

# === Input (e.g: Telegram, API) ===
class ChatRequest(BaseModel):
    question: Optional[str] = Field(None, description="User Question")
    image_path: Optional[str] = Field(None, description="Path file ")

# === Output ===
class ChatResponse(BaseModel):
    answer: str
    metadata: Dict[str, Any] = Field(default_factory=dict)

# === Internal State for graph workflow ===
class BookState(BaseModel):
    # Input
    question: Optional[str] = None
    image_path: Optional[str] = None  

    # Output OCR
    ocr_text: str = ""
    
    # Output from Correction
    corrected: Dict[str, str] = {"title": "", "author": "Unknown"} # Make sure dictionary

    # Output from Routing
    query_classification: str = ""

    # Output from Search
    current_book: Optional[Dict[str, Any]] = None # metadata book from vectordb
    
    # Output from Answer
    answer: str = ""
