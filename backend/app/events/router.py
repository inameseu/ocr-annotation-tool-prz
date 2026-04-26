import asyncio
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.auth.dependencies import get_current_user
from app.events.broadcaster import Event, broadcaster
from app.events.constants import PING_INTERVAL

router = APIRouter(tags=["events"])


async def _sse_generator():
    queue: asyncio.Queue[Event | None] = asyncio.Queue()

    async def feed_events():
        async for event in broadcaster.subscribe():
            await queue.put(event)

    async def feed_pings():
        while True:
            await asyncio.sleep(PING_INTERVAL)
            await queue.put(Event(type="ping", data={}))

    event_task = asyncio.create_task(feed_events())
    ping_task = asyncio.create_task(feed_pings())

    try:
        while True:
            event = await queue.get()
            if event is None:
                break
            yield f"event: {event.type}\ndata: {json.dumps(event.data)}\n\n"
    finally:
        event_task.cancel()
        ping_task.cancel()


@router.get("/events", dependencies=[Depends(get_current_user)])
async def sse_events():
    return StreamingResponse(
        _sse_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
