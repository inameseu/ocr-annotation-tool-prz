"""add thumb_ready to image

Revision ID: a3f1c8e92b74
Revises: 07a2ddca6e9d
Create Date: 2026-04-22

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'a3f1c8e92b74'
down_revision: Union[str, Sequence[str], None] = 'febd1b65b03d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'image',
        sa.Column('thumb_ready', sa.Boolean(), nullable=False, server_default='false'),
    )


def downgrade() -> None:
    op.drop_column('image', 'thumb_ready')
