"""Проверка: конец события строго позже начала

Revision ID: 9c4e7a1b2d30
Revises: 65fccf1ecf59
Create Date: 2026-12-10 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = '9c4e7a1b2d30'
down_revision: Union[str, Sequence[str], None] = '65fccf1ecf59'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # NOT VALID: действует для новых и изменяемых строк, старые данные не проверяются
    # (миграция не упадёт, даже если в таблице уже есть некорректные записи)
    op.execute(
        "ALTER TABLE events ADD CONSTRAINT ck_events_end_after_start "
        "CHECK (end_time IS NULL OR (start_time IS NOT NULL AND end_time > start_time)) NOT VALID"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE events DROP CONSTRAINT ck_events_end_after_start")
