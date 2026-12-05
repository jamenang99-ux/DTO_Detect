# ScanBot

A self-hosted Telegram security bot that checks links and file hashes for scams and
malware, in **Khmer and English**. It is inspired by the behavior of a
"detect bot": forward or send a link/file, get a verdict, a machine-readable reason
list, and a recommended action.

The Komnot reference analysis that motivated this build is kept in `docs/`
(see `docs/komnot-reference-README.md`).

## What it does

- Extracts URLs from message entities and raw text (handles UTF-16 entity offsets,
  so Khmer text does not break slicing).
- Normalizes domains: lowercase, IDNA/punycode, tracking-param removal.
- Checks in order: local blocklist → URL threat intel → (for files) SHA-256 threat
  intel → heuristics. Stops at the first dangerous result.
- Returns exactly one of `clean`, `suspicious`, `dangerous`, with reasons that are
  stable codes (`blocklist_hit`, `ti_malicious`, `brand_lookalike`, …).
- Never lets heuristics produce `dangerous`: they can only raise `clean` to
  `suspicious`.
- Works in private chat and in groups (bot as admin: delete the message, warn once
  per incident, optionally restrict the sender).
- Stores only user id, domain/hash, verdict, reason codes, timestamp, and chat id
  (for group dedupe). No message text, no file contents, no profiles.
- Purges scan records older than 90 days.

## Quick start (Docker)

```bash
cp .env.example .env
chmod 600 .env
# edit .env: BOT_TOKEN, POSTGRES_PASSWORD, and at least one TI provider key

docker compose up -d --build postgres redis
docker compose run --rm bot alembic upgrade head
BOT_MODE=polling docker compose up -d
docker compose logs -f bot
```

For a public domain, set `BOT_MODE=webhook`, `DOMAIN`, `WEBHOOK_URL`, and a
`WEBHOOK_SECRET` (32+ chars), then:

```bash
docker compose --profile webhook up -d --build
```

`DEPLOY.md` has the full Ubuntu install, firewall, backup/restore, update/rollback,
and troubleshooting steps.

Polling needs no inbound ports. Webhook needs DNS + Caddy for automatic HTTPS.
Postgres and Redis are never published; they live on an internal Docker network.

## Detection policy (deterministic, no LLM)

| Signal | Result |
|---|---|
| Blocklist hit (domain/suffix/URL) | `dangerous` |
| URL TI says malicious | `dangerous` |
| File hash TI says malicious | `dangerous` |
| URL TI says suspicious | `suspicious` |
| Any heuristic only | `suspicious` (never `dangerous`) |
| File hash unknown to TI | `suspicious` (hash-only cannot prove safety) |
| Nothing found | `clean` |

Heuristics: new domain (<30 days via RDAP), risky TLD, punycode, mixed-script
homoglyph, brand lookalike (Levenshtein ≤ 2), IP literal. Shorteners are expanded
first (max 5 redirects, 5s timeout); if expansion fails the URL is `suspicious`.

## Commands

| Command | Where | Does |
|---|---|---|
| `/start` | private | Welcome + settings button |
| `/help` | any | Command list |
| `/settings` | private | Language (en/kh), link/file checks, alerts |
| `/settings` | group, admin | Enable/disable group protection, delete, restrict |
| `/me` | any | Language, toggles, scan counts |
| `/history` | any | Last 20 scans (URL/hash only) |

Content handling: up to 5 URLs per message, documents streamed to SHA-256 and
discarded. Files larger than 20 MB are rejected with a message. Photos are not
scanned (Telegram recompresses them; a hash would not be the original file).

## Configuration

See `.env.example`. Key variables:

- `BOT_MODE=polling|webhook`
- `TI_URL_PROVIDER=web_risk|safe_browsing|none`
- `TI_HASH_PROVIDER=virustotal|none`
- `FILE_LIMIT_BYTES` (default 20 MiB)
- `STRIP_ALL_QUERY` (default `true`) — strips all query parameters before a
  provider lookup and cache write so tokens/session data are not sent upstream.
  Set to `false` only if you must scan signed URLs whose query is required.
- `DATABASE_URL`, `REDIS_URL`

Cache TTLs: clean 2h, suspicious 12h, dangerous 7d. Rate limit: 10 checks/minute
per user (fixed window, Redis).

## Tests

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
ruff check app migrations tests
ruff format --check app migrations tests
pytest
```

The suite covers extraction (including Khmer/UTF-16 offsets), normalization,
heuristics, the rule scorer, the 22-URL clean/suspicious/dangerous/punycode/
shortener corpus, Redis TTLs, rate limiting, streaming hashes, 20 MB rejection,
group dedupe/actions, retention, and the Alembic migration round-trip.

## Layout

```
app/
  main.py          aiohttp webhook server + polling, /health
  handlers.py      commands, content handling, group controls
  pipeline.py      orchestration and verdict assembly
  extract.py       entity/text URL extraction (UTF-16 offsets)
  normalize.py     IDNA, tracking params, punycode/homoglyph
  providers.py     Web Risk, Safe Browsing, VirusTotal, retries
  heuristics.py    RDAP, TLD, homoglyph, lookalike
  scorer.py        rule-based verdict combination
  blocklist.py     domain/suffix/URL blocklist
  files.py         streaming SHA-256, 20 MB limit
  cache.py         Redis verdicts with TTLs
  ratelimit.py     per-user fixed window
  groups.py        delete/warn/restrict actions
  cleanup.py       90-day retention job
migrations/        Alembic (0001 initial schema)
tests/             pytest suite
```

## Safe testing

Use only harmless fixtures; never upload or click real malware.

- **EICAR test file** — the standard 68-byte antivirus test string. Save it as
  `eicar.com` and send or upload it. The bot hashes uploaded files; it does not
  scan content, so you should get `suspicious` with the "not found in threat
  databases" reason, not `dangerous`. This verifies the download/hash path
  without any real payload.

  ```
  X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*
  ```

- **Safe Browsing test page** — <https://testsafebrowsing.appspot.com/> is
  Google's public page for testing the Safe Browsing API. It is safe to open and
  is the documented target for `TI_URL_PROVIDER=safe_browsing` smoke tests.

The test suite uses reserved `.example` domains and a fake provider, so no test
contacts a real threat-intelligence service or a malicious host.

## Privacy and safety

- Only links and file hashes are checked; text is not read, stored, or profiled.
- Files are streamed through SHA-256 and never written to disk.
- No log of message text or file contents; the token/keys are redacted from logs.
- `/health` returns no internal details on failure.
- Group actions require the bot to be admin and the group to be enabled by an admin.

Known assumptions / limitations:

- Unknown file hash → `suspicious`, not `clean` (by design).
- Provider outage is not a detection; it does not produce `dangerous`, but also does
  not prove a file is safe.
- RDAP failures are treated as "unknown age" (no `domain_new` signal).
- One warning per message id (6h Redis TTL), delete/restrict once per message.
- No payments, dashboard, sandbox/detonation, ML model, or languages beyond
  Khmer/English — out of scope for this build.
- The blocklist is empty until you add entries (there is no admin UI in this build;
  insert rows into the `blocklist` table).