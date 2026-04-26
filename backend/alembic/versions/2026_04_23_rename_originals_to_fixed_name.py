"""rename uploaded originals to fixed name

Revision ID: f83a5d412c90
Revises: e7b2f3d58a41
Create Date: 2026-04-23

Move each stored upload from `{image_dir}/{original_name}` to
`{image_dir}/original{ext}`. This eliminates the collision where an upload
literally called `display.webp` or `thumb.webp` would overlap the generated
variants.

"""
from pathlib import Path
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

from app.config import settings

revision: str = 'f83a5d412c90'
down_revision: Union[str, Sequence[str], None] = 'e7b2f3d58a41'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    upload_dir = Path(settings.UPLOAD_DIR)
    conn = op.get_bind()
    rows = conn.execute(sa.text('SELECT image_dir, original_name FROM image'))
    for row in rows:
        folder = upload_dir / row.image_dir
        old = folder / row.original_name
        new = folder / f"original{Path(row.original_name).suffix.lower()}"
        if old == new:
            continue
        if not old.exists():
            continue
        if new.exists():
            continue
        old.rename(new)


def downgrade() -> None:
    upload_dir = Path(settings.UPLOAD_DIR)
    conn = op.get_bind()
    rows = conn.execute(sa.text('SELECT image_dir, original_name FROM image'))
    for row in rows:
        folder = upload_dir / row.image_dir
        new = folder / f"original{Path(row.original_name).suffix.lower()}"
        old = folder / row.original_name
        if new == old:
            continue
        if not new.exists():
            continue
        if old.exists():
            continue
        new.rename(old)
