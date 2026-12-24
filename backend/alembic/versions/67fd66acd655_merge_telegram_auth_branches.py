"""merge telegram auth branches

Revision ID: 67fd66acd655
Revises: 3c7b9e14f2a5, 7749d3892f9e
Create Date: 2026-12-24 20:03:36.241462

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '67fd66acd655'
down_revision: Union[str, Sequence[str], None] = ('3c7b9e14f2a5', '7749d3892f9e')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass

def downgrade() -> None:
    """Downgrade schema."""
    pass
