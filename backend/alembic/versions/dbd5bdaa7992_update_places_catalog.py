"""update places catalog

Revision ID: dbd5bdaa7992
Revises: 67fd66acd655
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "dbd5bdaa7992"
down_revision: Union[str, Sequence[str], None] = "67fd66acd655"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Создаём справочник типов мест
    op.create_table(
        "place_types",
        sa.Column("code", sa.String(), primary_key=True),
        sa.Column("label", sa.String(), nullable=False),
    )

    # 2. Создаём таблицу регионов
    op.create_table(
        "regions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("short_desc", sa.Text(), nullable=True),
        sa.Column(
            "kind",
            sa.String(),
            nullable=False,
            server_default="sight",
        ),
        sa.UniqueConstraint("slug", name="uq_regions_slug"),
    )

    op.create_index(
        "ix_regions_id",
        "regions",
        ["id"],
        unique=False,
    )

    # 3. Добавляем новые поля в places
    op.add_column(
        "places",
        sa.Column("region_id", sa.Integer(), nullable=False),
    )

    op.add_column(
        "places",
        sa.Column("place_type", sa.String(), nullable=False),
    )

    op.add_column(
        "places",
        sa.Column("tags", sa.Text(), nullable=True),
    )

    op.add_column(
        "places",
        sa.Column("price_from", sa.Numeric(12, 2), nullable=True),
    )

    op.add_column(
        "places",
        sa.Column("price_to", sa.Numeric(12, 2), nullable=True),
    )

    op.add_column(
        "places",
        sa.Column("price_unit", sa.String(), nullable=True),
    )

    op.add_column(
        "places",
        sa.Column("price_note", sa.Text(), nullable=True),
    )

    op.add_column(
        "places",
        sa.Column(
            "verified",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

    op.add_column(
        "places",
        sa.Column(
            "free_entry",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

    op.add_column(
        "places",
        sa.Column(
            "permit_needed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

    op.add_column(
        "places",
        sa.Column("booking_note", sa.Text(), nullable=True),
    )

    op.add_column(
        "places",
        sa.Column("url_note", sa.Text(), nullable=True),
    )

    # 4. Создаём связь места с регионом
    op.create_foreign_key(
        "fk_places_region_id_regions",
        "places",
        "regions",
        ["region_id"],
        ["id"],
    )

    # 5. Создаём дополнительные расходы мест
    op.create_table(
        "place_extras",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("place_id", sa.Integer(), nullable=False),
        sa.Column("item", sa.String(), nullable=False),
        sa.Column("price", sa.Numeric(12, 2), nullable=True),
        sa.Column("unit", sa.String(), nullable=True),
        sa.ForeignKeyConstraint(
            ["place_id"],
            ["places.id"],
            name="fk_place_extras_place_id_places",
        ),
    )

    op.create_index(
        "ix_place_extras_id",
        "place_extras",
        ["id"],
        unique=False,
    )

    # 6. Удаляем старые поля.
    # Старых записей в places сейчас нет.
    op.drop_column("places", "category")
    op.drop_column("places", "description")
    op.drop_column("places", "longitude")
    op.drop_column("places", "created_at")
    op.drop_column("places", "average_price")
    op.drop_column("places", "region")
    op.drop_column("places", "latitude")


def downgrade() -> None:
    # Откат разрешён только при пустой таблице places:
    # иначе новые данные каталога будут потеряны.
    connection = op.get_bind()

    places_count = connection.execute(
        sa.text("SELECT COUNT(*) FROM places")
    ).scalar_one()

    if places_count > 0:
        raise RuntimeError(
            "Нельзя отменить миграцию: таблица places содержит данные."
        )

    op.drop_index("ix_place_extras_id", table_name="place_extras")
    op.drop_table("place_extras")

    op.drop_constraint(
        "fk_places_region_id_regions",
        "places",
        type_="foreignkey",
    )

    op.drop_column("places", "url_note")
    op.drop_column("places", "booking_note")
    op.drop_column("places", "permit_needed")
    op.drop_column("places", "free_entry")
    op.drop_column("places", "verified")
    op.drop_column("places", "price_note")
    op.drop_column("places", "price_unit")
    op.drop_column("places", "price_to")
    op.drop_column("places", "price_from")
    op.drop_column("places", "tags")
    op.drop_column("places", "place_type")
    op.drop_column("places", "region_id")

    op.add_column(
        "places",
        sa.Column("latitude", sa.Float(), nullable=True),
    )
    op.add_column(
        "places",
        sa.Column("longitude", sa.Float(), nullable=True),
    )
    op.add_column(
        "places",
        sa.Column("region", sa.String(), nullable=False),
    )
    op.add_column(
        "places",
        sa.Column("category", sa.String(), nullable=False),
    )
    op.add_column(
        "places",
        sa.Column("description", sa.Text(), nullable=True),
    )
    op.add_column(
        "places",
        sa.Column("average_price", sa.Numeric(12, 2), nullable=True),
    )
    op.add_column(
        "places",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
    )

    op.drop_index("ix_regions_id", table_name="regions")
    op.drop_table("regions")
    op.drop_table("place_types")