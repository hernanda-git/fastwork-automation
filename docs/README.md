# Fastwork Automation Suite 🤖

> **Location:** `~/fastwork-automation/`
> **Last updated:** 2026-06-13

Automated job discovery, filtering, applying, and online-status maintenance for [Fastwork.id](https://fastwork.id) freelancer.

---

## 📁 Directory Structure

```
~/fastwork-automation/
├── scripts/
│   ├── applier.py           # Submit offers to specific jobs
│   ├── auto-apply.py        # Fetch → filter → auto-apply orchestrator
│   ├── digest.py            # Job digest for Telegram (new jobs summary)
│   ├── keep-online.py       # Profile heartbeat (online status)
│   └── keep-online-cron.sh  # Bash wrapper for keep-online cron
├── data/
│   ├── config.json          # Auth token + user_id
│   ├── applied_jobs.json    # {job_id: {applied_at, budget, status, ...}}
│   ├── matched_jobs.json    # Latest batch of matched jobs
│   ├── seen_jobs.json       # Tracked jobs for digest
│   └── fetched_jobs.json    # Raw fetch history
├── docs/
│   ├── README.md            ← You are here
│   ├── workflow.md          # Pipeline & cron job reference
│   ├── api-endpoints.md     # All discovered Fastwork API endpoints
│   └── ideas-and-improvements.md  # Future roadmap & proposals
└── references/
    ├── my-gigs.md           # Gig details (7 packages, product IDs)
    ├── proposal-strategy.md # Anti-AI-tone proposal framework
    └── platform-details.md  # Fastwork platform notes
```

---

## 🎯 Core Pipeline

### 1. Job Digest (`digest.py`)
- **Schedule:** Every 4 hours → Telegram
- **Purpose:** See NEW matching jobs
- **API:** `GET /api/jobs` (public, no auth)
- **Output:** Compact Telegram digest (under 4000 chars)

### 2. Auto-Apply (`auto-apply.py`)
- **Schedule:** Every 6 hours → Telegram
- **Purpose:** Automatically apply to matching jobs
- **API:** `POST /api/jobs/{id}/offers` (auth required)
- **Filter:** Open jobs in target categories, skip already-applied
- **Max per run:** 5 jobs (configurable)
- **Safety:** Never re-applies, stops on 401

### 3. Keep-Online (`keep-online.py`)
- **Schedule:** Every 10 minutes → silent (local only)
- **Purpose:** Keep profile "Online" status active
- **API:** `PUT /api/v4/user/{userId}/online-stats` (Bearer only)

---

## 🔗 Symlinks (for cron compatibility)

Cron jobs resolve scripts relative to `~/.hermes/scripts/`. Symlinks bridge the gap:

| Cron Name | Symlink | → Actual |
|-----------|---------|---------|
| `fastwork-job-digest` | `~/.hermes/scripts/fastwork_digest.py` | `~/fastwork-automation/scripts/digest.py` |
| `fastwork-auto-apply` | `~/.hermes/scripts/fastwork_auto_apply.py` | `~/fastwork-automation/scripts/auto-apply.py` |
| `fastwork-keep-online` | `~/.hermes/scripts/fastwork_keep_online_cron.sh` | `~/fastwork-automation/scripts/keep-online-cron.sh` |

---

## ⚡ Quick Commands

```bash
cd ~/fastwork-automation

# See matching jobs (dry-run)
python3 scripts/auto-apply.py --dry-run --max 3

# Auto-apply status
python3 scripts/auto-apply.py --status

# Apply to specific job
python3 scripts/applier.py --job-id <uuid> --budget 75000 --days 1

# Apply history
python3 scripts/applier.py --history

# Get latest digest
python3 scripts/digest.py

# Validate token
python3 scripts/keep-online.py --validate
```

---

## 🧩 Key Constants

| Constant | Value |
|----------|-------|
| **Product ID** | `235accd8-5233-4aee-902a-a855985dd425` |
| **Default Budget** | Rp75.000 (Essential Data Entry) |
| **Default Days** | 1 hari |
| **Target Categories** | Lainnya, Penulisan dan Artikel, IT/Technical Support, Pemasaran |
| **Max Apply/Run** | 5 |

---

## 🛡️ Safety Rules

1. **Never re-apply** — tracked in `data/applied_jobs.json`
2. **Stop on 401** — marks token_invalid, exits code 99
3. **Silent on success** — keep-online exits 0 with no output
4. **Rate limiting** — 2s delay between offers
5. **Dry-run mode** — `--dry-run` tests without submitting

---

## 🐍 Requirements

- Python 3.11+ (stdlib only — no pip packages needed)
- Network access to `jobboard-api.fastwork.id` and `api.fastwork.id`
- Valid JWT token in `data/config.json`

---

## 🔐 Token Refresh

When token expires:
```bash
# The cron will fail with "TOKEN EXPIRED" and mark token_invalid=true
# Update via browser: copy accessToken cookie → paste into data/config.json
```
