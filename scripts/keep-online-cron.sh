#!/bin/bash
# Fastwork Keep-Online — cron wrapper (silent on success)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
OUTPUT=$(python3 "$SCRIPT_DIR/keep-online.py" 2>&1) || {
    echo "❌ Fastwork Keep-Online FAILED"
    echo "$OUTPUT"
    exit 1
}

# Silent on success — nothing gets delivered to Telegram
exit 0
