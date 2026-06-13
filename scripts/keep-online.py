#!/usr/bin/env python3
"""
Fastwork Keep-Online (Heartbeat)
=================================
Pings the online-stats endpoint every N minutes to keep profile "Online".

Usage:
  python3 fastwork_keep_online.py              # Single ping
  python3 fastwork_keep_online.py --validate   # Check if token is valid
  python3 fastwork_keep_online.py --daemon     # Run as daemon (every 10 min)

Safety: On 401 → stops immediately. Never retries with bad auth.
"""
import json
import os
import sys
import time
import subprocess
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = os.path.join(BASE_DIR, "data", "config.json")
ONLINE_STATS_URL = "https://api.fastwork.id/api/v4/user/{user_id}/online-stats"

def load_config():
    if not os.path.exists(CONFIG_FILE):
        print("❌ Config not found. Run setup first.")
        print("   python3 fastwork_orchestrator.py --setup")
        sys.exit(1)
    with open(CONFIG_FILE) as f:
        return json.load(f)

def validate_token(config):
    """Check if the token is valid by making a lightweight test call."""
    user_id = config.get("user_id", "")
    token = config.get("access_token", "")
    
    if not user_id or not token:
        return False
    
    url = ONLINE_STATS_URL.format(user_id=user_id)
    
    result = subprocess.run(
        ["curl", "-s", "-w", "\nHTTP_%{http_code}", "-X", "PUT", url,
         "-H", "accept: */*",
         "-H", f"authorization: Bearer {token}",
         "-H", f"cookie: accessToken={token}",
         "--connect-timeout", "10", "--max-time", "15"],
        capture_output=True, text=True
    )
    
    output = result.stdout.strip()
    lines = output.split("\n")
    body = "\n".join(lines[:-1]) if len(lines) > 1 else ""
    http_code_line = lines[-1] if lines else ""
    
    http_code = http_code_line.replace("HTTP_", "").strip() if "HTTP_" in http_code_line else "000"
    
    if http_code == "200":
        return True
    elif http_code == "401":
        return False
    else:
        # Transient error — don't invalidate token for network issues
        print(f"  ⚠️  Online-stats returned HTTP {http_code} (transient, not invalidating)")
        return "transient"

def ping_online(config):
    """Send a single keep-alive ping."""
    user_id = config.get("user_id", "")
    token = config.get("access_token", "")
    
    url = ONLINE_STATS_URL.format(user_id=user_id)
    
    result = subprocess.run(
        ["curl", "-s", "-w", "\nHTTP_%{http_code}", "-X", "PUT", url,
         "-H", "accept: */*",
         "-H", f"authorization: Bearer {token}",
         "-H", f"cookie: accessToken={token}",
         "--connect-timeout", "10", "--max-time", "15"],
        capture_output=True, text=True
    )
    
    output = result.stdout.strip()
    lines = output.split("\n")
    body = "\n".join(lines[:-1]) if len(lines) > 1 else ""
    http_code_line = lines[-1] if lines else ""
    
    http_code = http_code_line.replace("HTTP_", "").strip() if "HTTP_" in http_code_line else "000"
    now = datetime.now().strftime("%H:%M:%S")
    
    if http_code == "200":
        print(f"  ✅ [{now}] Online-stats: OK")
        return True
    elif http_code == "401":
        print(f"  ❌ [{now}] Online-stats: 401 UNAUTHORIZED — Token invalid!")
        print("  ⛔ Stopping. Please provide a new accessToken.")
        mark_token_invalid()
        return False
    else:
        print(f"  ⚠️  [{now}] Online-stats: HTTP {http_code} — {body[:100]}")
        return "transient"

def mark_token_invalid():
    """Mark token as expired in config so next run asks user."""
    config = load_config()
    config["token_invalid"] = True
    config["token_invalid_at"] = datetime.now().isoformat()
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)
    print("  Token marked as invalid in config")

def daemon_loop(interval_minutes=10):
    """Run keep-alive ping every N minutes."""
    config = load_config()
    print(f"🔄 Fastwork Keep-Online Daemon")
    print(f"   Interval: every {interval_minutes} min")
    print(f"   User: {config.get('user_id', 'unknown')}")
    print(f"   Exit: Ctrl+C to stop")
    print()
    
    # Validate first
    print("  🔍 Validating token...")
    valid = validate_token(config)
    if valid is True:
        print("  ✅ Token valid")
    elif valid is False:
        print("  ❌ Token invalid! Stopping.")
        mark_token_invalid()
        sys.exit(99)
    else:
        print("  ⚠️  Transient error, will retry on next ping")
    
    print()
    ping_online(config)  # First ping immediately
    
    while True:
        time.sleep(interval_minutes * 60)
        
        config = load_config()  # Reload in case token changed
        if config.get("token_invalid"):
            print("  ⛔ Token marked invalid externally. Stopping daemon.")
            break
        
        result = ping_online(config)
        if result is False:
            break  # Stop on auth failure

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Fastwork Keep-Online")
    parser.add_argument("--validate", action="store_true", help="Validate token only")
    parser.add_argument("--daemon", action="store_true", help="Run as daemon (every 10 min)")
    parser.add_argument("--interval", type=int, default=10, help="Interval in minutes (default: 10)")
    
    args = parser.parse_args()
    
    config = load_config()
    
    if args.validate:
        print("🔍 Validating Fastwork token...")
        valid = validate_token(config)
        if valid is True:
            print("✅ Token valid — OK to proceed")
            sys.exit(0)
        elif valid is False:
            print("❌ Token INVALID — please update accessToken")
            sys.exit(99)
        else:
            print("⚠️  Transient error (network issue)")
            sys.exit(1)
    
    if args.daemon:
        daemon_loop(args.interval)
    else:
        # Single ping
        result = ping_online(config)
        if result is False:
            sys.exit(99)

if __name__ == "__main__":
    main()
