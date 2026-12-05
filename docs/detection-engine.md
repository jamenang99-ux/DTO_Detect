# Detection Engine

## How Detection Works

### [Confirmed] — from website, privacy policy, and product page

| # | Mechanism | Source |
|---|---|---|
| 1 | URL/Domain reputation checks against third-party threat-intelligence services | Privacy Policy §7 |
| 2 | SHA-256 file hashing — files fingerprinted, then discarded | Privacy Policy §2, §4 |
| 3 | File hash compared against known-threat databases | Privacy Policy §2 |
| 4 | AI-generated explanations of risk reasons and next steps | Product page, Khmer Coders article |
| 5 | Per-user plan enforcement with monthly scan counters | Privacy Policy §3, Terms §7 |
| 6 | Telegram Chat Automation API for passive message delivery | Privacy Policy §5 |
| 7 | Telegram Bot API for posting warnings, deleting messages, banning users | Product page, Privacy Policy §5 |

### [Hypothesis] — inferred from behavior and competitor patterns

| # | Mechanism | Reasoning |
|---|---|---|
| 8 | VirusTotal API integration | Broryat (competitor) uses VT; Komnot's 97.93% accuracy and "60K+ files scanned" suggest multi-engine scanning |
| 9 | Custom domain/URL blocklist | Business plan lists "Custom blocklist"; likely curated Cambodian scam domains |
| 10 | Heuristic URL analysis (domain age, TLD, subdomain patterns, homograph chars) | Required to detect new/unknown scam domains not yet in reputation databases |
| 11 | Text/keyword analysis on link anchor text or surrounding message | Bot distinguishes "scam link" from "safe message" — uses surrounding text for context |
| 12 | Image OCR + visual analysis for Personal plan's image scanning | Screenshot analysis: OCR to extract text, then check for scam patterns (fake bank UI, prize overlays) |
| 13 | Telegram user profile analysis for auto-ban decisions | Auto-ban on Business plan likely considers user's message history, account age, prior verdicts |
| 14 | Scheduled periodic enrichment of blocklist from threat feeds | "Improve detection using anonymised threat data" (Privacy Policy §8) implies batch jobs |

## Detection Pipeline

```
Incoming Message
    │
    ├── Has URL? ───▶ Extract URL ───▶ Check reputation DB ───▶ Check VT API ───▶ Heuristic analysis ───▶ Verdict
    │
    ├── Has File? ──▶ Download file ───▶ Encrypt ───▶ Send to Sandbox ───▶ SHA-256 hash ───▶ Check hash DB ───▶ Verdict
    │
    ├── Has Image? ─▶ Download image ──▶ OCR text ──▶ Pattern match ──▶ Verdict (Personal+)
    │
    └── No content? ──▶ Return "No scannable content"
```

## Verdict Levels

| Level | Meaning | Example Reasons | Example Actions |
|---|---|---|---|
| **Safe** (សុវត្ថិភាព) | No threats detected | Domain age > 90 days, VT score 0/70, known good domain | None needed |
| **Suspicious** (អាចមានគ្រោះថ្នាក់) | Some indicators present | Domain registered recently, 2/70 VT engines flag it, suspicious TLD | "Check sender before tapping" |
| **Dangerous** (មានគ្រោះថ្នាក់) | Multiple threats detected | Known phishing domain, 15/70 VT engines flag it, APK contains malware | "Don't tap — uninstall after delete" |

## Encryption

- Files are encrypted before being sent to Sandbox
- After scan and analysis, files are deleted
- Only SHA-256 hash is stored (not the file itself)

## Sandbox

- Files are run in isolated Sandbox environment
- Multi-engine malware scanning
- Behavior analysis (file system changes, network calls, registry edits)
- After scan, sandbox copies are deleted
