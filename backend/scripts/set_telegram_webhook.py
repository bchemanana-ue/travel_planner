"""Установка и проверка вебхука Telegram-бота.

Использование (из каталога backend):

    python scripts/set_telegram_webhook.py https://example.com/telegram/webhook
    python scripts/set_telegram_webhook.py --info
    python scripts/set_telegram_webhook.py --delete

Адрес и секрет можно не передавать: по умолчанию берутся
TELEGRAM_WEBHOOK_URL и TELEGRAM_WEBHOOK_SECRET из файла .env.
"""

import argparse
import asyncio
import os
import sys

from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")


from app import telegram_bot  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Настройка вебхука Telegram для Travel Planner"
    )

    parser.add_argument(
        "url",
        nargs="?",
        help="Публичный HTTPS-адрес вебхука, например "
             "https://example.com/telegram/webhook"
    )

    parser.add_argument(
        "--secret",
        help="Секрет вебхука (по умолчанию TELEGRAM_WEBHOOK_SECRET)"
    )

    parser.add_argument(
        "--delete",
        action="store_true",
        help="Удалить текущий вебхук"
    )

    parser.add_argument(
        "--info",
        action="store_true",
        help="Показать сведения о текущем вебхуке"
    )

    parser.add_argument(
        "--menu-button",
        action="store_true",
        help="Установить кнопку меню с запуском Mini App "
             "(адрес берётся из TELEGRAM_WEBAPP_URL)"
    )

    parser.add_argument(
        "--menu-button-text",
        default="Открыть приложение",
        help="Текст кнопки меню"
    )

    return parser


async def run(args) -> int:
    if not telegram_bot.get_bot_token():
        print(
            "Не задан TELEGRAM_BOT_TOKEN в файле backend/.env",
            file=sys.stderr
        )

        return 1

    if args.delete:
        await telegram_bot.delete_webhook()

        print("Вебхук удалён")

        return 0

    if args.info:
        info = await telegram_bot.call_bot_api(
            "getWebhookInfo",
            {}
        )

        print(info)

        return 0

    menu_configured = False

    if args.menu_button:
        webapp_url = telegram_bot.get_webapp_url()

        if not webapp_url:
            print(
                "Не задан TELEGRAM_WEBAPP_URL в backend/.env",
                file=sys.stderr
            )

            return 1

        if not webapp_url.startswith("https://"):
            print(
                "Telegram открывает Mini App только по HTTPS",
                file=sys.stderr
            )

            return 1

        await telegram_bot.set_chat_menu_button(
            webapp_url,
            args.menu_button_text
        )

        print(f"Кнопка меню установлена: {webapp_url}")

        menu_configured = True

    url = args.url or os.getenv("TELEGRAM_WEBHOOK_URL")

    if not url:
        if menu_configured:
            return 0

        print(
            "Не указан адрес вебхука. Передайте URL аргументом "
            "или задайте TELEGRAM_WEBHOOK_URL в backend/.env",
            file=sys.stderr
        )

        return 1

    if not url.startswith("https://"):
        print(
            "Telegram принимает вебхук только по HTTPS",
            file=sys.stderr
        )

        return 1

    secret = args.secret or telegram_bot.get_webhook_secret()

    if not secret:
        print(
            "Внимание: секрет вебхука не задан, "
            "запросы можно будет подделать",
            file=sys.stderr
        )

    await telegram_bot.set_webhook(url, secret)

    print(f"Вебхук установлен: {url}")

    if not telegram_bot.get_webapp_url():
        print(
            "Подсказка: задайте TELEGRAM_WEBAPP_URL, "
            "иначе кнопка запуска Mini App не появится",
            file=sys.stderr
        )

    return 0


def main() -> int:
    args = build_parser().parse_args()

    return asyncio.run(run(args))


if __name__ == "__main__":
    sys.exit(main())
