"""split id into autoincrement id and uuid

Revision ID: 07a2ddca6e9d
Revises: fe2f090ffd6b
Create Date: 2026-03-26 21:41:31.383788

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '07a2ddca6e9d'
down_revision: Union[str, Sequence[str], None] = 'fe2f090ffd6b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add uuid column, copy existing id values into it
    op.add_column('image', sa.Column('uuid', sa.UUID(), nullable=True))
    op.execute('UPDATE image SET uuid = id')
    op.alter_column('image', 'uuid', nullable=False)

    # 2. Drop the old UUID primary key and replace with bigint serial
    op.drop_constraint('image_pkey', 'image', type_='primary')
    op.drop_column('image', 'id')
    op.add_column('image', sa.Column('id', sa.BigInteger(), sa.Identity(), nullable=False))
    op.create_primary_key('image_pkey', 'image', ['id'])

    # 3. Add unique constraint on uuid
    op.create_unique_constraint(op.f('image_uuid_key'), 'image', ['uuid'])


def downgrade() -> None:
    # Reverse: drop integer id, restore UUID id
    op.drop_constraint(op.f('image_uuid_key'), 'image', type_='unique')
    op.drop_constraint('image_pkey', 'image', type_='primary')
    op.drop_column('image', 'id')

    op.alter_column('image', 'uuid',
                    new_column_name='id',
                    existing_type=sa.UUID(),
                    existing_nullable=False)
    op.create_primary_key('image_pkey', 'image', ['id'])
