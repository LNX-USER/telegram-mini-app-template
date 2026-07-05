# Frontend

Minimal React/Vite shell for a Telegram Mini App.

## Setup

```bash
cp .env.example .env
yarn install
yarn dev
```

`VITE_API_BASE_URL` should point to the backend users API, for example:

```text
VITE_API_BASE_URL=http://127.0.0.1:8000/api/users
```

For local browser testing outside Telegram, keep `VITE_ALLOW_MOCK_INIT_DATA=true` and enable insecure dev auth in the backend `.env`.
