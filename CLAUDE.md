# CLAUDE.md — Elsewhere

Travel-discovery and trip-planning app (CIDM 3312 final project). Django 6.1 · Python 3.14 · uv · HTMX · Bootstrap 5 · OpenTripMap.

**Read first:** `docs/PRD.md` (what), `docs/decisions.md` (why, D1–D17), `docs/implementation-plan.md` (phases and cuts).
The decisions are binding. If code needs to deviate, stop and ask, then record a "D-impl" note in `decisions.md`.

## Commands (always use `--env-file .env` for manage.py)
```
uv sync                                              # install from uv.lock
uv run --env-file .env manage.py runserver
uv run --env-file .env manage.py migrate
uv run --env-file .env manage.py seed_destinations   # create-only; --update refreshes seed records
uv run --env-file .env manage.py test                # all tests (offline, no API key needed)
uv run --env-file .env manage.py test trips          # one app
uv run --env-file .env python -m coverage run manage.py test && uv run python -m coverage report
uv run ruff check . && uv run ruff format .
uv run --env-file .env manage.py makemigrations --check --dry-run
```
Add dependencies only with `uv add` (or `uv add --dev`), and commit `uv.lock`. **Don't** add hosting packages (gunicorn, WhiteNoise,
PostgreSQL drivers) or new frameworks without asking (D15).

## Layout (D13)
`config/` settings and URLs · `accounts/` custom User, sign-up · `destinations/` Destination, SavedDestination, home, browse,
detail, save toggle, `seed_destinations` · `trips/` Itinerary, ItineraryItem, `services.py` (date changes), reorder ·
`importer/` `services/{opentripmap,mapping,importing}.py`, staff views (no models) · `templates/` (project-level,
`<app>/partials/` for HTMX) · `static/vendor/` (pinned Bootstrap and HTMX; never use a CDN) · `static/css/elsewhere.css` · `docs/`.

## Non-negotiable rules
- **Test first.** For every business rule, write a failing `TestCase` test, then the code. Use the Django test runner only
  (no pytest). Test data comes from helpers in `<app>/tests/factories.py`.
- **No network in tests.** OpenTripMap is mocked with `responses`; unregistered calls must fail. The only live test is
  skipped unless `OPENTRIPMAP_LIVE_TESTS=1`.
- **Only `importer/services/opentripmap.py` imports `requests`.** Views never call the API; browse, detail, save, and
  trip pages never touch the network.
- **Enforce rules in the DB and forms.** Use `UniqueConstraint`/`CheckConstraint`, and `full_clean()` in services.
  Use `transaction.atomic()` for reorder, date changes, and imports.
- **Ownership:** query user data through `request.user` (`get_object_or_404(Itinerary, pk=..., user=request.user)`).
  Another user's object → 404. Staff-only views: anonymous → login, non-staff → 403.
- **Public catalog:** non-staff only see `Destination.objects.published()`. Saving and adding stops use the published
  queryset. Removing and unsaving use the user's own rows (D11).
- **HTMX:** one view serves both: `request.htmx` → render the partial; otherwise the full page, which `{% include %}`s the
  same partial. POST actions without HTMX redirect. Use `hx-push-url` only for browse/search/filter/sort/pagination.
  CSRF comes via `hx-headers` on `<body>`.
- **Accessibility:** real `<button>`/`<a>`, labels, visible focus, `aria-pressed` on hearts, `aria-live` on swapped regions,
  `disabled` on boundary reorder buttons, alt text = destination name. Palette contrast is verified; **sage and sand are never
  used for text.**
- **Images:** always render through the shared image partial (placeholder when blank, `onerror` fallback). Show `image_credit` on
  the detail page.
- **Secrets:** never commit `.env`, keys, `db.sqlite3`, `__pycache__`, `.coverage`, or fixtures containing `apikey`. The repo is
  **public**. Check `git diff --staged` before every commit.

## Git and workflow (D16, D17)
- One branch per phase (`phase-N-<name>`), small imperative commits, a PR per phase with the D-numbers, test summary,
  browser results, and any cuts.
- Create commits, pushes, and PRs **only when the user asks**. **Never merge.** The user approves and merges every phase.
- Never rewrite history, force-push, or skip hooks.
- **Browser verification:** record results in `docs/browser-verification.md`. **Never mark a step Pass unless it was actually
  performed.** If no browser tools are available, give the user exact steps and record what they report.
- `PROMPTS.md`, if present, is append-only. Preserve it.
- Deadline 2026-12-10, 11:59 PM: respect the phase cut-off times in the plan. Drop **Cut** items before risking a **Must** item.

## Style
Ruff defaults (line length 100). Class-based views are fine where they're simpler (auth, CRUD); use function views for HTMX
actions. Keep services as plain functions. Comments explain *why*. Templates: Bootstrap classes plus `el-*` custom classes, and no inline styles.
