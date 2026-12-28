# Deploy to a server

You need a Linux server with [Docker](https://docs.docker.com/engine/install/) 25 or newer, a domain and a bot token from [@BotFather](https://t.me/BotFather). Run all commands on the server, in the folder of the project.

## First start

1. Add a DNS record of type A that points your domain to the server. Open ports 80 and 443. The https certificate is issued without your help, but only when both are ready.

2. Get the code:

   ```bash
   git clone https://github.com/LNX-USER/telegram-mini-app-template.git
   cd telegram-mini-app-template
   cp .env.example .env
   chmod 600 .env
   ```

3. Write three random secrets into `.env`. Do it once: Postgres remembers the password from its first start.

   ```bash
   for name in SECRET_KEY BOT_SECRET POSTGRES_PASSWORD; do
     sed -i "s/^$name=.*/$name=$(openssl rand -hex 32)/" .env
   done
   ```

4. Open `.env` and fill in the rest:

   | Value | What it is |
   | --- | --- |
   | `TELEGRAM_BOT_TOKEN` | From @BotFather. Required |
   | `DOMAIN` | `app.example.com`, without `https://`. Required |
   | `SUPPORT_CONTACT`, `TERMS_URL` | Required by Telegram if you take payments |
   | `ADMIN_IDS` | Telegram IDs that may use `/broadcast` and hear about refused payments |

   `WEB_APP_URL` stays empty, the server takes it from `DOMAIN`.

5. Start:

   ```bash
   docker compose -f compose.prod.yml up -d --build
   ```

   Always pass `-f compose.prod.yml`. Plain `docker compose up` starts the emulator, which signs people in without Telegram.

6. Create an administrator before you open the app yourself. It asks for your Telegram ID and a password:

   ```bash
   docker compose -f compose.prod.yml exec api python manage.py createsuperuser
   ```

   If the ID is already taken, use the two commands from [telegram.md](telegram.md#create-an-administrator): put `docker compose -f compose.prod.yml exec api python` in place of `DJANGO_DEBUG=1 uv run`.

7. The shop is empty. Add your products at `https://your-domain/admin/`, or take the demo ones:

   ```bash
   docker compose -f compose.prod.yml exec api python manage.py demo
   ```

8. In @BotFather set `https://your-domain` as the Main Mini App, the way it is done in [telegram.md](telegram.md), step 4. Send `/start` to the bot.

## Update and logs

```bash
git pull
docker compose -f compose.prod.yml up -d --build
```

Migrations run before the new version starts. After a change in `.env` run the second command too.

```bash
docker compose -f compose.prod.yml ps -a
docker compose -f compose.prod.yml logs -f --tail 100 api bot
```

`migrate` with the status `Exited (0)` is fine, it has done its work.

## Backup

Two places hold data: Postgres, and the volume of the bot with payments that have not reached the API yet.

```bash
docker compose -f compose.prod.yml exec -T db pg_dump -U postgres -Fc app > app.dump

docker compose -f compose.prod.yml stop bot
docker compose -f compose.prod.yml run --rm --no-deps -T bot tar cz -C /data . > bot.tgz
docker compose -f compose.prod.yml start bot
```

The bot stops for a few seconds, and Telegram keeps its messages until it is back. Copy both files and `.env` to another machine.

To restore, on this server or a new one. This replaces everything in the database:

```bash
docker compose -f compose.prod.yml up -d --build
docker compose -f compose.prod.yml stop api bot ton
docker compose -f compose.prod.yml exec -T db pg_restore -U postgres -d app --clean --if-exists --single-transaction < app.dump
docker compose -f compose.prod.yml run --rm --no-deps -T bot tar xz -C /data < bot.tgz
docker compose -f compose.prod.yml up -d
```

`docker compose -f compose.prod.yml down` keeps the data. The same command with `-v` deletes it for good.

## TON

- Set `TON_WALLET` to sell physical goods. The wallet must be active: send any transfer from it once.
- To rehearse without money, set `TON_NETWORK=testnet` and use a testnet wallet.
- `TONCENTER_API_KEY` raises the request limit. The key is free, from @tonapibot.
- The server looks for the transfer on the chain by the code in its comment. If the buyer closes the app, the `ton` container finds the payment within minutes. An order waits for three days.
- Paid orders and delivery addresses are in the admin, Orders. Nobody sends you a message about them.
- A refund in TON is a transfer you make by hand. The refund button is for Stars only.

## What is closed from outside

- Only ports 80 and 443 are open. Postgres and the API are reachable inside Docker only.
- `/api/bot/` answers 404 to the internet. The bot calls it inside Docker with `BOT_SECRET`.
- The emulator and the API docs do not exist on a server.
- `/admin/` is open to everyone who knows the password. After five wrong tries it locks for 15 minutes for that address. Choose a long password.
