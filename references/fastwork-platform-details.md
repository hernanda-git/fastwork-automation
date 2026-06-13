# Fastwork.id Platform Reference

> **Last updated:** 2026-06-13 (live-tested)
> **Source:** API reverse-engineered from jobboard.fastwork.id JS bundles, browser network inspection, and direct API testing.

---

## 🔑 Key Verification Results (2026-06-13)

### Jobboard API — PUBLIC (NO auth required!)
- `GET https://jobboard-api.fastwork.id/api/jobs?page=1&page_size=3`
- Tested with **no Bearer token** → ✅ HTTP 200, full data returned
- The jobs API is fully public for reads. Token only needed for user-specific fields like `already_offered`.

### Online-stats — Bearer-only works
- `PUT https://api.fastwork.id/api/v4/user/{userId}/online-stats`
- Tested with **Bearer header only** (no Cookie) → ✅ HTTP 200, `{"message":"success to update user online stat"}`
- Dual auth (Bearer + Cookie) may not be strictly required — Bearer alone appears sufficient

### Standalone Scripts (created this session)
- `~/.hermes/scripts/fastwork_digest.py` — uses public API, no auth, outputs compact Telegram digest
- `~/.hermes/scripts/fastwork_keep_online_cron.sh` — silent cron wrapper for keep-online (zero tokens)

---

## 🏗 Architecture Overview

| Subdomain | Purpose | Type |
|-----------|---------|------|
| `jobboard.fastwork.id` | Jobboard SPA | Next.js frontend |
| `jobboard-api.fastwork.id` | **Jobboard REST API** | Backend API |
| `api.fastwork.id` | Legacy/GQL API + v4 REST | Backend API |
| `auth2.fastwork.id` | OAuth2 auth server | Auth |
| `chat.fastwork.id` | Chat app (SvelteKit) | Chat frontend |
| `chat-api.fastwork.id` | Chat API + WebSocket | Chat backend |
| `seller.fastwork.id` | Seller Center (Next.js) | Freelancer dashboard |
| `fastwork.id` | Main marketplace site (Next.js) | Main site |
| `static.fastwork.id` | Static assets | CDN |

---

## 🎯 Jobboard API (`jobboard-api.fastwork.id`)

**Base URL:** `https://jobboard-api.fastwork.id`

### Discovery Method
Found via `window.__NEXT_DATA__.runtimeConfig.API_URL` in the jobboard page HTML:
```json
{
  "API_URL": "https://jobboard-api.fastwork.id",
  "APP_FLAVOR_CONFIG": "60YK",
  "GQL_URL": "https://api.fastwork.id",
  "AUTH_2_URL": "https://auth2.fastwork.id",
  "AUTH_2_CLIENT_ID": "eccda035-0fba-47f0-9b8b-c41e19daec71"
}
```

### Public Endpoints (No Auth Required)

#### `GET /api/jobs` — List all jobs
```
GET https://jobboard-api.fastwork.id/api/jobs?page=1&page_size=20&order_by[]=inserted_at&order_directions[]=desc
```

| Param | Type | Description |
|-------|------|-------------|
| `page` | int | Page number (default: 1) |
| `page_size` | int | Items per page (max ~100) |
| `order_by[]` | string[] | Sort field (e.g. `inserted_at`) |
| `order_directions[]` | string[] | Sort direction (`desc`/`asc`) |

**Stats:** 228 total jobs · 46 pages at page_size=5 · 76 pages at page_size=3

**Response shape:**
```json
{
  "data": [{
    "id": "uuid",
    "status": "open",
    "tag": { "id": "uuid", "name": "IT/Technical Support", "sort": 10 },
    "type": "freelance" | "contract" | "part-time",
    "title": "Job Title",
    "description": "Full job description...",
    "budget": "1250000",
    "is_anonymous": true | false,
    "inserted_at": "2026-06-12T06:03:37.295530Z",
    "updated_at": "2026-06-12T06:44:53.409238Z",
    "deadline_at": "2026-06-15",
    "expired_at": "2026-07-12T06:03:37.292342Z",
    "freelance_offers_count": 2,
    "require_english_speaker": false,
    "is_official": false,
    "source": "jobboard_web_...",
    "files": [],
    "brief_url": "https://drive.google.com/...",
    "usage_type": "personal" | "business" | "nonspecific",
    "business_type": "Pariwisata dan Hiburan" | null,
    "already_offered": null (anon) | true/false (authed),
    "user_profile": {
      "id": "uuid" | null,
      "username": "string" | null,
      "display_name": "Freelancer Name" | "***** (Akun anonim)",
      "image_url": "https://..."
    }
  }],
  "meta": {
    "current_page": 1,
    "page_size": 20,
    "total_count": 228,
    "total_pages": 46
  }
}
```

#### `GET /api/jobs/{id}` — Job detail
```
GET https://jobboard-api.fastwork.id/api/jobs/{jobId}
```
Returns the same shape as above but single item in `data`. Includes `already_offered` when authed.

#### `GET /api/tags` — All categories
```
GET https://jobboard-api.fastwork.id/api/tags
```
Returns array of `{ id: "uuid", name: "string" }`.

### Category Tag UUIDs (for filtering)

| Category | UUID |
|----------|------|
| Pengisi Suara | `d2339d10-db3e-47a7-9ed6-4e82bf48924c` |
| Desain Grafis | `28956f70-de0f-4333-8da6-f8307489c5b5` |
| **Pengembangan Aplikasi** | `3327d5e5-7b28-45c8-b552-9da38b3d585d` |
| Desain UX/UI | `c9bfb440-da65-4334-b2df-015729bf2c37` |
| Fotografi & Videografi | `65cf001b-9843-4ba5-8386-3eb53ba094ae` |
| **Penulisan dan Artikel** | `fc275f48-6a46-4f69-b3a2-714df5aba1c1` |
| Penata Rias | `eac52fa3-e15e-49cb-9da6-abf6c125297b` |
| Bisnis & Keuangan | `81f7bcc2-1694-400c-87ec-055243de0e48` |
| Pengembangan Diri | `9ea921d0-3a69-4de2-8865-f89f1422fb58` |
| Pemasaran | `a880a9d4-fe0c-4fad-908c-ca4050c5ebea` |
| **IT/Technical Support** | **`a1fc9903-6384-40da-b527-9bb84a710de2`** |
| **Pengembangan Website** | **`eb7276d1-1b83-454e-83e6-c1ee68f80c0a`** |
| Teknik Audio | `b1a4abc1-0cdb-4fbc-9967-f709c42418ed` |
| Lainnya | `f257cc79-1074-4b6f-a961-4b17b0418b1e` |

---

## 🔐 Authenticated Endpoints (`api.fastwork.id`)

**Base URL:** `https://api.fastwork.id`

### Authentication Requirements
- Dual auth: **Authorization: Bearer {token}** + **Cookie: accessToken={token}**
- Token source: `accessToken` cookie from `.fastwork.id` domain
- Token is a JWT with payload: `{ user_id, role, iss: "fastwork", sub, exp }`

### `PUT /api/v4/user/{userId}/online-stats` — Keep Online
```
PUT https://api.fastwork.id/api/v4/user/{userId}/online-stats
Authorization: Bearer {token}
Cookie: accessToken={token}
Content-Type: application/json

(NO BODY NEEDED — empty PUT)
```

**Response:** `{"message":"success to update user online stat"}` → HTTP 200

**Purpose:** Heartbeat/keep-alive to show profile as "Online". Called periodically by client apps.

**Safety:**
- If HTTP 401 → token expired/invalid → **STOP immediately**, do NOT retry
- Ask user for fresh token to avoid rate-limit/ban
- Recommend interval: every 10 minutes

### `POST /api.fastwork.id/graphql` — GraphQL API
```
POST https://api.fastwork.id/graphql
Content-Type: application/json
Authorization: Bearer {token}
```

Internal path prefix pattern: `/v1/{queryName}` (e.g. `/v1/users.getAccount`)

---

## 🎯 Target Categories for Job Filtering

| Category | UUID | Typical Budget |
|----------|------|---------------|
| IT/Technical Support | `a1fc9903...` | Rp500K–3M |
| Pengembangan Website | `eb7276d1...` | Rp1M–10M |
| Pengembangan Aplikasi | `3327d5e5...` | Rp2M–15M |
| Penulisan dan Artikel | `fc275f48...` | Rp50K–2M |
| Lainnya (admin/data) | `f257cc79...` | Rp100K–5M |

---

## 📊 Job Distribution (Snapshot 2026-06-13)

| Category | Count |
|----------|-------|
| Lainnya | 29 |
| Pemasaran | 28 |
| Fotografi & Videografi | 12 |
| IT/Technical Support | 6 |
| Pengembangan Aplikasi | 6 |
| Desain Grafis | 5 |
| Pengembangan Website | 5 |
| Others (7 categories) | 8 |

---

## ⚙️ Runtime Config (from jobboard page)

```json
{
  "STAGE": "production",
  "ACCESS_TOKEN_COOKIE_NAME": "accessToken",
  "API_URL": "https://jobboard-api.fastwork.id",
  "GQL_URL": "https://api.fastwork.id",
  "AUTH_2_URL": "https://auth2.fastwork.id",
  "AUTH_2_CLIENT_ID": "eccda035-0fba-47f0-9b8b-c41e19daec71",
  "JOBBOARD_OFFER_WITHOUT_PRODUCT": "true",
  "CF_TURNSTILE_SITE_KEY": "0x4AAAAAABWVuauqGRhPbZGl",
  "SELLER_CENTER_URL": "https://seller.fastwork.id",
  "CHAT_URL": "https://chat.fastwork.id",
  "COOKIE_DOMAIN": "fastwork.id",
  "LOCALE": "id"
}
```

---

## 🛡 Safety & Rate Limiting

1. **Always validate token first** — before any authenticated call, check if token returns 401
2. **Stop on auth failure** — never retry with bad token, risk of permanent ban
3. **Rate limits:**
   - Online-stats: max every 10 min (gentle)
   - Job fetch: every 2–6h (228 jobs is small dataset)
   - Store fetched jobs with timestamps to detect "new" vs "seen"
4. **Token update flow:** If 401 detected, save a flag, next run will prompt user for new token

---

## 🔄 API Change Detection

Since this is a reverse-engineered SPA:
- Build ID changes on each deploy (from `__NEXT_DATA__.buildId`)
- API base URL is in `window.__NEXT_DATA__.runtimeConfig.API_URL`
- JS chunk filenames change with each build (cache-busting hashes)
- If API endpoints stop working, re-extract from current JS bundles
