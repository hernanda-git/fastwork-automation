# Fastwork Pipeline Redesign — Proposal

> **Current state:** 3 fragmented cron jobs → semuanya paused
> **Goal:** Pipeline terpadu, LLM-driven proposal, smart prioritization

---

## Arsitektur Baru

```
┌──────────────────────────────────────────────────┐
│                  CRON 1 (every 10m)               │
│  keep-online       no_agent                       │
│  → Script: keep-online.py                         │
│  → Silent mode, lightweight ping                  │
│  → Exit 1 only on error / token expired           │
└──────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────┐
│              CRON 2 (every 4-6h)                  │
│  fastwork-orchestrator    AGENT MODE              │
│  → LLM-driven pipeline:                           │
│                                                     │
│   Langkah:                                          │
│   1. FETCH — 2 page dari jobboard API              │
│   2. FILTER — by category + exclude applied         │
│   3. PRIORITIZE — scoring: budget, offers, recency │
│   4. DIGEST — kirim daftar lowongan baru ke TG     │
│   5. GENERATE — LLM bikin proposal per job top-3   │
│      → Context: identity-template.md               │
│      → Skill: proposal-strategy.md                 │
│      → Wajib: anti-AI-tone check                   │
│   6. APPLY — submit offer, track ke applied_jobs   │
│   7. REPORT — kirim hasil ke Telegram              │
└──────────────────────────────────────────────────┘
```

---

## Detail Komponen

### Cron 1: Keep-Online (no_agent, setiap 10m)
- **Script:** `keep-online.py` (existing, tinggal reuse)
- **Deliver:** `local` — silent, hanya error yg terlihat
- **Logika:** Ping `/api/v4/user/{user_id}/online-stats` → 401? token_invalid, alert ke Telegram

### Cron 2: Fastwork Orchestrator (agent mode, setiap 6h)
- **Schedule:** `0 */6 * * *` (setiap 6 jam, sama kaya auto-apply dulu)
- **Deliver:** `telegram`
- **Skills yang diload:**
  - `fastwork-automation` (skill baru — berisi workflow)
- **Script awal:** fetch jobs → simpan ke `data/fetched_jobs.json`

**LLM workflow detail:**

```
1. Fetch jobs dari API (2 page, 50 jobs)
2. Filter: open + target category + not applied
3. Scoring & ranking:
   - Budget tinggi = skor tinggi
   - Few offers = skor tinggi (kurang kompetitif)
   - Baru diposting = skor tinggi
4. Kirim DIGEST ke Telegram (top 8 new jobs)
5. Untuk top 3 jobs:
   a. Baca identity-template.md → siapa lo
   b. Baca proposal-strategy.md → anti-AI-tone rules
   c. Cari tau job title & description
   d. Generate proposal personal:
      - Natural, kayak chat WhatsApp
      - NO em dash, NO numbering, NO marketing
      - Reference job specifics
      - Pake "voice" lo dari identity file
   e. Submit offer via API
6. Kirim summary ke Telegram
```

---

## Files Baru yang Dibutuhkan

| File | Fungsi |
|------|--------|
| `scripts/orchestrator.py` | Main orchestrator — fetch, filter, score, generate, apply (LLM-driven) |
| `data/identity.md` | Symlink/copy dari `references/identity-template.md` — context untuk LLM |
| `SKILL.md` | Skill Hermes buat orchestrator — berisi prompt workflow |

---

## Scoring & Prioritization

Jobs bakal diskor pake formula:

```python
score = 0
if budget >= 200000:     score += 20
elif budget >= 100000:   score += 15
elif budget >= 75000:    score += 10
if offers <= 2:          score += 10   # first mover advantage
elif offers <= 5:        score += 5
if "data entry" in title: score += 8  # core niche
if "excel" in title:     score += 5
if "urgent" in title:    score += 3
if "ocr" in title or "scan" in title: score += 8  # niche high-value
```

Top-3 jobs by score → generate proposal → apply.

---

## Identity Context Flow

```
identity-template.md (lo isi manual)
        │
        ▼
Dibaca LLM tiap cron run sebagai context:
  ┌──────────────────────────────┐
  │  Siapa lo                    │
  │  Skill & tools               │
  │  Working style               │
  │  Portfolio highlights        │
  │  Anti-AI-tone rules (WAJIB)  │
  │  Pricing reference           │
  └──────────────────────────────┘
        │
        ▼
LLM generate proposal per job
→ Natural, personal, sesuai karakter lo
→ Gak ada template generic lagi
```

---

## Keuntungan Dibanding Pipeline Lama

| Aspek | Old (3 cron) | New (2 cron) |
|-------|-------------|--------------|
| Complexity | 3 cron, 5 scripts | 2 cron, reusable scripts |
| Proposal quality | Random template | LLM-generated, personal |
| Prioritization | First-come | Smart scoring |
| Maintenance | Duplikasi logic | Satu orchestrator |
| Error handling | Terpisah | Terpusat di orchestrator |
| Identity context | ❌ Gak ada | ✅ identity-template.md |

---

## Implementation Order

1. ✅ Git init + gitignore + push to GitHub
2. ⏳ Isi identity-template.md (isi manual)
3. ⏳ Buat Hermes skill `fastwork-job-automation` (update existing atau baru)
4. ⏳ Buat `scripts/orchestrator.py` sebagai script helper (fetch + filter + simpan)
5. ⏳ Setup cron 1: keep-online (no_agent, setiap 10m)
6. ⏳ Setup cron 2: fastwork-orchestrator (agent, setiap 6h, dengan skills)
7. ⏳ Test run: dry-run dulu → verify proposal quality → baru enable real
