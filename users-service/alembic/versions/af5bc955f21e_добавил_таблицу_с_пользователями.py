"""Добавил таблицу с пользователями

Revision ID: af5bc955f21e
Revises: 
Create Date: 2026-12-09 18:36:42.131733

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'af5bc955f21e'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'user_onboarding',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('birth_date', sa.Date(), nullable=False),
        sa.Column('interests', sa.JSON(), nullable=False),
        sa.Column('timezone', sa.String(length=64), server_default=sa.text("'UTC'"), nullable=False),
        sa.Column('locale', sa.String(length=16), server_default=sa.text("'ru'"), nullable=False),
        sa.Column('goal', sa.String(length=255), nullable=True),
        sa.Column(
            'completed_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id'),
    )

    op.add_column(
        'users',
        sa.Column(
            'is_onboarding_completed',
            sa.Boolean(),
            server_default=sa.text('false'),
            nullable=False,
        ),
    )

    op.alter_column(
        'users',
        'username',
        existing_type=sa.VARCHAR(length=32),
        type_=sa.String(length=100),
        existing_nullable=False,
    )
    op.alter_column(
        'users',
        'hashed_pwd',
        existing_type=sa.VARCHAR(length=60),
        type_=sa.String(length=255),
        existing_nullable=False,
    )

    op.drop_index(op.f('ix_users_username'), table_name='users')
    op.create_unique_constraint('uq_users_username', 'users', ['username'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('uq_users_username', 'users', type_='unique')
    op.create_index(op.f('ix_users_username'), 'users', ['username'], unique=True)

    op.alter_column(
        'users',
        'hashed_pwd',
        existing_type=sa.String(length=255),
        type_=sa.VARCHAR(length=60),
        existing_nullable=False,
    )
    op.alter_column(
        'users',
        'username',
        existing_type=sa.String(length=100),
        type_=sa.VARCHAR(length=32),
        existing_nullable=False,
    )

    op.drop_column('users', 'is_onboarding_completed')
    op.drop_table('user_onboarding')