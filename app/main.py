import base64
import os
import tempfile
import uuid
import uvicorn
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional

# --- LANGCHAIN / LANGGRAPH IMPORTS ---
from langchain_core.messages import HumanMessage, AIMessage
import logging
from app.graph.workflow import build_graph

# --- LOGGER SETUP ---
# Configure basic logging for backend service
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Build LangGraph workflow once at startup
book_graph = build_graph()

# Initialize FastAPI application
app = FastAPI(title="Book Management AI Agent")

# --- Pydantic Models for API ---

class ChatRequest(BaseModel):
    """
    Incoming request schema from client (Telegram / frontend).
    Supports optional text question and optional image input.
    """
    question: Optional[str] = None
    image_base64: Optional[str] = Field(
        None,
        description="Base64 encoded image string"
    )
    thread_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Session ID for conversation memory"
    )

class ChatResponse(BaseModel):
    """
    Response schema returned to the client.
    """
    answer: str
    thread_id: str

# --- Helper: Base64 to Temporary File ---

def save_base64_image(b64_string: str) -> str:
    """
    Decode a Base64-encoded image and save it as a temporary file.
    Returns the file path if successful.
    """
    try:
        # Remove data URI header if present (e.g., "data:image/jpeg;base64,")
        if "," in b64_string:
            b64_string = b64_string.split(",")[1]
        
        image_data = base64.b64decode(b64_string)
        
        # Create a temporary file that will be deleted manually later
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp_file:
            tmp_file.write(image_data)
            return tmp_file.name
    except Exception as e:
        logger.error(f"Error saving base64 image: {e}")
        return None

def cleanup_file(path: str):
    """
    Remove temporary files created during request processing.
    Executed as a background task.
    """
    if path and os.path.exists(path):
        os.remove(path)
        logger.info(f"Cleaned up temp file: {path}")

# --- API Endpoint ---

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest, background_tasks: BackgroundTasks):
    """
    Main chat endpoint:
    - Accepts text and/or image input
    - Runs LangGraph workflow
    - Returns the final AI-generated response
    """
    
    image_temp_path = None
    
    # Handle image input if provided
    if request.image_base64:
        image_temp_path = save_base64_image(request.image_base64)
        if not image_temp_path:
            raise HTTPException(
                status_code=400,
                detail="Invalid Base64 image data"
            )
        
        # Schedule temporary file cleanup after response
        background_tasks.add_task(cleanup_file, image_temp_path)

    # LangGraph configuration for session-based memory
    config = {"configurable": {"thread_id": request.thread_id}}
    
    # Prepare initial messages for the graph
    initial_messages = []

    if request.question:
        initial_messages.append(
            HumanMessage(content=str(request.question))
        )

    # Initial graph input state
    initial_inputs = {
        "messages": initial_messages,
        "image_path": image_temp_path,
    }
    
    logger.info(
        f"FASTAPI_RAW_REQUEST | question={request.question} | has_image={bool(request.image_base64)}"
    )

    try:
        # Invoke LangGraph asynchronously
        result = await book_graph.ainvoke(
            initial_inputs,
            config=config
        )
    
        final_answer = ""
        messages = result.get("messages", [])

        # Retrieve the last AI message from the graph output
        last_ai = next(
            (m for m in reversed(messages) if isinstance(m, AIMessage)),
            None
        )

        if last_ai:
            final_answer = last_ai.content

        # Fallback if no AI response is found
        if not final_answer:
            final_answer = "No response generated."

        logger.info(
            f"FASTAPI_RESPONSE | answer_len={len(final_answer)} | thread_id={request.thread_id}"
        )

        return ChatResponse(
            answer=final_answer,
            thread_id=request.thread_id
        )

    except Exception as e:
        # Catch and log unexpected graph execution errors
        logger.error(f"Error processing graph: {e}")
        if image_temp_path:
            cleanup_file(image_temp_path)
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

# --- Application Entrypoint ---

if __name__ == "__main__":
    # Run FastAPI app with Uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
