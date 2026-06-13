# Fastwork API Endpoints 🔌

> **Source:** Reverse-engineered from browser traffic
> **Last updated:** 2026-06-13

---

## 1. Fetch Jobs (Public — No Auth)

```
GET https://jobboard-api.fastwork.id/api/jobs
```

**Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| `page` | int | Page number (default: 1) |
| `page_size` | int | Items per page (max: 50) |
| `order_by[]` | string | `inserted_at` (default) |
| `order_directions[]` | string | `desc` (default) |

**Example:**
```bash
curl 'https://jobboard-api.fastwork.id/api/jobs?page=1&page_size=30&order_by[]=inserted_at&order_directions[]=desc'
```

**Response fields (per job):**
| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Job identifier |
| `title` | string | Job title |
| `description` | string | Full description (HTML) |
| `budget` | string | Budget (nullable, e.g. "8000000") |
| `status` | string | `open`, `in_progress`, `completed`, `cancelled` |
| `tag` | object | `{id: UUID, name: string, slug: string}` |
| `inserted_at` | datetime | ISO 8601 |
| `deadline` | datettime | ISO 8601 or null |
| `offer_count` | int | Number of offers received |
| `already_offered` | boolean | True if current user already offered |
| `user` | object | Poster info `{id, name, avatar_url}` |

---

## 2. Submit Offer (Auth Required — Bearer Token)

```
POST https://jobboard-api.fastwork.id/api/jobs/{job_id}/offers
```

**Headers:**
```
Authorization: Bearer {token}
Content-Type: application/json
fw-locale: id-ID
origin: https://jobboard.fastwork.id
referer: https://jobboard.fastwork.id/
```

**Body:**
```json
{
  "job_freelance_offer": {
    "product_id": "235accd8-5233-4aee-902a-a855985dd425",
    "description": "Proposal text (natural, anti-AI-tone)",
    "brief_url": "",
    "budget": 75000,
    "working_days": 1
  }
}
```

**Response:** HTTP 200/201 on success

**Note:** `brief_url` appears optional — always sent as empty string.

---

## 3. Get Tags (Public — No Auth)

```
GET https://jobboard-api.fastwork.id/api/tags
```

Returns 14 tag categories with UUIDs, names, slugs, and `total_open_jobs_count`.

**Current categories (2026-06-13):**
| Name | Slug |
|------|------|
| Lainnya | lainnya |
| Penulisan dan Artikel | penulisan-dan-artikel |
| Pengembangan Website | pengembangan-website |
| Desain dan Kreatif | desain-dan-kreatif |
| Pemasaran | pemasaran |
| Bisnis | bisnis |
| Video dan Animasi | video-dan-animasi |
| Audio | audio |
| IT/Technical Support | ittechnical-support |
| Mobile Apps | mobile-apps |
| Pengembangan Aplikasi | pengembangan-aplikasi |
| Data Science & AI | data-science-ai |
| Engineering | engineering |
| Fotografi | fotografi |

---

## 4. Keep Online (Auth Required)

```
PUT https://api.fastwork.id/api/v4/user/{user_id}/online-stats
```

**Headers (Bearer-only verified):**
```
Authorization: Bearer {token}
accept: */*
```

**Note:** Cookie auth also accepted but not required. Bearer-only confirmed working.

---

## 5. Job Offer Data (Post-Offer)

When viewing a job after offering, includes offer status:
```
GET https://jobboard-api.fastwork.id/api/jobs/{job_id}
```

**Additional response fields (authenticated):**
| Field | Type | Description |
|-------|------|-------------|
| `already_offered` | boolean | True if you've already submitted |
| `offer_count` | int | Total offers received |

---

## 6. Product/Gigs API (Internal)

Product IDs for gigs can be extracted from the `product_id` field when submitting an offer.
Current product ID for "AI Automation Data Entry & Typing": `235accd8-5233-4aee-902a-a855985dd425`

---

## 🔐 Auth Flow

1. JWT token (`accessToken`) obtained from browser cookie/login
2. Stored in `data/config.json` as `access_token`
3. Sent as `Authorization: Bearer {token}` header
4. Token expiry encoded in JWT `exp` claim
5. On 401 → script marks `token_invalid: true` and exits code 99
6. Manual token refresh required (copy from browser cookie)

---

## 📊 Rate Limiting Notes

| Limit | Observed Behavior |
|-------|------------------|
| Job fetch | No rate limiting (public) |
| Offer submission | Safe with 2s delay between requests |
| Online-stats | Every 10min, no issues observed |
| Max offers/job | Not observed — Fastwork internal limit |
