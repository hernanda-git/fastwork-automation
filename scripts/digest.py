#!/usr/bin/env python3
"""
Fastwork Job Digest v2
======================
Fetches jobs from jobboard-api.fastwork.id directly (no browser).
Filters by target categories, tracks seen jobs, outputs compact Telegram digest.

Usage:
  python3 fastwork_digest.py          # Fetch + print digest
  python3 fastwork_digest.py --json   # Output raw JSON
  python3 fastwork_digest.py --reset  # Reset seen jobs tracker
"""
import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta

# ── Config ─────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = os.path.join(BASE_DIR, "data", "config.json")
SEEN_FILE = os.path.join(BASE_DIR, "data", "seen_jobs.json")

JOBBOARD_API = "https://jobboard-api.fastwork.id/api/jobs"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
MAX_DIGEST = 8          # Max jobs in Telegram digest
PAGE_SIZE = 30          # Items per API call
MAX_PAGES = 2           # How many pages to scan

TARGET_CATEGORIES = {
    "IT/Technical Support": "💻",
    "Penulisan dan Artikel": "✍️",
    "Pengembangan Website": "🌐",
    "Pengembangan Aplikasi": "📱",
    "Lainnya": "📋",      # Admin / data entry usually here
}

# Budget thresholds (IDR)
BUDGET_TIERS = [
    (5000000,  "🟢"),    # ≥5jt
    (1000000,  "🔵"),    # ≥1jt
    (500000,   "🟡"),    # ≥500rb
    (0,        "⚪"),    # below
]


def load_config():
    """Load access token from config."""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {}


def load_seen():
    """Load list of seen job IDs."""
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE) as f:
            return set(json.load(f))
    return set()


def save_seen(ids):
    """Save seen job IDs (keep only last 500)."""
    sorted_ids = sorted(ids)[-500:]
    with open(SEEN_FILE, "w") as f:
        json.dump(sorted_ids, f, indent=2)


def fetch_jobs(page=1, page_size=PAGE_SIZE):
    """Fetch one page of jobs from the API."""
    url = (f"{JOBBOARD_API}?page={page}&page_size={page_size}"
           f"&order_by[]=inserted_at&order_directions[]=desc")
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json, text/plain, */*",
    })
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode())


def budget_emoji(budget_str):
    """Return emoji indicator based on budget."""
    try:
        amount = int(budget_str)
    except (ValueError, TypeError):
        return "⚪"
    for threshold, emoji in BUDGET_TIERS:
        if amount >= threshold:
            return emoji
    return "⚪"


def format_budget(budget_str):
    """Format budget for display."""
    try:
        amount = int(budget_str)
        if amount >= 1_000_000:
            return f"Rp{amount/1_000_000:.1f}jt"
        return f"Rp{amount:,}"
    except (ValueError, TypeError):
        return "Nego"


def format_digest(jobs):
    """Build compact Telegram digest from filtered job list."""
    if not jobs:
        return "📭 *Fastwork* — No new matching jobs"

    seen = load_seen()
    new_jobs = [j for j in jobs if j["id"] not in seen]

    if not new_jobs:
        return "📭 *Fastwork* — No new jobs since last check"

    # Sort by budget descending
    def budget_sort(j):
        try:
            return int(j.get("budget", "0") or "0")
        except (ValueError, TypeError):
            return 0

    new_jobs.sort(key=budget_sort, reverse=True)

    # Take top N for digest
    digest = new_jobs[:MAX_DIGEST]

    lines = ["📌 *Fastwork Job Digest*"]
    lines.append("")

    cat_stats = {}
    for j in new_jobs:
        cat_name = j.get("tag", {}).get("name", "Lainnya")
        cat_stats[cat_name] = cat_stats.get(cat_name, 0) + 1

    # Summary line
    total_new = len(new_jobs)
    cat_summary = " · ".join(f"{n} {c}" for c, n in sorted(cat_stats.items(), key=lambda x: -x[1]))
    lines.append(f"*{total_new} new* — {cat_summary}")
    lines.append("")

    for job in digest:
        title = job.get("title", "Untitled")
        cat_name = job.get("tag", {}).get("name", "Lainnya")
        emoji = TARGET_CATEGORIES.get(cat_name, "📌")
        badge = budget_emoji(job.get("budget", "0"))
        budget_str = format_budget(job.get("budget", ""))
        offers = job.get("freelance_offers_count", "?")
        deadline = (job.get("deadline_at") or "")[:10] if job.get("deadline_at") else "-"
        inserted = (job.get("inserted_at", "")[:16]).replace("T", " ") if job.get("inserted_at") else "?"

        # Offer count indicator
        if isinstance(offers, int):
            if offers <= 2:
                offer_str = f"{offers} tawaran 🟢"
            elif offers <= 5:
                offer_str = f"{offers} tawaran 🟡"
            else:
                offer_str = f"{offers} tawaran 🔴"
        else:
            offer_str = f"{offers} tawaran"

        lines.append(f"{badge} {emoji} *{title}*")
        lines.append(f"   ├ Budget: {budget_str}")
        lines.append(f"   ├ {offer_str}")
        lines.append(f"   └ Deadline: {deadline}")
        lines.append("")

    # Track these as seen
    seen_ids = seen | {j["id"] for j in digest}
    save_seen(seen_ids)

    remaining = len(new_jobs) - len(digest)
    if remaining > 0:
        lines.append(f"*+{remaining} more* — check jobboard.fastwork.id")

    return "\n".join(lines)


def format_json(jobs):
    """Output all matching jobs as JSON."""
    seen = load_seen()
    new_jobs = [j for j in jobs if j["id"] not in seen]

    summary = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "total_new": len(new_jobs),
        "total_all": len(jobs),
    }

    # Mark as seen
    seen_ids = load_seen() | {j["id"] for j in new_jobs}
    save_seen(seen_ids)

    output = {"summary": summary, "jobs": new_jobs}
    print(json.dumps(output, indent=2, ensure_ascii=False))


def main():
    config = load_config()

    # Determine if we want JSON output
    json_mode = "--json" in sys.argv
    reset_mode = "--reset" in sys.argv

    if reset_mode:
        save_seen(set())
        print("✅ Seen jobs tracker reset")
        return

    # Fetch multiple pages
    all_jobs = []
    for page in range(1, MAX_PAGES + 1):
        try:
            data = fetch_jobs(page)
            all_jobs.extend(data.get("data", []))
        except Exception as e:
            print(f"⚠️  Page {page} fetch error: {e}", file=sys.stderr)
            continue

    # Filter by target categories
    target_names = set(TARGET_CATEGORIES.keys())
    matched = [j for j in all_jobs if j.get("tag", {}).get("name") in target_names]

    if json_mode:
        format_json(matched)
    else:
        print(format_digest(matched))


if __name__ == "__main__":
    main()
