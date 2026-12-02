"""Локальный запуск backend без Docker.

PostgreSQL в этом режиме не нужен: используется SQLite.
Схема создаётся автоматически при первом запуске.

Использование (из каталога backend):

    python scripts/run_local.py
    python scripts/run_local.py --port 8080
    python scripts/run_local.py --database-url sqlite:///D:/data/travel.db

По умолчанию база лежит в backend/dev.db.
Чтобы запустить с PostgreSQL из .env, передайте --database-url явно.
"""

import argparse
import os
import sys

from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Локальный запуск Travel Planner на SQLite"
    )

    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Адрес, на котором слушает сервер (по умолчанию 127.0.0.1)"
    )

    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Порт сервера (по умолчанию 8000)"
    )

    parser.add_argument(
        "--database-url",
        default=None,
        help="Строка подключения SQLAlchemy. "
             "По умолчанию SQLite в backend/dev.db"
    )

    return parser


def main() -> int:
    args = build_parser().parse_args()

    database_url = args.database_url or (
        f"sqlite:///{(PROJECT_ROOT / 'dev.db').as_posix()}"
    )

    # database.py читает переменную при импорте, поэтому задаём её заранее
    os.environ["DATABASE_URL"] = database_url

    from app.database import Base, engine
    from app import models  # noqa: F401  (нужен для регистрации таблиц)

    Base.metadata.create_all(engine)

    from app.main import app as application

    import uvicorn

    print(f"База данных: {database_url}")
    print(f"Swagger UI:  http://{args.host}:{args.port}/docs")
    print(f"Mini App:    http://{args.host}:{args.port}/webapp/")

    uvicorn.run(
        application,
        host=args.host,
        port=args.port,
        log_level="info"
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
