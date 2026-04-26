from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.annotations.router import router as annotations_router
from app.auth.router import router as auth_router
from app.config import settings
from app.events.broadcaster import broadcaster
from app.events.router import router as events_router
from app.exports.router import router as exports_router
from app.images.router import router as images_router
from app.ocr.queue import start_pool, stop_pool
from app.ocr.router import router as ocr_router
from app.presence import service as presence_service
from app.presence.router import router as presence_router
from app.users.router import router as users_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await broadcaster.start(settings.REDIS_URL)
    await presence_service.start(settings.REDIS_URL)
    await start_pool()
    try:
        yield
    finally:
        await stop_pool()
        await presence_service.stop()
        await broadcaster.stop()


app = FastAPI(title="Paddle Annotation Tool", lifespan=lifespan)

app.include_router(auth_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(images_router, prefix="/api")
app.include_router(annotations_router, prefix="/api")
app.include_router(exports_router, prefix="/api")
app.include_router(ocr_router, prefix="/api")
app.include_router(presence_router, prefix="/api")
app.include_router(events_router, prefix="/api")
