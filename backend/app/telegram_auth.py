from pathlib import Path
from dotenv import load_dotenv

import os
import json
import hmac
import hashlib

from urllib.parse import parse_qsl
from datetime import datetime, timezone


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


DEFAULT_MAX_AUTH_AGE = 86400
CLOCK_SKEW = 60


def get_bot_token() -> str | None:
    return os.getenv("TELEGRAM_BOT_TOKEN")


def get_max_auth_age() -> int:
    raw_value = os.getenv("TELEGRAM_INIT_DATA_MAX_AGE")

    if not raw_value:
        return DEFAULT_MAX_AUTH_AGE

    try:
        value = int(raw_value)
    except ValueError:
        return DEFAULT_MAX_AUTH_AGE

    if value <= 0:
        return DEFAULT_MAX_AUTH_AGE

    return value


def validate_telegram_init_data(init_data: str):
    bot_token = get_bot_token()

    if not bot_token:
        raise ValueError("Не настроен токен Telegram-бота")

    if not init_data:
        raise ValueError("Данные авторизации отсутствуют")

    try:
        params_list = parse_qsl(
            init_data,
            keep_blank_values=True,
            strict_parsing=True
        )
    except ValueError:
        raise ValueError("Некорректный формат данных Telegram")

    params = {}

    for key, value in params_list:
        if key in params:
            raise ValueError("Обнаружен повторяющийся параметр")

        params[key] = value

    original_hash = params.pop("hash", None)

    if (
        not original_hash
        or len(original_hash) != 64
        or any(
            char not in "0123456789abcdefABCDEF"
            for char in original_hash
        )
    ):
        raise ValueError("Некорректная подпись Telegram")

    data_check_string = "\n".join(
        f"{key}={value}"
        for key, value in sorted(params.items())
    )

    secret_key = hmac.new(
        key=b"WebAppData",
        msg=bot_token.encode("utf-8"),
        digestmod=hashlib.sha256
    ).digest()

    calculated_hash = hmac.new(
        key=secret_key,
        msg=data_check_string.encode("utf-8"),
        digestmod=hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(
        calculated_hash,
        original_hash.lower()
    ):
        raise ValueError("Подпись Telegram недействительна")

    try:
        auth_date = int(params["auth_date"])
    except (KeyError, ValueError):
        raise ValueError("Некорректная дата авторизации")

    current_timestamp = int(datetime.now(timezone.utc).timestamp())

    if current_timestamp - auth_date > get_max_auth_age():
        raise ValueError("Данные авторизации устарели")

    if auth_date > current_timestamp + CLOCK_SKEW:
        raise ValueError("Некорректная дата авторизации")

    try:
        user = json.loads(params["user"])
    except (KeyError, json.JSONDecodeError):
        raise ValueError("Данные пользователя отсутствуют")

    if not isinstance(user, dict):
        raise ValueError("Некорректные данные пользователя")

    user_id = user.get("id")

    if (
        isinstance(user_id, bool)
        or not isinstance(user_id, int)
        or user_id <= 0
    ):
        raise ValueError("Некорректный ID пользователя")

    return user
