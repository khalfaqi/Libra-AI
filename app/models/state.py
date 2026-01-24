from typing import List, Optional, Literal, Annotated
from pydantic import BaseModel, Field

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

class BookState(BaseModel):
    
    messages: Annotated[List[BaseMessage], add_messages] = Field(default_factory=list)
    image_path: Optional[str] = None

    ocr_text: Optional[str] = ""

    next_step: Optional[Literal["recommendation_node", "general_node", "specific_node"]] = None

    answer: Optional[str] = None

    class Config:
        extra = "ignore"


