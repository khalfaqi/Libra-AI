import asyncio
import backoff
import cv2
import easyocr
import numpy as np
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from app.config.settings import settings
from app.utils.logging import get_logger
import os


logger = get_logger(__name__)

@dataclass
class OCRResult:
    """Structured OCR result with text and detailed detections."""
    text: str
    details: List[Dict[str, Any]]

class ImageService:
    """OCR service with image preprocessing and async processing."""
    
    CONFIDENCE_THRESHOLD = 0.1
    VALID_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}
    
    def __init__(self):
        self.ocr_languages = settings.OCR_LANGUAGES
        self._reader: Optional[easyocr.Reader] = None
        self._clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))

    @property
    def reader(self) -> easyocr.Reader:
        """Lazy load OCR reader."""
        if self._reader is None:
            logger.info(f"Loading OCR reader with languages: {self.ocr_languages}")
            self._reader = easyocr.Reader(
                self.ocr_languages, 
                gpu=False,
                verbose=False
            )
        return self._reader

    def _preprocess_image(self, img_path: str) -> Optional[np.ndarray]:
        """Load and preprocess image with CLAHE enhancement."""
        img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            logger.error(f"Failed to load image: {img_path}")
            return None
        
        return self._enhance_image(img)

    def _preprocess_bytes(self, image_bytes: bytes) -> Optional[np.ndarray]:
        """Decode and preprocess image bytes with CLAHE enhancement."""
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_GRAYSCALE)
        if img is None:
            logger.error("Failed to decode image bytes")
            return None
        
        return self._enhance_image(img)

    def _enhance_image(self, img: np.ndarray) -> np.ndarray:
        """Apply CLAHE enhancement for better OCR accuracy."""
        try:
            enhanced = self._clahe.apply(img)
            return enhanced
        except Exception as e:
            logger.error(f"Image enhancement failed: {str(e)}")
            return img  # Fallback to original

    def _extract_text(self, ocr_results: List) -> OCRResult:
        """Extract and filter OCR results by confidence threshold."""
        filtered = [res for res in ocr_results if res[2] > self.CONFIDENCE_THRESHOLD]
        text = " ".join(res[1] for res in filtered)
        details = [
            {"text": res[1], "confidence": res[2], "bbox": res[0]}
            for res in filtered
        ]
        return OCRResult(text=text, details=details)

    @backoff.on_exception(backoff.expo, Exception, max_tries=3)
    async def ocr_from_path(self, image_path: str) -> OCRResult: #from file path
        """Perform OCR on image file path asynchronously."""
        if not self._validate_image(image_path):
            return OCRResult(text="", details=[])
        
        enhanced_img = self._preprocess_image(image_path)
        if enhanced_img is None:
            return OCRResult(text="", details=[])

        results = await self._run_ocr(enhanced_img)
        ocr_result = self._extract_text(results)
        
        logger.info(f"OCR completed for {image_path}, extracted: {ocr_result.text[:50]}...")
        return ocr_result

    @backoff.on_exception(backoff.expo, Exception, max_tries=3)
    async def ocr_from_bytes(self, image_bytes: bytes) -> OCRResult: #from HTTP request
        """Perform OCR on image bytes asynchronously."""
        enhanced_img = self._preprocess_bytes(image_bytes)
        if enhanced_img is None:
            return OCRResult(text="", details=[])

        results = await self._run_ocr(enhanced_img)
        ocr_result = self._extract_text(results)
        
        logger.info(f"OCR completed from bytes, extracted: {ocr_result.text[:50]}...")
        return ocr_result

    async def _run_ocr(self, image: np.ndarray) -> List:
        """Run OCR in thread pool executor."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.reader.readtext(image, detail=1)
        )

    def _validate_image(self, file_path: str) -> bool:
        """Validate image file extension."""
        _, ext = os.path.splitext(file_path.lower())
        return ext in self.VALID_EXTENSIONS

# Singleton factory
def get_image_service() -> ImageService:
    """Get singleton ImageService instance."""
    if not hasattr(get_image_service, "_instance"):
        get_image_service._instance = ImageService()
    return get_image_service._instance
