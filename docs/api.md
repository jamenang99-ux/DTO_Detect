# API Endpoints

## Telegram Bot Webhook

```
POST /webhook
Headers:
  X-Telegram-Bot-Api-Secret-Token: <secret_token>
Body: Telegram Update JSON
```

### Request Body (Telegram Update)

```json
{
  "update_id": 123456789,
  "message": {
    "message_id": 100,
    "from": {
      "id": 987654321,
      "is_bot": false,
      "first_name": "Sokha",
      "username": "sokha",
      "language_code": "km"
    },
    "chat": {
      "id": 987654321,
      "first_name": "Sokha",
      "type": "private"
    },
    "date": 1700000000,
    "forward_from_chat": {
      "id": -1001234567890,
      "title": "Company Group",
      "type": "supergroup"
    },
    "entities": [
      {"type": "url", "offset": 10, "length": 30},
      {"type": "text_link", "offset": 50, "length": 20, "url": "https://example.com"}
    ],
    "caption_entities": [],
    "document": {
      "file_name": "app-release.apk",
      "mime_type": "application/vnd.android.package-archive",
      "file_size": 15728640,
      "file_id": "AgACAgIAAxkBAAIBZmX..."
    }
  }
}
```

### Response

- Bot processes update asynchronously
- Sends reply via Telegram Bot API (sendMessage, editMessageText, deleteMessage)
- Webhook returns HTTP 200 immediately

## REST API (Internal + Dashboard)

### User Management

```
GET    /api/v1/users/{telegram_id}         # Get user info
PUT    /api/v1/users/{telegram_id}/settings # Update settings
GET    /api/v1/users/{telegram_id}/plan    # Get current plan
GET    /api/v1/users/{telegram_id}/scans   # Get user scan history
DELETE /api/v1/users/{telegram_id}         # Delete user data
```

### Scan API

```
POST   /api/v1/scans/url                   # Scan a URL
POST   /api/v1/scans/file                  # Scan a file (multipart)
POST   /api/v1/scans/image                 # Scan an image (multipart)
GET    /api/v1/scans/{scan_id}             # Get scan result
POST   /api/v1/scans/batch                 # Batch scan multiple URLs
```

### Group Management

```
GET    /api/v1/groups                      # List all groups
GET    /api/v1/groups/{telegram_group_id}  # Get group info
PUT    /api/v1/groups/{telegram_group_id}/settings  # Update group settings
GET    /api/v1/groups/{telegram_group_id}/scans     # Get group scan history
GET    /api/v1/groups/{telegram_group_id}/report    # Generate monthly report
DELETE /api/v1/groups/{telegram_group_id}           # Remove group
```

### Blocklist Management

```
GET    /api/v1/blocklist                   # List all blocklist entries
POST   /api/v1/blocklist                   # Add entry
PUT    /api/v1/blocklist/{id}              # Update entry
DELETE /api/v1/blocklist/{id}              # Remove entry
GET    /api/v1/blocklist/check?url=...     # Check if URL is blocked
```

### Dashboard Analytics

```
GET    /api/v1/dashboard/overview          # Overall stats
GET    /api/v1/dashboard/scans-by-day      # Daily scan count chart
GET    /api/v1/dashboard/verdict-distribution # Safe/suspicious/dangerous pie
GET    /api/v1/dashboard/top-scams         # Top scam domains this month
GET    /api/v1/dashboard/employee-report   # Employee targeting (Business)
GET    /api/v1/dashboard/export-pdf        # Monthly PDF report
```

### Billing

```
POST   /api/v1/billing/create-subscription    # Create Stripe subscription
POST   /api/v1/billing/cancel-subscription    # Cancel subscription
GET    /api/v1/billing/usage/{telegram_id}    # Current scan usage
POST   /api/v1/billing/webhook                # Stripe webhook handler
```

### Scan Endpoint Examples

#### POST /api/v1/scans/url

```json
// Request
{
  "url": "https://fb.com/login.php?ref=12345",
  "user_id": 987654321,
  "group_id": null
}

// Response
{
  "scan_id": "scan_abc123",
  "url": "https://fb.com/login.php?ref=12345",
  "domain": "fb.com",
  "verdict": "dangerous",
  "risk_score": 85.5,
  "reasons": [
    "Domain registered 3 days ago",
    "Phishing pattern: facebook.com subdomain",
    "15/70 engines flagged as phishing"
  ],
  "recommended_action": "មិនគួរចុច — ផ្ទៀងផ្ទាត់ជាមួយ Facebook ផ្លូវការ",
  "engines": {
    "checked": 70,
    "flagged": 15,
    "top_detections": [
      {"engine": "Sophos", "detection": "Phish.URL"},
      {"engine": "Kaspersky", "detection": "Phish.Facebook"},
      {"engine": "BitDefender", "detection": "URL.Phish.Facebook"}
    ]
  },
  "scan_time_ms": 1250
}
```

#### POST /api/v1/scans/file

```json
// Request (multipart/form-data)
file: <binary>  (app-release.apk)
user_id: 987654321

// Response
{
  "scan_id": "scan_def456",
  "file_name": "app-release.apk",
  "file_size": 15728640,
  "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "verdict": "dangerous",
  "risk_score": 92.3,
  "reasons": [
    "Known APK malware (SHA-256 match)",
    "Requests SMS permissions",
    "Sends data to 3rd party server"
  ],
  "recommended_action": "មេរោគ — លុបកម្មវិធី បន្ទាប់ពី scan រួច",
  "engines": {
    "checked": 72,
    "flagged": 18,
    "top_detections": [
      {"engine": "DrWeb", "detection": "Trojan.AndroidOS.MalGen"},
      {"engine": "ESET", "detection": "AndroidOS/Hydraus.A"},
      {"engine": "CrowdStrike", "detection": "Falcon:MalGen"}
    ]
  },
  "sandbox_results": {
    "file_system_changes": 12,
    "network_calls": 3,
    "permissions_requested": ["sms", "camera", "location"],
    "suspicious_urls_contacted": ["https://api.malware.com/data"]
  },
  "scan_time_ms": 4500
}
```

## Telegram Bot API Methods Used

| Method | Purpose |
|---|---|
| `sendMessage` | Reply with verdict |
| `editMessageText` | Update verdict when analysis completes |
| `deleteMessage` | Auto-delete scam messages |
| `banChatMember` | Auto-ban scammers (Business) |
| `setMyCommands` | Set bot command list |
| `setMyDescription` | Set bot description |
| `getChat` | Get group info |
| `getChatMemberCount` | Get member count |
| `getChatAdministrators` | Get group admins |
| `answerInlineQuery` | Inline query responses |
