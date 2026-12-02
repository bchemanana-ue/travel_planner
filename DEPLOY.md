# Развёртывание на сервере

Да, проект разворачивается на обычном VPS: в нём уже есть `Dockerfile`
и `docker-compose.yml`, а для HTTPS — готовый `docker-compose.prod.yml`
с Caddy (сертификат Let's Encrypt получается автоматически).

Что понадобится:

- VPS с Ubuntu 22.04/24.04 (хватает 1 CPU и 1 ГБ RAM);
- домен, A-запись которого указывает на IP сервера;
- открытые порты `80` и `443`;
- токен бота от @BotFather.

## 1. Установить Docker

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2
sudo usermod -aG docker $USER
```

После `usermod` перелогиньтесь, чтобы команда `docker` работала без sudo.
На Ubuntu 22.04 пакет может называться `docker-compose-plugin` —
подойдёт любой вариант с `docker compose` (v2).

## 2. Скопировать проект

```bash
sudo mkdir -p /opt/travel_planner
sudo chown $USER:$USER /opt/travel_planner
git clone <адрес-репозитория> /opt/travel_planner
cd /opt/travel_planner
```

Если репозитория с git нет, скопируйте каталог `travel_planner`
на сервер, например через `scp -r`.

## 3. Заполнить переменные окружения

```bash
cp backend/.env.example backend/.env
nano backend/.env
```

Обязательные значения:

```env
DATABASE_URL=postgresql+psycopg://travel_user:travel_password@db:5432/travel_planner

TELEGRAM_BOT_TOKEN=<токен из @BotFather>
TELEGRAM_WEBAPP_URL=https://example.com/webapp/
TELEGRAM_WEBHOOK_SECRET=<openssl rand -hex 24>
TELEGRAM_WEBHOOK_URL=https://example.com/telegram/webhook
```

Домен подставьте свой. `DATABASE_URL` внутри Docker остаётся таким,
как в примере: имя хоста `db` — это сервис PostgreSQL из compose.

## 4. Запустить сервисы с HTTPS

```bash
echo "DOMAIN=example.com" > .env
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

`DOMAIN` в корневом `.env` нужен Caddy: он выпустит сертификат
и будет проксировать запросы в backend.

Проверка:

```bash
curl -I https://example.com/health
curl https://example.com/ready
```

`/ready` должен вернуть `{"status":"ready","database":"connected"}`.
Миграции Alembic применяются автоматически при старте backend.

> Порт `8000` нужен только для отладки. Снаружи его лучше закрыть
> фаерволом или заменить в `docker-compose.yml`
> `"8000:8000"` на `"127.0.0.1:8000:8000"`.

## 5. Подключить бота

```bash
docker compose exec backend python scripts/set_telegram_webhook.py
docker compose exec backend python scripts/set_telegram_webhook.py --menu-button
docker compose exec backend python scripts/set_telegram_webhook.py --info
```

Первая команда ставит вебхук, вторая — кнопку меню в чате с ботом,
третья показывает состояние (`last_error_message` подскажет причину,
если Telegram не может достучаться до сервера).

После этого отправьте боту `/start` — он пришлёт кнопку запуска
приложения, и та же кнопка появится в меню чата.

## 6. Обновление версии

```bash
cd /opt/travel_planner
git pull
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

## 7. Резервная копия базы

```bash
docker compose exec db pg_dump -U travel_user travel_planner > backup.sql
```

Восстановление:

```bash
cat backup.sql | docker compose exec -T db psql -U travel_user -d travel_planner
```

## Если вместо Caddy нужен nginx

Caddy можно не запускать: поставьте nginx и certbot на сам сервер,
а `backend` оставьте на `127.0.0.1:8000`. Минимальный конфиг:

```nginx
server {
    listen 443 ssl;
    server_name example.com;

    ssl_certificate     /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Сертификат: `sudo certbot --nginx -d example.com`.

## Диагностика

| Симптом | Что проверить |
|---|---|
| `curl https://домен/health` не отвечает | DNS-запись, порты 80/443, `docker compose ps` |
| `/ready` возвращает 503 | контейнер `db`, логи `docker compose logs db` |
| бот молчит на `/start` | `scripts/set_telegram_webhook.py --info`, поле `last_error_message` |
| Mini App открывается пустым | `TELEGRAM_WEBAPP_URL` должен заканчиваться на `/webapp/` и быть `https://` |
| 502 от Caddy | backend не поднялся: `docker compose logs backend` |

Логи: `docker compose logs -f backend`.
