# ScanBot — deployment guide

Self-hosted Telegram link/file threat checker. Python 3.12, aiogram, PostgreSQL 16,
Redis 7, Caddy (optional, webhook mode only).

Tested target: Ubuntu 22.04 / 24.04 LTS. No Docker-in-Docker required.

## 1. Prerequisites

- A Linux server (2 vCPU / 2 GB RAM is enough for a few thousand scans/day)
- A domain name pointed at the server **only if you want webhook mode**
- Docker Engine + the Compose plugin (https://docs.docker.com/engine/install/ubuntu/)
- A Telegram bot token from @BotFather
- Optional API keys: Google Web Risk, VirusTotal

```bash
sudo apt update
sudo apt install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker "$USER"   # log out/in
```

## 2. Install the project

```bash
sudo mkdir -p /opt/scanbot && sudo chown "$USER" /opt/scanbot
cd /opt/scanbot
# copy the project (git clone, scp, or upload)
cp .env.example .env
chmod 600 .env
```

Edit `.env`:

```bash
nano .env
```

Required values:

| Variable | Notes |
|---|---|
| `BOT_TOKEN` | From @BotFather |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | Keep `komnot` or change all three |
| `BOT_MODE` | `polling` (no public IP) or `webhook` (public HTTPS) |
| `TI_URL_PROVIDER` | `web_risk` (default), `safe_browsing`, or `none` |
| `TI_HASH_PROVIDER` | `virustotal` (default) or `none` |
| `GOOGLE_WEB_RISK_API_KEY` | Required when provider is `web_risk` |
| `VIRUSTOTAL_API_KEY` | Required when hash provider is `virustotal` |
| `WEBHOOK_URL` | Required in webhook mode, e.g. `https://scan.example.com/webhook` |
| `WEBHOOK_SECRET` | Random string, **at least 32 chars** |
| `DOMAIN` | Caddy domain in webhook mode |

Generate secrets:

```bash
openssl rand -hex 32   # paste into POSTGRES_PASSWORD and WEBHOOK_SECRET
```

Do not commit `.env`. It is git-ignored.

## 3. Run migrations

The container does not run migrations automatically (safer for production).

Polling mode:

```bash
docker compose run --rm bot alembic upgrade head
```

Webhook mode: start the database first, then migrate:

```bash
docker compose up -d postgres redis
docker compose run --rm bot alembic upgrade head
```

Check status: `docker compose run --rm bot alembic current`.

## 4. Start the bot

### Polling (no public IP / internal network)

```bash
BOT_MODE=polling docker compose up -d --build
docker compose logs -f bot
```

No ports are published by the bot, Postgres, or Redis. The bot polls
`getUpdates` and reaches Telegram outbound-only.

### Webhook (public HTTPS domain)

Set in `.env`:

```
BOT_MODE=webhook
DOMAIN=scan.example.com
WEBHOOK_URL=https://scan.example.com/webhook
WEBHOOK_SECRET=<32+ random chars>
```

Then:

```bash
docker compose --profile webhook up -d --build
docker compose logs -f bot caddy
```

Caddy obtains and renews the TLS certificate automatically. The webhook path is
`/webhook` and Telegram must send the `X-Telegram-Bot-Api-Secret-Token` header;
aiogram verifies it and returns 403 on mismatch.

Do not run polling and webhook at the same time — Telegram returns 409 Conflict.
Switching modes: `deleteWebhook` / `deleteWebhook` is handled by the bot on start.

## 5. Firewall and network exposure

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status
```

Only 80/443 (webhook) may be public. Postgres (5432) and Redis (6379) are on a
Docker `internal` network with **no published ports**. Verify:

```bash
docker compose ps
docker port postgres   # should print nothing
docker port redis      # should print nothing
ss -lntp | grep -E '5432|6379' || echo "db ports not listening publicly"
```

The bot listens on 8080 **inside** the Compose network only (no `ports:` entry);
Caddy reaches it as `bot:8080`.

## 6. Backups and retention

Backup script (uses `docker compose exec postgres pg_dump`):

```bash
chmod +x backup.sh
./backup.sh
ls -l backups/
```

Daily cron (system cron or `crontab -e`):

```cron
17 3 * * * cd /opt/scanbot && ./backup.sh >> /var/log/scanbot-backup.log 2>&1
30 3 * * * cd /opt/scanbot && docker compose exec -T bot python -m app.cleanup --days 90 >> /var/log/scanbot-cleanup.log 2>&1
```

Restore (verify the backup first with `gzip -t`):

```bash
docker compose down
docker compose up -d postgres
# create a fresh database, then restore
docker compose exec -T postgres psql -U komnot -d komnot -c 'DROP SCHEMA public CASCADE; CREATE SCHEMA public;'
gunzip -c backups/komnot-YYYYmmddTHHMMSS.sql.gz | docker compose exec -T postgres psql -U komnot -d komnot
docker compose up -d
```

Keep at least one copy off the server (S3/rsync). Backups contain scan metadata
(domains/hashes, verdicts), not message text and not file contents.

## 7. Update and rollback

Update:

```bash
cd /opt/scanbot
git pull --ff-only
docker compose build bot
docker compose run --rm bot alembic upgrade head
docker compose up -d
docker compose logs -f bot
```

Rollback:

```bash
cd /opt/scanbot
git checkout <previous-tag-or-commit>
docker compose build bot
docker compose up -d
```

Migrations are forward-only. If a release includes a migration you need to undo,
write a new downgrade migration and run it deliberately; do not rely on
`alembic downgrade` in production without a restore point. Always take a backup
before an upgrade.

## 8. Health, logs, monitoring

```bash
curl -fsS http://127.0.0.1:8080/health   # only inside the network/through Caddy
docker compose ps
docker compose logs --tail=200 bot
```

`/health` returns `200 {"status":"ok","db":"ok","redis":"ok"}` or `503` with
the failing component set to `"error"`. The Compose healthcheck polls it every 30s and the bot restarts
unless stopped.

Structured logs are plain text with a redaction filter for `token/key/secret=`
pairs. The bot never logs message text or file bytes.

Suggested external checks: an uptime pinger on
`https://your-domain/health` (webhook mode), and an alert if
`docker compose ps` shows the bot not healthy for 2 minutes.

## 9. Troubleshooting

| Symptom | Check |
|---|---|
| `409 Conflict` on start | Polling + webhook both configured. Set `BOT_MODE` to one mode and restart. |
| `403` on webhook | `WEBHOOK_SECRET` differs from the one Telegram was given; check Caddy path and DNS. |
| `401 Unauthorized` from Telegram | `BOT_TOKEN` invalid or malformed. |
| Health `503`, `db=error` | PostgreSQL not healthy; `docker compose logs postgres`; run migrations. |
| `alembic` complains about the version table | Restore a backup or run `alembic current`; do not edit the version table by hand. |
| Bot silent in groups | Group protection must be enabled by an admin via `/settings` in the group, and the bot must be admin with Delete/Restrict rights. |
| Files always "suspicious" | Hash-only lookup: an unknown hash cannot be proven clean. Add a TI hash provider or accept the policy. |

## 10. Resource notes

- Redis is a cache/queue with AOF enabled; it can be rebuilt from Postgres.
- No file contents are stored: downloads are streamed through SHA-256 and discarded.
- The 20 MB Telegram download limit is enforced before/during download.
- RDAP lookups are per unique domain and are cached only by the Redis verdict cache
  (not separately); a large first-day scan volume will incur RDAP calls.