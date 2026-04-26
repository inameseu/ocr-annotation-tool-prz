"""drop rejected annotation status

Revision ID: c4d9e1b70a12
Revises: 0813da8f3fbf
Create Date: 2026-04-23

"""
from typing import Sequence, Union

from alembic import op

revision: str = 'c4d9e1b70a12'
down_revision: Union[str, Sequence[str], None] = '0813da8f3fbf'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("DELETE FROM annotation WHERE status = 'rejected'")


def downgrade() -> None:
    # Rejected rows are lost on upgrade; nothing to restore.
    pass
