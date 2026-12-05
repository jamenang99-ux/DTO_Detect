# Komnot research — public information only

Scope: public Komnot pages (product, pricing, privacy/about) as observed earlier.
No account, no bot interaction, no reverse engineering.

- `[confirmed]` = stated or observable on public pages.
- `[hypothesis]` = inferred from behavior/positioning, or not publicly documented.
- Marketing numbers are published claims, not independently audited.
- This is a research summary, not an endorsement or a security assessment.

## Claim table

| # | Claim | Status | Note |
|---|---|---|---|
| 1 | Komnot is a Telegram bot plus web dashboard for checking links/files, aimed at Khmer/English (Cambodia-focused) users | `[confirmed]` | Public product pages |
| 2 | Personal plan $3/month, Team $10/month, Business from $50/month | `[confirmed]` | Pricing page |
| 3 | Free tier: 50 scans/month for users in Cambodia; one-off $2 per 100 scans | `[confirmed]` | Pricing/product pages |
| 4 | Published scan limits: 500 / 2,500 / 20,000 scans by plan | `[confirmed]` | Pricing page |
| 5 | Payment via ABA/KHQR, not Stripe | `[confirmed]` | Checkout/pricing |
| 6 | Unused scans roll over | `[confirmed]` | Product/pricing; an older repo doc said otherwise |
| 7 | Auto-ban/restrict is available on Team+, not Business-only | `[confirmed]` | Plan table |
| 8 | Image scanning is listed as Personal+; a demo line says forwarding images works | `[confirmed inconsistency]` | Copy is inconsistent; exact availability unverified |
| 9 | Files are handled hash-only; no sandbox/detonation; file is deleted immediately | `[confirmed]` | Privacy/product copy; exact deletion timing unverified |
| 10 | Threat intel comes from unnamed third-party services; VirusTotal is **not** confirmed as the provider | `[confirmed]` for "unnamed"; `[hypothesis]` for the actual vendor |
| 11 | Five Chat Automation toggles exist | `[confirmed]` | Feature list/UI |
| 12 | 10K+ users, 60K+ files, 97.93% accuracy | `[confirmed as published claim]` | Marketing; methodology not public |
| 13 | Exact URL/file providers and whether any ML model is used | `[hypothesis]` | Not documented |
| 14 | Exact verdict thresholds/weights; whether heuristics can escalate to `dangerous` | `[hypothesis]` | Not documented |
| 15 | Command set beyond `/start` and `/settings`; inline mode; exact verdict copy/buttons | `[hypothesis]` | Not fully documented |
| 16 | Retention period, data residency, and deletion implementation details | `[hypothesis]` | Policy exists; specifics not audited |
| 17 | Whether group auto-delete/restrict is automatic on `dangerous` or owner-confirmed | `[hypothesis]` | "Chat Automation" implies automation; exact trigger unverified |
| 18 | Free-plan eligibility verification (Cambodia phone/ID/etc.) | `[hypothesis]` | Stated as "anyone in Cambodia"; verification method unclear |

## Corrections to the older repo scaffold

The repo's initial `docs/` were a scaffold and contained several errors. Known
corrections:

- Payment is ABA/KHQR, not Stripe.
- Unused scans roll over (the old doc said they do not).
- Auto-ban/restrict is Team+, not Business-only.
- VirusTotal is not confirmed; the policy refers to unnamed third-party services.
- There is no sandbox/detonation; file handling is hash-only with deletion.
- Image scanning is Personal+ per pricing, despite demo copy.

## What was not checked

- Live bot commands, buttons, or verdicts (no account/interaction).
- Real detection quality, false positives/negatives, or the accuracy claim.
- Infrastructure, retention, or data-handling implementation.