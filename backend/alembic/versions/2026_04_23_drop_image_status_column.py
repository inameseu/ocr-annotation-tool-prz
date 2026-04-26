"""drop image.status column

Revision ID: e7b2f3d58a41
Revises: c4d9e1b70a12
Create Date: 2026-04-23

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'e7b2f3d58a41'
down_revision: Union[str, Sequence[str], None] = 'c4d9e1b70a12'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column('image', 'status')


def downgrade() -> None:
    op.add_column(
        'image',
        sa.Column('status', sa.String(), nullable=False, server_default='pending'),
    )
