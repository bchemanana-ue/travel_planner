from pathlib import Path

import os

import httpx
from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


# Адрес Bot API можно переопределить (например, для локального прокси)
DEFAULT_API_BASE = "https://api.telegram.org"

REQUEST_TIMEOUT = 10.0


def get_bot_token() -> str | None:
    return os.getenv("TELEGRAM_BOT_TOKEN") or None


def get_webapp_url() -> str | None:
    """Публичный HTTPS-адрес Mini App.

    Telegram открывает web_app-кнопки только по HTTPS,
    поэтому локальный http://localhost здесь не подойдёт.
    """

    return os.getenv("TELEGRAM_WEBAPP_URL") or None


def get_webhook_secret() -> str | None:
    return os.getenv("TELEGRAM_WEBHOOK_SECRET") or None


def get_api_base() -> str:
    return os.getenv("TELEGRAM_API_BASE_URL", DEFAULT_API_BASE).rstrip("/")


def is_configured() -> bool:
    return get_bot_token() is not None


async def call_bot_api(method: str, payload: dict) -> dict:
    """Вызов метода Bot API с проверкой ответа."""

    bot_token = get_bot_token()

    if not bot_token:
        raise RuntimeError("Не настроен токен Telegram-бота")

    url = f"{get_api_base()}/bot{bot_token}/{method}"

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        response = await client.post(url, json=payload)

    if response.status_code >= 400:
        raise RuntimeError(
            f"Telegram Bot API вернул HTTP {response.status_code}"
        )

    data = response.json()

    if not data.get("ok"):
        raise RuntimeError(
            f"Telegram Bot API: {data.get('description')}"
        )

    return data.get("result")


async def send_message(
    chat_id: int | str,
    text: str,
    reply_markup: dict | None = None
) -> dict:
    payload = {
        "chat_id": chat_id,
        "text": text
    }

    if reply_markup is not None:
        payload["reply_markup"] = reply_markup

    return await call_bot_api("sendMessage", payload)


def webapp_button(text: str, url: str) -> dict:
    return {
        "inline_keyboard": [
            [
                {
                    "text": text,
                    "web_app": {"url": url}
                }
            ]
        ]
    }


def start_reply_markup() -> dict | None:
    """Кнопка запуска Mini App, если адрес приложения настроен."""

    webapp_url = get_webapp_url()

    if not webapp_url:
        return None

    return webapp_button("Открыть Travel Planner", webapp_url)


async def set_webhook(
    url: str,
    secret_token: str | None = None
) -> dict:
    payload = {
        "url": url,
        "allowed_updates": ["message"]
    }

    if secret_token:
        payload["secret_token"] = secret_token

    return await call_bot_api("setWebhook", payload)


async def set_chat_menu_button(
    url: str,
    text: str = "Открыть приложение"
) -> dict:
    """Кнопка меню в чате с ботом, открывающая Mini App."""

    return await call_bot_api(
        "setChatMenuButton",
        {
            "menu_button": {
                "type": "web_app",
                "text": text,
                "web_app": {"url": url}
            }
        }
    )


async def delete_webhook() -> dict:
    return await call_bot_api("deleteWebhook", {})
