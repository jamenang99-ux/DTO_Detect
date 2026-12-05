# Handoff — ScanBot

Telegram link/file threat checker (Khmer + English), self-hosted with Docker.

- Branch: `main`
- Local head: `fe0dc665ade777544fba506e1cc9bbea4ed6b7b9`
- Working tree: clean
- Tests: 67 passed (ruff clean)
- Pushed: **no**. Remote `origin` is configured but empty; push is blocked on
  GitHub authentication and requires the owner's explicit go-ahead.

Treat this file as the source of truth. Some files in `docs/` are an older
scaffold and contain claims that were later corrected (see
`docs/RESEARCH.md` and the "Corrections" note there).

---

## 1. Goal and scope

The bot checks links and uploaded files before a user trusts them, and can
moderate dangerous messages in groups.

**Does**

- Extracts URLs from message text, Telegram entities, and captions (including
  UTF-16 offsets so non-Latin text does not break slicing).
- Downloads documents only to SHA-256 them, streams them, and never writes bytes
  to disk. Telegram's 20 MB download limit is enforced.
- Normalizes URLs: lowercase/IDNA/punycode, optional query stripping, homoglyph
  and punycode flags.
- Checks in order: local blocklist → URL threat intelligence → (files) SHA-256
  threat intelligence → heuristics. Stops at a dangerous result where possible.
- Returns one of `clean`, `suspicious`, `dangerous`, with machine-readable reason
  codes and a plain-language EN/KM explanation plus recommended action.
- Works in private chat and in groups. In groups it deletes the message, warns
  once per incident, and can restrict the sender — only when the bot is admin and
  the group owner enabled the toggles.
- Stores only: user id, domain/hash, verdict, reason codes, timestamp, and chat id
  (for group dedupe). No message text, no file contents.
- Deletes scan records older than 90 days (manual/cron job).

**Does NOT**

- Scan file content, execute/detonate files, or use an ML model.
- Provide a dashboard, payments, or a blocklist admin UI.
- Guarantee accuracy. An unknown file hash is `suspicious`, not `clean`.
- Store or profile message text. The bot reads only enough to extract URLs/hashes.
- Prove a file is safe when the threat-intelligence providers have not seen it.

---

## 2. Architecture and module map

Entry point: `app/main.py` — aiohttp webhook server (`/health`, `/webhook`) and
long polling; builds deps and dispatches through aiogram.

| File | Responsibility |
|---|---|
| `app/__init__.py` | Package marker/version |
| `app/blocklist.py` | Loads active blocklist rows and matches exact URL, domain, or suffix |
| `app/bot_deps.py` | Builds `Deps`: Redis, httpx, providers, cache, limiter, `ScanService`; closes them |
| `app/cache.py` | Redis verdict cache with TTLs: clean 2h, suspicious 12h, dangerous 7d |
| `app/cleanup.py` | CLI job deleting scans older than N days (default 90) |
| `app/config.py` | Pydantic settings from env: mode, providers, keys, limits, `STRIP_ALL_QUERY` |
| `app/db.py` | Async SQLAlchemy engine/sessionmaker, `ping`, `ping_redis` |
| `app/extract.py` | URL extraction from entities/captions with UTF-16 offset conversion |
| `app/files.py` | Streaming SHA-256 with 20 MB cap; `HashSink`; `FileTooLarge` |
| `app/groups.py` | Group moderation: one delete, one warning per message id (6h Redis key), optional 1h restrict |
| `app/handlers.py` | Commands, settings/group callbacks, content handling, admin gating |
| `app/heuristics.py` | TLD risk list, brand lookalike (Levenshtein), punycode/homoglyph, RDAP age |
| `app/logging_conf.py` | Logging with redaction of `token/key/secret/password` |
| `app/main.py` | aiohttp `/health` (DB + Redis), webhook/polling entrypoint |
| `app/models.py` | SQLAlchemy models: users, scans, blocklist, group_settings |
| `app/normalize.py` | IDNA/punycode, tracking or all query stripping, registrable domain, flags |
| `app/pipeline.py` | Orchestration: shortener expand → blocklist → TI → heuristics → score; file hash path |
| `app/providers.py` | Web Risk, Safe Browsing, VirusTotal, null providers, retry/backoff/`Retry-After` |
| `app/ratelimit.py` | Per-user fixed-window limiter (10 checks / 60s) |
| `app/render.py` | Deterministic EN/KM verdict and settings text from reason codes |
| `app/repos.py` | DB access: users, scans, groups, usage counts, recent scans |
| `app/scorer.py` | Rule-based verdict combination (never a weighted sum) |
| `app/shorteners.py` | Known shortener host list for expansion |

Supporting: `tests/` (unit, corpus, E2E through the real Dispatcher),
`migrations/` (Alembic 0001), `docker-compose.yml`, `Dockerfile`, `Caddyfile`,
`backup.sh`, `DEPLOY.md`.

**Tests** include a 22-URL clean/suspicious/dangerous/punycode/shortener corpus,
provider/query-strip tests, file hashing/20 MB rejection, rate limiting, retention,
group moderation, and 12 end-to-end update flows using a real Dispatcher with a
fake Telegram transport and fake threat-intel.

---

## 3. Phase status

| Phase | Status | Notes |
|---|---|---|
| 1. Skeleton, Compose, config, Alembic | Done | Migration round-trip passes on SQLite |
| 2. Commands, webhook + polling | Code done | Real Telegram token/webhook not exercised |
| 3. URL pipeline, TI, EN/KM render | Done | 22-URL corpus, provider tests |
| 4. File hashing + hash lookup | Code done | Streaming/20 MB unit-tested; real 20 MB download not run |
| 5. Heuristics, scorer, tests | Done | Heuristics cannot produce `dangerous`; tests enforce |
| 6. Redis cache, rate limit | Code done | Fake-Redis tests; real Redis not run |
| 7. Group moderation | Code done | Fake-bot tests; real admin rights not run |
| 8. DEPLOY, backups, logs | Done | `DEPLOY.md`, `backup.sh`, purge job; cron/Task Scheduler not installed on a server |
| Add-ons | Done | Redis-aware `/health`, query stripping, safe-testing docs, `.gitattributes`, E2E harness |

**Not verified / next**

- Real Telegram delivery, real webhook secret handling, real group admin rights.
- Real PostgreSQL 16 and Redis 7 (tests use SQLite + fakes).
- Real Docker Compose stack (no Docker in the development container).
- Large (20 MB) APK download through Telegram.
- Native Khmer review.
- GitHub push (blocked on auth; no force, no other branches/tags).
- Optional blocklist admin UI (not in the original build; direct SQL is the only
  way to add entries).

---

## 4. Key decisions and why

| Decision | Why |
|---|---|
| Rule-based scoring, not a weighted sum | Deterministic and auditable; heuristics structurally cannot produce `dangerous`. Blocklist/TI malicious → dangerous; heuristics alone → suspicious. |
| Hash-only file handling | Never store file bytes or contents; fits Telegram's 20 MB limit and the privacy goal. A hash-only lookup cannot prove safety, so unknown → suspicious. |
| Strip all query params by default (`STRIP_ALL_QUERY=true`) | Prevents tokens, session IDs, and other query data from being sent to third-party TI providers or cached. Set `false` only for signed URLs that require their query. |
| Cache TTLs 2h / 12h / 7d | Clean results are stable but not permanent; dangerous results should stay cached; suspicious in between. |
| Unknown hash → suspicious | Absence of evidence is not evidence of safety. Never let an unknown or provider failure become `clean`. |
| Pluggable TI providers via env | Avoid hard-coding one vendor; Web Risk/Safe Browsing for URLs, VirusTotal for hashes, `none` for smoke tests. |
| Group actions require admin + owner toggles | Prevents the bot from deleting/restricting in groups it does not control; one warning per message id is idempotent. |
| Minimal storage + 90-day purge | Privacy by design: no message text, no file bytes, bounded retention. |
| Streaming hash, no disk write | Avoids temporary files and accidental persistence; memory-only `HashSink`. |
| `Integer` primary keys for scans/blocklist | SQLite does not auto-increment `BigInteger` PKs; `Integer` works on SQLite and as `SERIAL` on Postgres. |
| E2E harness with a real Dispatcher | Exercises commands, callbacks, extraction, moderation, and rate limiting without a Telegram token or network. |

---

## 5. Open assumptions and known gaps

- **Khmer text** is generated, not reviewed by a native speaker. Tone/accuracy of
  Khmer verdicts is unverified.
- **Real infrastructure** (Telegram, PostgreSQL, Redis, Docker) is unverified.
  The test suite uses SQLite, fake Redis, a fake service, and a fake Telegram
  transport; the E2E harness feeds synthetic updates.
- **No blocklist admin UI.** Entries are added/removed with SQL; there is no
  `/admin` command.
- **RDAP failures** are treated as unknown age (no `domain_new` signal). RDAP is
  not cached separately.
- **`STRIP_ALL_QUERY=true`** breaks signed URLs whose query is required. Documented;
  set `false` only when needed.
- **Fixed-window rate limiting** allows a burst around the window boundary (up to
  20 checks across two adjacent 60s windows in the worst case). Use a sliding
  window if strict fairness is required.
- **Blocklist is loaded per check** (all active rows), so cost grows with list
  size. Fine for small lists; add an index/query strategy for large lists.
- **Group moderation swallows per-action errors** and returns counts; missing bot
  rights can look like a silent no-op. There is no per-action log line.
- **`_is_admin` fails closed** on API errors, so an error is indistinguishable
  from "not an admin" in the UI.
- **Health** opens and closes a Redis client per probe; fine at 30s, not for
  high-frequency probes.
- **No metrics/alerting** beyond `/health` and logs. Backups are manual/scripted;
  no scheduler is installed by the repo.
- **E2E harness** uses synthetic messages and a patched `Bot.__call__` (test-only).
  Real Telegram payload shapes, entity edge cases, and media download behavior
  are only partially covered.
- **Old `docs/` scaffold** may be stale. Prefer `HANDOFF.md`, `RUNBOOK.md`, and
  `RESEARCH.md`.

---

## 6. Known review findings

- `app/blocklist.py:15-18` — one query loads all active entries; the loop matches
  in Python. Fine for small lists, not for large ones.
- `app/ratelimit.py` — fixed window (`int(time.time()) // 60`); boundary burst.
- `app/render.py` — the English settings title is rendered as
  `Settings / ការកំណត់` (mixed language). Cosmetic; fix if the UI is refined.
- `app/db.py` — `ping_redis()` creates a client per health check.
- `app/groups.py` — delete/warn/restrict exceptions are swallowed and counted as
  `0`; there is no warning log, so operator troubleshooting is harder.
- `app/handlers.py` — `_is_admin` catches all exceptions and returns `False`.
- `app/cleanup.py` — no `--dry-run`; it deletes directly.
- `tests/test_e2e_flows.py` — patches `Bot.__call__` globally per test (autouse
  fixture). Test-only; do not carry the pattern into production code.
- `.env` / backups / keys are gitignored; history scan found no token shapes.
  The remote is still empty and push is not authorized in this handoff.

---

## 7. Next steps

1. Owner runs `gh auth login` (if choosing GitHub auth), then approves a single
   non-force push of `main` to the agreed remote.
2. Deploy on Windows 10 / WSL2 + Docker per `docs/RUNBOOK.md`; create `.env`
   with a new token (never a token pasted in chat).
3. Run the safe checklist: `/start`, `/help`, clean link, EICAR upload,
   rate limit, and a blocklist-based dangerous URL in a test group with the bot
   as admin.
4. If desired: native Khmer review, blocklist admin UI, sliding-window rate limit,
   and a real 20 MB file test.
5. Keep changes spec-bound; mark `[ASSUMPTION]` when unsure; never push without
   explicit approval.