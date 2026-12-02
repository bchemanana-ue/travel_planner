"""Генерация тестовых данных авторизации Telegram Mini App.

Скрипт подписывает initData токеном бота из backend/.env,
чтобы Mini App можно было открыть в обычном браузере.

Использование (из каталога backend):

    python scripts/make_test_init_data.py --user-id 12345

Внутри Telegram такой способ не нужен: initData приходит
от клиента и подписан настоящим ключом Telegram.
"""

import argparse
import hashlib
import hmac
import json
import os
import sys
import time

from urllib.parse import quote, urlencode

from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")


def build_init_data(
    bot_token: str,
    user_id: int,
    first_name: str,
    last_name: str | None,
    username: str | None,
    auth_date: int
) -> str:
    user = {
        "id": user_id,
        "first_name": first_name
    }

    if last_name:
        user["last_name"] = last_name

    if username:
        user["username"] = username

    params = {
        "auth_date": str(auth_date),
        "query_id": "AAH-test-query",
        "user": json.dumps(user, ensure_ascii=False)
    }

    launch_params = "\n".join(
        f"{key}={value}"
        for key, value in sorted(params.items())
    )

    secret_key = hmac.new(
        key=b"WebAppData",
        msg=bot_token.encode("utf-8"),
        digestmod=hashlib.sha256
    ).digest()

    params["hash"] = hmac.new(
        key=secret_key,
        msg=launch_params.encode("utf-8"),
        digestmod=hashlib.sha256
    ).hexdigest()

    return urlencode(params)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Тестовые данные авторизации Telegram Mini App"
    )

    parser.add_argument(
        "--user-id",
        type=int,
        default=12345,
        help="ID пользователя Telegram (по умолчанию 12345)"
    )

    parser.add_argument(
        "--first-name",
        default="Тест",
        help="Имя пользователя"
    )

    parser.add_argument(
        "--last-name",
        default="Пользователь",
        help="Фамилия пользователя"
    )

    parser.add_argument(
        "--username",
        default=None,
        help="Username без символа @"
    )

    parser.add_argument(
        "--base-url",
        default="http://localhost:8000",
        help="Базовый адрес backend"
    )

    args = parser.parse_args()

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not bot_token:
        print(
            "Не задан TELEGRAM_BOT_TOKEN в файле backend/.env",
            file=sys.stderr
        )

        return 1

    init_data = build_init_data(
        bot_token=bot_token,
        user_id=args.user_id,
        first_name=args.first_name,
        last_name=args.last_name,
        username=args.username,
        auth_date=int(time.time())
    )

    url = f"{args.base_url.rstrip('/')}/webapp/?initData={quote(init_data, safe='')}"

    print(url)

    return 0


if __name__ == "__main__":
    sys.exit(main())
