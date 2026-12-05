# Privacy & Data Flow

## Data Collection Summary

### [Collected]

| Data Type | Stored? | Purpose | Retention |
|---|---|---|---|
| Telegram user ID | ✅ | Reply, plan enforcement | While active + legal period |
| Display name / username | ✅ | Reply to user | While active + legal period |
| Profile photo | ❌ (via dashboard only) | Dashboard display | While active |
| Settings (language, toggles) | ✅ | Personalize bot | While active |
| URL/Domain checked | ✅ | Scan history, analytics | Indefinite |
| File SHA-256 hash | ✅ | Threat matching, history | Indefinite |
| Scan verdict (safe/suspicious/dangerous) | ✅ | History, reports | Indefinite |
| Scan date/time | ✅ | Reports, billing | Indefinite |
| Scan type (link/file/image) | ✅ | Reports, analytics | Indefinite |
| Group ID, group name | ✅ | Group reports | Indefinite |
| Payment records | ✅ | Billing | Legal requirement |
| Email, name, org (Business) | ✅ | Dashboard, reports | While active |

### [NOT Collected]

| Data Type | Stored? | Reason |
|---|---|---|
| Message text (private/group) | ❌ | Only links/files extracted |
| Phone number | ❌ | Telegram doesn't share |
| Contacts | ❌ | Not accessed |
| Passwords / OTP codes | ❌ | Never asked |
| Bank details | ❌ | Never asked |
| File contents | ❌ | Only SHA-256 hash stored |
| Voice notes | ❌ | Not processed |
| Stickers | ❌ | Not processed |

## File Lifecycle

```
User forwards file → Bot downloads → Encrypt (AES-256) →
Send to Sandbox → Hash (SHA-256) → Check threat DB →
Delete file from storage → Keep hash only →
Return verdict to user
```

**Key points:**
1. File encrypted before transit (in transit)
2. File encrypted at rest in temporary storage
3. File deleted immediately after hash calculation
4. Only SHA-256 hash persisted long-term
5. Hash used for threat matching and anonymized analytics

## Chat Automation Data Flow

```
User's chat → Telegram Chat Automation API → Bot receives message →
Extract URLs/files → Check → Discard message →
If dangerous: post warning / delete message →
If clean: nothing (silent)
```

**Key points:**
1. Bot only sees messages in selected chats
2. Bot does NOT store message text
3. Bot can only post when dangerous (unless "reply when clean" is on)
4. User can stop Chat Automation at any time via Telegram settings

## Group Data Flow

```
Group member sends message → Bot (as admin) receives message →
Extract URLs/files → Check →
If dangerous: delete message + ban user (Business) + post warning →
If clean: nothing (silent) →
Monthly: Generate group report → Send to admin
```

**Key points:**
1. Bot needs admin rights: Delete Messages + Ban Users
2. Bot never posts unless dangerous (unless configured)
3. Group admin responsible for informing members about protection
4. Monthly report sent to admin only

## Business Dashboard Data Flow

```
User logs in via Telegram OAuth → Dashboard loads →
Fetch scan data for protected groups →
Display: scan counts, verdicts, employee targets, custom blocklist →
Admin manages blocklist → Saved to database →
Applied to future scans
```

**Key points:**
1. Dashboard shows only groups bot is added to
2. Employee targeting report: which Telegram accounts sent dangerous content
3. Never shows message text
4. Organization responsible for informing staff about monitoring

## Third-Party Data Sharing

| Service | Data Sent | Purpose |
|---|---|---|
| VirusTotal | URL, domain, or SHA-256 hash | Multi-engine scanning |
| WHOIS API | Domain name | Domain age, registration info |
| Stripe | User ID, plan, payment method | Billing |
| Email service | Email address, report data | Send reports |
| Hosting provider | All data | Infrastructure |
| Analytics | Page visits, events | Website analytics |

**Key points:**
1. Komnot does NOT sell personal information
2. Data shared only with service providers
3. Aggregated, anonymized stats may be published
4. Users can request data deletion via email

## Legal & Compliance

- **Last updated:** October 6, 2026
- **Data retention:** Scan records kept as long as needed for history/reports, then deleted or anonymized
- **Account records:** Kept while active + legal requirement
- **Temporary files:** Deleted immediately after scan
- **Minimum age:** Follows Telegram's minimum age
- **Children's data:** Parents can request deletion
- **Changes:** Announced in bot, users notified
