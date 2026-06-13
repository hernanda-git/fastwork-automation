#!/usr/bin/env python3
"""
Fastwork Auto-Apply Orchestrator — Fetch jobs → Filter → Apply automatically.

This ties together the job fetcher (public API) and the applier.
Runs as a cron job to automatically find and apply to matching jobs.

Usage:
  python3 fastwork_auto_apply.py                    # Full run: fetch + filter + apply
  python3 fastwork_auto_apply.py --dry-run           # Test without submitting
  python3 fastwork_auto_apply.py --fetch-only        # Fetch & show matching jobs only
  python3 fastwork_auto_apply.py --apply-file <file>  # Apply from saved results
  python3 fastwork_auto_apply.py --status             # Show stats
"""

import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

# ─── Paths ──────────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "data", "config.json")
FETCHED_PATH = os.path.join(BASE_DIR, "data", "fetched_jobs.json")
APPLIED_PATH = os.path.join(BASE_DIR, "data", "applied_jobs.json")
MATCHED_PATH = os.path.join(BASE_DIR, "data", "matched_jobs.json")

# ─── API ────────────────────────────────────────────────────────────────────

API_BASE = "https://jobboard-api.fastwork.id"

# Target categories for auto-apply (gig ini cocok untuk kategori ini)
TARGET_CATEGORIES = [
    "Lainnya",           # Admin/Data Entry
    "Penulisan dan Artikel",
    "IT/Technical Support",
    "Pemasaran",
]

# Default offer values
PRODUCT_ID = "235accd8-5233-4aee-902a-a855985dd425"
DEFAULT_BUDGET = 75000
DEFAULT_WORKING_DAYS = 1

# ─── Helpers ────────────────────────────────────────────────────────────────

def load_json(path, default=None):
    if default is None:
        default = {}
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return default


def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    os.chmod(path, 0o644)  # readable by group


def load_config():
    config = load_json(CONFIG_PATH)
    token = config.get("access_token", "")
    if not token or config.get("token_invalid", False):
        return None, config
    return token, config


def get_applied():
    data = load_json(APPLIED_PATH, {})
    if isinstance(data, list):
        data = {}
        save_json(APPLIED_PATH, data)
    return data


def timestamp():
    return datetime.now(timezone.utc).isoformat()[:19]


# ─── Fetch Jobs ─────────────────────────────────────────────────────────────

def fetch_jobs(page=1, page_size=30):
    """Fetch jobs from the public API. Returns list of jobs or None on error."""
    url = (f"{API_BASE}/api/jobs?page={page}&page_size={page_size}"
           f"&order_by[]=inserted_at&order_directions[]=desc")
    
    headers = {
        "accept": "application/json, text/plain, */*",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    req = urllib.request.Request(url, headers=headers)
    
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("data", [])
    except Exception as e:
        print(f"Error fetching jobs: {e}", file=sys.stderr)
        return None


def is_in_target_category(job):
    """Check if a job's category matches our target list."""
    tag = job.get("tag")
    if not tag or not isinstance(tag, dict):
        return False
    return tag.get("name") in TARGET_CATEGORIES


def is_job_open(job):
    return job.get("status") == "open"


def estimate_budget(job):
    """Try to extract budget from the job or return default."""
    budget_str = job.get("budget")
    if budget_str:
        try:
            return int(budget_str)
        except (ValueError, TypeError):
            pass
    return DEFAULT_BUDGET


def filter_matching_jobs(jobs):
    """Filter jobs that match our criteria and haven't been applied to."""
    applied = get_applied()
    matching = []
    
    for job in jobs:
        job_id = job.get("id")
        if not job_id:
            continue
        
        # Must be open
        if not is_job_open(job):
            continue
        
        # Must be in target category
        if not is_in_target_category(job):
            continue
        
        # Not already applied
        if job_id in applied:
            continue
        
        # Check if already_offered (when authenticated)
        if job.get("already_offered") is True:
            continue
        
        matching.append(job)
    
    return matching


# ─── Apply ──────────────────────────────────────────────────────────────────

def submit_offer(job_id, proposal_text, budget, working_days, token):
    """Submit an offer. Returns (success, response_text)."""
    url = f"{API_BASE}/api/jobs/{job_id}/offers"
    
    payload = {
        "job_freelance_offer": {
            "product_id": PRODUCT_ID,
            "description": proposal_text,
            "brief_url": "",
            "budget": budget,
            "working_days": working_days
        }
    }
    
    headers = {
        "accept": "application/json, text/plain, */*",
        "authorization": f"Bearer {token}",
        "content-type": "application/json",
        "fw-locale": "id-ID",
        "origin": "https://jobboard.fastwork.id",
        "referer": "https://jobboard.fastwork.id/",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            return True, body
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        if e.code == 401:
            return False, "TOKEN_EXPIRED"
        return False, f"HTTP {e.code}: {body[:200]}"
    except Exception as e:
        return False, f"ERROR: {str(e)[:200]}"


# ─── Proposal Generation ────────────────────────────────────────────────────

PROPOSALS = {
    "data_entry": [
        "Halo, saya baca deskripsi project Anda. Saya bisa handle data entry dan pengetikan berbasis AI, hasilnya rapi dan akurat. Biasanya dalam hitungan jam sudah selesai tergantung volume. File output bisa Word, Excel, atau CSV sesuai yang dibutuhkan.",
        "Saya bisa bantu kerjakan data entry ini. Prosesnya pakai AI untuk ekstraksi cepat ditambah manual check biar akurat. Hasil akhir ready pakai, formatting rapi.",
        "Untuk project data entry seperti ini saya biasa handle dengan cepat. Hasil dicek manual dulu sebelum dikirim, jadi bukan hasil AI mentah. Format bisa disesuaikan dengan kebutuhan Anda."
    ],
    "ocr_scan": [
        "Halo, saya bisa bantu konversi scan/PDF ke dokumen yang bisa diedit. Pakai OCR + koreksi manual biar akurasinya tinggi. Struktur tabel, heading, dan bullet tetap dipertahankan. Hasil langsung siap pakai.",
        "Saya bisa proses file scan atau PDF Anda ke Word/Excel yang rapi. Setelah OCR saya cek manual tiap halaman biar tidak ada yang terlewat."
    ],
    "general": [
        "Halo, saya bisa bantu kerjakan project ini. Layanan saya berbasis AI automation dengan quality check manual, jadi hasilnya cepat tapi tetap akurat. Format output bisa disesuaikan. Silakan diskusi lebih lanjut.",
        "Saya tertarik dengan project ini. Biasa handle data processing dan dokumentasi dengan hasil rapi dan siap pakai. Untuk detail lebih lanjut bisa diskusi ya."
    ]
}


def pick_proposal(category):
    import random
    cat_map = {
        "Lainnya": "data_entry",
        "Penulisan dan Artikel": "data_entry",
        "IT/Technical Support": "general",
        "Pemasaran": "data_entry",
    }
    pool = PROPOSALS.get(cat_map.get(category, "general"), PROPOSALS["general"])
    return random.choice(pool)


# ─── Main Logic ─────────────────────────────────────────────────────────────

def run_auto_apply(dry_run=False, max_jobs=5):
    """Fetch, filter, and auto-apply. Returns summary dict."""
    result = {
        "run_at": timestamp(),
        "fetched": 0,
        "matched": 0,
        "applied": 0,
        "skipped": 0,
        "failed": 0,
        "dry_run": dry_run,
        "details": []
    }
    
    # 1. Fetch jobs
    print(f"[{timestamp()}] Fetching jobs...")
    jobs = fetch_jobs(page=1, page_size=50)
    if jobs is None:
        print("ERROR: Failed to fetch jobs")
        result["error"] = "Fetch failed"
        return result
    
    result["fetched"] = len(jobs)
    print(f"Fetched {len(jobs)} jobs total")
    
    # 2. Filter
    matching = filter_matching_jobs(jobs)
    result["matched"] = len(matching)
    print(f"Found {len(matching)} matching jobs (open + target category + not applied)")
    
    if not matching:
        print("No matching jobs found.")
        return result
    
    # Save matched for review
    save_json(MATCHED_PATH, {"fetched_at": timestamp(), "jobs": matching[:20]})
    
    # 3. Apply (limited to max_jobs)
    token, config = load_config()
    if not token and not dry_run:
        print("ERROR: Token invalid or missing")
        result["error"] = "No valid token"
        return result
    
    jobs_to_apply = matching[:max_jobs]
    print(f"\nApplying to {len(jobs_to_apply)} jobs (max={max_jobs})...")
    
    for i, job in enumerate(jobs_to_apply):
        job_id = job["id"]
        title = job.get("title", "Unknown")
        category = job.get("tag", {}).get("name", "") if isinstance(job.get("tag"), dict) else ""
        
        # Estimate budget based on job
        job_budget = estimate_budget(job)
        job_days = DEFAULT_WORKING_DAYS
        
        # Generate proposal
        proposal = pick_proposal(category)
        
        print(f"\n  [{i+1}/{len(jobs_to_apply)}] {title[:50]}")
        print(f"         Cat: {category} | Budget: Rp{job_budget:,}")
        print(f"         Proposal: {proposal[:80]}...")
        
        if dry_run:
            print(f"         ✅ [DRY RUN] Would apply")
            result["applied"] += 1
            result["details"].append({
                "job_id": job_id,
                "title": title,
                "status": "dry_run"
            })
            continue
        
        success, response = submit_offer(job_id, proposal, job_budget, job_days, token)
        
        if success:
            result["applied"] += 1
            print(f"         ✅ Applied!")
            result["details"].append({
                "job_id": job_id,
                "title": title,
                "status": "applied",
                "budget": job_budget,
                "days": job_days
            })
            # Track in applied_jobs
            applied = get_applied()
            applied[job_id] = {
                "applied_at": timestamp(),
                "title": title,
                "category": category,
                "budget": job_budget,
                "working_days": job_days,
                "status": "submitted"
            }
            save_json(APPLIED_PATH, applied)
        elif response == "TOKEN_EXPIRED":
            result["failed"] += 1
            print(f"         ❌ Token expired! Stopping.")
            config["token_invalid"] = True
            save_json(CONFIG_PATH, config)
            break
        else:
            result["failed"] += 1
            print(f"         ❌ {response[:80]}")
            result["details"].append({
                "job_id": job_id,
                "title": title,
                "status": "failed",
                "error": response[:100]
            })
        
        # Rate limiting delay
        if not dry_run:
            time.sleep(2.0)
    
    return result


def print_summary(result):
    """Print a Telegram-friendly summary."""
    prefix = "[DRY RUN] " if result.get("dry_run") else ""
    
    lines = [
        f"{prefix}🤖 Auto-Apply Report",
        f"🕐 {result['run_at']}",
        f"",
        f"📊 Stats:",
        f"  • {result['fetched']} jobs fetched",
        f"  • {result['matched']} matched criteria",
        f"  • {result['applied']} applied",
        f"  • {result['failed']} failed",
    ]
    
    if result.get("details"):
        lines.append("")
        lines.append("📋 Details:")
        for d in result["details"]:
            status_icon = "✅" if d["status"] == "applied" else "⏭️" if d["status"] == "dry_run" else "❌"
            title_short = d["title"][:40]
            lines.append(f"  {status_icon} {title_short}")
    
    if result.get("error"):
        lines.append("")
        lines.append(f"⚠️ Error: {result['error']}")
    
    print("\n".join(lines))


# ─── CLI ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Fastwork Auto-Apply Orchestrator")
    parser.add_argument("--dry-run", action="store_true", help="Test without submitting")
    parser.add_argument("--max", type=int, default=5, help="Max jobs to apply per run (default: 5)")
    parser.add_argument("--fetch-only", action="store_true", help="Only fetch & show matching jobs")
    parser.add_argument("--apply-file", help="Apply from a JSON file of jobs instead of fetching")
    parser.add_argument("--status", action="store_true", help="Show cumulative stats")
    
    args = parser.parse_args()
    
    if args.status:
        applied = get_applied()
        total = len(applied)
        recent = [v for v in applied.values() if v.get("applied_at", "").startswith(timestamp()[:10])]
        today = len(recent)
        print(f"📊 Auto-Apply Status")
        print(f"  Total applied: {total}")
        print(f"  Applied today: {today}")
        print(f"  Product ID: {PRODUCT_ID}")
        if total > 0:
            print(f"\n  Latest 5:")
            for job_id in list(applied.keys())[-5:]:
                info = applied[job_id]
                t = info.get("title", "?")[:40]
                b = info.get("budget", "?")
                a = info.get("applied_at", "?")[:16]
                print(f"    • {t} — Rp{b:,} ({a})")
        return
    
    if args.fetch_only:
        jobs = fetch_jobs()
        if jobs:
            matching = filter_matching_jobs(jobs)
            print(f"Total: {len(jobs)} | Open + Target: {len(matching)}")
            for job in matching[:10]:
                t = job.get("title", "?")
                c = job.get("tag", {}).get("name", "?")
                b = estimate_budget(job)
                print(f"  • {t[:60]} — {c} — Rp{b:,}")
        return
    
    result = run_auto_apply(dry_run=args.dry_run, max_jobs=args.max)
    print_summary(result)
    
    # Exit code for cron
    if result.get("error") == "No valid token":
        sys.exit(99)
    if result.get("error") == "Fetch failed":
        sys.exit(1)


if __name__ == "__main__":
    main()
