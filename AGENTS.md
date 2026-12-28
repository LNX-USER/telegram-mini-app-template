# Guide for AI agents

A working starter for Telegram Mini Apps: a Django API, a React app and an aiogram bot, with payments in Telegram Stars and TON. This file tells how it works, how to change it and how to check your work.

## Run and check

| What | Command |
| --- | --- |
| Start everything, no bot token needed | `python dev.py --no-browser`, then open http://localhost:5173 |
| The same in Docker | `docker compose up` |
| Backend tests | `cd backend && uv run manage.py test` |
| Bot tests | `cd bot && uv run python -m unittest` |
| Frontend | `cd frontend && yarn lint && yarn test && yarn build` |
| Python style | `uv run ruff check . && uv run ruff format .` |
| Migrations match the models | `cd backend && DJANGO_DEBUG=1 uv run manage.py makemigrations --check` |

- http://localhost:5173 opens an emulator of Telegram. The app inside it runs Telegram's own script and signs in for real.
- The checklist on the right covers every feature. After a change, go through the lines you touched.
- The admin is at `/admin/`, login `1`, password `admin`. API docs are at http://localhost:8000/api/docs/.
- Without a `.env`, any `manage.py` command except `test` needs `DJANGO_DEBUG=1`.
- Tests of parallel payments run only on Postgres. Set `POSTGRES_DB`, `POSTGRES_HOST` and `POSTGRES_PASSWORD` when you touch money.

## Map

```text
backend/telegram/    init data check, Bot API calls, base view for the bot. No imports from our apps
backend/users/       sign in on every request, referrals
backend/ledger/      balance. post_entry() is the only code that changes it
backend/shop/        products, orders, Stars, TON, refunds
backend/rewards/     free daily chest
backend/emulator/    plays Telegram on a developer machine, never on a server
backend/config/      settings, errors, urls
bot/                 /start, payments, /broadcast. Talks to the API only, never to the database
frontend/src/        telegram, api, session, payments are the core; screens is the demo
frontend/src/emulator/  the emulator page, not a part of the build
deploy/              Caddy config
```

Imports go one way: `telegram` and `config.errors`, then `users`, `ledger`, `shop` and `rewards`, `emulator`. The one exception: `users.services` calls `ledger.services` for the referral bonus.

## How it works

- **Sign in.** The app sends `Authorization: tma <initData>` with every request. The server checks Telegram's signature and finds or creates the user. There are no tokens to store. `request.user` is the Telegram user. Init data works for 24 hours.
- **Stars.** `POST /api/orders/` returns an invoice link. Telegram asks the bot, the bot asks the API. After the payment the bot writes it to a file and sends it to the API until the API confirms.
- **TON.** The app sends a transfer with the order code as its comment. The server finds the transfer on the chain.
- **Errors.** Every error is JSON with a `code`. The app translates it.

## Rules

1. Digital goods are sold for Stars only. TON is for physical goods. Telegram bans bots for breaking this, so the database refuses such products too.
2. Coins change only through `post_entry(user_id, amount, kind, key)`. The key names the event, such as `order:42`. The same key never pays twice.
3. Never trust the app about money. The price comes from the product, the payment from Telegram or the chain.
4. No network calls inside `transaction.atomic()`. Lock the order first, then the user.
5. A new endpoint is closed by default. Open it only with `OpenView`, for the bot use `BotView`.
6. Never log init data, the bot token or `BOT_SECRET`.
7. Only `src/telegram/webApp.ts` reads `window.Telegram`. Only `src/api/client.ts` calls `fetch`.
8. Every text of the app exists in `src/i18n/en.ts` and `ru.ts`, every text of the bot in both tables of `bot/texts.py`.
9. Import with aliases: `@components/Button/Button`, `@api/client`. The linter refuses `../`.
10. Comment only what the code cannot say. Name tests after the behaviour. Never weaken a test to make it pass.

## Recipes

### Add a product

No code. Admin, Products, Add. Put the picture into `frontend/public/products/` or give a full URL. To have the product in every fresh copy, add it to `PRODUCTS` in `backend/shop/management/commands/demo.py`. TON goods stay hidden until `TON_WALLET` is set.

### Add a screen

1. `frontend/src/screens/Name/Name.tsx` with `Name.module.css`.
2. A `<Route>` in `src/App.tsx`.
3. A tab in `src/components/Layout/Tabs.tsx`, its icon in `components/Icon/Icon.tsx`.
4. Texts in both languages.

Telegram's back button follows the address, it needs no code.

### Add an endpoint

1. A function in the `services` of the app, a view, a line in `urls.py`, a test.
2. `@extend_schema(responses=...)` on every method of an `APIView`, the settings test checks it.
3. To refuse: `raise Refusal("some_code")`, and `some_code` in `errors` of both languages.
4. In the app: a type in `src/api/types.ts`, then `useResource<T>('path/')` to read, `usePages<T>` for long lists, `api.post<T>` to change.
5. A public endpoint also goes to `OPEN` in `backend/config/tests/test_api.py`.

### Add a bot command

1. `bot/handlers/name.py` with a `router` and `@router.message(Command("name"))`.
2. The router in `bot/bot.py`, after `payments.router`, which must stay first.
3. Texts in `bot/texts.py`.
4. A test with `BotTestCase`: `await self.feed(message=self.message(text="/name"))`.

### Sell from any screen

```tsx
const { step, error, start } = usePayment(product, onPaid);
<Button onClick={() => start('stars')}>{t.payment.payStars(product.price_stars)}</Button>;
```

### Remove the chest

1. Delete `backend/rewards/`, its name in `INSTALLED_APPS` and its line in `config/urls.py`.
2. Delete `frontend/src/chest/` and the `@chest` alias. Put your own screen into `src/screens/Home/`.
3. Delete `Chest`, `Prize`, `Rarity` in `src/api/types.ts` and the `chest` task in `src/emulator/tasks.ts`.
4. `yarn remove three @types/three`.
5. Change the texts that mention the chest, in the app and in the bot.

### Remove the demo shop, keep payments

1. Keep `backend/shop/` and `frontend/src/payments/`. Put your goods into `demo.py`.
2. Delete `frontend/src/screens/Shop/`, its route and its tab.
3. Remove the crown from `src/screens/Profile/`.
4. Update the tasks in `src/emulator/tasks.ts`.
