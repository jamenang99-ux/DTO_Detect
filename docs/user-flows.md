# User Flows

## Flow A: Forward-to-Bot Scanning (Free / Personal)

```
User finds suspicious message → Long-press message → Tap Forward →
Select @komnot_dec_bot → Send → Bot replies with verdict
```

**Input:** Forwarded message containing text, URL, file (APK/EXE/ZIP/PDF), or image (Personal+)
**Output:** Risk level (safe / suspicious / dangerous), reasons (e.g., "phishing domain", "known APK malware"), recommended action ("don't tap", "check sender", "uninstall after delete")
**Language:** Khmer or English (user-selectable)
**Rate limit:** Free = 50 scans/month; Personal = 500 scans/month

## Flow B: Chat Automation (Free+ on iPhone / Android / Desktop)

```
User enables Chat Automation → Settings → Edit → Chat Automation →
Add bot → Select chats → Allow "Manage Messages" → Bot passively scans
```

**How it works:** Telegram's Chat Automation API delivers incoming messages in selected chats to the bot. Bot extracts links/files, discards message, and acts (warns or deletes) only when something is dangerous.

**Bot settings (inline):**
1. Check all links (toggle on/off)
2. Check all files (toggle on/off)
3. Auto-delete scam messages (toggle on/off)
4. Reply when nothing is dangerous (toggle on/off — default: only reply to risky)
5. Send threat alerts to [designated chat]

**Platforms:** iPhone (Settings → Edit → Chat Automation), Android (Settings → Chat Automation), Desktop (Settings → My Account → Chat Automation)

## Flow C: Group Protection (Team / Business)

```
Admin adds bot to group → Bot becomes admin (Delete + Ban permissions) →
Bot scans every incoming link/file → Dangerous: Delete + Ban + Warning
Clean: Nothing (silent) → Monthly report sent to admin
```

**Bot permissions needed:**
- Delete Messages
- Ban Users (Business plan)
- Manage Topics (optional, for forum groups)

**What the bot does in groups:**
- Auto-deletes scam links and files
- Auto-bans suspicious accounts (Team & Business)
- Posts short warning in group when scam detected
- Monthly group report of everything caught

**Group limits:**
- Team: up to 3 groups
- Business: up to 20 groups (+20 per $50)

## Flow D: Dashboard / Admin (Team / Business)

```
User opens dashboard → Telegram OAuth shares identity (user ID, name) →
User sees dashboard with scans, verdicts, group reports →
Admin manages custom blocklist, analytics, reports
```

**Dashboard data:**
- Scam counts by verdict
- Group reports
- Employee targeting report (Business)
- Custom blocklist management
- Monthly PDF security report download
- Analytics charts

**What Telegram shares with dashboard:**
- User's name and username
- Telegram user ID
- Profile photo

**What Komnot CANNOT see:**
- Private chat contents
- Posts or acts as user
- Groups bot hasn't been added to

## Flow E: Payment & Billing

```
User clicks "Try [Plan]" → Goes to https://dashboard.komnot.org/plans?buy=[plan] →
Telegram OAuth login → Payment via Stripe → Plan activated
```

**Plans:**
- Free: $0, 50 scans/mo
- Personal: $3/mo or $30/yr, 500 scans/mo
- Team: $10/mo or $100/yr, 2,500 scans/mo
- Business: $50+/mo, 20,000 scans/mo (+20,000 per $50)

**Unused scans do not roll over.** Cancel before renewal to stop paying.

## Flow F: Business Demo

```
User clicks "Book Demo" → https://www.komnot.org/book-demo →
Sliders for monthly budget ($50–$500) → Estimates scans and groups →
Form: name, email, org → Opens email app to send request
```

**For 200K+ scans or 200+ groups:** Custom quote via email.
