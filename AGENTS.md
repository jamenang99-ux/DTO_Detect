# AGENTS.md — ScanBot

Read first, in order: `AGENTS.md`, `docs/HANDOFF.md`, `docs/RUNBOOK.md`,
`docs/RESEARCH.md`. Then the code and tests.

## Hard rules

- Never print, log, commit, or ask for tokens/keys. Secrets live only in
  gitignored `.env`; `.env.example` has placeholders.
- Never push without explicit approval and the exact remote URL. No force push,
  no other branches or tags. If auth fails, tell the user to run `gh auth login`;
  never request a token.
- Before every commit: `ruff format --check`, `ruff check`, and `pytest` must be
  green. Keep them green.
- Stay within the spec. No ML, sandbox/detonation, dashboard, payments, or new
  languages/features unless the user asks.
- Mark `[ASSUMPTION]` when unsure. Do not invent behavior or claim a test passed
  that did not run.
- Windows 10 + Docker (WSL2) is the target; keep LF endings (`.gitattributes`).
- No real malware domains, tokens, or personal data in docs/tests. Use
  `.example` domains, `testsafebrowsing.appspot.com`, and the EICAR test string.
- Group actions require bot admin and owner-enabled toggles; one warning per
  incident; unknown file hash is `suspicious`, never `clean`.
- Do not change code or push until the user approves a plan.