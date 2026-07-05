# Telegram Mini App Base Template

A small public starter for Telegram Mini Apps with a Django REST backend, a React/Vite frontend, and an optional Aiogram bot.

## Stack

- Backend: Django, Django REST Framework, Simple JWT, drf-spectacular
- Frontend: React, TypeScript, Vite
- Bot: Aiogram 3
- Local database: SQLite by default
- Optional database: PostgreSQL through environment variables

## Project Structure

```text
backend/   Django API, Telegram initData auth, OpenAPI docs
frontend/  Minimal Telegram Mini App shell
bot/       Optional Telegram bot with /start, registration, admin broadcast hooks
```

## Backend

```bash
cd backend
cp .env.example .env
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Useful URLs:

- Health check: `http://127.0.0.1:8000/api/health/`
- OpenAPI schema: `http://127.0.0.1:8000/api/schema/`
- Swagger UI: `http://127.0.0.1:8000/api/docs/`
- Telegram auth: `POST /api/users/auth/`
- User registration: `POST /api/users/register/`

Local development can use unsigned mock `initData` when `TELEGRAM_BOT_TOKEN` is empty and `TELEGRAM_AUTH_ALLOW_INSECURE_DEV=true`. In production, set `TELEGRAM_BOT_TOKEN` and turn insecure dev auth off.

## Frontend

```bash
cd frontend
cp .env.example .env
yarn install
yarn dev
```

The frontend reads Telegram data in this order:

1. `window.Telegram.WebApp.initData`
2. `VITE_TELEGRAM_INIT_DATA`
3. A local mock payload when `VITE_ALLOW_MOCK_INIT_DATA=true`

The `@` alias points to `frontend/src`.

## Bot

```bash
cd bot
cp .env.example .env
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python bot.py
```

Set these variables before running a real bot:

- `TELEGRAM_BOT_TOKEN`
- `APP_NAME`
- `WEB_APP_URL`
- `BACKEND_URL`
- `ADMIN_IDS` for admin commands

The bot is intentionally neutral. All app names, URLs, button labels, admin IDs, and webhook paths are configured through environment variables.

## Notes for Publishing

- Keep real `.env` files out of git.
- `backend/venv`, `frontend/node_modules`, SQLite databases, logs, build output, and caches are ignored.
- Replace placeholder URLs and secrets before deployment.
- Add your own product pages and domain-specific models on top of this template.

## License

MIT
