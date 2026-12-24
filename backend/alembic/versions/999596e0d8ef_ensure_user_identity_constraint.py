"""ensure user identity constraint

Revision ID: 999596e0d8ef
Revises: dbd5bdaa7992
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "999596e0d8ef"
down_revision: Union[str, Sequence[str], None] = "dbd5bdaa7992"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    connection = op.get_bind()

    constraint_exists = connection.execute(
        sa.text("""
            SELECT EXISTS (
                SELECT 1
                FROM pg_constraint
                WHERE conname = 'ck_users_identity_present'
                  AND conrelid = 'users'::regclass
            )
        """)
    ).scalar()

    if not constraint_exists:
        op.create_check_constraint(
            "ck_users_identity_present",
            "users",
            "max_user_id IS NOT NULL OR telegram_user_id IS NOT NULL",
        )


def downgrade() -> None:
    connection = op.get_bind()

    constraint_exists = connection.execute(
        sa.text("""
            SELECT EXISTS (
                SELECT 1
                FROM pg_constraint
                WHERE conname = 'ck_users_identity_present'
                  AND conrelid = 'users'::regclass
            )
        """)
    ).scalar()

    if constraint_exists:
        op.drop_constraint(
            "ck_users_identity_present",
            "users",
            type_="check",
        )