import hashlib
import hmac
import json

from urllib.parse import urlencode
from datetime import datetime, timezone

from app import models, telegram_bot
from app.telegram_auth import validate_telegram_init_data


BOT_TOKEN = "123456789:test_telegram_bot_token"


# Создаём тестовые данные Telegram Mini App с правильной подписью
def create_telegram_init_data(
    user_id,
    bot_token=BOT_TOKEN,
    auth_date=None,
    extra=None,
    user=None
):
    if auth_date is None:
        auth_date = int(datetime.now(timezone.utc).timestamp())

    if user is None:
        user = {
            "id": user_id,
            "first_name": "Тест",
            "last_name": "Пользователь",
            "username": "test_user"
        }

    params = {
        "auth_date": str(auth_date),
        "query_id": "AAH-test-query",
        "user": json.dumps(user, ensure_ascii=False)
    }

    if extra:
        params.update(extra)

    launch_params = "\n".join(
        f"{key}={value}"
        for key, value in sorted(params.items())
    )

    secret_key = hmac.new(
        key=b"WebAppData",
        msg=bot_token.encode("utf-8"),
        digestmod=hashlib.sha256
    ).digest()

    signature = hmac.new(
        key=secret_key,
        msg=launch_params.encode("utf-8"),
        digestmod=hashlib.sha256
    ).hexdigest()

    params["hash"] = signature

    return urlencode(params)


# Проверяем правильность подписи Telegram
def test_validate_telegram_init_data(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    init_data = create_telegram_init_data(user_id=12345)

    user = validate_telegram_init_data(init_data)

    assert user["id"] == 12345
    assert user["first_name"] == "Тест"


# Поле signature участвует в data-check-string и не ломает проверку
def test_validate_init_data_with_signature_field(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    init_data = create_telegram_init_data(
        user_id=12345,
        extra={"signature": "some_base64url_signature"}
    )

    user = validate_telegram_init_data(init_data)

    assert user["id"] == 12345


# Проверяем отклонение подделанных данных
def test_validate_invalid_signature(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    init_data = create_telegram_init_data(user_id=12345)
    init_data = init_data.replace("test_user", "hacker")

    try:
        validate_telegram_init_data(init_data)
        assert False, "Ожидалась ошибка авторизации"

    except ValueError:
        pass


# Проверяем отсутствие токена бота
def test_validate_without_bot_token(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)

    try:
        validate_telegram_init_data("some_data")
        assert False, "Ожидалась ошибка отсутствующего токена"

    except ValueError as error:
        assert "токен" in str(error).lower()


# Проверяем отклонение устаревших данных
def test_validate_expired_data(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    old_auth_date = int(
        datetime.now(timezone.utc).timestamp()
    ) - 86400 * 2

    init_data = create_telegram_init_data(
        user_id=12345,
        auth_date=old_auth_date
    )

    try:
        validate_telegram_init_data(init_data)
        assert False, "Ожидалась ошибка устаревших данных"

    except ValueError as error:
        assert "устарели" in str(error)


# Свежие данные в пределах суток принимаются
def test_validate_recent_data(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    auth_date = int(
        datetime.now(timezone.utc).timestamp()
    ) - 3600

    init_data = create_telegram_init_data(
        user_id=12345,
        auth_date=auth_date
    )

    user = validate_telegram_init_data(init_data)

    assert user["id"] == 12345


# Проверяем отклонение некорректного ID пользователя
def test_validate_invalid_user_id(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    for invalid_id in (-1, 0, "123"):
        init_data = create_telegram_init_data(
            user_id=invalid_id,
            user={"id": invalid_id, "first_name": "Тест"}
        )

        try:
            validate_telegram_init_data(init_data)
            assert False, "Ожидалась ошибка некорректного ID"

        except ValueError:
            pass


# Регистрация нового пользователя через Telegram
def test_telegram_auth_creates_user(
    unauthenticated_client,
    db_session,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    init_data = create_telegram_init_data(user_id=12345)

    response = unauthenticated_client.post(
        "/auth/telegram",
        headers={"X-Telegram-Init-Data": init_data}
    )

    assert response.status_code == 200

    body = response.json()

    assert body["telegram_user_id"] == "12345"
    assert body["display_name"] == "Тест Пользователь"
    assert body["role"] == "user"

    user = db_session.query(models.User).filter(
        models.User.telegram_user_id == "12345"
    ).first()

    assert user is not None
    assert user.max_user_id is None
    assert user.role == "user"


# Повторная авторизация не создаёт дубликат
def test_telegram_auth_existing_user(
    unauthenticated_client,
    db_session,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    init_data = create_telegram_init_data(user_id=12345)

    first_response = unauthenticated_client.post(
        "/auth/telegram",
        headers={"X-Telegram-Init-Data": init_data}
    )

    second_response = unauthenticated_client.post(
        "/auth/telegram",
        headers={"X-Telegram-Init-Data": init_data}
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    assert (
        first_response.json()["user_id"]
        == second_response.json()["user_id"]
    )

    users_count = db_session.query(models.User).filter(
        models.User.telegram_user_id == "12345"
    ).count()

    assert users_count == 1


# Заголовок Telegram открывает доступ к защищённым маршрутам
def test_telegram_header_allows_registered_user(
    unauthenticated_client,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    init_data = create_telegram_init_data(user_id=12345)

    auth_response = unauthenticated_client.post(
        "/auth/telegram",
        headers={"X-Telegram-Init-Data": init_data}
    )

    assert auth_response.status_code == 200

    trips_response = unauthenticated_client.get(
        "/trips/",
        headers={"X-Telegram-Init-Data": init_data}
    )

    assert trips_response.status_code == 200
    assert trips_response.json() == []


# Профиль текущего пользователя
def test_telegram_auth_me(
    unauthenticated_client,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    init_data = create_telegram_init_data(user_id=12345)

    unauthenticated_client.post(
        "/auth/telegram",
        headers={"X-Telegram-Init-Data": init_data}
    )

    response = unauthenticated_client.get(
        "/auth/me",
        headers={"X-Telegram-Init-Data": init_data}
    )

    assert response.status_code == 200

    body = response.json()

    assert body["identity_provider"] == "telegram"
    assert body["telegram_user_id"] == "12345"
    assert body["max_user_id"] is None


# Запрос без заголовков авторизации
def test_telegram_auth_without_header(unauthenticated_client):
    response = unauthenticated_client.post("/auth/telegram")

    assert response.status_code == 401


# При наличии обоих заголовков приоритет у Telegram
def test_telegram_header_has_priority(
    unauthenticated_client,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    init_data = create_telegram_init_data(user_id=12345)

    unauthenticated_client.post(
        "/auth/telegram",
        headers={"X-Telegram-Init-Data": init_data}
    )

    response = unauthenticated_client.get(
        "/auth/me",
        headers={
            "X-Telegram-Init-Data": init_data,
            "X-Max-Init-Data": "broken"
        }
    )

    assert response.status_code == 200
    assert response.json()["identity_provider"] == "telegram"


# Неподписанные данные не дают доступ
def test_telegram_invalid_signature_rejected(
    unauthenticated_client,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    init_data = create_telegram_init_data(user_id=12345)

    response = unauthenticated_client.post(
        "/auth/telegram",
        headers={"X-Telegram-Init-Data": init_data + "&extra=1"}
    )

    assert response.status_code == 401


# Пользователи MAX и Telegram — разные учётные записи
def test_max_and_telegram_users_are_separate(
    unauthenticated_client,
    db_session,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)

    max_user = models.User(
        max_user_id="500500",
        display_name="MAX пользователь"
    )

    db_session.add(max_user)
    db_session.commit()
    db_session.refresh(max_user)

    # Telegram-пользователь с тем же числовым ID — отдельная запись
    init_data = create_telegram_init_data(user_id=500500)

    response = unauthenticated_client.post(
        "/auth/telegram",
        headers={"X-Telegram-Init-Data": init_data}
    )

    assert response.status_code == 200
    assert response.json()["user_id"] != max_user.id

    telegram_user = db_session.query(models.User).filter(
        models.User.telegram_user_id == "500500"
    ).first()

    assert telegram_user is not None
    assert telegram_user.id != max_user.id
    assert max_user.telegram_user_id is None


# Вебхук отклоняет запрос без секрета
def test_webhook_without_secret_header(
    unauthenticated_client,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "secret-token")

    response = unauthenticated_client.post(
        "/telegram/webhook",
        json={"update_id": 1}
    )

    assert response.status_code == 403


# Вебхук отклоняет запрос с неверным секретом
def test_webhook_with_wrong_secret(
    unauthenticated_client,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "secret-token")

    response = unauthenticated_client.post(
        "/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-token"},
        json={"update_id": 1}
    )

    assert response.status_code == 403


# Без настроенного секрета вебхук выключен
def test_webhook_without_configured_secret(
    unauthenticated_client,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.delenv("TELEGRAM_WEBHOOK_SECRET", raising=False)

    response = unauthenticated_client.post(
        "/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "secret-token"},
        json={"update_id": 1}
    )

    assert response.status_code == 503


# Команда /start присылает кнопку запуска Mini App
def test_webhook_start_command(
    unauthenticated_client,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "secret-token")
    monkeypatch.setenv(
        "TELEGRAM_WEBAPP_URL",
        "https://example.com/webapp/"
    )

    sent_messages = []

    async def fake_send_message(chat_id, text, reply_markup=None):
        sent_messages.append(
            {
                "chat_id": chat_id,
                "text": text,
                "reply_markup": reply_markup
            }
        )

        return {"message_id": 1}

    monkeypatch.setattr(
        telegram_bot,
        "send_message",
        fake_send_message
    )

    response = unauthenticated_client.post(
        "/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "secret-token"},
        json={
            "update_id": 1,
            "message": {
                "message_id": 10,
                "chat": {"id": 555, "type": "private"},
                "text": "/start"
            }
        }
    )

    assert response.status_code == 200
    assert response.json() == {"ok": True}
    assert len(sent_messages) == 1

    message = sent_messages[0]

    assert message["chat_id"] == 555
    assert "Travel Planner" in message["text"]

    button = message["reply_markup"]["inline_keyboard"][0][0]

    assert button["web_app"]["url"] == "https://example.com/webapp/"


# Ошибка отправки ответа не ломает подтверждение вебхука
def test_webhook_handles_send_error(
    unauthenticated_client,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "secret-token")

    async def failing_send_message(chat_id, text, reply_markup=None):
        raise RuntimeError("Telegram недоступен")

    monkeypatch.setattr(
        telegram_bot,
        "send_message",
        failing_send_message
    )

    response = unauthenticated_client.post(
        "/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "secret-token"},
        json={
            "update_id": 2,
            "message": {
                "message_id": 11,
                "chat": {"id": 555, "type": "private"},
                "text": "/start"
            }
        }
    )

    assert response.status_code == 200
    assert response.json() == {"ok": True}


# Некорректный JSON отклоняется
def test_webhook_invalid_json(
    unauthenticated_client,
    monkeypatch
):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "secret-token")

    response = unauthenticated_client.post(
        "/telegram/webhook",
        headers={
            "X-Telegram-Bot-Api-Secret-Token": "secret-token",
            "Content-Type": "application/json"
        },
        content=b"not a json"
    )

    assert response.status_code == 400


# Кнопка меню указывает на Mini App
def test_set_chat_menu_button(monkeypatch):
    calls = []

    async def fake_call_bot_api(method, payload):
        calls.append((method, payload))

        return True

    monkeypatch.setattr(telegram_bot, "call_bot_api", fake_call_bot_api)

    import asyncio

    asyncio.run(
        telegram_bot.set_chat_menu_button(
            "https://example.com/webapp/",
            "Открыть приложение"
        )
    )

    assert len(calls) == 1

    method, payload = calls[0]

    assert method == "setChatMenuButton"

    button = payload["menu_button"]

    assert button["type"] == "web_app"
    assert button["text"] == "Открыть приложение"
    assert button["web_app"]["url"] == "https://example.com/webapp/"
