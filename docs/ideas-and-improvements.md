# Fastwork Automation — Ideas & Improvements 🚀

> **Session context for next work session**
> **Priority:** 🔴 HIGH | 🟡 MEDIUM | 🟢 LOW | 💡 FUTURE

---

## 1. 🎯 Proposal Quality (Next Session Focus)

### Current State
- 4 hardcoded template categories (`data_entry`, `ocr_scan`, `excel_cleaning`, `general`)
- Random selection from 2-3 templates per category
- No personalization per job
- Proposal text is generic

### 🔴 Proposal Tweaks — Ideas to Discuss

**A. Smart Budget Proposal**
```
Current: Always Rp75.000 default
Idea:    Match budget to job complexity
```
- **Auto-detect job scope** from title/description keywords:
  - "20 halaman" → Rp75K (Essential)
  - "50 halaman" / "cleaning" → Rp200K (Business)
  - "100+ halaman" / "volume besar" → Rp450K (Professional)
  - "scan" / "OCR" / "PDF" → Rp120K (OCR)
  - "same day" / "urgent" / "hari ini" → Rp200K (Express)
- **Budget negotiation strategy:** Offer slightly below job budget if available

**B. Job-Aware Proposal Generation**
```
Current: Generic template, no reference to job details
Idea:    Proposals that reference specific job requirements
```
- Extract keywords from job title/description
- Insert relevant phrases: "saya lihat project Anda butuh [X], saya bisa bantu handle"
- Reference file format mentioned (PDF, scan, Excel)
- Reference volume/scale mentioned
- **Anti-AI-Tone verification:** Every generated proposal must pass: no em dashes, no numbered lists, no marketing speak, reads like WhatsApp message

**C. Proposal Personalization by Client**
- Reply to client's language: if job in English → English proposal
- Reference job's specific pain points
- If client has past reviews → reference their style (don't overdo)

**D. A/B Testing Proposals**
- Track which proposals get accepted vs rejected
- Learn from `applied_jobs.json` + manual feedback
- Auto-pick higher-performing template styles

---

## 2. 🔴 Auto-Apply Intelligence

### Current State
- Static filter by category only
- Fixed max 5 jobs/run
- No prioritization

### Ideas

**A. Smart Prioritization**
```python
score = 0
if "data entry" in title: score += 10
if "excel" in title: score += 8
if budget > 100000: score += 5
if offer_count < 5: score += 5  # Less competition
if "urgent" in description: score += 3
```
- Sort matching jobs by score before applying
- Only apply to top-N

**B. Competition-Aware Strategy**
- Skip jobs with 50+ offers already (too competitive)
- Prioritize jobs with 0-5 offers (first-mover advantage)
- Flag jobs where client is actively reviewing (last active < 1 hour)

**C. Time-Based Strategy**
- Apply within first hour of job posting = higher conversion
- Track response times: which days/times get best replies
- Schedule auto-apply runs during peak hours

**D. Budget Negotiation**
```
If job budget < 75000: skip (below minimum)
If job budget >= 200000: offer 150000 (discount for volume)
If job budget is unknown: offer default 75000
```

---

## 3. 🟡 Proposal Templates Expansion

### Current Gaps
- No template for: Excel/formula work, API integration, web scraping
- Limited variety (2-3 per category)
- No follow-up variations

### New Categories Needed
```
"admin":        Admin tasks, chat support, data entry non-technical
"excel":        Excel formulas, pivot tables, complex spreadsheets  
"document":     Document formatting, proposal writing, report creation
"translation":  Translation + formatting combo
"research":     Web research, data collection, lead generation
"api":          API integration, automation workflow (n8n, make)
```

### Anti-AI-Tone Template Guidelines (STRICT)
**DO:**
- "Halo, saya bisa bantu..."
- "Biasanya project seperti ini saya selesaikan dalam..."
- "Kalau ada format khusus bisa saya ikuti"
- "Hasil dicek manual dulu ya"
- "Untuk diskusi lebih lanjut bisa chat"

**DON'T:**
- ❌ Em dash (—) or en dash (–)
- ❌ Numbered lists like "1. 2. 3."
- ❌ "Dengan ini" / "Melalui" / "Sebagai" formal openings
- ❌ Marketing phrases ("solusi terbaik", "profesional berpengalaman")
- ❌ "Anda butuh...? Siap membantu!"
- ❌ Overly structured/perfect formatting — looks AI-generated

---

## 4. 🟡 Technical Improvements

### Current State
- `applied_jobs.json` grows unbounded
- No dedup of proposal content
- No webhook/notification when application succeeds

### Ideas

**A. Job Database (SQLite)**
```python
# Instead of flat JSON
CREATE TABLE jobs (
  id TEXT PRIMARY KEY,
  title TEXT,
  description TEXT,
  category TEXT,
  budget INTEGER,
  status TEXT,
  applied INTEGER DEFAULT 0,
  applied_at TIMESTAMP,
  offer_response TEXT
);
```
- Queryable: "how many applied this week", "total value offered"
- Faster than JSON for 1000+ jobs

**B. Auto-Rotate Proposals**
- After 10 applications with same template → switch
- Track which template was used for which job
- Avoid duplicate-looking proposals to same client

**C. Stats Dashboard**
```bash
python3 auto-apply.py --stats
```
- Total applied: 47
- This week: 12
- Avg budget offered: Rp125,000
- Total value offered: Rp5,875,000
- Conversion rate: N/A (need client feedback)

**D. Multi-Product Support**
- Currently 1 product_id hardcoded
- Support multiple gigs: pick right product based on job type
- Product IDs for each of the 7 packages

**E. Smart Retry**
- If offer fails with transient error → retry once after 30s
- If token expired → don't retry, send alert to Telegram
- Rate limit detection → back off for 1 hour

**F. Config Cleanup**
```json
{
  "access_token": "",
  "user_id": "",
  "token_exp": 0,
  "product_id": "235accd8...",
  "default_budget": 75000,
  "max_apply_per_run": 5,
  "target_categories": ["Lainnya", "Penulisan..."],
  "enabled": true
}
```
- All config in one place
- No hardcoded constants in scripts
- Edit config instead of code

---

## 5. 🟢 Pipeline Enhancements

### A. Job Match Webhook
- When auto-apply finds a high-value match (>Rp500K) → instant Telegram alert
- "🚨 High-value job found: [title] — Rp[X] — [link]"

### B. Daily Summary Cron
```
Schedule: Daily at 20:00 WIB
Content:
  • Applied today: N jobs
  • Total value offered: RpX
  • Matches missed: N (already applied or too competitive)
  • Token health: ✅ / ❌
```

### C. Weekly Performance Report
```
Schedule: Sunday 20:00
Content:
  • Jobs applied this week: N
  • Budget range: RpX - RpY
  • Categories breakdown
  • Total potential earnings: RpZ
  • Conversion (by client feedback): X%
```

### D. Feedback Collection
- After applying, check job status weekly
- If job was assigned → track as "won"
- Calculate win rate: won / applied * 100

---

## 6. 💡 Long-Term Ideas

| Idea | Description | Complexity |
|------|-------------|-----------|
| **Multi-User** | Run auto-apply for multiple Fastwork accounts | High |
| **AI Proposal Gen** | Use LLM to generate personalized proposals (via Hermes API) | Medium |
| **Price Optimizer** | ML model that predicts optimal offer price based on job features | High |
| **Client Profiling** | Build client profiles: response time, budget, repeat rate | Medium |
| **N8n Integration** | Trigger n8n workflows on job match (your automation stack) | Low |
| **Portfolio Auto-DM** | Auto-send portfolio link to matching clients | Medium |
| **Job Alert Groups** | Auto-post matching jobs to Telegram group | Low |

---

## 7. 🚨 Known Issues & Edge Cases

1. **Token expiry detection** — reliable but no auto-refresh yet
2. **Duplicate detection** — `already_offered` field is TRUE only if Fastwork detects it. Our `applied_jobs.json` is more reliable.
3. **Network errors** — transient errors (timeout/500) are NOT retried currently
4. **Empty budget** — some jobs have no budget set; script uses default
5. **Foreign jobs** — jobs tagged "en" or in English may not fit templates
6. **Multiple offers** — Fastwork may limit total active offers per user (TODO: verify limit)

---

## 📝 Next Session Agenda (Suggested)

1. **Proposal overhaul** — rewrite templates with anti-AI-tone strict rules
2. **Smart budget estimation** — auto-detect scope from job description
3. **Job-aware proposals** — personalize per job title
4. **Prioritization scoring** — sort jobs before applying
5. **Stats command** — `--stats` for dashboard
6. **Config cleanup** — externalize all constants
7. **Test run** — execute 1 real submission, verify delivery

---

## 🔗 Quick Links

- Scripts: `~/fastwork-automation/scripts/`
- Data: `~/fastwork-automation/data/`
- Gigs: `~/fastwork-automation/references/my-gigs.md`
- Proposals: `~/fastwork-automation/references/proposal-strategy.md`
- API: `~/fastwork-automation/docs/api-endpoints.md`
- README: `~/fastwork-automation/docs/README.md`
