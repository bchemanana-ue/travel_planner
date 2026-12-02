# Travel Planner

Backend-приложение для планирования коротких путешествий по России
на 1–3 дня: поездки, каталог мест, бюджет, история переписки,
сохранение готовых планов от AI.

Авторизация поддерживает два Mini App: **MAX** и **Telegram**.

## Стек

- Python 3.12, FastAPI 0.165
- SQLAlchemy 2.1, Alembic
- PostgreSQL 17
- Docker Compose
- pytest

## Структура проекта

```
travel_planner/
├── backend/
│   ├── app/
│   │   ├── main.py              # точка входа, подключение роутеров
│   │   ├── models.py            # таблицы SQLAlchemy
│   │   ├── schemas.py           # Pydantic-схемы
│   │   ├── max_auth.py          # проверка initData MAX
│   │   ├── telegram_auth.py     # проверка initData Telegram
│   │   ├── telegram_bot.py      # клиент Telegram Bot API
│   │   └── routers/             # trips, places, budgets, chat, ai, auth, telegram
│   ├── alembic/                 # миграции
│   ├── webapp/                  # Telegram Mini App (HTML/CSS/JS)
│   ├── scripts/                 # вебхук, тестовый initData, локальный запуск
│   ├── tests/                   # pytest
│   ├── .env.example
│   └── requirements.txt
├── deploy/Caddyfile             # HTTPS-прокси для сервера
├── docker-compose.yml
├── docker-compose.prod.yml      # серверный вариант с HTTPS
├── DEPLOY.md                    # развёртывание на VPS
├── API.md                       # описание HTTP API
└── README.md
```

## Быстрый старт

1. Создайте файл с переменными окружения:

   ```bash
   cp backend/.env.example backend/.env
   ```

   и заполните `MAX_BOT_TOKEN`, `TELEGRAM_BOT_TOKEN` и остальные значения.

2. Запустите сервисы:

   ```bash
   docker compose up --build
   ```

3. Откройте:

   - Swagger UI — <http://localhost:8000/docs>
   - Mini App — <http://localhost:8000/webapp/>
   - проверка готовности — <http://localhost:8000/ready>

Миграции применяются автоматически при старте контейнера
(`alembic upgrade head`).

## Локальный запуск без Docker

Если Docker и PostgreSQL недоступны, backend можно запустить на SQLite:

```bash
cd backend
pip install -r requirements.txt
python scripts/run_local.py
```

Схема создаётся автоматически, база — `backend/dev.db`.
Сервер слушает `http://127.0.0.1:8000`, Swagger — `/docs`,
Mini App — `/webapp/`.

Чтобы открыть Mini App в обычном браузере (вне Telegram),
сгенерируйте ссылку с тестовым initData:

```bash
python scripts/make_test_init_data.py --user-id 12345
```

Скрипт печатает готовый адрес вида
`http://localhost:8000/webapp/?initData=...`. Такая ссылка действует
сутки и создаёт отдельного тестового пользователя.

> Для запуска внутри Telegram всё равно нужен публичный HTTPS-адрес:
> кнопка `web_app` и вебхук принимают только его.

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | строка подключения к PostgreSQL |
| `MAX_BOT_TOKEN` | токен бота MAX для проверки его initData |
| `TELEGRAM_BOT_TOKEN` | токен бота из @BotFather |
| `TELEGRAM_WEBAPP_URL` | публичный HTTPS-адрес Mini App |
| `TELEGRAM_WEBHOOK_SECRET` | секрет вебхука, сверяется с заголовком Telegram |
| `TELEGRAM_INIT_DATA_MAX_AGE` | срок жизни initData в секундах, по умолчанию `86400` |
| `TELEGRAM_WEBHOOK_URL` | адрес вебхука для скрипта настройки |
| `TELEGRAM_API_BASE_URL` | адрес Bot API, по умолчанию `https://api.telegram.org` |

## Авторизация

Пользователь определяется по подписанным данным мессенджера.
Оба провайдера используют один и тот же алгоритм HMAC-SHA256,
но разные идентификаторы в таблице `users`.

### MAX

Frontend передаёт данные авторизации в заголовке `X-Max-Init-Data`.
Первая авторизация выполняется через `POST /auth/max`.

### Telegram Mini App

Frontend передаёт `Telegram.WebApp.initData` в заголовке
`X-Telegram-Init-Data`. Первая авторизация выполняется через
`POST /auth/telegram`, профиль доступен в `GET /auth/me`.

Проверка подписи описана в `backend/app/telegram_auth.py`:

- `data_check_string` — все поля initData, отсортированные по ключу,
  в формате `key=value` через перевод строки, без поля `hash`;
- `secret_key = HMAC_SHA256(key="WebAppData", msg=bot_token)`;
- `hash = HMAC_SHA256(key=secret_key, msg=data_check_string)`;
- дополнительно проверяется свежесть `auth_date`.

Если переданы оба заголовка, приоритет у Telegram.

> Пользователи MAX и Telegram — разные учётные записи:
> автоматической привязки аккаунтов нет.

## Настройка Telegram Mini App

1. Создайте бота в [@BotFather](https://t.me/botfather) командой `/newbot`
   и укажите токен в `TELEGRAM_BOT_TOKEN`.

2. Получите публичный HTTPS-адрес. Для локальной разработки удобны
   туннели:

   ```bash
   ngrok http 8000
   # или
   cloudflared tunnel --url http://localhost:8000
   ```

3. Пропишите в `backend/.env`:

   ```env
   TELEGRAM_WEBAPP_URL=https://your-domain/webapp/
   TELEGRAM_WEBHOOK_SECRET=случайная-строка
   TELEGRAM_WEBHOOK_URL=https://your-domain/telegram/webhook
   ```

4. Установите вебхук и кнопку меню:

   ```bash
   cd backend
   python scripts/set_telegram_webhook.py
   python scripts/set_telegram_webhook.py --menu-button
   ```

   Если backend запущен в Docker, скрипты удобнее выполнить внутри
   контейнера — там уже установлены все зависимости:

   ```bash
   docker compose exec backend python scripts/set_telegram_webhook.py
   ```

   Проверить текущий вебхук: `python scripts/set_telegram_webhook.py --info`.

5. Отправьте боту `/start` — он ответит кнопкой запуска приложения.
   Кнопка меню (`--menu-button`) открывает приложение из чата в один тап.

6. Чтобы открыть Mini App в обычном браузере, сгенерируйте тестовые
   данные авторизации:

   ```bash
   cd backend
   python scripts/make_test_init_data.py --user-id 12345
   ```

   Скрипт напечатает ссылку вида
   `http://localhost:8000/webapp/?initData=<подписанные данные>`.
   Такие данные годятся только для отладки: они подписаны вашим
   ботом и живут ограниченное время.

> Развёртывание на сервере с доменом и HTTPS — в
> [DEPLOY.md](DEPLOY.md).

### Что умеет Mini App

`backend/webapp/` — статическая страница без сборки:

- авторизуется через `POST /auth/telegram`;
- показывает список поездок пользователя;
- создаёт и удаляет поездки;
- использует тему оформления Telegram (`--tg-theme-*`).

Страница раздаётся самим backend по адресу `/webapp/`, поэтому
CORS не требуется. Если вы вынесете frontend на другой домен,
понадобится `CORSMiddleware` и разрешение заголовка
`X-Telegram-Init-Data`.

## Вебхук бота

`POST /telegram/webhook` принимает обновления Telegram:

- проверяет заголовок `X-Telegram-Bot-Api-Secret-Token`;
- на `/start` и `/app` присылает кнопку запуска Mini App;
- на данные из `Telegram.WebApp.sendData` отвечает подтверждением.

Если `TELEGRAM_WEBHOOK_SECRET` не задан, вебхук отвечает `503`,
чтобы нельзя было подделать обновления.

## База данных

Схема описана в `backend/app/models.py`, изменения — в миграциях Alembic.

```bash
cd backend
alembic upgrade head
alembic revision --autogenerate -m "описание изменения"
```

Миграция `3c7b9e14f2a5` добавляет `users.telegram_user_id`
и делает `users.max_user_id` необязательным: пользователь может прийти
из любого мессенджера. Ограничение `ck_users_identity_present`
требует, чтобы был заполнен хотя бы один идентификатор.

## Тесты

```bash
cd backend
pytest tests
```

Тесты используют SQLite в памяти и не требуют PostgreSQL.
Если зависимости не установлены локально, запустите их в контейнере:

```bash
docker compose exec backend pytest tests
```

## Полезные скрипты

| Скрипт | Назначение |
|---|---|
| `scripts/set_telegram_webhook.py` | установка, проверка и удаление вебхука |
| `scripts/make_test_init_data.py` | ссылка на Mini App с тестовым initData |
| `create_test_user.py` | тестовый пользователь MAX |
| `make_admin.py` | выдать роль `admin` тестовому пользователю |
| `check_db.py` | проверка подключения к базе |
