# Elsewhere

[![CI](https://github.com/Deanabujuma/Elsewhere/actions/workflows/ci.yml/badge.svg)](https://github.com/Deanabujuma/Elsewhere/actions/workflows/ci.yml)

Discover remarkable places, from national parks to hidden beaches, waterfalls, hot springs, and caves.
Save favorites and plan simple day-by-day trips. Staff can import new places from the
[OpenTripMap](https://dev.opentripmap.org) API. Built with Django 6.1, HTMX, and Bootstrap 5 for
CIDM 3312.

## Features

- **Design (Phase 6):** a Cinematic Dark look (midnight navy, slate, electric blue, glacier accents) with vendored
  Cormorant Garamond and Manrope fonts, rounded full-bleed photo cards, and a **quick view** pop-up on every card
  (keyboard accessible, Esc to close). The original design is kept as the git tag `v1-original-design`.
- **Home:** a cinematic hero with rotating, credited destination photos (pause/play, respects reduced motion) and five
  horizontal collections: Somewhere Warm, Somewhere Cold, By the Water, Views Worth the Trip, and Somewhere Extraordinary.
- **Explore:** search (name, region, country, description), a **climate** filter, category chips,
  sorting (newest, A–Z, Z–A), and HTMX **Load more**, with normal `?page=N` links when JavaScript is off.
- **Destination pages:** a large photo with its credit, description, location, and links. Logged-in users can **Save** a place
  (an HTMX toggle) and **Add to trip**.
- **Traveler Experiences (Phases 5–6):** every destination page shows its average star rating, the number of reviews, a
  five-star distribution, and each review (username, date, rating, text). Anyone can read reviews; logged-in travelers rate 1–5 stars and write one review per
  place, which they can edit or delete (HTMX, and works without JavaScript).
- **My Saved** and **My Trips:**
  - Trips have optional dates. Dated trips list **every day** (with its date), including empty days, up to 60 days; stops can
    also be Unscheduled. Undated trips use **+ Add day** / **Remove last day** (a day with stops can't be removed).
  - ↑/↓ reorders stops within a day (HTMX), and stops can change day or be removed.
  - Shortening a trip moves stops that no longer fit to Unscheduled and says which ones; nothing is deleted.
- **Staff import:** search OpenTripMap by location, category, and radius, then import places as **unpublished drafts** to review
  and publish in the Django admin. Duplicates are blocked, and API failures show friendly messages.
- **Rules enforced in the database and in forms:** a published place needs a description, a trip's end date can't be before its
  start, a place can be in a trip only once, and day numbers must fit the trip. Other users' trips return 404.

## Try it (demo walkthrough)

1. Log in as `demo` (or sign up), open **Explore**, and **Save** a few places; check **My Saved**.
2. Under **My Trips → New trip**, create "Iceland" for Jun 1–5. On a destination page, use **Add to trip** with a day.
3. On the trip page, use ↑/↓, change a stop's day, then edit the trip to fewer days and read the message.
4. On any destination page, scroll to **Traveler Reviews**, pick a star rating, write a tip, and post it; then edit or delete it.
5. As `demo-staff` (or the superuser), open **Import** (this needs `OPENTRIPMAP_API_KEY`), search "Reykjavik", and import a place. In
   `/admin/`, add a description, region, and verified image credit, then tick **Is published**.

## Setup (fresh clone)

Prerequisite: [uv](https://docs.astral.sh/uv/). uv installs Python 3.14 automatically from `.python-version`.

```bash
git clone https://github.com/Deanabujuma/Elsewhere.git
cd Elsewhere
uv sync
```

Create your local environment file (never commit it):

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```
```bash
# macOS / Linux
cp .env.example .env
```

Generate a secret key and paste it into `.env` as `DJANGO_SECRET_KEY`:

```bash
uv run python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Optionally add a free OpenTripMap key (`OPENTRIPMAP_API_KEY`). Only the staff import page needs it.

Then set up the database and run the server:

```bash
uv run --env-file .env manage.py migrate
uv run --env-file .env manage.py createsuperuser
uv run --env-file .env manage.py seed_destinations
uv run --env-file .env manage.py create_demo_accounts   # optional: local demo logins (below)
uv run --env-file .env manage.py runserver
```

### Demonstration accounts (local only)

`create_demo_accounts` creates two logins on **your local database**:

| Username | Password | Role | What it has |
|---|---|---|---|
| `demo` | `Explore-Demo-2026!` | Regular user | 5 saved destinations and a 3-day sample trip, "Iceland Ring Road (demo)" |
| `demo-staff` | `Import-Staff-2026!` | Staff (not superuser) | **Import** page access, and admin permission to review and publish destinations |

- **These are demo credentials for local evaluation only.** The command refuses to run unless `DJANGO_DEBUG=True`, so they
  can't be created on a production deployment.
- It never overwrites an existing account. If a username already exists it's left unchanged, so re-running is safe.
- Run `seed_destinations` first, because the sample trip uses seeded places.
- The importer also needs `OPENTRIPMAP_API_KEY` in `.env`.
- `createsuperuser` is still the way to get full admin access.

Open http://127.0.0.1:8000/.

## Tests and code quality

```bash
uv run --env-file .env manage.py test
uv run --env-file .env python -m coverage run manage.py test && uv run python -m coverage report
uv run ruff check . && uv run ruff format --check .
```

Tests run offline and need no API key.

## Where to find each deliverable

| Deliverable | Location |
|---|---|
| Application and tests | `accounts/`, `destinations/`, `trips/`, `importer/` (each with `tests/`), `config/`, `templates/`, `static/`; migrations in each app's `migrations/`; dependencies in `pyproject.toml` and `uv.lock` |
| Research findings | `docs/research/findings.md` (questions, findings, decisions), `docs/research/opentripmap.md` (API sources), `docs/research/seed-images.md` (image sources and licenses) |
| Prototype | `prototype/index.html` (open in a browser); the decisions it informed are in `docs/research/findings.md` |
| PRD (including scope changes) | `docs/PRD.md` (section 10: scope changes) |
| Phased plan | `docs/implementation-plan.md` |
| CLAUDE.md | `CLAUDE.md` |
| PROMPTS.md and Git history | `PROMPTS.md`; one branch and PR per phase (`phase-0-foundation` … `phase-4-submission`) |
| Verification and review notes | `docs/browser-verification.md` (browser checks), `docs/decisions.md` (D1–D19 plus implementation notes D-impl-1 to D-impl-5), `docs/submission-audit.md`, `docs/deployment.md` (known limitations) |
| README and sample data | this file; sample data in `destinations/seed/destinations.json` (load with `seed_destinations`) |
| REFLECTION.md | `REFLECTION.md` (written by the developer) |

## Project documents

- `docs/PRD.md`: product requirements
- `docs/decisions.md`: design decisions D1–D19, plus implementation notes and cuts
- `docs/implementation-plan.md`: phases
- `docs/browser-verification.md`: browser test log (only checks the developer performed are marked)
- `docs/deployment.md`: production settings and known limitations
- `docs/research/`: OpenTripMap research and seed image sources and licenses
- `PROMPTS.md`: AI-assisted development log

## Attribution

Place data © OpenStreetMap contributors (ODbL), via OpenTripMap. Seed destination photos come from Wikimedia
Commons under their individual licenses. Each photo is credited on its page, and sources are listed in
`docs/research/seed-images.md`. Vendored Bootstrap (MIT) and htmx (0BSD);
see `static/vendor/VERSIONS.md`.
