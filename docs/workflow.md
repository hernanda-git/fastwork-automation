# Fastwork Automation — Workflow & Cron Jobs ⏰

---

## Pipeline Overview

```
                    ┌─────────────────────┐
                    │   Keep-Online        │  ← every 10min (local, silent)
                    │   (keep-online.py)   │
                    └─────────────────────┘
                              │
                    ┌─────────────────────┐
                    │   Job Digest         │  ← every 4h → Telegram
                    │   (digest.py)        │     New matching jobs summary
                    └─────────────────────┘
                              │
                    ┌─────────────────────┐
                    │   Auto-Apply         │  ← every 6h → Telegram
                    │   (auto-apply.py)    │     Fetch → Filter → Apply
                    └─────────────────────┘
```

---

## Cron Jobs

| Job ID | Name | Schedule | Script | Deliver | Status |
|--------|------|----------|--------|---------|--------|
| `22d80e4444c9` | fastwork-keep-online | `*/10 * * * *` | keep-online-cron.sh | local (silent) | ✅ Active |
| `935a39e7a4b2` | fastwork-job-digest | `0 */4 * * *` | digest.py | Telegram | ✅ Active |
| `7b6fd2f7f414` | fastwork-auto-apply | `0 */6 * * *` | auto-apply.py | Telegram | ✅ Active |

### Cron Commands

```bash
# List all crons
hermes cron list

# Run once (test)
hermes cron run fastwork-auto-apply

# Pause
hermes cron pause fastwork-auto-apply

# Resume
hermes cron resume fastwork-auto-apply

# Remove
hermes cron remove fastwork-auto-apply
```

---

## Data Flow

### Auto-Apply (`auto-apply.py`)
```
1. GET /api/jobs           → 50 latest jobs (public API)
2. Filter by category      → keep only target categories
3. Filter by status        → keep only "open" jobs
4. Filter by applied       → skip jobs in applied_jobs.json
5. Score & sort            → prioritize by budget, competition
6. Generate proposal       → pick anti-AI-tone template
7. POST /api/jobs/{id}/offers → submit offer
8. Track in applied_jobs.json
9. Repeat for max 5 jobs
10. Deliver report to Telegram
```

### Job Digest (`digest.py`)
```
1. GET /api/jobs           → 50 latest jobs
2. Filter by category      → keep target categories
3. Dedup by seen_jobs.json → only NEW jobs
4. Format compact digest   → name, budget, offers, deadline
5. Track seen job IDs      → append to seen_jobs.json
6. Deliver to Telegram     → under 4000 chars
```

### Keep-Online (`keep-online.py`)
```
1. Load config
2. PUT /api/v4/user/{id}/online-stats → Bearer token
3. Exit 0 on success → silent (no Telegram delivery)
4. Exit 1 on failure → error delivered to Telegram
```

---

## File Dependencies

```
config.json ──┬── auto-apply.py ──┬── applied_jobs.json
              │                   └── matched_jobs.json
              ├── applier.py ──────── applied_jobs.json
              ├── digest.py ──────── seen_jobs.json
              └── keep-online.py
```

All persistent data lives in `~/fastwork-automation/data/`.
