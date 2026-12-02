from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '7749d3892f9e'
down_revision: Union[str, Sequence[str], None] = '65e9b17432d7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'users',
        sa.Column('telegram_user_id', sa.String(), nullable=True)
    )
    op.alter_column(
        'users',
        'max_user_id',
        existing_type=sa.VARCHAR(),
        nullable=True
    )
    op.create_unique_constraint(
        'uq_users_telegram_user_id',
        'users',
        ['telegram_user_id']
    )


def downgrade() -> None:
    op.drop_constraint(
        'uq_users_telegram_user_id',
        'users',
        type_='unique'
    )
    op.alter_column(
        'users',
        'max_user_id',
        existing_type=sa.VARCHAR(),
        nullable=False
    )
    op.drop_column('users', 'telegram_user_id')