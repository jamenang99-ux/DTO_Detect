# Runbook — ScanBot on Windows 10 / Docker (WSL2)

Target: Windows 10 with Docker Desktop + WSL2, Git for Windows. Linux commands
are shown for the server; Windows equivalents are noted. Keep files LF
(`.gitattributes` enforces this for `.sh` and `Dockerfile`).

> Safe test data only: `example.com`, `testsafebrowsing.appspot.com`, the EICAR
> test string, and a local blocklist entry. Do not use real malware or real
> malicious domains.

---

## 1. Prerequisites and environment check

```powershell
git --version
docker --version
docker compose version
```

Expected: Git for Windows, Docker Desktop with the WSL2 engine, Compose v2.

Optional, for the test gate on the host: Python 3.12+ and `pip`.

Check that `.env` exists **without printing values**:

```powershell
Test-Path .env
```

```powershell
# from Git Bash / WSL
test -f .env && echo "env: yes" || echo "env: no"
```

Confirm variables are set, not their values:

```bash
grep -c '^BOT_TOKEN=.\{20,\}' .env
grep -c '^POSTGRES_PASSWORD=.\{1,\}' .env
```

Expected: `1` for each (do not paste the values into logs or chat).

---

## 2. Get the code and configure `.env`

```powershell
git clone <REMOTE_URL> DTO_Detect
cd DTO_Detect
git checkout main
git status
```

```powershell
copy .env.example .env
```

Edit `.env` (not in chat) and set at least:

- `BOT_TOKEN` — a **new** token from BotFather. If a token was ever pasted into
  chat, revoke it in BotFather first.
- `POSTGRES_PASSWORD` — long random value.
- `TI_URL_PROVIDER` — `web_risk`, `safe_browsing`, or `none`.
- `TI_HASH_PROVIDER` — `virustotal` or `none`.
- The matching API key(s), if used.
- `BOT_MODE=polling` for now (no public IP/domain needed).
- `STRIP_ALL_QUERY=true` unless you must scan signed URLs.

Never commit `.env`; it is gitignored. Only `.env.example` is tracked.

---

## 3. Run the test gate (before starting)

Host Python (PowerShell/Git Bash):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
ruff format --check app migrations tests
ruff check app migrations tests
pytest -q
```

Expected: formatting clean, all checks pass, all tests collected/passed. On this
project the suite is 67 tests; if the count changes, all should pass.

If Python is unavailable, run the tests in a container with dev extras installed;
do not skip the gate because the container is "just for deployment".

---

## 4. Migrate and start (polling)

```powershell
docker compose up -d --build postgres redis
docker compose run --rm bot alembic upgrade head
docker compose up -d --build
docker compose ps
docker compose logs -f bot
```

`BOT_MODE=polling` is the default in `.env.example`. Polling needs no inbound
ports and no public DNS. Postgres/Redis are on an internal Docker network and
must not publish 5432/6379.

Check health without printing secrets:

```powershell
docker compose exec bot python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=3).read().decode())"
```

Expected: `{"status":"ok","db":"ok","redis":"ok"}` (or `503` with the failing
component marked `error`).

---

## 5. Webhook (only when a domain and TLS exist)

Set in `.env`:

```
BOT_MODE=webhook
DOMAIN=scan.example.com
WEBHOOK_URL=https://scan.example.com/webhook
WEBHOOK_SECRET=<32+ random characters>
```

Then:

```powershell
docker compose --profile webhook up -d --build
docker compose logs -f bot caddy
```

Caddy obtains TLS automatically. Do not run polling and webhook at the same time
(Telegram returns 409). Switching modes: restart the bot; it deletes the webhook
when starting polling.

---

## 6. Safe test checklist

Use a private chat and a test group. Add the bot to the group and make it an admin
with Delete/Restrict permissions before group tests.

1. `/start` and `/help` — expect the welcome/help text and buttons.
2. Forward `https://example.com` — expect a clean/suspicious verdict depending on
   provider coverage; no moderation in private chat.
3. `https://testsafebrowsing.appspot.com/` — only meaningful with
   `TI_URL_PROVIDER=safe_browsing`; use it as the documented Safe Browsing smoke
   target.
4. Upload the EICAR test file (string below) as a document — expect
   `suspicious` with "not found in threat databases", **not** `dangerous`.
   The bot hashes files; it does not scan content.

   ```
   X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*
   ```

5. Rate limit: run 11 checks quickly as one user — the 11th should say
   "Too many checks in a short time".
6. Group moderation with a safe blocklist entry:

   ```bash
   docker compose exec -T postgres psql -U komnot -d komnot \
     -c "INSERT INTO blocklist (pattern, match_type, reason) VALUES ('test-danger.example','domain','safe test') ON CONFLICT (pattern) DO NOTHING;"
   ```

   In the test group (protection enabled, bot admin), forward
   `http://test-danger.example/x` — expect the message deleted, one warning, and
   (if restrict is on) a 1-hour restriction. Clean up:

   ```bash
   docker compose exec -T postgres psql -U komnot -d komnot \
     -c "DELETE FROM blocklist WHERE pattern='test-danger.example';"
   ```

7. Large file: a real 20 MB+ document should be rejected with "larger than
   20 MB" and no download. A small APK verifies the hash path (expect
   `suspicious`/not found unless the hash is known).

Do not upload real malware to "test" the dangerous path; the blocklist entry above
exercises the same moderation code safely.

---

## 7. Backup and restore

Backup (Git Bash / WSL; `backup.sh` is LF and executable):

```bash
cd /path/to/DTO_Detect
bash backup.sh
ls -l backups/
```

It runs `pg_dump` through Compose, gzips it, and keeps 14 days. Copy a backup
off the server.

Restore (verify the archive first with `gzip -t`):

```bash
docker compose down
docker compose up -d postgres
docker compose exec -T postgres psql -U komnot -d komnot \
  -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
gunzip -c backups/komnot-YYYYmmddTHHMMSS.sql.gz \
  | docker compose exec -T postgres psql -U komnot -d komnot
docker compose up -d
```

Schedule: cron on Linux, Task Scheduler on Windows (run `bash backup.sh` from
Git Bash). The repo does not install a scheduler.

---

## 8. Update and rollback

Update (take a backup first):

```powershell
git pull --ff-only
docker compose build bot
docker compose run --rm bot alembic upgrade head
docker compose up -d
docker compose logs -f bot
```

Rollback:

```powershell
git checkout <previous-commit-or-tag>
docker compose build bot
docker compose up -d
```

Migrations are forward-only. If a release includes a migration you must undo,
write a new downgrade migration and restore a backup if needed; do not rely on
`alembic downgrade` blindly. Always back up before an upgrade.

---

## 9. Retention and maintenance

```bash
docker compose exec -T bot python -m app.cleanup --days 90
```

Schedule daily (cron/Task Scheduler). `/health` checks PostgreSQL and Redis; it
does not check third-party TI availability.

Logs:

```bash
docker compose logs --tail=200 bot
```

The logging filter redacts `token/key/secret/password=...` values, but do not rely
on it as a substitute for not logging sensitive data.

---

## 10. Troubleshooting

| Symptom | Check |
|---|---|
| `409 Conflict` on start | Polling + webhook both configured; set one `BOT_MODE` and restart |
| `403` on webhook | `WEBHOOK_SECRET` mismatch, DNS/Caddy path, or wrong URL |
| `401` from Telegram | `BOT_TOKEN` invalid/revoked |
| `/health` 503 | `db` or `redis` is `error`; `docker compose logs postgres redis` |
| Group messages not actioned | Bot not admin, group protection disabled, or owner toggles off |
| File always suspicious | Hash-only lookup: unknown hash cannot prove safety; add a hash provider or accept the policy |
| Provider errors | API key/quota; provider outage is not a detection and must not become `dangerous` |
| Tests fail on Windows | Check LF endings (`.gitattributes`), Python version, and that `.env` is not in the way of `DATABASE_URL` tests |

---

## 11. Hard rules

- Never print, log, commit, or paste tokens/API keys. `.env` is gitignored.
- No force push, no other branches/tags, no push without explicit approval and the
  exact remote URL. If auth fails, run `gh auth login` yourself.
- No real malware domains or personal data in docs/tests. Use `.example`,
  `testsafebrowsing.appspot.com`, and EICAR.
- Run `ruff format --check`, `ruff check`, and `pytest` before every commit.
- Stay within the spec; mark `[ASSUMPTION]` when unsure.