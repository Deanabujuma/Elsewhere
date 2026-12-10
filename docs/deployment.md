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

## Known limitations (v1)
- **OpenTripMap:** the import code and tests follow the official OpenAPI spec. **Live API verified 2026-12-10** with the developer's key
  (in local `.env` only): the `OPENTRIPMAP_LIVE_TESTS=1` smoke test passed, and a staff search through the running server
  returned results. Offline tests still use fixtures synthesized from the spec.
  - Imported places get a 2-letter country code and no region; staff complete these in the admin before publishing.
- **Images** are hot-linked from Wikimedia Commons (1280px). If the host is unreachable, a local placeholder appears; the home
  hero falls back to a dark background. 21 of 25 seed photos were awaiting the developer's visual review when this was written
  (see `docs/research/seed-images.md`).
- **Search** uses database `icontains`. On SQLite it's accent-sensitive, so "Skogafoss" doesn't match "Skógafoss".
- **Cut for time** (documented in `docs/decisions.md`):
  - the "add from saved" shortcut on the trip page
  - dates on day headings
  - focus restore after a reorder (an `aria-live` status announces moves instead)
  - the import management command
  - per-stop notes in the UI (admin only)
- **Keyboard:** the home page has about 107 Tab stops (each collection card is a link plus a Save button), which is tedious
  but works (browser check 0.6 passed on retest).
- **The JavaScript** (`static/js/elsewhere.js`: hero slideshow and collection arrows) isn't covered by automated tests. It is
  verified in the browser.
