# Elsewhere — Phased Implementation Plan

**Deadline:** Thursday 2026-12-10, **11:59 PM**. Planning finished ~10:15 AM.
**Workflow (D16):** one branch and PR per phase → local tests and ruff → CI green → user's browser verification (D17) →
**user approves and merges**. Claude never merges.

**Priorities:** **Must** = a course requirement or a core flow. **Cut** = cut-if-late: drop it if the phase passes its
merge-by time, and record the cut in the PR and `decisions.md`.

**Test rule:** write the business-rule tests first (red), then the code (green). Must tests are the rules named in the
decisions. Cut tests are secondary edge cases.

| Phase | Branch | Target merge-by | Hard cut-off |
|---|---|---|---|
| 0 Foundation | `phase-0-foundation` | 11:30 AM | 12:00 PM |
| 1 Destinations + Explore + Save | `phase-1-explore` | 3:00 PM | 3:45 PM |
| 2 Trips | `phase-2-trips` | 6:00 PM | 6:45 PM |
| 3 OpenTripMap import | `phase-3-importer` | 9:00 PM | 9:45 PM |
| 4 Polish + submission | `phase-4-submission` | 11:00 PM | 11:30 PM |
| Buffer | | 11:30–11:59 PM | **Submit by 11:45 PM** |

At each hard cut-off: stop, cut the remaining Cut items, make sure Must items pass, and merge.

---

## Before Phase 0 (user actions, about 10 minutes)
- [ ] **B2:** register an OpenTripMap key at https://dev.opentripmap.org (needed by Phase 3; do it now in case activation is slow).
- [ ] **B3:** approve the edit to `C:\Users\deana\pyproject.toml` (remove `cidm3312/Elsewhere` from the workspace members).
- [ ] **B4:** answer whether `PROMPTS.md` must be created, and where any existing one is.
- [ ] **B7:** approve committing the planning docs (`docs/`, `CLAUDE.md`, `prototype/`, `.claude/skills/`).
- [ ] Approve starting Phase 0.

## Phase 0 — Foundation (D3, D6, D8, D13, D15)
**Must**
1. uv: detach from the home workspace (approved edit); `pyproject.toml` → remove `[build-system]` and `[project.scripts]`,
   add `[tool.uv] package = false`, real description; delete `src/`; `uv add django-htmx requests`;
   `uv add --dev responses coverage ruff`; `uv lock`; verify that `sys.prefix` is `Elsewhere\.venv` with no warning.
2. `.gitignore`; `git rm --cached` the `.pyc` files and `db.sqlite3`; delete the old DB.
3. `settings.py`: env-driven `SECRET_KEY` (required), `DEBUG` (default False), `ALLOWED_HOSTS`, `OPENTRIPMAP_API_KEY`;
   `django_htmx` middleware; `TEMPLATES DIRS`, `STATICFILES_DIRS`, `STATIC_ROOT`; `LocMemCache`; `LOGIN_URL`/redirects;
   production security settings conditional on `not DEBUG`. Add `.env.example`.
4. Create apps `accounts`, `destinations`, `trips`, `importer`. Add `accounts.User(AbstractUser)` with
   `AUTH_USER_MODEL`, **then** the first `migrate`. Register the User in admin.
5. Sign-up view + form; login/logout templates; URLs.
6. Vendor pinned Bootstrap 5 (CSS + bundle JS) and HTMX into `static/vendor/`, and record the versions.
   `static/css/elsewhere.css` theme from the prototype; `placeholder.svg`; `base.html` (skip link, navbar with role-based
   links, messages, footer attribution, `hx-headers` CSRF).
7. `.github/workflows/ci.yml` (D8). `[tool.ruff]` and `[tool.coverage]` config.
8. `PROMPTS.md` (if B4 says so); a README skeleton with setup steps.

**Must tests:** D3 #1–7 (custom user, sign-up valid and invalid, login, POST logout, new users not staff, login-required pages
once they exist); D6 #4 (nav links by role) and #6 (vendored assets, no CDN); D15 #2–4 (settings parsing, `.env.example`).
**Cut:** D15 #1 (missing-secret subprocess test).
**Browser:** checklist Phase 0 (0.1–0.8).

## Phase 1 — Destinations, Explore feed, and saving (D5, D6, D11, D12, D14, **D18**)
**Must**
1. `Destination` model: fields, choices, `published()` manager, `clean()`, constraints (publish requires a description,
   lat/lon ranges, unique `otm_xid` nullable), slug generation, http(s) URL validation. *(D19: `aspect_class` removed; optional `climate` field added.)*
   Admin with list filters and "publish" review help text.
2. `seed_destinations` command (validate everything first, create-only, `--update` seed-only, `--file`, report).
3. `destinations/seed/destinations.json`: **20** records minimum, with licensed images and credits
   (`docs/research/seed-images.md` source log), in a curated category-mixed order. **Cut:** records 21–30.
4. **Explore (D18, layout per D19):** landscape card grid (D18's masonry was replaced by D19), category chips, collapsible Search & sort, newest-first default,
   **HTMX Load more** (appends a block; no URL change) + non-JS `?page=N` Previous/Next links; chips/search/sort push the URL;
   `Vary: HX-Request`; empty state. Nav label "Browse" → "Explore".
5. Shared **card partial** (photo, name, country, Save; `stretched-link`) and **image partial** (`onerror` placeholder).
6. **Save (moved from Phase 2):** `SavedDestination` (unique, PROTECT); toggle view (published-only for saving, unsave always
   allowed); HTMX heart partial with `aria-pressed`; anonymous → login link with `next`; **My Saved** page (card grid, with the
   "No longer available" state from D11).
7. Home (**D19 redirection**): rotating photo hero (5 s crossfade, Ken Burns, pause/play, reduced motion, credit caption,
   green navbar unchanged), search (→ `/explore/?q=`), chips, **five horizontal collections** with independent arrows,
   "Explore all." Done before Phase 2 starts; the developer reviews the design first.
8. Detail page (staff preview of unpublished); credit caption; OpenStreetMap/OpenTripMap attribution for imported places.

**Must tests:** D18 #1–14; D5 #1–6, #9–12, #14–15 (as revised by D18); D12 #1–6, #8–9; D14 #1–10; D4 #1–5;
D11 #1, #3, #4, #7, #9; D6 #3 (heart partial).
**Cut:** "More like this" on the detail page; D14 #11–12; 30-record seed; responsive image `srcset`.
**Browser:** checklist Phase 1 (1.1–1.17).

## Phase 2 — Trips (D4, D9, D10, D11)
**Must**
1. (Saving moved to Phase 1 by D18.)
2. `Itinerary` (check constraint), `ItineraryItem` (unique, PROTECT); trip CRUD scoped to the owner.
3. Add stop (from detail page: choose a trip; published only; duplicate and day validation); remove stop; edit a stop's day
   (→ end of the new group).
4. Trip detail grouped by day + Unscheduled; ↑/↓ HTMX move within a group (atomic swap; boundary no-op).
5. `update_itinerary_dates` service (atomic; unscheduling; message).

**Must tests:** D4 #6–14, #17–18; D9 #1–12; D10 #1–9, #11–13; D11 #2, #5, #6, #8, #10.
**Cut:** "add from saved" shortcut on the trip page; date shown on day headings; focus restore after reorder (keep the
`aria-live` message); D10 #10 (forced-failure atomicity test); D11 #11; D9 #13 detail checks.
**Browser:** checklist Phase 2 (2.1–2.17).

## Phase 3 — OpenTripMap import (D2, D7)
**Must**
1. Live research (if the key is ready): run the `opentripmap.md` checklist and record **scrubbed** fixtures. Otherwise use
   spec-derived fixtures labeled `# synthesized from openapi.en.json`.
2. `importer/services/opentripmap.py`: client, exceptions, `timeout=5`, status → exception mapping.
3. `importer/services/mapping.py`: category ↔ kinds tables, precedence, field mapping (D12 credit pre-fill).
4. `importer/services/importing.py`: `import_place` (duplicate check before the API call, validation, IntegrityError guard).
5. Cached search (600s, errors not cached).
6. Staff views: search page, HTMX results, POST import (row swap), error partial. Nav link for staff.

**Must tests:** D7 #1–25; D2 #1–5; D7 #26–27 (isolation); D12 #7.
**Cut:** D7 #28 live smoke test; radius choice limited to 50 km if pressed for time (keep the field).
**Browser:** checklist Phase 3 (3.1–3.12).

## Phase 4 — Polish and submission (D8, D15, D16, D17)
**Must**
1. README complete (setup for Windows and macOS/Linux, env, migrate, superuser, seed, run, test, coverage, ruff, features,
   decisions link, CI badge, attribution).
2. Coverage run: fill gaps in **meaningful** rule tests only.
3. `docs/deployment.md` (production settings + limitations).
4. Fresh-clone run-through (checklist 4.1–4.2) **by the user**.
5. Update `decisions.md` with any D-impl notes; final PR; **user merges**; submit.

**Cut:** `check --deploy` write-up details; screenshot polish; extra README screenshots.

---

## Phase 5 — Enhancements: flexible itineraries and Traveler Reviews (D21, D22)
Added after PR #5 at the developer's request (approved 2026-12-10, about 90 minutes). Branch `phase-5-enhancements`, PR #6.

**Must**
1. Flexible itineraries (D21): every day of a dated trip shown with its date, including empty days; `planned_days` with
   **Add day / Remove last day** for undated trips (a day with stops can't be removed); 60-day limit in the model and form;
   removing dates keeps the day count; existing date-change and Unscheduled rules unchanged.
2. Traveler Reviews (D22): `Review` (rating 1–5 `CheckConstraint`, one per user per destination `UniqueConstraint`, text ≤
   2000); public reading with average and count; create/edit/delete own via HTMX with no-JS fallback; published destinations
   only; empty state; admin moderation.
3. Tests first for validation, ownership (404), permissions (login, 405), and the rules above; full checks; docs; PR.

**Cut (not built):** photo uploads, likes, comments/replies, review sorting and pagination, dates on undated days.

## Phase 6 — Cinematic Dark redesign (D23)
Added after PR #6 at the developer's request (approved 2026-12-10). Branch `phase-6-design`, PR #7. Worktree on port 8002;
the original design is kept as tag `v1-original-design` (port 8001).

**Must**
1. Vendored fonts with licenses; dark palette with measured contrast; glass navigation; footer.
2. Home: cinematic rotating hero with a working Destination, Experience, and Climate search (adds a tested Explore climate
   filter); horizontal collections.
3. Rounded full-bleed cards with hover motion; a quick-view modal (keyboard, focus trap, Esc, focus return) with Explore
   destination; Save synced across repeated cards.
4. Detail page: cinematic hero, two columns, and a **Plan your visit** panel (existing trip, optional day, Add to trip,
   Create a new trip). No booking.
5. Traveler Experiences as prototyped, using real data: independently rounded distribution, review modal, character
   counter, empty and logged-out states.
6. Restyle Saved, Trips, itinerary, trip forms, auth, importer, and error pages. Reduced motion respected.
7. Tests first; full checks; docs (PRD, D23, plan, PROMPTS, browser log); PR #7, not merged.

**Cut (not built):** booking or payments of any kind, review photos, likes, replies, sorting, and pagination (still
future work, D22).

## Definition of done (per phase)
- [ ] Must items implemented; any Cut items dropped are recorded
- [ ] `uv run ruff check .` and `uv run ruff format --check .` are clean
- [ ] `uv run --env-file .env manage.py test` passes; `makemigrations --check` is clean
- [ ] CI green on the PR
- [ ] Browser checklist results recorded **from actual runs** (D17)
- [ ] `git status` and the staged diff checked for secrets
- [ ] PR description: what was built, D-numbers, test summary, browser results, cuts
- [ ] **User approval and merge**
