# Data Models

## Entity-Relationship Overview

```
users ──┬── scans
        ├── groups
        ├── settings
        └── billing

groups ──┬── scans (via user)
         ├── group_members
         └── group_settings

scans ──┬── scan_results
        └── scan_details
```

## Database Schema (PostgreSQL + SQLAlchemy)

### Users Table

```sql
CREATE TABLE users (
    id              SERIAL PRIMARY KEY,
    telegram_id     BIGINT UNIQUE NOT NULL,           -- Telegram user ID
    telegram_name   VARCHAR(255),                      -- Display name
    telegram_username VARCHAR(100),                    -- @username
    profile_photo_url TEXT,                            -- From Telegram
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_users_telegram_id ON users(telegram_id);
```

### User Settings Table

```sql
CREATE TABLE user_settings (
    id              SERIAL PRIMARY KEY,
    telegram_id     BIGINT UNIQUE NOT NULL REFERENCES users(telegram_id),
    language        VARCHAR(10) DEFAULT 'km',          -- km, en
    check_links     BOOLEAN DEFAULT TRUE,
    check_files     BOOLEAN DEFAULT TRUE,
    check_images    BOOLEAN DEFAULT TRUE,
    auto_delete     BOOLEAN DEFAULT FALSE,             -- Delete scam messages
    reply_when_safe BOOLEAN DEFAULT FALSE,             -- Reply to safe messages
    alert_chat_id   BIGINT,                            -- Alert destination chat
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_user_settings_telegram_id ON user_settings(telegram_id);
```

### Plans Table

```sql
CREATE TABLE plans (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(50) UNIQUE NOT NULL,       -- free, personal, team, business
    price_monthly   DECIMAL(10,2) NOT NULL,            -- Monthly price
    scans_per_month INT NOT NULL,                      -- Monthly scan limit
    max_groups      INT NOT NULL DEFAULT 0,            -- Max groups
    features        JSONB,                             -- Feature flags
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Seed data
INSERT INTO plans (name, price_monthly, scans_per_month, max_groups, features) VALUES
    ('free', 0.00, 50, 0, '{"check_links": true, "check_files": true, "check_images": false, "auto_delete": false, "auto_ban": false, "dashboard": false}'),
    ('personal', 3.00, 500, 0, '{"check_links": true, "check_files": true, "check_images": true, "auto_delete": false, "auto_ban": false, "dashboard": false}'),
    ('team', 10.00, 2500, 3, '{"check_links": true, "check_files": true, "check_images": true, "auto_delete": true, "auto_ban": false, "dashboard": true}'),
    ('business', 50.00, 20000, 20, '{"check_links": true, "check_files": true, "check_images": true, "auto_delete": true, "auto_ban": true, "dashboard": true}');
```

### Subscriptions Table

```sql
CREATE TABLE subscriptions (
    id                  SERIAL PRIMARY KEY,
    telegram_id         BIGINT NOT NULL REFERENCES users(telegram_id),
    plan_id             INT NOT NULL REFERENCES plans(id),
    stripe_subscription_id VARCHAR(255) UNIQUE,
    stripe_customer_id  VARCHAR(255) UNIQUE,
    status              VARCHAR(20) DEFAULT 'active',  -- active, cancelled, past_due, trialing
    current_period_end  TIMESTAMP WITH TIME ZONE,
    cancel_at_period_end BOOLEAN DEFAULT FALSE,
    created_at          TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at          TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_subscriptions_telegram_id ON subscriptions(telegram_id);
```

### Scans Table

```sql
CREATE TABLE scans (
    id              SERIAL PRIMARY KEY,
    user_id         INT NOT NULL REFERENCES users(id),
    scan_type       VARCHAR(20) NOT NULL,              -- link, file, image
    content_hash    VARCHAR(64),                       -- SHA-256 hash (for files)
    content_url     TEXT,                              -- URL (for link scans)
    verdict         VARCHAR(20) NOT NULL,              -- safe, suspicious, dangerous
    risk_score      DECIMAL(5,2),                      -- 0.00 - 100.00
    engine_count    INT,                               -- Number of engines checked
    engines_flagged INT,                               -- Number of engines that flagged
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_scans_user_id ON scans(user_id);
CREATE INDEX idx_scans_verdict ON scans(verdict);
CREATE INDEX idx_scans_created_at ON scans(created_at);
```

### Scan Details Table

```sql
CREATE TABLE scan_details (
    id              SERIAL PRIMARY KEY,
    scan_id         INT NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    engine_name     VARCHAR(50) NOT NULL,              -- clamav, sophos, kaspersky, etc.
    result          VARCHAR(30),                       -- clean, suspicious, malicious
    detection_name  VARCHAR(255),                      -- e.g., "Trojan.GenericKD", "Phish.Website"
    details         TEXT                               -- Additional engine-specific details
);

CREATE INDEX idx_scan_details_scan_id ON scan_details(scan_id);
```

### Groups Table

```sql
CREATE TABLE groups (
    id              SERIAL PRIMARY KEY,
    telegram_group_id BIGINT UNIQUE NOT NULL,          -- Telegram group ID
    group_name      VARCHAR(255),                      -- Group display name
    group_type      VARCHAR(20) DEFAULT 'supergroup',  -- group, supergroup
    owner_telegram_id BIGINT NOT NULL REFERENCES users(telegram_id),
    plan_id         INT NOT NULL REFERENCES plans(id),
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_groups_telegram_group_id ON groups(telegram_group_id);
```

### Group Settings Table

```sql
CREATE TABLE group_settings (
    id              SERIAL PRIMARY KEY,
    telegram_group_id BIGINT UNIQUE NOT NULL REFERENCES groups(telegram_group_id),
    check_links     BOOLEAN DEFAULT TRUE,
    check_files     BOOLEAN DEFAULT TRUE,
    auto_delete     BOOLEAN DEFAULT TRUE,
    auto_ban        BOOLEAN DEFAULT FALSE,             -- Business plan only
    ban_threshold   INT DEFAULT 3,                     -- Ban after N dangerous scans from same user
    alert_enabled   BOOLEAN DEFAULT TRUE,
    alert_chat_id   BIGINT,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### Custom Blocklist Table

```sql
CREATE TABLE custom_blocklist (
    id              SERIAL PRIMARY KEY,
    group_id        INT REFERENCES groups(id),         -- NULL = global blocklist
    url_pattern     VARCHAR(255) NOT NULL,             -- Domain or full URL pattern
    reason          VARCHAR(255) NOT NULL,             -- e.g., "Fake Facebook login", "Scam prize"
    risk_level      VARCHAR(20) DEFAULT 'dangerous',   -- suspicious, dangerous
    created_by      BIGINT NOT NULL,                   -- Telegram user ID of creator
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_blocklist_url ON custom_blocklist(url_pattern);
```

### Scan History View (for dashboard)

```sql
CREATE VIEW user_scan_history AS
SELECT
    s.id,
    u.telegram_id,
    u.telegram_name,
    s.scan_type,
    s.content_url,
    s.content_hash,
    s.verdict,
    s.risk_score,
    s.created_at
FROM scans s
JOIN users u ON s.user_id = u.id
ORDER BY s.created_at DESC;
```

### Monthly Scan Counter View

```sql
CREATE VIEW user_monthly_scan_count AS
SELECT
    s.user_id,
    DATE_TRUNC('month', s.created_at) AS scan_month,
    COUNT(*) AS scan_count
FROM scans s
GROUP BY s.user_id, DATE_TRUNC('month', s.created_at);
```

### Group Monthly Report View

```sql
CREATE VIEW group_monthly_report AS
SELECT
    g.telegram_group_id,
    g.group_name,
    DATE_TRUNC('month', s.created_at) AS report_month,
    COUNT(*) AS total_scans,
    COUNT(*) FILTER (WHERE s.verdict = 'safe') AS safe_count,
    COUNT(*) FILTER (WHERE s.verdict = 'suspicious') AS suspicious_count,
    COUNT(*) FILTER (WHERE s.verdict = 'dangerous') AS dangerous_count,
    COUNT(DISTINCT s.user_id) AS unique_users_scanned,
    COUNT(DISTINCT s.content_url) AS unique_links_checked,
    COUNT(DISTINCT s.content_hash) AS unique_files_checked
FROM groups g
JOIN scans s ON g.id = (
    SELECT g2.id FROM groups g2 WHERE g2.telegram_group_id = s.telegram_group_id LIMIT 1
)
GROUP BY g.telegram_group_id, g.group_name, DATE_TRUNC('month', s.created_at);
```

## Key Design Decisions

1. **content_hash is optional** — Only set for file scans. URL scans use content_url.
2. **content_hash is SHA-256** — 64 characters, matches VARCHAR(64).
3. **scans table stores raw data** — Not processed text. Only hash and URL.
4. **scan_details stores per-engine results** — Enables multi-engine reporting.
5. **custom_blocklist can be global or per-group** — NULL group_id = global.
6. **auto_ban only in Business plan** — Enforced via subscription check.
7. **monthly reset via cron** — Reset scan counters on the 1st of each month.
