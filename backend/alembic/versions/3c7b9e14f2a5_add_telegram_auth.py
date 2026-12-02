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
    """Upgrade schema."""
    # Пользователь может прийти из MAX или из Telegram,
    # поэтому оба идентификатора становятся необязательными
    op.alter_column(
        'users',
        'max_user_id',
        existing_type=sa.String(),
        nullable=True
    )

    op.add_column(
        'users',
        sa.Column('telegram_user_id', sa.String(), nullable=True)
    )

    op.create_unique_constraint(
        'users_telegram_user_id_key',
        'users',
        ['telegram_user_id']
    )

    # Хотя бы один способ авторизации должен быть заполнен
    op.create_check_constraint(
        'ck_users_identity_present',
        'users',
        'max_user_id IS NOT NULL OR telegram_user_id IS NOT NULL'
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        'ck_users_identity_present',
        'users',
        type_='check'
    )

    op.drop_constraint(
        'users_telegram_user_id_key',
        'users',
        type_='unique'
    )

    op.drop_column('users', 'telegram_user_id')

    # Перед возвратом NOT NULL проверяем, что пользователей
    # без MAX-идентификатора не осталось.
    # В offline-режиме (--sql) проверку пропускаем: запрос к БД невозможен.
    if not context.is_offline_mode():
        connection = op.get_bind()

        telegram_only_users = connection.execute(
            sa.text(
                "SELECT COUNT(*) FROM users WHERE max_user_id IS NULL"
            )
        ).scalar_one()

        if telegram_only_users:
            raise RuntimeError(
                "Нельзя откатить миграцию: есть пользователи, "
                "авторизованные только через Telegram"
            )

    op.alter_column(
        'users',
        'max_user_id',
        existing_type=sa.String(),
        nullable=False
    )
