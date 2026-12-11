# Deployment notes and known limitations (D15)

Elsewhere v1 is built to run **locally** from a fresh clone (see the README). It is *deployment-ready*, meaning its settings
come from the environment, but it is **not deployed**. By design (D15) there is no hosting package, no PostgreSQL driver, and
no Gunicorn or WhiteNoise.

## Production settings
| Variable | Production value |
|---|---|
| `DJANGO_SECRET_KEY` | A long random value (`python -c "import secrets; print(secrets.token_urlsafe(50))"`). Required: the app refuses to start without it. |
| `DJANGO_DEBUG` | `False`. This is the default when the variable is unset. Only `True`/`1` turn debug on. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames, e.g. `elsewhere.example.com` |
| `OPENTRIPMAP_API_KEY` | Optional. Only the staff import page uses it. |

When `DEBUG` is off, `config/settings.py` enables secure cookies, HSTS, SSL redirect, and related security headers. Run
`uv run --env-file .env manage.py check --deploy` against the production environment before going live.

## What a real deployment would still need
- **A WSGI server** (e.g. Gunicorn) behind HTTPS, and static files served by the web server or a CDN after
  `manage.py collectstatic` (into `STATIC_ROOT=staticfiles/`).
- **A production database:** SQLite is fine for this single-user demo but not for concurrent writes. Use PostgreSQL with
  backups.
- **A shared cache:** OpenTripMap search caching uses per-process LocMemCache. Several workers would each keep their own
  cache; use Redis or Memcached.
- **Email:** password reset and verification are out of scope (D3). Email uses the console backend.

## Known limitations (updated 2026-12-10, after Phases 5 and 6)
- **OpenTripMap:** the import code and tests follow the official OpenAPI spec. **Live API verified 2026-12-10** with the developer's key
  (in local `.env` only): the `OPENTRIPMAP_LIVE_TESTS=1` smoke test passed, and a staff search through the running server
  returned results. Offline tests still use fixtures synthesized from the spec.
  - Imported places get a 2-letter country code and no region; staff complete these in the admin before publishing.
- **Images** are hot-linked from Wikimedia Commons (1280px). If the host is unreachable, a local placeholder appears; the home
  hero falls back to a dark background. 21 of 25 seed photos are still marked **Pending** visual review in
  `docs/research/seed-images.md`.
  - The placeholder fallback passed a manual check (row 1.12). Blocking the image host in the browser (row 1.13) could not be
    made to work, so that case is covered by automated tests only.
- **Search** uses database `icontains`. On SQLite it's accent-sensitive, so "Skogafoss" doesn't match "Skógafoss".
- **Cut for time** (documented in `docs/decisions.md`):
  - the "add from saved" shortcut on the trip page
  - focus restore after a reorder (an `aria-live` status announces moves instead)
  - the import management command
  - per-stop notes in the UI (admin only)
- **No longer a limitation:** dates on day headings were cut in Phase 2 but **added in Phase 5** (D21). Dated trips now show
  every day with its date, including empty days, and trips are capped at 60 days. Undated trips show "Day N" with no date,
  by design.
- **Not built (out of scope):** bookings or payments (PRD non-goal); review photos, likes, replies, sorting, and pagination
  (future work, D22).
- **Keyboard:** the home page has about 107 Tab stops (each collection card is a link plus a Save button), which is tedious
  but works (browser check 0.6 passed on retest).
- **The JavaScript** (`static/js/elsewhere.js`) has **no automated tests**. Since Phase 6 it covers the hero slideshow,
  collection arrows, the quick-view and review dialogs, Save sync, the review character counter, and the floating filter
  menus.
  - Its behavior is verified **manually** only, through the developer's browser rows 6.1–6.16 (all Pass).
  - The server side of each feature (partials, validation, permissions) does have automated tests.
- **Manual verification gaps** (automated tests cover each case):
  - Partial: 1.6 and 4.2.
  - Not verified: 1.13, and 1.21 (reduced motion on the original design; the Phase 6 check, 6.12, passed).
  - Skipped to meet the deadline: 2.8, 2.13, 2.15, 2.16, 2.17, 2.22, 3.8, 3.9, 3.10, 3.12.
  - Full details are in `docs/browser-verification.md`.
