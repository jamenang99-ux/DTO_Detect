# Scan Bot — Komnot Detect Reference Project

**Purpose:** Build a Telegram scam-detection bot inspired by Komnot (កំណត់), a Cambodian-focused service that checks links, files, and screenshots for phishing, malware, and social-engineering scams.

**Status:** Reference/Analysis — ready for development

---

## Table of Contents

- [Overview](README.md#overview)
- [User Flows](docs/user-flows.md)
- [Feature Matrix](docs/features.md)
- [Detection Engine](docs/detection-engine.md)
- [Architecture](docs/architecture.md)
- [Pricing & Plans](docs/pricing.md)
- [Privacy & Data Flow](docs/privacy.md)
- [Tech Stack](docs/tech-stack.md)
- [Data Models](docs/data-models.md)
- [API Endpoints](docs/api.md)
- [Security Checklist](docs/security.md)

---

## Overview

| Attribute | Value |
|---|---|
| Bot username | `@komnot_dec_bot` |
| Target market | Cambodia (Khmer + English) |
| Detection accuracy | Claimed 97.93% |
| Users | 10K+ |
| Files scanned | 60K+ |
| Languages | Khmer, English |
| Platform | Telegram (Discord, WhatsApp coming) |
| Email | komnotcambodia@gmail.com |
| Website | https://www.komnot.org |
| Dashboard | https://dashboard.komnot.org |
| Free plan URL | https://t.me/komnot_dec_bot |

### What It Does

Komnot Detect scans links, files (APK, EXE, ZIP, PDF), and images forwarded to it — or passively monitors chats via Telegram's Chat Automation API — and returns a risk verdict (safe / suspicious / dangerous) with plain-language explanations in Khmer or English.

For groups, it acts as an admin: auto-deletes scam links/files, auto-bans suspicious accounts (Business plan). For organizations, it provides a dashboard with analytics, employee targeting reports, and monthly PDF security reports.

---

## Quick Start

1. Read `docs/user-flows.md` → understand how users interact with the bot
2. Read `docs/features.md` → feature matrix for your own bot
3. Read `docs/detection-engine.md` → how scanning works
4. Read `docs/architecture.md` → system design
5. Read `docs/tech-stack.md` → recommended tools
6. Read `docs/data-models.md` → database schema
7. Read `docs/api.md` → API endpoint specs
8. Read `docs/security.md` → security checklist
