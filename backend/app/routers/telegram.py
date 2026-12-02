import hmac
import logging

from fastapi import APIRouter, Header, HTTPException, Request

from .. import telegram_bot


router = APIRouter(
    prefix="/telegram",
    tags=["Telegram"]
)

logger = logging.getLogger(__name__)


WELCOME_TEXT = (
    "Привет! Это Travel Planner — планировщик коротких путешествий "
    "по России на 1–3 дня.\n\n"
    "Внутри приложения можно создать поездку, добавить места "
    "из каталога и посчитать бюджет."
)

NO_WEBAPP_TEXT = (
    "Привет! Это Travel Planner. "
    "Адрес Mini App ещё не настроен, поэтому кнопка запуска недоступна."
)


async def handle_start_message(message: dict) -> None:
    chat_id = (message.get("chat") or {}).get("id")

    if chat_id is None:
        return

    reply_markup = telegram_bot.start_reply_markup()

    await telegram_bot.send_message(
        chat_id,
        WELCOME_TEXT if reply_markup else NO_WEBAPP_TEXT,
        reply_markup=reply_markup
    )


async def handle_web_app_data(message: dict) -> None:
    """Ответ на данные, отправленные из Mini App через sendData."""

    chat_id = (message.get("chat") or {}).get("id")

    if chat_id is None:
        return

    data = (message.get("web_app_data") or {}).get("data")

    if data:
        text = f"Данные из приложения получены:\n{data}"

    else:
        text = "Данные из приложения получены."

    await telegram_bot.send_message(chat_id, text)


async def handle_update(update: dict) -> None:
    message = update.get("message")

    if not isinstance(message, dict):
        return

    if isinstance(message.get("web_app_data"), dict):
        await handle_web_app_data(message)
        return

    text = (message.get("text") or "").strip()

    if text.startswith("/start") or text.startswith("/app"):
        await handle_start_message(message)


# Приём обновлений от Telegram
@router.post("/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None)
):
    expected_secret = telegram_bot.get_webhook_secret()

    if not expected_secret:
        raise HTTPException(
            status_code=503,
            detail=(
                "Вебхук Telegram не настроен: "
                "не задан TELEGRAM_WEBHOOK_SECRET"
            )
        )

    if (
        not x_telegram_bot_api_secret_token
        or not hmac.compare_digest(
            x_telegram_bot_api_secret_token,
            expected_secret
        )
    ):
        raise HTTPException(
            status_code=403,
            detail="Неверный секрет вебхука Telegram"
        )

    try:
        update = await request.json()

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Некорректный JSON обновления"
        )

    if not isinstance(update, dict):
        raise HTTPException(
            status_code=400,
            detail="Некорректное обновление Telegram"
        )

    # Telegram повторяет доставку при ошибке, поэтому
    # подтверждаем получение даже если ответ отправить не удалось
    try:
        await handle_update(update)

    except Exception:
        logger.exception("Ошибка обработки обновления Telegram")

    return {"ok": True}
