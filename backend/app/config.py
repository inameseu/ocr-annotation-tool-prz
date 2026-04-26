from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ENVIRONMENT: str = ""
    DATABASE_URL: str = ""
    UPLOAD_DIR: Path = Path(__file__).resolve().parent.parent / "data" / "images"
    ALLOWED_MIME_TYPES: set[str] = {"image/jpeg", "image/png", "image/webp", "image/tiff", "image/avif"}
    MAX_FILE_SIZE: int = 50 * 1024 * 1024  # 50 MB
    DEFAULT_LIMIT: int = 20
    MAX_LIMIT: int = 100

    # Auth / JWT
    JWT_SECRET: str = ""
    JWT_ALG: str = "HS256"
    JWT_EXP_MINUTES: int = 60 * 24 * 7  # 7 days
    MAGIC_LINK_EXP_MINUTES: int = 15
    APP_URL: str = ""

    # Redis / worker queue
    REDIS_URL: str = ""
    OCR_WORKER_CONCURRENCY: int = 1

    # SMTP (Gmail)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = ""

    model_config = {"env_file": (".env", ".env.local"), "extra": "ignore"}


settings = Settings()
