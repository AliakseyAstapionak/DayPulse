"""Создал таблицу вытянутых карт Таро (одна карта на пользователя и день)

Revision ID: c3f1a8d2e5b7
Revises:
Create Date: 2026-12-12 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c3f1a8d2e5b7'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('tarot_draws',
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('number', sa.SmallInteger(), nullable=False),
    sa.Column('reversed', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'day', name='uq_tarot_draws_user_day')
    )
    op.create_index(op.f('ix_tarot_draws_user_id'), 'tarot_draws', ['user_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_tarot_draws_user_id'), table_name='tarot_draws')
    op.drop_table('tarot_draws')
