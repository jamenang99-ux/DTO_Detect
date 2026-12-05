# Tech Stack

## Recommended Stack (Minimal Viable Product)

This stack mirrors Komnot's capabilities at minimal cost. All tools are either free-tier or open-source.

### Backend

| Tool | Purpose | Cost |
|---|---|---|
| **Python 3.12+** | Language | Free |
| **FastAPI** | HTTP API, Telegram bot framework | Free |
| **aiogram 3.x** | Telegram Bot API library (async) | Free |
| **Docker** | Sandbox containers | Free |
| **PostgreSQL 16** | Primary database | Free |
| **Redis 7** | Rate limiting, caching | Free |
| **SQLAlchemy 2.0** | ORM | Free |

### Detection

| Tool | Purpose | Cost |
|---|---|---|
| **VirusTotal API** | Multi-engine URL + file scanning | Free (500 req/day) |
| **ClamAV** | Open-source antivirus engine | Free |
| **YARA** | Rule-based malware detection | Free |
| **Tesseract OCR** | Image text extraction | Free |
| **whois** | Domain WHOIS lookups | Free (or $10/yr API) |
| **PhishTank** | Phishing URL database | Free |

### LLM / Explanation

| Option | Tool | Cost |
|---|---|---|
| **Budget** | OpenAI GPT-4o-mini | ~$1-3/mo |
| **Budget** | Google Gemini Flash | ~$0.5-2/mo |
| **Local** | Llama 3 via ollama | Free (needs GPU) |
| **Local** | Phi-3 via Ollama | Free (needs GPU) |

### Hosting

| Provider | Purpose | Cost |
|---|---|---|
| **Railway / Render / Fly.io** | Backend + API | $5-20/mo |
| **Supabase** | PostgreSQL (managed) | Free tier |
| **DigitalOcean** | VPS for sandbox | $5-20/mo |
| **Cloudflare** | CDN + DNS | Free |

### Payments

| Tool | Purpose | Cost |
|---|---|---|
| **Stripe** | Monthly subscriptions | 2.9% + 30¢ per transaction |
| **Stripe Billing** | Plan management, renewals | Included |

### Dashboard

| Tool | Purpose | Cost |
|---|---|---|
| **Next.js 14** | Dashboard frontend | Free |
| **Tailwind CSS** | Styling | Free |
| **shadcn/ui** | UI components | Free |
| **Prisma** | ORM for dashboard | Free |

### DevOps

| Tool | Purpose | Cost |
|---|---|---|
| **GitHub Actions** | CI/CD | Free |
| **Docker** | Containerization | Free |
| **Prometheus + Grafana** | Monitoring | Free |

## Project Structure

```
Scan.bot/
├── README.md
├── docs/
│   ├── user-flows.md
│   ├── features.md
│   ├── detection-engine.md
│   ├── architecture.md
│   ├── pricing.md
│   ├── privacy.md
│   ├── tech-stack.md
│   ├── data-models.md
│   ├── api.md
│   └── security.md
├── backend/
│   ├── main.py                    # FastAPI app entry
│   ├── config.py                  # Settings (env vars)
│   ├── bot/
│   │   ├── __init__.py
│   │   ├── bot.py                 # Telegram Bot instance
│   │   ├── router.py              # Message router
│   │   ├── handlers/
│   │   │   ├── __init__.py
│   │   │   ├── forward.py         # Forward-to-bot handler
│   │   │   ├── chat_automation.py # Chat Automation handler
│   │   │   ├── group.py           # Group message handler
│   │   │   └── settings.py        # /settings handler
│   │   └── keyboards.py           # Inline keyboards
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── url_scanner.py         # URL/Domain detection
│   │   ├── file_scanner.py        # File detection
│   │   ├── image_scanner.py       # Image/OCR detection
│   │   ├── heuristic.py           # Domain heuristic analysis
│   │   └── llm.py                 # Explanation generation
│   ├── sandbox/
│   │   ├── __init__.py
│   │   ├── sandbox_manager.py     # Docker sandbox control
│   │   └── yara_rules/            # YARA rule files
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── temp_files.py          # Encrypted temp storage
│   │   └── hash_db.py             # SHA-256 hash storage
│   ├── database/
│   │   ├── __init__.py
│   │   ├── models.py              # SQLAlchemy models
│   │   ├── migrations/            # Alembic migrations
│   │   └── seed.py                # Seed data
│   ├── billing/
│   │   ├── __init__.py
│   │   ├── stripe_client.py       # Stripe integration
│   │   └── plan_enforcer.py       # Scan counter enforcement
│   ├── report/
│   │   ├── __init__.py
│   │   ├── weekly_digest.py       # Weekly digest generation
│   │   ├── monthly_report.py      # Monthly report generation
│   │   └── pdf_report.py          # PDF report generation
│   └── utils/
│       ├── __init__.py
│       ├── encryptor.py           # AES-256 encryption
│       ├── translator.py          # Khmer/English translator
│       └── rate_limiter.py        # Redis rate limiter
├── dashboard/
│   ├── app.py                     # Next.js app entry
│   ├── pages/
│   ├── components/
│   └── lib/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Environment Variables (.env.example)

```env
# Telegram Bot
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_WEBHOOK_URL=https://your-domain.com/webhook

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/scanbot

# Redis
REDIS_URL=redis://localhost:6379/0

# VirusTotal
VIRUSTOTAL_API_KEY=your_vt_key_here

# Stripe
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

# LLM
LLM_PROVIDER=openai                    # openai | gemini | local
LLM_API_KEY=your_llm_key_here
LLM_MODEL=gpt-4o-mini

# Cloud Storage (temp files)
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
AWS_BUCKET_NAME=scanbot-temp-files
AWS_REGION=us-east-1

# Email
EMAIL_SERVICE=sendgrid
SENDGRID_API_KEY=your_key

# App
APP_ENV=development
LOG_LEVEL=INFO
SCAN_TIMEOUT=30                       # seconds per scan
MAX_FILE_SIZE=50MB
```
