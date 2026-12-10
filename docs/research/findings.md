# Elsewhere — Research Findings

Research done during planning (2026-12-09 → 2026-12-10). Each finding links to the decision it informed.
Status key: **Verified** = checked against a primary source or this repo · **Pending** = needs a live check.

## R1. OpenTripMap API → D1, D2, D7

**Question:** Can OpenTripMap reliably supply named natural places (with coordinates, categories, images, and descriptions) on a free tier, and which endpoints and parameters do we need?

Full notes: [`opentripmap.md`](opentripmap.md).

| Finding | Status |
|---|---|
| Official spec at `dev.opentripmap.org/openapi.en.json`; catalog at `dev.opentripmap.org/catalog.en.json` | Verified |
| Base URL `https://api.opentripmap.com/0.1/en/places/`; `apikey` query parameter | Verified (spec) |
| Free tier: 5,000 req/day, 10 req/s, non-commercial | Verified (pricing page) |
| `radius` defaults to `format=geojson`, `limit=500`, so we must send `format=json&limit=20` | Verified (spec) |
| The `xid` response has **no `address`**; country comes from `geoname` | Verified (spec) |
| No `lakes` or `landmarks` kinds; explicit kind lists built from the catalog | Verified (catalog) |
| 401/403/429 behavior is undocumented | **Pending** (needs a key) |
| Data is ODbL; storing and caching are allowed; attribution follows OSM ODbL | Verified (terms summary) |
| `opentripmap.io` redirects to a third-party domain, so we use only `dev.opentripmap.org` / `api.opentripmap.com` | Verified |

## R2. HTMX with Django → D5, D6, D9

**Question:** How do we serve HTMX partials and full pages from one view, keep CSRF working, and keep browser history correct?

| Finding | Use in Elsewhere |
|---|---|
| HTMX sends an `HX-Request: true` header; `django-htmx` middleware exposes it as `request.htmx` | One view returns either the partial or the full page |
| `hx-push-url="true"` puts the request URL in browser history; on Back, HTMX restores from its history cache, or re-requests the URL **without** `HX-Request`, so the view must render the full page for plain GETs | Browse/search/filter/sort/pagination URLs stay shareable; tested both ways |
| `hx-trigger="keyup changed delay:300ms"` debounces live search | Search box |
| CSRF: set `hx-headers='{"X-CSRFToken": "{{ csrf_token }}"}'` on `<body>` | All HTMX POSTs |
| `hx-indicator` shows a loading element during requests; `aria-live="polite"` announces swapped content | Results regions, reorder status |
| When a response varies by `HX-Request`, caches must vary on that header. `django-htmx` docs recommend `Vary: HX-Request` | Browse view adds `vary_on_headers("HX-Request")` |

## R3. Django platform details → D3, D4, D5, D10

**Question:** Which built-in Django features (auth, constraints, transactions, messages) enforce our rules without extra packages?

| Finding | Status / use |
|---|---|
| Custom user model must be set before the first migration; switching later is hard | D3: fresh DB in Phase 0 |
| `LogoutView` requires **POST** (GET logout removed in Django 5.0) | Logout is a POST form |
| `UniqueConstraint` and `CheckConstraint` are enforced by SQLite | Duplicate saves/stops, date order, publish-requires-description |
| A `unique=True, null=True` field allows **multiple NULLs** on SQLite and PostgreSQL | `otm_xid` NULL for seed rows |
| `on_delete=PROTECT` raises `ProtectedError`; admin shows the "protected related objects" page | D4 |
| `Paginator.get_page()` handles invalid and out-of-range pages gracefully | D5 |
| `transaction.atomic()` + `select_for_update()` (a no-op on SQLite but correct on PostgreSQL) | D9 reorder, D10 date change |

## R4. Images and licensing → D12

**Question:** Where can we get destination photos we may legally reuse, and what attribution must we show?

| Finding | Use |
|---|---|
| Wikimedia Commons file pages list author and license; reuse is allowed under CC0, PD, CC BY, and CC BY-SA **with attribution** (BY/BY-SA) | Seed images with `image_credit` |
| Commons serves resized thumbnails at `upload.wikimedia.org/.../thumb/.../<width>px-<file>` | Use ~1200px thumbnails |
| US National Park Service photos are generally public domain (federal works), but **some are credited to non-federal photographers**, so check each one | Prefer NPS images credited "NPS Photo" |
| OpenTripMap `preview.source` is usually a Commons thumbnail but **carries no license data** | Imports pre-fill "verify license"; admin reviews |
| `<img onerror>` fires when an image fails to load; set `this.onerror=null` before swapping `src` to avoid loops | Placeholder fallback |

## R5. Accessibility: palette contrast → D6 (computed 2026-12-10, WCAG 2.x formula)

**Question:** Which forest/cream/sage/sand combinations meet WCAG contrast for text?

| Pair | Ratio | AA normal text (≥4.5) |
|---|---|---|
| Forest `#2F4A3A` on cream `#FAF6EE` | **9.01** | ✅ |
| Ink `#2B2B2B` on cream | **13.14** | ✅ |
| White on forest (buttons, navbar) | **9.72** | ✅ |
| Forest on sage `#C9D5C3` (badges) | **6.38** | ✅ |
| Ink on sand `#E3D3B5` | **9.61** | ✅ |
| Cream on forest-dark `#223829` (hover) | **11.70** | ✅ |
| Muted text `#5E6B60` on cream | **5.20** | ✅ |
| Sage on cream | 1.41 | ❌ **never use for text** |

## R6. Tooling and repository state → D8, D13, D15 (verified in this repo, 2026-12-10)

**Question:** What state was the repo in, and which tools (uv, Ruff, CI) fit the course requirements?

| Finding | Consequence |
|---|---|
| Python 3.14.7 and Django 6.1 installed; `.python-version` = 3.14 | CI uses `.python-version` |
| `C:\Users\deana\pyproject.toml` defines a uv **workspace** that includes `cidm3312/Elsewhere` | Shared `.venv` and lockfile, and **no `Elsewhere/uv.lock`**, so CI `uv sync --locked` would fail → detach in Phase 0 (needs approval) |
| `src/elsewhere/` stub is referenced only by `pyproject.toml` | Safe to delete; `package = false` |
| `__pycache__/*.pyc` and `db.sqlite3` are committed; no `.gitignore` | Untrack + `.gitignore` in Phase 0 |
| `db.sqlite3`: 0 users, only built-in migrations | Safe to recreate for the custom User |
| `startproject` `SECRET_KEY` is in **public** git history | Treated as compromised; moved to env var |
| Repo is public at github.com/Deanabujuma/Elsewhere | Secrets discipline; Actions available |
| No Claude in Chrome tools in this session | Manual browser verification (D17) |

## R7. Hosting constraints (for the future) → D15

**Question:** Does v1 need hosting, and what would production require later?

| Finding | Status |
|---|---|
| PythonAnywhere free accounts restrict outbound HTTP to an allowlist, which could block OpenTripMap | Known policy; unverified for this API. Not needed for v1 |
| Render/Railway-style hosts commonly use ephemeral disks, so SQLite data is lost on redeploy | Would require PostgreSQL. Not needed for v1 |

## Prototype → decisions informed
`prototype/index.html` is a static UI prototype.
- It informed **D6**: the visual system, palette, cards, and navigation.
- The developer's review of the live app and prototype led to **D18** (discovery-first Explore feed) and **D19** (photo hero and
  horizontal collections). Both screens are kept in the prototype file for comparison.
