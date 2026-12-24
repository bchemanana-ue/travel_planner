"""add telegram auth

Revision ID: 3c7b9e14f2a5
Revises: 65e9b17432d7
Create Date: 2026-12-02 15:05:00.000000

"""
from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3c7b9e14f2a5'
down_revision: Union[str, Sequence[str], None] = '65e9b17432d7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass