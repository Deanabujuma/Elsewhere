# Elsewhere

[![CI](https://github.com/Deanabujuma/Elsewhere/actions/workflows/ci.yml/badge.svg)](https://github.com/Deanabujuma/Elsewhere/actions/workflows/ci.yml)

Discover remarkable places, from national parks to hidden beaches, waterfalls, hot springs, and caves.
Save favorites and plan simple day-by-day trips. Staff can import new places from the
[OpenTripMap](https://dev.opentripmap.org) API. Built with Django 6.1, HTMX, and Bootstrap 5 for
CIDM 3312.

> Status: under active development. See `docs/implementation-plan.md`.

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
uv run --env-file .env manage.py runserver
```

Open http://127.0.0.1:8000/.

## Tests and code quality

```bash
uv run --env-file .env manage.py test
uv run --env-file .env python -m coverage run manage.py test && uv run python -m coverage report
uv run ruff check . && uv run ruff format --check .
```

Tests run offline and need no API key.

## Project documents

- `docs/PRD.md`: product requirements
- `docs/decisions.md`: design decisions D1–D17
- `docs/implementation-plan.md`: phases
- `docs/browser-verification.md`: browser test log
- `PROMPTS.md`: AI-assisted development log

## Attribution

Place data © OpenStreetMap contributors (ODbL), via OpenTripMap. Vendored Bootstrap (MIT) and htmx (0BSD);
see `static/vendor/VERSIONS.md`.
