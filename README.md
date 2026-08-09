# anonbot — анонимные сообщения в Telegram / anonymous Telegram messaging

Бот выдаёт каждому владельцу персональную ссылку вида
`https://t.me/<bot>?start=<6 символов>`. По этой ссылке любой может написать
владельцу анонимно, а владелец может ответить — переписка остаётся двусторонней
и анонимной для обеих сторон. Интерфейс на русском и английском.

Every owner gets a personal `https://t.me/<bot>?start=<6 chars>` link. Anyone
who opens it can message the owner anonymously, and the owner can reply — the
conversation stays two-way and anonymous for both sides. UI in Russian and
English.

## Как это устроено

| Слой | Что делает |
| --- | --- |
| `bot/handlers` | `/start` (deep link), `/link`, `/settings`, `/cancel`, `/help`, `/delete_me`, админ-команды, inline-кнопки |
| `bot/middlewares` | сессия БД на апдейт, загрузка пользователя, троттлинг, логи и метрики |
| `services/relay.py` | валидация, лимиты, доставка сообщения в нужную сторону |
| `services/moderation.py` | жалобы, дедупликация жалоб, авто-бан по порогу |
| `services/ratelimit.py` | Redis-счётчики окон и защита от дублей |
| `db/` | модели SQLAlchemy 2 (async), репозитории, миграции Alembic |

### Что делает переписку анонимной

* сообщения **никогда не форвардятся** — форвард-заголовок раскрывает автора;
* текст пересылается как **новое** сообщение, а форматирование срезается:
  entity `text_mention` содержит объект пользователя-автора;
* медиа копируется через `copyMessage` по `file_id`, подпись пере-отправляется
  без entities;
* ответ владельца привязывается к диалогу через `reply_to_message` — по паре
  `(chat_id, message_id)` доставленного сообщения, поэтому несколько диалогов
  не путаются между собой;
* Telegram ID в логи попадают только как усечённый хеш.

### Защита от злоупотреблений

* whitelist типов контента (`ALLOWED_CONTENT_TYPES`), по умолчанию text, photo,
  video, voice, video_note, animation, sticker;
* лимит длины текста;
* троттлинг апдейтов на пользователя (окно `THROTTLE_WINDOW_SECONDS`);
* лимиты отправки в минуту и в час, лимит новых диалогов в сутки;
* блокировка повторной отправки одинакового текста в окне
  `DUPLICATE_WINDOW_SECONDS`;
* блокировка диалога владельцем;
* жалобы (одна на сообщение от одного отправителя) и авто-бан при
  `REPORTS_TO_AUTOBLOCK`;
* `/delete_me` удаляет профиль вместе с диалогами и сообщениями, отдельная
  задача чистит сообщения старше `MESSAGE_RETENTION_DAYS`.

## Локальная разработка

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pre-commit install

docker compose -f docker-compose.dev.yml up -d   # postgres + redis
cp .env.example .env                             # впишите BOT_TOKEN
alembic upgrade head
anonbot                                          # long polling
```

Проверки:

```bash
ruff check . && ruff format --check . && mypy && pytest
```

Тесты, которым нужен PostgreSQL, используют `TEST_DATABASE_URL`
(по умолчанию `postgresql+asyncpg://anonbot:anonbot@localhost:5432/anonbot_test`)
и пропускаются, если база недоступна. Redis подменяется `fakeredis`.

## Деплой на свой сервер

```bash
git clone <repo> && cd anon-bot
cp .env.example .env
# BOT_TOKEN, MODE=webhook, WEBHOOK_BASE_URL=https://bot.example.com,
# WEBHOOK_SECRET=$(openssl rand -hex 32), POSTGRES_PASSWORD=..., DOMAIN=...
docker compose up -d --build
```

`docker compose` поднимает бота, PostgreSQL, Redis и Caddy. Caddy сам получает
TLS-сертификат для `DOMAIN` и проксирует наружу только `/tg/webhook` и
`/healthz`; порт `8080` бота внутри сети, метрики (`/metrics`) снаружи не
торчат. Миграции применяются на старте контейнера (`deploy/entrypoint.sh`).
Требования к серверу минимальны: 1 vCPU / 1 GB RAM, открытые 80 и 443, домен
с A-записью на сервер.

Альтернативы своему VPS: Fly.io или Railway (webhook «из коробки» + managed
Postgres/Redis), Hetzner/Timeweb + этот же compose, либо polling-режим вообще
без публичного домена — он работает и за NAT, только чуть медленнее и без
горизонтального масштабирования.

## Конфигурация

Все настройки читаются из окружения (см. `.env.example`); секреты в репозиторий
не попадают. Ключевые переменные: `BOT_TOKEN`, `MODE` (`polling`/`webhook`),
`WEBHOOK_BASE_URL`, `WEBHOOK_SECRET`, `DATABASE_URL`, `REDIS_URL`,
`ADMIN_IDS`, лимиты из раздела выше.
