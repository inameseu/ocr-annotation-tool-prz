from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.database import get_session
from app.exports import service
from app.exports.schemas import ExportRequest

router = APIRouter(
    prefix="/exports",
    tags=["exports"],
    dependencies=[Depends(get_current_user)],
)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.post(
    "",
    response_class=Response,
    responses={200: {"content": {"application/zip": {}}}},
)
async def create_export(body: ExportRequest, session: SessionDep) -> Response:
    data = await service.build_export_zip(session, body)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return Response(
        content=data,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="export-{stamp}.zip"',
        },
    )
