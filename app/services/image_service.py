import asyncio
import backoff
import cv2
import easyocr
from typing import List, Dict, Any, Optional
from app.config.settings import settings
from app.utils.logging import get_logger
import os

logger = get_logger(__name__)

class ImageService:
    def __init__(self):
        self.ocr_languages = settings.OCR_LANGUAGES
        self._reader = None  # Lazy load

    @property
    def reader(self):
        """Lazy load OCR reader"""
        if self._reader is None:
            logger.info(f"Loading OCR reader with languages: {self.ocr_languages}")
            self._reader = easyocr.Reader(
                self.ocr_languages, 
                gpu=False,  # Gunakan False untuk resource rendah
                verbose=False  # Matikan log berlebihan
            )
        return self._reader

    @backoff.on_exception(backoff.expo, Exception, max_tries=3)
    async def ocr_from_path_async(self, image_path: str) -> Dict[str, Any]:
        """
        Perform OCR on image file path
        """
        try:
            # Load and enhance image
            enhanced_img = await self._preprocess_image_async(image_path)
            if enhanced_img is None:
                return {"text": "", "details": []}

            # Perform OCR
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None, 
                lambda: self.reader.readtext(enhanced_img, detail=1)
            )

            # Format results
            ocr_text = " ".join([res[1] for res in results if res[2] > 0.1])  # Filter low confidence
            ocr_details = [
                {"text": res[1], "confidence": res[2], "bbox": res[0]}
                for res in results if res[2] > 0.1
            ]

            logger.info(f"OCR completed for {image_path}, extracted: {ocr_text[:50]}...")
            return {"text": ocr_text, "details": ocr_details}

        except Exception as e:
            logger.error(f"OCR failed for {image_path}: {str(e)}")
            raise

    @backoff.on_exception(backoff.expo, Exception, max_tries=3)
    async def ocr_from_bytes_async(self, image_bytes: bytes) -> Dict[str, Any]:
        """
        Perform OCR on image bytes (for file upload)
        """
        try:
            import numpy as np
            
            # Convert bytes to numpy array
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_GRAYSCALE)
            
            if img is None:
                logger.error("Failed to decode image bytes")
                return {"text": "", "details": []}

            # Enhance image
            enhanced_img = self._enhance_image(img)

            # Perform OCR
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None,
                lambda: self.reader.readtext(enhanced_img, detail=1)
            )

            # Format results
            ocr_text = " ".join([res[1] for res in results if res[2] > 0.1])
            ocr_details = [
                {"text": res[1], "confidence": res[2], "bbox": res[0]}
                for res in results if res[2] > 0.1
            ]

            logger.info(f"OCR completed from bytes, extracted: {ocr_text[:50]}...")
            return {"text": ocr_text, "details": ocr_details}

        except Exception as e:
            logger.error(f"OCR from bytes failed: {str(e)}")
            raise

    async def _preprocess_image_async(self, image_path: str) -> Optional[Any]:
        """
        Load and enhance image for OCR
        """
        try:
            img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
            if img is None:
                logger.error(f"Failed to load image: {image_path}")
                return None
            
            return self._enhance_image(img)
        except Exception as e:
            logger.error(f"Image preprocessing failed: {str(e)}")
            return None

    def _enhance_image(self, img) -> Any:
        """
        Enhance image quality for better OCR
        """
        try:
            # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(img)
            return enhanced
        except Exception as e:
            logger.error(f"Image enhancement failed: {str(e)}")
            return img  # Return original if enhancement fails

    def validate_image_format(self, file_path: str) -> bool:
        """
        Validate if file is a valid image format
        """
        valid_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}
        _, ext = os.path.splitext(file_path.lower())
        return ext in valid_extensions

# Singleton instance
_image_service = None

def get_image_service() -> ImageService:
    global _image_service
    if _image_service is None:
        _image_service = ImageService()
    return _image_service