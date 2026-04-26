import asyncio
import json
from collections.abc import AsyncGenerator
from dataclasses import dataclass

from redis.asyncio import Redis

from app.events.constants import CHANNEL


@dataclass
class Event:
    type: str
    data: dict


class EventBroadcaster:
    def __init__(self) -> None:
        self._queues: list[asyncio.Queue[Event | None]] = []
        self._redis: Redis | None = None
        self._listener_task: asyncio.Task | None = None

    async def start(self, redis_url: str, *, with_listener: bool = True) -> None:
        self._redis = Redis.from_url(redis_url, decode_responses=True)
        if with_listener:
            self._listener_task = asyncio.create_task(self._listen())

    async def stop(self) -> None:
        if self._listener_task:
            self._listener_task.cancel()
            try:
                await self._listener_task
            except asyncio.CancelledError:
                pass
            self._listener_task = None
        for q in self._queues:
            await q.put(None)
        if self._redis:
            await self._redis.aclose()
            self._redis = None

    async def _listen(self) -> None:
        assert self._redis is not None
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(CHANNEL)
        try:
            async for message in pubsub.listen():
                if message.get("type") != "message":
                    continue
                try:
                    payload = json.loads(message["data"])
                    event = Event(type=payload["type"], data=payload.get("data", {}))
                except (json.JSONDecodeError, KeyError):
                    continue
                for q in list(self._queues):
                    await q.put(event)
        finally:
            await pubsub.unsubscribe(CHANNEL)
            await pubsub.aclose()

    async def publish(self, event: Event) -> None:
        if self._redis is None:
            raise RuntimeError("EventBroadcaster not started — call start(redis_url) first")
        payload = json.dumps({"type": event.type, "data": event.data})
        await self._redis.publish(CHANNEL, payload)

    async def subscribe(self) -> AsyncGenerator[Event, None]:
        q: asyncio.Queue[Event | None] = asyncio.Queue()
        self._queues.append(q)
        try:
            while True:
                event = await q.get()
                if event is None:
                    break
                yield event
        finally:
            self._queues.remove(q)


broadcaster = EventBroadcaster()


