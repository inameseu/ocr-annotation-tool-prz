from pydantic_settings import BaseSettings


class OcrConfig(BaseSettings):
    OCR_MIN_CONFIDENCE: float = 0.5
    OCR_LANG: str = "en"
    OCR_MODEL_VARIANT: str = "mobile"  # "mobile" or "server"

    model_config = {"env_file": ".env", "extra": "ignore"}


ocr_settings = OcrConfig()
