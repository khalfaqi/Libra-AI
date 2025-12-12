# main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.models.state import ChatRequest, ChatResponse, BookState
from app.graph.workflow import build_graph
from app.utils.logging import get_logger
import time
import os  

app = FastAPI(title="Library Assistant", version="2.0.0")
logger = get_logger(__name__)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.post("/ask", response_model=ChatResponse)
async def ask_book(request: ChatRequest):  
    start_time = time.time()

    try:
        if not request.question and not request.image_path:
            raise HTTPException(
                status_code=400,
                detail="Please provide a question or upload a book cover image."
            )

        if request.image_path and not os.path.exists(request.image_path):
            raise HTTPException(status_code=400, detail="Image file not found.")

        initial_state = BookState(
            question=request.question or "",
            image_path=request.image_path or ""
        )

        graph = build_graph()

        final_state = await graph.ainvoke(initial_state.dict())

        # Pastikan final_state adalah BookState atau dict yang valid
        if isinstance(final_state, BookState):
            answer = final_state.answer or "Sorry, I cannot answer that."
            metadata = final_state.metadata or {}
        elif isinstance(final_state, dict):
            answer = final_state.get("answer", "Sorry, I cannot answer that.")
            metadata = final_state.get("metadata", {})
        else:
            logger.error(f"Unexpected type from graph.ainvoke: {type(final_state)} = {final_state}")
            answer = "Sorry, an unexpected error occurred during processing."
            metadata = {}

        if request.image_path and os.path.exists(request.image_path):
            try:
                os.remove(request.image_path)
            except Exception as e:
                logger.warning(f"Failed to delete temporary file: {e}")

        # Hapus baris berikut karena metrics dihapus
        # REQUEST_COUNT.inc()
        # REQUEST_DURATION.observe(time.time() - start_time)
        logger.info("Request completed", extra={
            "duration": time.time() - start_time,
            "has_image": bool(request.image_path),
            "has_question": bool(request.question)
        })

        return ChatResponse(answer=answer, metadata=metadata)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Request failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error.")

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": time.time()}