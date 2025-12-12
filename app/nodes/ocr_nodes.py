from app.models.state import BookState
from app.services.image_service import get_image_service
from app.utils.logging import get_logger

logger = get_logger(__name__)

async def ocr_node(state: BookState) -> BookState:
    image_path = state.image_path
    
    if not image_path:
        logger.warning("No image provided to OCR node")
        state.ocr_text = ""
        return state

    try:
        image_service = get_image_service()
        ocr_result = await image_service.ocr_from_path_async(image_path)
        
        state.ocr_text = ocr_result
        logger.info(f"OCR completed: {state.ocr_text[:50]}...")

    except Exception as e:
        logger.error(f"OCR failed: {str(e)}")
        state.ocr_text = ""

    return state