# Elsewhere — Browser Verification Log

Rules (D17):
- **Never mark a step Pass unless someone actually performed it.** Unperformed steps stay `Not run`.
- "By" = who performed it (**User** or **Claude**). Claude has **no browser access** in the current session, so
  the user performs the steps and Claude records the reported results verbatim.
- Screenshots: `docs/screenshots/phase-N-<flow>.png`.
- Every phase includes: anonymous / regular / staff flows, permissions, HTMX (no full reload), keyboard-only,
  and a **375px** viewport (DevTools → Toggle device toolbar → Responsive → width 375).

**How to tell whether HTMX worked without a full page reload:** open DevTools → **Network** → filter **Fetch/XHR**.
An HTMX action shows a request with the request header `HX-Request: true`, and the page doesn't flash or scroll to the top.
A full reload shows a "document" request instead.

**Test accounts (created locally, never committed):**
- `staff_demo`, via `createsuperuser`
- `alice` and `bob`, regular users, via the Sign-up page

---

## Phase 0 — Foundation

Environment: Browser/version: ______ · Date: ______ · Server: `uv run --env-file .env manage.py runserver`

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 0.1 | Open http://127.0.0.1:8000/ | Elsewhere base page with themed navbar (forest), cream background, footer with attribution | Not run | | |
| 0.2 | Click **Sign up**, register `alice` / strong password | Redirected and logged in; navbar shows Log out, My Saved, My Trips; **no Import** link | Not run | | |
| 0.3 | Click **Log out** | Logged out; navbar shows Log in / Sign up | Not run | | |
| 0.4 | Log in with a wrong password | Error message; still logged out | Not run | | |
| 0.5 | Log in as `staff_demo` | Navbar shows **Import** | Not run | | |
| 0.6 | Keyboard: press Tab from the top of the page | First stop is "Skip to main content"; focus ring visible on every link and button | Not run | | |
| 0.7 | 375px viewport | Navbar collapses to a hamburger; menu opens with Enter/Space | Not run | | |
| 0.8 | DevTools → Network, reload | Bootstrap and HTMX load from `/static/vendor/`; **no CDN requests** | Not run | | |

## Phase 1 — Destinations

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 1.1 | Home page | Hero photo, prominent search field, featured destination cards, category chips | Not run | | |
| 1.2 | Type "falls" in the home search and submit | Browse page with `?q=falls` in the URL; matching results | Not run | | |
| 1.3 | On Browse, type in the search box slowly | Results update after typing pauses, with **no full reload** (Network: XHR with `HX-Request`); URL updates | Not run | | |
| 1.4 | Choose a category, then sort Z–A | Results filter and re-sort; URL includes `category` and `sort` | Not run | | |
| 1.5 | Go to page 2, then press **Back** twice, then **Forward** | Back restores page 1, then the previous filter state; Forward re-applies them | Not run | | |
| 1.6 | Copy the Browse URL with filters into a new tab | Same results as a full page | Not run | | |
| 1.7 | Search "zzzz" | Friendly empty-state message | Not run | | |
| 1.8 | Open a destination detail page | Large image, description, category, location, image credit caption, external link | Not run | | |
| 1.9 | **Image failure:** in admin, set one destination's image URL to `https://upload.wikimedia.org/does-not-exist.jpg`; view it on Browse and its detail page | **Placeholder image**; no broken-image icon | Not run | | |
| 1.10 | **Host blocked:** DevTools → Network request blocking → add `upload.wikimedia.org`, reload Home | Hero still shows (local); destination cards show placeholders | Not run | | |
| 1.11 | As a non-staff user, visit an unpublished destination URL | 404 page | Not run | | |
| 1.12 | Keyboard-only: search, choose a category, change sort, paginate | All usable with Tab/Enter/arrow keys; focus visible | Not run | | |
| 1.13 | 375px viewport on Home, Browse, and Detail | One column; readable text; no horizontal scroll | Not run | | |

## Phase 2 — Saved destinations and trips

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 2.1 | Logged out, click a heart | Redirected to log in | Not run | | |
| 2.2 | As `alice`, click a heart on Browse | Heart fills **without a reload**; URL unchanged | Not run | | |
| 2.3 | Open **My Saved** | The saved destination appears; click the heart again → removed | Not run | | |
| 2.4 | Create a trip "Iceland" Jun 1–5 | Trip page with no stops | Not run | | |
| 2.5 | Try end date before start date | Form error; nothing saved | Not run | | |
| 2.6 | Add 3 destinations to Day 1 and 1 with no day | "Day 1" group with 3 stops; "Unscheduled" group last | Not run | | |
| 2.7 | Add the same destination again | Error: already in this trip | Not run | | |
| 2.8 | Day 6 on a 5-day trip | Error: outside trip dates | Not run | | |
| 2.9 | Click ↓ on the first Day 1 stop | Swaps with the second **without a reload**; the status message announces the move | Not run | | |
| 2.10 | Check button states | First stop ↑ disabled; last ↓ disabled; single-stop group both disabled | Not run | | |
| 2.11 | Change a stop to Day 2 | It moves to the end of Day 2 | Not run | | |
| 2.12 | Edit the trip to Jun 1–1 (1 day) with a stop on Day 2 | Saved; message names the stop moved to Unscheduled | Not run | | |
| 2.13 | Remove the dates | Day numbers unchanged | Not run | | |
| 2.14 | As `bob`, open `alice`'s trip URL | 404 | Not run | | |
| 2.15 | As staff in admin, unpublish a destination `alice` saved; view as `alice` | Muted card, "No longer available," no link, Remove works | Not run | | |
| 2.16 | Keyboard-only: heart toggle and ↑/↓ | Operable; focus stays near the moved stop | Not run | | |
| 2.17 | 375px viewport on My Saved and the trip page | Readable; buttons large enough to tap | Not run | | |

## Phase 3 — OpenTripMap import

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 3.1 | As `alice`, visit `/import/` | 403 page | Not run | | |
| 3.2 | Logged out, visit `/import/` | Redirected to log in | Not run | | |
| 3.3 | As staff: location "Reykjavik", category Waterfall, radius 50 km, Search | Results appear **without a reload** (one XHR); names, categories, distances | Not run | | |
| 3.4 | Click **Import** on one result | The row changes to "Imported – review in admin" **without a reload** | Not run | | |
| 3.5 | Search again | The same place shows **"Already Imported"**, with no button | Not run | | |
| 3.6 | Public Browse | The imported draft is **not** visible | Not run | | |
| 3.7 | In admin, add a description and credit, then publish | Visible on Browse; detail shows OpenStreetMap/OpenTripMap attribution | Not run | | |
| 3.8 | In admin, clear the description of a published place and save | Validation error; not saved | Not run | | |
| 3.9 | **API error:** set `OPENTRIPMAP_API_KEY=invalid` in `.env`, restart, search | Friendly "key missing or invalid" message; no crash | Not run | | |
| 3.10 | **Offline:** DevTools can't block server-side calls, so disconnect Wi-Fi (or unset the key), then search | Friendly "unavailable" / "not configured" message; Browse still works | Not run | | |
| 3.11 | Search for "qwxzzy" | "Location not found" message | Not run | | |
| 3.12 | Keyboard-only and 375px on the import page | Operable; results readable | Not run | | |

## Phase 4 — Final regression (fresh clone)

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 4.1 | Fresh clone → follow the README exactly | App runs; seed loads 20–30 destinations | Not run | | |
| 4.2 | Repeat the key flows: 1.3, 1.9, 2.2, 2.9, 2.12, 3.4, 3.5, 3.9 | As above | Not run | | |
