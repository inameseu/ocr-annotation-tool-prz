"""add file_hash to image

Revision ID: febd1b65b03d
Revises: 07a2ddca6e9d
Create Date: 2026-03-26 21:44:50.443796

"""
import hashlib
from pathlib import Path
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'febd1b65b03d'
down_revision: Union[str, Sequence[str], None] = '07a2ddca6e9d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "images"


def upgrade() -> None:
    op.add_column('image', sa.Column('file_hash', sa.String(length=128), nullable=True))

    # Backfill hashes for existing rows
    conn = op.get_bind()
    rows = conn.execute(sa.text('SELECT id, image_dir, original_name FROM image'))
    for row in rows:
        file_path = UPLOAD_DIR / row.image_dir / row.original_name
        if file_path.exists():
            file_hash = hashlib.blake2b(file_path.read_bytes(), digest_size=32).hexdigest()
        else:
            file_hash = hashlib.blake2b(f"missing-{row.id}".encode(), digest_size=32).hexdigest()
        conn.execute(
            sa.text('UPDATE image SET file_hash = :hash WHERE id = :id'),
            {"hash": file_hash, "id": row.id},
        )

    op.alter_column('image', 'file_hash', nullable=False)
    op.create_unique_constraint(op.f('image_file_hash_key'), 'image', ['file_hash'])


def downgrade() -> None:
    op.drop_constraint(op.f('image_file_hash_key'), 'image', type_='unique')
    op.drop_column('image', 'file_hash')
