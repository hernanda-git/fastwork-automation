#!/usr/bin/env python3
"""
Fastwork Job Applier — Submit offers to Fastwork jobs.

Uses the offer submission endpoint:
  POST https://jobboard-api.fastwork.id/api/jobs/{job_id}/offers

Usage:
  # Apply to a specific job
  python3 fastwork_applier.py --job-id <uuid> [--budget 75000] [--days 1]
  
  # Batch apply from a JSON file of jobs
  python3 fastwork_applier.py --file jobs.json
  
  # Dry run (test without actually submitting)
  python3 fastwork_applier.py --job-id <uuid> --dry-run
  
  # Check if already applied to a job
  python3 fastwork_applier.py --check <uuid>
  
  # Show applied jobs history
  python3 fastwork_applier.py --history

Config: reads ~/.hermes/scripts/fastwork-automation/config.json for token
Track: reads/writes ~/.hermes/scripts/fastwork-automation/applied_jobs.json
"""

import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

# ─── Paths ──────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "data", "config.json")
APPLIED_PATH = os.path.join(BASE_DIR, "data", "applied_jobs.json")

PRODUCT_ID = "235accd8-5233-4aee-902a-a855985dd425"
API_BASE = "https://jobboard-api.fastwork.id"

# Default values for offers
DEFAULT_BUDGET = 75000  # Essential Data Entry (termurah)
DEFAULT_WORKING_DAYS = 1

# ─── Proposal Templates ────────────────────────────────────────────────────
# ⚠️ These are ANTI-AI-TONE: natural, conversational, no em dashes, no numbering
# See references/proposal-strategy.md Natural Voice Overrides

PROPOSAL_TEMPLATES = {
    "data_entry": [
        "Halo, saya baca deskripsi project Anda. Saya bisa handle data entry dan pengetikan berbasis AI, hasilnya rapi dan akurat. Biasanya dalam hitungan jam sudah selesai tergantung volume. File output bisa Word, Excel, atau CSV sesuai yang dibutuhkan.",
        "Saya bisa bantu kerjakan data entry ini. Prosesnya pakai AI untuk ekstraksi cepat ditambah manual check biar akurat. Hasil akhir ready pakai, formatting rapi. Kalau ada template khusus bisa saya ikuti.",
        "Untuk project data entry seperti ini saya biasa handle dengan cepat. Hasil dicek manual dulu sebelum dikirim, jadi bukan hasil AI mentah. Format bisa disesuaikan dengan kebutuhan Anda."
    ],
    "ocr_scan": [
        "Halo, saya bisa bantu konversi scan/PDF ke dokumen yang bisa diedit. Pakai OCR + koreksi manual biar akurasinya tinggi. Struktur tabel, heading, dan bullet tetap dipertahankan. Hasil langsung siap pakai.",
        "Saya bisa proses file scan atau PDF Anda ke Word/Excel yang rapi. Setelah OCR saya cek manual tiap halaman biar tidak ada yang terlewat. Cocok untuk dokumen lama atau scan kualitas rendah."
    ],
    "excel_cleaning": [
        "Saya bisa bantu bersihin dan standarisasi data Excel Anda. Duplikat dihapus, format diseragamkan, validasi tanggal dan angka. Hasilnya siap untuk dianalisis atau dipindah ke sistem lain.",
        "Halo, untuk pembersihan data Excel ini saya biasa handle. Prosesnya termasuk hapus duplikat, standarisasi format, dan validasi isian. Hasil excel bersih dan terstruktur."
    ],
    "data_extraction": [
        "Saya bisa ekstrak data dari dokumen tidak terstruktur ke format spreadsheet. Baik dari invoice, form, atau dokumen lainnya. Field disesuaikan dengan kebutuhan Anda, hasilnya siap input sistem.",
        "Halo, saya bisa bantu ekstraksi data dari dokumen Anda ke Excel. Struktur field bisa disesuaikan. Cocok untuk dokumen dalam jumlah banyak karena prosesnya bisa dibatch."
    ],
    "general": [
        "Halo, saya bisa bantu kerjakan project ini. Layanan saya berbasis AI automation dengan quality check manual, jadi hasilnya cepat tapi tetap akurat. Format output bisa disesuaikan. Silakan diskusi lebih lanjut.",
        "Saya tertarik dengan project ini. Biasa handle data processing dan dokumentasi dengan hasil rapi dan siap pakai. Untuk detail lebih lanjut bisa diskusi ya."
    ]
}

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


def load_config():
    config = load_json(CONFIG_PATH)
    token = config.get("access_token", "")
    if not token or config.get("token_invalid", False):
        print("ERROR: Token invalid or missing in config.json", file=sys.stderr)
        sys.exit(99)
    return config


def get_applied():
    """Returns dict of {job_id: {applied_at, budget, status}}"""
    data = load_json(APPLIED_PATH, {})
    if isinstance(data, list):
        # Legacy format — convert list to empty dict
        data = {}
        save_json(APPLIED_PATH, data)
    return data


def mark_applied(job_id, budget, working_days, status="submitted", response_data=None):
    applied = get_applied()
    applied[job_id] = {
        "applied_at": datetime.now(timezone.utc).isoformat(),
        "budget": budget,
        "working_days": working_days,
        "status": status,
        "response": response_data
    }
    save_json(APPLIED_PATH, applied)
    return applied


def is_already_applied(job_id):
    applied = get_applied()
    return job_id in applied


def pick_template(category="general"):
    """Pick a random template from the best matching category."""
    import random
    # Map job tags to template categories
    tag_map = {
        "Lainnya": "data_entry",
        "Penulisan": "data_entry",
        "IT/Technical Support": "general",
        "Pemasaran": "data_entry",
        "Pengembangan Website": "general",
    }
    cat = tag_map.get(category, "general")
    templates = PROPOSAL_TEMPLATES.get(cat, PROPOSAL_TEMPLATES["general"])
    return random.choice(templates)


def build_proposal(job_title, job_description="", category=""):
    """Build a natural-sounding proposal text.
    
    Follows Anti-AI-Tone rules: no em dashes, no numbered sections,
    no marketing language, reads like a human talking.
    """
    base = pick_template(category)
    
    # Optionally customize with job context
    if job_title and "data entry" in job_title.lower():
        return pick_template("data_entry")
    elif job_title and any(w in job_title.lower() for w in ["ocr", "scan", "pdf"]):
        return pick_template("ocr_scan")
    elif job_title and any(w in job_title.lower() for w in ["cleaning", "bersih", "validasi"]):
        return pick_template("excel_cleaning")
    elif job_title and any(w in job_title.lower() for w in ["extract", "ekstrak", "invoice"]):
        return pick_template("data_extraction")
    
    return base


def submit_offer(job_id, proposal_text, budget=DEFAULT_BUDGET, working_days=DEFAULT_WORKING_DAYS, dry_run=False):
    """Submit an offer to the job. Returns (success: bool, response: str)."""
    if dry_run:
        print(f"[DRY RUN] Would submit offer to job {job_id}:")
        print(f"  Budget: Rp{budget:,}")
        print(f"  Working days: {working_days}")
        print(f"  Proposal: {proposal_text[:100]}...")
        return True, "DRY RUN - no actual request made"
    
    config = load_config()
    token = config["access_token"]
    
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
        "accept-language": "en-US,en;q=0.6",
        "authorization": f"Bearer {token}",
        "content-type": "application/json",
        "fw-locale": "id-ID",
        "origin": "https://jobboard.fastwork.id",
        "referer": "https://jobboard.fastwork.id/",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    data = json.dumps(payload).encode("utf-8")
    
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            status = resp.status
            if status == 200 or status == 201:
                return True, body
            else:
                return False, f"HTTP {status}: {body[:500]}"
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        if e.code == 401:
            print("ERROR: Token expired (HTTP 401). Marking token_invalid.", file=sys.stderr)
            config["token_invalid"] = True
            save_json(CONFIG_PATH, config)
            return False, f"TOKEN_EXPIRED: {body[:300]}"
        return False, f"HTTP {e.code}: {body[:500]}"
    except urllib.error.URLError as e:
        return False, f"NETWORK_ERROR: {str(e)[:300]}"
    except Exception as e:
        return False, f"ERROR: {str(e)[:300]}"


def apply_to_job(job_id, budget=DEFAULT_BUDGET, working_days=DEFAULT_WORKING_DAYS, 
                 dry_run=False, force=False, proposal_text=None):
    """Main apply function. Returns dict with result info."""
    result = {
        "job_id": job_id,
        "success": False,
        "message": "",
        "already_applied": False,
        "dry_run": dry_run
    }
    
    # Check if already applied
    if not force and is_already_applied(job_id):
        result["already_applied"] = True
        result["message"] = f"Already applied to {job_id} on {get_applied()[job_id]['applied_at']}"
        return result
    
    # Generate or use provided proposal
    if not proposal_text:
        proposal_text = build_proposal("")
    
    success, response = submit_offer(job_id, proposal_text, budget, working_days, dry_run)
    
    if dry_run:
        result["success"] = True
        result["message"] = "DRY RUN (no actual submission)"
        return result
    
    if success:
        mark_applied(job_id, budget, working_days, "submitted", response[:200] if response else None)
        result["success"] = True
        result["message"] = f"Offer submitted successfully"
        return result
    else:
        if "TOKEN_EXPIRED" in response:
            result["message"] = response
            result["token_expired"] = True
        else:
            result["message"] = response
        return result


def show_history():
    applied = get_applied()
    if not applied:
        print("No jobs applied yet.")
        return
    
    print(f"\n{'='*60}")
    print(f"  Applied Jobs History ({len(applied)} total)")
    print(f"{'='*60}")
    
    # Sort by applied_at descending
    sorted_jobs = sorted(applied.items(), key=lambda x: x[1].get("applied_at", ""), reverse=True)
    
    for job_id, info in sorted_jobs[:20]:  # Show last 20
        applied_at = info.get("applied_at", "?")
        budget = info.get("budget", "?")
        days = info.get("working_days", "?")
        status = info.get("status", "?")
        short_id = job_id[:8]
        print(f"  [{short_id}] Rp{budget:,} · {days}d · {status}")
        print(f"           Applied: {applied_at[:19]}")
    
    if len(sorted_jobs) > 20:
        print(f"  ... and {len(sorted_jobs) - 20} more")


# ─── Batch Apply from File ─────────────────────────────────────────────────

def apply_from_jobs_file(filepath, budget=None, days=None, dry_run=False, limit=0, force=False):
    """Apply to jobs from a JSON file (array of job objects)."""
    jobs = load_json(filepath, [])
    if not jobs:
        print(f"No jobs found in {filepath}")
        return
    
    if isinstance(jobs, dict) and "data" in jobs:
        jobs = jobs["data"]
    
    print(f"\nLoaded {len(jobs)} jobs from {filepath}")
    
    applied_count = 0
    skipped_count = 0
    failed_count = 0
    already_count = 0
    
    for i, job in enumerate(jobs):
        if limit > 0 and i >= limit:
            break
        
        job_id = job.get("id")
        if not job_id:
            continue
        
        # Use provided budget or estimate from job if available
        job_budget = budget or DEFAULT_BUDGET
        job_days = days or DEFAULT_WORKING_DAYS
        
        title = job.get("title", "Unknown")
        category = ""
        if "tag" in job and isinstance(job["tag"], dict):
            category = job["tag"].get("name", "")
        
        print(f"\n  [{i+1}/{len(jobs)}] {title[:60]}")
        print(f"         Cat: {category} | Budget: Rp{job_budget:,} | Days: {job_days}")
        
        result = apply_to_job(job_id, job_budget, job_days, dry_run, force)
        
        if result["already_applied"]:
            print(f"         ⏭️  Already applied")
            already_count += 1
        elif result["success"]:
            print(f"         ✅ {result['message']}")
            applied_count += 1
        else:
            print(f"         ❌ {result['message'][:100]}")
            failed_count += 1
        
        # Small delay between submissions to avoid rate limiting
        if not dry_run and not result["already_applied"]:
            time.sleep(1.5)
    
    print(f"\n{'='*50}")
    print(f"Summary: {applied_count} applied, {already_count} already seen, {failed_count} failed")
    if dry_run:
        print("(DRY RUN — no actual submissions)")
    return applied_count


# ─── CLI ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Fastwork Job Applier")
    parser.add_argument("--job-id", help="UUID of the job to apply to")
    parser.add_argument("--budget", type=int, default=DEFAULT_BUDGET, 
                        help=f"Offer budget in IDR (default: {DEFAULT_BUDGET:,})")
    parser.add_argument("--days", type=int, default=DEFAULT_WORKING_DAYS,
                        help=f"Working days (default: {DEFAULT_WORKING_DAYS})")
    parser.add_argument("--proposal", help="Custom proposal text (overrides auto-generated)")
    parser.add_argument("--file", help="JSON file of jobs to batch-apply to")
    parser.add_argument("--limit", type=int, default=0, help="Max jobs to apply (0 = unlimited)")
    parser.add_argument("--dry-run", action="store_true", help="Test without submitting")
    parser.add_argument("--force", action="store_true", help="Apply even if already applied")
    parser.add_argument("--check", help="Check if a job ID has been applied to")
    parser.add_argument("--history", action="store_true", help="Show applied jobs history")
    
    args = parser.parse_args()
    
    if args.history:
        show_history()
        return
    
    if args.check:
        applied = get_applied()
        if args.check in applied:
            info = applied[args.check]
            print(f"Job {args.check} was applied on {info['applied_at']}")
            print(f"  Budget: Rp{info['budget']:,} | Days: {info['working_days']} | Status: {info['status']}")
        else:
            print(f"Job {args.check} has NOT been applied to yet.")
        return
    
    if args.file:
        apply_from_jobs_file(args.file, args.budget, args.days, args.dry_run, args.limit, args.force)
        return
    
    if args.job_id:
        proposal_text = args.proposal if args.proposal else None
        result = apply_to_job(args.job_id, args.budget, args.days, args.dry_run, args.force, proposal_text)
        
        if result["already_applied"]:
            print(f"⏭️  {result['message']}")
        elif result["success"]:
            print(f"✅ {result['message']}")
        else:
            print(f"❌ {result['message']}")
            if result.get("token_expired"):
                print("TOKEN EXPIRED — update config.json with fresh token")
                sys.exit(99)
        return
    
    parser.print_help()


if __name__ == "__main__":
    main()
