import sqlite3
import psycopg
from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv(Path(__file__).resolve().parent / "backend" / ".env")

sqlite_path = Path(__file__).resolve().parent / "travel_mvp.db"

sqlite_conn = sqlite3.connect(sqlite_path)
sqlite_conn.row_factory = sqlite3.Row

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise RuntimeError("DATABASE_URL не найден в backend/.env")

pg_conn = psycopg.connect(
    database_url.replace("postgresql+psycopg://", "postgresql://")
)

try:
    with pg_conn.cursor() as cur:
        # Регионы
        regions = sqlite_conn.execute(
            "SELECT * FROM regions"
        ).fetchall()

        for row in regions:
            cur.execute(
                """
                INSERT INTO regions (id, slug, name, short_desc, kind)
                VALUES (%s, %s, %s, %s, %s)
                """,
                tuple(row)
            )

        # Типы мест
        place_types = sqlite_conn.execute(
            "SELECT * FROM place_types"
        ).fetchall()

        for row in place_types:
            cur.execute(
                """
                INSERT INTO place_types (code, label)
                VALUES (%s, %s)
                """,
                tuple(row)
            )

        # Места
        places = sqlite_conn.execute(
            "SELECT * FROM places"
        ).fetchall()

        for row in places:
            cur.execute(
                """
                INSERT INTO places (
                    id, region_id, name, place_type, tags,
                    price_from, price_to, price_unit, price_note,
                    verified, free_entry, permit_needed,
                    booking_note, url_note
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s, %s
                )
                """,
                (
                    row["id"],
                    row["region_id"],
                    row["name"],
                    row["place_type"],
                    row["tags"],
                    row["price_from"],
                    row["price_to"],
                    row["price_unit"],
                    row["price_note"],
                    bool(row["verified"]),
                    bool(row["free_entry"]),
                    bool(row["permit_needed"]),
                    row["booking_note"],
                    row["url_note"],
                )
            )

        # Дополнительные услуги
        extras = sqlite_conn.execute(
            "SELECT * FROM place_extras"
        ).fetchall()

        for row in extras:
            cur.execute(
                """
                INSERT INTO place_extras (id, place_id, item, price, unit)
                VALUES (%s, %s, %s, %s, %s)
                """,
                tuple(row)
            )

        # Синхронизация последовательностей ID
        cur.execute(
            """
            SELECT setval(
                'regions_id_seq',
                COALESCE((SELECT MAX(id) FROM regions), 1),
                EXISTS(SELECT 1 FROM regions)
            )
            """
        )

        cur.execute(
            """
            SELECT setval(
                'places_id_seq',
                COALESCE((SELECT MAX(id) FROM places), 1),
                EXISTS(SELECT 1 FROM places)
            )
            """
        )

        cur.execute(
            """
            SELECT setval(
                'place_extras_id_seq',
                COALESCE((SELECT MAX(id) FROM place_extras), 1),
                EXISTS(SELECT 1 FROM place_extras)
            )
            """
        )

    pg_conn.commit()
    print("Каталог успешно перенесён!")

except Exception:
    pg_conn.rollback()
    raise

finally:
    sqlite_conn.close()
    pg_conn.close()