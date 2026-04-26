from app.exceptions import NotFound
from fastapi import HTTPException, status


class OcrJobNotFound(NotFound):
    def __init__(self):
        super().__init__(detail="OCR job not found")


class OcrUnavailable(HTTPException):
    def __init__(self, detail: str = "PaddleOCR is not installed. Install paddlepaddle and paddleocr."):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )
