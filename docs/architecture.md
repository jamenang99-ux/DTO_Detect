# Architecture

## System Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                          Telegram Platform                           │
│  ┌─────────┐   ┌──────────┐   ┌──────────────┐   ┌──────────────┐  │
│  │  Users  │   │  Groups  │   │ Chat Auto    │   │  Dashboard   │  │
│  │         │   │          │   │  Automation  │   │  (OAuth)     │  │
│  └────┬────┘   └────┬─────┘   └──────┬───────┘   └──────┬───────┘  │
└───────┼─────────────┼────────────────┼──────────────────┼──────────┘
        │             │                │                  │
        ▼             ▼                ▼                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     Scan Bot Backend (FastAPI)                       │
│                                                                      │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐              │
│  │ Message      │  │ File         │  │ Image         │              │
│  │ Router       │  │ Processor   │  │ Processor     │              │
│  │              │  │              │  │               │              │
│  │ • Extract    │  │ • Download  │  │ • Download    │              │
│  │   URLs/files │  │ • Encrypt   │  │ • OCR         │              │
│  │ • Dispatch   │  │ • Hash      │  │ • Pattern     │              │
│  │   to engine  │  │ • Delete    │  │   match       │              │
│  └──────┬───────┘  └──────┬──────┘  └───────┬───────┘              │
│         │                 │                  │                       │
│         ▼                 ▼                  ▼                       │
│  ┌─────────────────────────────────────────────────────────┐       │
│  │              Detection Engine                            │       │
│  │                                                          │       │
│  │  ┌────────────┐  ┌─────────────┐  ┌──────────────────┐  │       │
│  │  │ URL/Domain  │  │ File Hash   │  │ Heuristic        │  │       │
│  │  │ Reputation  │  │ Database    │  │ Analysis         │  │       │
│  │  │ Check       │  │ (SHA-256)   │  │ (domain age,     │  │       │
│  │  │             │  │             │  │  TLD, homograph) │  │       │
│  │  │ • VT API    │  │ • Match     │  │                  │  │       │
│  │  │ • Custom    │  │ • Verdict   │  │ • VT API         │  │       │
│  │  │   blocklist │  │             │  │ • Keyword DB     │  │       │
│  │  │ • Domain    │  │             │  │ • LLM analysis   │  │       │
│  │  │   WHOIS     │  │             │  │                  │  │       │
│  │  └────────────┘  └─────────────┘  └──────────────────┘  │       │
│  └─────────────────────────────────────────────────────────┘       │
│                                                                      │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐              │
│  │ Sandbox      │  │ LLM          │  │ Response      │              │
│  │ (Isolated    │  │ (Explanation │  │ Builder       │              │
│  │  File Runner)│  │  Generator)  │  │               │              │
│  │              │  │              │  │ • Verdict     │              │
│  │ • Run files  │  │ • Khmer     │  │ • Reasons     │              │
│  │ • Multi-     │  │   / English │  │ • Action      │              │
│  │   engine     │  │ • Context   │  │ • Language    │              │
│  │ • Delete     │  │   aware     │  │   selection   │              │
│  │   after scan │  │             │  │               │              │
│  └─────────────┘  └──────────────┘  └───────┬───────┘              │
│                                              │                     │
│                                              ▼                     │
│  ┌─────────────────────────────────────────────────────────┐       │
│  │              Persistence Layer                           │       │
│  │                                                          │       │
│  │  ┌────────────┐  ┌─────────────┐  ┌──────────────────┐  │       │
│  │  │ PostgreSQL │  │ Redis       │  │ Object Storage   │  │       │
│  │  │ (Primary)  │  │ (Cache)     │  │ (Temp files)     │  │       │
│  │  │            │  │             │  │                  │  │       │
│  │  │ • users    │  │ • Rate      │  │ • Encrypted     │  │       │
│  │  │ • scans    │  │   limiting  │  │   files (temp)  │  │       │
│  │  │ • groups   │  │ • Session   │  │ • Deleted after  │  │       │
│  │  │ • blocklist│  │   storage   │  │   scan           │  │       │
│  │  │ • billing  │  │             │  │                  │  │       │
│  │  └────────────┘  └─────────────┘  └──────────────────┘  │       │
│  └─────────────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────────────┘
        │                    │                    │
        ▼                    ▼                    ▼
┌──────────────┐  ┌──────────────────┐  ┌──────────────────┐
│  Stripe      │  │  Third-party     │  │  Email/Dashboard │
│  (Payments)  │  │  Threat Intel    │  │  (Reports)       │
│              │  │  (VT, PhishTank) │  │                  │
└──────────────┘  └──────────────────┘  └──────────────────┘
```

## Component Breakdown

### 1. Telegram Integration Layer
- **Webhook** or **Long-polling** to receive updates from Telegram
- Handles: messages, forwarded content, inline queries, callback queries
- Routes content by type: URL, file, image, text, media group

### 2. Message Router
- Extracts URLs from message text/annotations
- Downloads files (APK, EXE, ZIP, PDF, images)
- Dispatches to appropriate processor
- Rate-limiting check against user's plan

### 3. Detection Engine
- **URL Scanner:** Domain extraction → WHOIS check → Reputation DB lookup → VT API → Verdict
- **File Scanner:** Download → Encrypt → Send to Sandbox → SHA-256 hash → Hash DB match → Verdict
- **Image Scanner:** Download → OCR (Tesseract) → Extract text → Pattern match → Verdict
- **Heuristic Analyzer:** Domain age, TLD risk score, homograph detection, subdomain patterns
- **LLM Analyzer:** Context-aware explanation generation in Khmer/English

### 4. Sandbox (Isolated File Runner)
- Runs files in isolated environment (Docker container or VM)
- Multi-engine scanning (ClamAV, YARA rules, custom signatures)
- Behavior analysis (file system changes, network calls)
- Files deleted after scan

### 5. LLM (Explanation Generator)
- Takes verdict + raw data → generates plain-language explanation
- Must support Khmer and English
- Can use: OpenAI GPT-4o-mini, local Llama 3, or Cambodian-specific model
- Prompt template includes: verdict, reasons, recommended action

### 6. Persistence Layer
- **PostgreSQL:** Primary database for users, scans, groups, blocklist, billing
- **Redis:** Rate limiting, session storage, caching
- **Object Storage:** Temporary encrypted files (deleted after scan)

### 7. Response Builder
- Constructs final response: verdict + reasons + action + language
- Sends via Telegram Bot API (sendMessage, editMessageText)
- For groups: deleteMessage, banUser, sendGroupWarning

### 8. Admin Dashboard
- Web app (React/Next.js) with Telegram OAuth
- Shows: scan stats, group reports, custom blocklist, analytics
- Business plan: employee targeting, PDF report generation

### 9. Billing System
- Stripe integration for monthly subscriptions
- Plan enforcement: scan counter per user
- Monthly reset of scan limits
- Cancellation handling

### 10. Third-party Services
- **VirusTotal API:** Multi-engine file and URL scanning
- **PhishTank/PhishStats:** Phishing URL database
- **WHOIS API:** Domain registration details
- **Email Service:** Send reports (SendGrid, Resend)
