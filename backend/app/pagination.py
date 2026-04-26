from typing import Annotated

from fastapi import Query
from pydantic import BaseModel

from app.config import settings


class PaginationParams(BaseModel):
    limit: int
    offset: int


async def pagination(
    limit: Annotated[int, Query(ge=1, le=settings.MAX_LIMIT)] = settings.DEFAULT_LIMIT,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PaginationParams:
    return PaginationParams(limit=limit, offset=offset)
