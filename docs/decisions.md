# Elsewhere — Design Decisions Log

Decisions made during the question-driven planning interview. Each entry records
the question, the options considered, the decision, and the rationale.

Fixed constraints (from the submitted proposal):
- Stack: Django 6.1, Python 3.14, uv
- Additional feature 1: **OpenTripMap** external API integration
- Additional feature 2: **HTMX**
- Core purpose: discover destinations, save places, build simple travel itineraries

---

## D1 — Source of destination data

**Question:** Where does destination data come from?

**Options considered:**
- A. Curated seed data only
- B. Live external API only
- C. Hybrid: seed data plus an API integration

**Decision:** **C, hybrid.** The OpenTripMap integration is a **required** feature, not a stretch goal.

- **Seed data:** about 20–30 hand-curated destinations, both US and international.
  The mix includes popular places and unusual ones: national parks, hidden beaches,
  waterfalls, hot springs, mountains, and unique landmarks.
- **Storage:** every destination, seeded or imported, lives in the Django database.
  Browsing and searching use only the local DB, so the site works when the API is down.
- **OpenTripMap:** the app retrieves additional places from the API, and **selected results are
  imported** into the DB. No live API call happens on ordinary browse or search requests.
- **Requirements carried forward:**
  - Research and test the API (with a real key) before building on it.
  - Handle failed requests (timeouts, HTTP errors, bad or empty responses, missing key).
  - Prevent duplicate imports.
  - Document the API decisions.

**Rationale:** Reliability on demo day and for graders, plus a real external-API feature from the proposal,
without making every page depend on a third-party service.

### Preliminary API research (2026-12-09)

> Superseded by `docs/research/opentripmap.md`, which was verified against the official OpenAPI spec and catalog. Kept for history.

| Item | Finding | Status |
|---|---|---|
| Availability | dev.opentripmap.org pages respond; no deprecation notice found | Verify with a live call |
| Base URL | `https://api.opentripmap.com/0.1/en/places/` | Verify |
| Auth | `apikey` query parameter; free key via registration at dev.opentripmap.org | Verify |
| Free tier | 5,000 requests/day, 10 requests/sec, **non-commercial use** (OK for coursework) | Sourced |
| Endpoints | `geoname` (name → lat/lon), `radius` (places near a point; `kinds`, `rate`, `limit`, `format`), `xid/<xid>` (details: name, kinds, point, preview image, wikipedia_extracts, address, url) | Partly verified; docs render client-side |
| Kinds | Likely `national_parks`, `beaches`, `waterfalls`, `natural_springs`, `mountain_peaks`, … | **Unverified**; check catalog or live responses |
| License | ODbL; caching and storing are permitted; attribution to OpenTripMap/OpenStreetMap contributors expected | Confirm attribution wording in ToS |
| Unique ID | `xid`, a stable place identifier, is the natural key for duplicate prevention | Proposed |

Open research tasks (see D2 for the import feature):
- [ ] Register an API key and make test calls to `geoname`, `radius`, and `xid`
- [ ] Save sample JSON responses as test fixtures
- [ ] Confirm the `kinds` values for our categories
- [ ] Confirm the attribution text required by the ToS
- [ ] Observe error behavior (bad key, unknown xid, empty results)

---

## D2 — Who can import from OpenTripMap, and how

**Question:** Who can import destinations from OpenTripMap, and through what interface?

**Options considered:**
- A. Staff-only web import page (HTMX), optionally mirrored by a management command
- B. Any logged-in user can search and import
- C. Management command only (no web UI)

**Decision:** **A, a staff-only import page.**

- **Roles:**
  - Regular users discover destinations, save them, and build itineraries.
  - Only staff/admin users can search OpenTripMap and import.
- **Search:** the admin searches by place name or location. Results load into the page with
  **HTMX** (a partial swap, no full page reload).
- **Per-result action:** each result has an **Import** button. On success the button is replaced in place
  (HTMX) with an "Imported" state.
- **Duplicates:** if a result's OpenTripMap `xid` already exists in the DB, the result shows
  **"Already Imported"** with no Import button. The server also rejects duplicate imports even if someone
  bypasses the UI (DB uniqueness constraint plus a view check).
- **Resilience:** browsing, searching, saving, and itineraries never call the API, so they keep working
  when OpenTripMap is down. API failures are shown only on the import page, as a friendly message.
- **Management-command mirror:** optional. Decide during phased planning whether it's worth the time.

**Business rules to enforce and test:**
1. Anonymous users and non-staff users can't access the import page or the import endpoint
   (anonymous → redirect to login; logged-in non-staff → 403).
2. Importing a place whose `xid` already exists creates no new record.
3. API failures (timeout, connection error, non-200, malformed JSON, missing API key) produce a
   user-facing error message, not a 500, and create no records.
4. Non-import pages make no network calls.
5. HTMX requests (`HX-Request` header) get partial templates; normal requests get full pages.

**Rationale:** Keeps the catalog clean, protects the free-tier quota, avoids moderation issues, and
gives a clear demo flow (the admin imports a place, then a regular user saves it to an itinerary).

---

## D3 — User accounts and authentication

**Question:** How do user accounts work?

**Options considered:**
- A. Django built-in auth plus a simple sign-up page
- B. django-allauth (email verification, social login)
- C. No sign-up; admin creates all accounts

**Decision:** **A, with a custom User model.**

- **Model:** `User(AbstractUser)` with no extra fields, in a project app (e.g. `accounts`), and
  `AUTH_USER_MODEL = "accounts.User"` set **before** the first project migration.
- **Sign-up:** username and password, using a `UserCreationForm` subclass bound to the custom model.
  The user is logged in automatically after sign-up.
- **Log in / log out:** Django's built-in `LoginView` / `LogoutView` with project templates. Logout is a POST,
  as Django 5+ requires.
- **Staff:** granted only through Django admin or `createsuperuser`. There is no in-app way to become staff.
- **Out of scope for v1:** social/Google login, email verification, password reset by email.

**Pre-change check (2026-12-09):** `db.sqlite3` contains only Django built-in tables. It has 0 users,
0 sessions, and 0 admin log entries, and the only applied migrations are admin(3), auth(12),
contenttypes(2), and sessions(1). There are no project apps or migrations. **Conclusion:** the data is
disposable, so in Phase 0 we delete `db.sqlite3`, remove it from git, add it to `.gitignore`, then
create the custom User model and run fresh migrations.

**Business rules to test:**
1. `get_user_model()` is the custom `accounts.User`.
2. A visitor can sign up with a valid username and password, and ends up logged in.
3. Sign-up rejects a duplicate username and mismatched or invalid passwords, re-rendering the form with errors.
4. Log in with valid credentials succeeds; invalid credentials show an error.
5. Log out requires POST and ends the session.
6. New sign-ups are **not** staff or superusers.
7. Pages for saved destinations and itineraries require login (anonymous → redirect to login).
8. Users can only see and modify **their own** saved destinations and itineraries. Another user's
   objects return 404, which avoids leaking that they exist.
9. Logged-out visitors can still browse and search destinations.

**Rationale:** Uses only built-in Django, covers everything the app needs, and avoids extra dependencies
and email setup. A custom User model costs nothing now but is painful to add after the first migration.

---

## D4 — Saved destinations and itineraries

**Question:** How do saving places and itineraries relate?

**Options considered:**
- A. Two separate features: a wishlist plus itineraries; any destination can go into an itinerary
- B. Itineraries only (saving = adding to a trip)
- C. Places must be saved before they can go into an itinerary

**Decision:** **A, with all five recommended defaults accepted.** Also confirmed from D3: visitors can browse
and search without an account, but saving destinations and creating trips require login.

### Data model and relationships

```
User 1───* SavedDestination *───1 Destination
User 1───* Itinerary 1───* ItineraryItem *───1 Destination
```

| Model | Fields | Constraints / on_delete |
|---|---|---|
| `SavedDestination` | `user` FK, `destination` FK, `created_at` | `UniqueConstraint(user, destination)`; `user` → CASCADE; `destination` → **PROTECT** |
| `Itinerary` | `user` FK, `title`, `start_date` (null), `end_date` (null), `notes` (blank), `created_at`, `updated_at` | `CheckConstraint`: end ≥ start when both set; `user` → CASCADE |
| `ItineraryItem` | `itinerary` FK, `destination` FK, `day_number` (positive, null), `position` (positive int), `notes` (blank) | `UniqueConstraint(itinerary, destination)`; `itinerary` → CASCADE; `destination` → **PROTECT**; ordering `(day_number, position)` |

Note: deleting a *user* cascades to their saved destinations and itineraries. PROTECT applies only to deleting a
**Destination** that is still referenced.

### Behavior

- **Heart toggle:** the Save button POSTs to a toggle endpoint. An HTMX request gets back only the button
  partial, in its new state. A non-HTMX request redirects back to the page, so it still works without JS.
- **Itinerary CRUD:** create, view, edit, and delete the user's own trips.
- **Add a stop:** from a destination page ("Add to trip…" → pick one of your itineraries) or from the
  itinerary page, which offers a shortcut to add from your saved list. The new stop goes after existing stops.
- **Reorder:** ↑/↓ buttons swap `position` with the neighboring item. HTMX re-renders the item list.
  ↑ on the first item and ↓ on the last do nothing.
- **Day validation:** if the trip has both dates, `1 ≤ day_number ≤ (end − start).days + 1`. Without dates,
  `day_number` is any positive integer or empty.

### Business rules to test

1. **Save:** saving twice doesn't create a second row. Toggling on a saved destination unsaves it.
2. **Save:** the DB rejects a duplicate `(user, destination)` (IntegrityError), independent of the view.
3. **Save:** an HTMX toggle returns only the button partial; a non-HTMX toggle redirects.
4. **Save:** anonymous users trying to save are redirected to login, and nothing is created.
5. **Save:** a user's saved list shows only their own saves.
6. **Itinerary:** a valid itinerary is created and belongs to the logged-in user.
7. **Itinerary:** `end_date < start_date` is rejected by the form (with an error message) and by the DB constraint.
8. **Itinerary:** dates are optional; only one date, or neither, is valid.
9. **Itinerary:** another user's itinerary returns 404 for view, edit, delete, add-stop, and reorder.
10. **Itinerary:** deleting an itinerary deletes its items.
11. **Items:** any destination can be added, whether saved or not.
12. **Items:** adding the same destination twice to one itinerary is rejected (form error plus DB constraint);
    adding it to a *different* itinerary works.
13. **Items:** day number outside the trip's length is rejected when dates are set (including 0 and > duration);
    the boundary values 1 and the last day are accepted.
14. **Items:** with no dates, any positive day number or none is accepted.
15. **Items:** a new stop gets the next position.
16. **Reorder:** ↑/↓ swaps positions correctly; ↑ on the first and ↓ on the last are no-ops; HTMX returns the list partial.
17. **Protect:** deleting a Destination referenced by a SavedDestination or ItineraryItem raises `ProtectedError`,
    and admin shows a protected-objects message instead of deleting it.
18. **Protect:** an unreferenced Destination can be deleted.

**Rationale:** Matches the proposal's separate "save places" and "plan trips" features. Database constraints
back up form validation. Up/down buttons give HTMX interactions that are easy to test, without JS drag-and-drop.

---

## D5 — Destination model and discovery

**Question:** What does a Destination look like, and how do users find destinations?

**Options considered (categories):**
- A. Fixed `TextChoices` on the model
- B. Admin-editable `Category` model (M2M)
- C. Free-form tags

**Decision:** **A, fixed choices**, with an expanded list, a publish/review step, and sorting added.

### Categories

`national_park` National Park · `beach` Beach · `waterfall` Waterfall · `hot_spring` Hot Spring ·
`mountain` Mountain · `lake` Lake · `cave` Cave · `landmark` Landmark · `other` Other

Imported places are mapped from OpenTripMap `kinds` to one category, falling back to `other`. The mapping
table is a pure function, tested separately. The exact `kinds` values will be confirmed during API research.

### Destination fields

| Field | Type | Notes |
|---|---|---|
| `name` | Char | required |
| `slug` | Slug, unique | generated from the name; de-duplicated (`-2`, `-3`, …) on collision |
| `category` | Char (choices) | required, default `other` |
| `country` | Char | required |
| `region` | Char | optional (state or province) |
| `description` | Text | **required to publish**; may be blank on an unpublished import |
| `latitude` / `longitude` | Decimal(9,6) | required; validated −90..90 / −180..180 |
| `image_url` | URL | optional; a placeholder image is shown when blank |
| `external_url` | URL | optional (Wikipedia, official site, or OpenTripMap page) |
| `source` | Char (choices) | `seed` or `opentripmap` |
| `otm_xid` | Char, unique, null | set only for imports; NULL for seed (multiple NULLs allowed) |
| `is_published` | Bool | seed = True; import = **False** until an admin reviews it |
| `created_at` / `updated_at` | DateTime | auto |

**Publish/review workflow (interpretation of "published destinations must have a description"):**
imported records are saved as **unpublished drafts**. The admin adds or edits the description in Django
admin and marks the destination published. A destination can't be published with a blank description,
which is enforced in `Model.clean()` (admin and forms) and by a DB `CheckConstraint`. Unpublished
destinations don't appear in public browse or search, and their detail page returns 404 for non-staff users.

### Discovery

- **Search** `q`: case-insensitive match on name, region, country, or description (`icontains`, OR'd together).
- **Filter** `category`: one category, or all.
- **Sort** `sort`: `name` (A–Z, default), `-name` (Z–A), `newest` (`-created_at`). An unknown value falls back to the default.
- **Pagination:** 12 per page via `Paginator.get_page` (an out-of-range or non-numeric page is handled gracefully).
  Pagination links keep `q`, `category`, and `sort`.
- **HTMX:** the search input (`keyup changed delay:300ms`), the category select, and the sort select all target the
  results container, and the URL updates via `hx-push-url`. The same GET form works without JS.
- **Detail page:** `/destinations/<slug>/` shows the image or placeholder, the description, location, category, and the
  external link, plus Save and "Add to trip" actions (login required). Imported places show OpenTripMap/OSM attribution.
- **Out of scope for v1:** maps, "near me," and distance-based search or sorting.

### Business rules to test

1. Public browse and search show **only published** destinations; drafts are excluded.
2. An unpublished detail page → 404 for anonymous and regular users; staff can preview it.
3. Publishing with a blank (or whitespace-only) description fails validation, and the DB constraint rejects it.
4. Search matches name, region, country, and description, case-insensitively; no match → an empty-state message.
5. The category filter returns only that category; an invalid category is ignored (shows all) without crashing.
6. Search and filter combine (AND).
7. Sorting: A–Z, Z–A, and newest each order correctly; an invalid sort falls back to A–Z.
8. Pagination: 12 per page; page 2 shows the rest; an invalid page number doesn't 500; links keep the filters.
9. An HTMX request to browse returns the results partial; a normal request returns the full page.
10. Slug generation is unique even when names collide.
11. Latitude and longitude outside valid ranges are rejected.
12. `otm_xid` is unique, while multiple seed rows with a NULL `otm_xid` are allowed.
13. Mapping OpenTripMap kinds to a category: each known kind maps correctly, and unknown or empty kinds → `other`.
14. A blank `image_url` renders the placeholder image.
15. Browse, search, and detail pages make no outbound HTTP calls.

**Rationale:** Fixed choices keep filtering simple and testable. The publish step meets the
"published destinations have descriptions" requirement without forcing the admin to write a description
before importing. Sorting meets the professor's explicit requirement.

---

## D6 — Front end, visual design, and templates

**Question:** How should the front end look, and how are CSS and HTMX delivered?

**Decision:** Bootstrap 5 for structure and components, plus a small custom stylesheet for the Elsewhere
brand. Bootstrap and HTMX are **vendored and pinned** in `static/vendor/`, and **`django-htmx`** middleware
is used. Templates are reusable, with **shared HTMX partials**.

### Visual direction

A polished, calm, modern travel-discovery site, not a stock Bootstrap look.

| Token | Role | Proposed value (finalize in prototype) |
|---|---|---|
| `--el-forest` | primary: navbar, buttons, headings, links | `#2F4A3A` |
| `--el-forest-dark` | hover/active states | `#223829` |
| `--el-cream` | page background | `#FAF6EE` |
| `--el-sage` | soft surfaces, badges, section backgrounds | `#C9D5C3` |
| `--el-sand` | subtle accents, dividers, highlights | `#E3D3B5` |
| `--el-ink` | body text | `#2B2B2B` |

- Bootstrap's CSS variables (`--bs-primary`, `--bs-body-bg`, `--bs-border-radius`, …) are overridden in
  `static/css/elsewhere.css`, so components pick up the theme without forking Bootstrap.
- **Typography:** clean sans-serif body text plus an elegant serif for headings. Start with system font
  stacks (no extra assets). An OFL-licensed self-hosted font can be considered during the prototype.
- **Look:** large photographs, spacious cards, generous whitespace, rounded corners (about 1rem),
  soft shadows, and subtle hover lift on cards.
- **Homepage:**
  - A full-width hero with a large travel photo (a locally stored, properly licensed image, with credit in the footer)
    and a dark overlay for contrast.
  - The tagline and a **prominent search field**. Submitting goes to Browse with `q` filled in.
  - A "Featured destinations" grid of published places (for example, 6 cards).
  - Category quick links (chips).
- **Responsive:** one column on phones, two on tablets, three on desktop (`row-cols-1 row-cols-md-2
  row-cols-lg-3`). The navbar collapses to a hamburger on small screens.
- **Navigation:** Browse · My Saved · My Trips · Import (staff only) · Log in / Log out. Sign up appears
  next to Log in for anonymous users. Logout is a small POST form styled as a link.

### Accessibility requirements

- Text contrast is at least **4.5:1** (WCAG AA). Forest on cream and ink on cream meet this. Sage and sand
  are used **only for backgrounds and accents**, never for body text. Check with a contrast checker during the prototype.
- Semantic landmarks (`<header>`, `<nav>`, `<main>`, `<footer>`), one `<h1>` per page, and logical heading order.
- A "Skip to main content" link.
- Every image has meaningful `alt` text (the destination name); decorative images use `alt=""`.
- All controls are real `<button>` or `<a>` elements, so they work with the keyboard. Focus outlines are visible
  (not removed) and styled in the brand colors.
- Form fields have `<label>`s, and errors are linked to their fields and announced.
- **The heart button:** `aria-pressed="true|false"` and an accessible label ("Save Yosemite" / "Remove Yosemite
  from saved"), so it doesn't depend on the icon.
- **HTMX result regions:** `aria-live="polite"` on the results container and a visible loading indicator
  (`hx-indicator`). Swapping content must not lose keyboard focus.
- Reduced motion: card hover animations are disabled under `prefers-reduced-motion`.

### Template structure

```
templates/
  base.html                 # <head>, navbar, messages, footer (attribution), vendored assets
  home.html
  registration/             # login.html, signup.html
  destinations/
    list.html  detail.html
    partials/ destination_card.html  results.html  save_button.html  pagination.html
  trips/
    list.html  detail.html  form.html  confirm_delete.html
    partials/ item_list.html  add_to_trip.html
  importer/
    search.html
    partials/ results.html  result_row.html  error.html
static/
  vendor/ bootstrap.min.css  bootstrap.bundle.min.js  htmx.min.js  (pinned; versions in README)
  css/elsewhere.css
  img/ hero.jpg  placeholder.svg
```

- A full page `{% include %}`s the same partial that the HTMX view returns, so one template is the
  single source of truth.
- `<body hx-headers='{"X-CSRFToken": "{{ csrf_token }}"}'>`, so HTMX POSTs pass CSRF.

### Tests (HTMX and templates)

1. Each HTMX endpoint (browse results, save toggle, reorder, importer search, importer import) returns
   **only the partial** when `HX-Request: true` is sent: the response uses the partial template and has no
   `<html>` or navbar markup.
2. The same URL without the header returns the full page (or a redirect for POST actions).
3. The heart button partial renders `aria-pressed` and the correct label for both the saved and unsaved states.
4. The Import link appears in the nav **only for staff**; Log in / Sign up only for anonymous users; Log out only for
   authenticated users.
5. A destination with a blank `image_url` renders the placeholder; card images have the destination name as alt text.
6. The base template includes the vendored asset paths (no CDN URLs) and the attribution footer.
7. Manual checklist (documented, not automated): keyboard-only walkthrough, a 375px mobile viewport,
   and a contrast check.

---

## D7 — OpenTripMap integration design

**Question:** How does the OpenTripMap integration work internally?

**Decision:** Accept all recommendations: `requests`, `responses` for tests, the geoname → radius → xid
workflow, env-var configuration, and 10-minute search caching. Imports are unpublished drafts that
are reviewed in Django admin. Full research: **`docs/research/opentripmap.md`**.

### Research sources
- Official OpenAPI spec: https://dev.opentripmap.org/openapi.en.json
- Official category catalog: https://dev.opentripmap.org/catalog.en.json
- Pricing and limits: https://dev.opentripmap.org/price · Terms summary: https://dev.opentripmap.org/legal/short-offer

**Corrections found by checking the spec:**
- `radius` defaults to `format=geojson` and `limit=500`, so we must send `format=json&limit=20`.
- There's no `address` field documented on the `xid` response, so country comes from the geoname step and
  region is filled in by the admin.
- There are no `lakes` or `landmarks` kinds, so we use explicit lists.
- 401, 403, and 429 aren't documented and will be confirmed during live testing.

### Workflow
1. The admin enters a **location** (text), a **category** (any of the 9, or Any), and a **radius** (10, 50, or 100 km).
2. `GET /en/places/geoname?name=…` gives lat, lon, and country. A 404 shows "Location not found."
3. `GET /en/places/radius?lat&lon&radius&kinds&rate=2&format=json&limit=20`. Unnamed results are dropped.
   Each result shows its name, category, distance, and **Import** or **Already Imported**, based on whether
   `otm_xid` exists in the DB.
4. **Import:** POST to `xid` with the country, then `GET /en/places/xid/{xid}`. The response is validated and
   mapped, and a Destination is created with `source=opentripmap`, `is_published=False`. HTMX swaps the row to
   "Imported – review in admin," with a link to the admin change page.
5. **Review:** in Django admin, the staff user edits the name, description, category, region, and image URL, then
   publishes. Publishing requires a non-blank description (D5).

### Architecture
- `importer/services/opentripmap.py`: `OpenTripMapClient` with `geoname()`, `radius()`, and `details()`.
  - It is the **only** module that imports `requests`. Every request uses `timeout=5`.
  - It returns plain dicts or dataclasses, validated and normalized.
- `importer/services/mapping.py`: pure functions `category_for_kinds()`, `kinds_for_category()`, and
  `destination_fields_from_detail()`.
- `importer/services/importing.py`: `import_place(xid, country)`. It does a transaction, a duplicate check, the
  details call, validation, and a create, and returns `(destination, created)`.
- Views call the services and catch `OpenTripMapError`, then render `partials/error.html`.
  **No view imports `requests`.**
- **Exceptions:** `OpenTripMapError` (base) is subclassed by `NotConfigured` (missing or invalid key),
  `Unavailable` (timeout, connection, 5xx), `RateLimited` (429), `NotFound` (404), and `BadResponse` (400,
  invalid JSON, wrong shape, invalid data).

### Configuration
- `.env` (git-ignored) holds `OPENTRIPMAP_API_KEY`, `DJANGO_SECRET_KEY`, and `DJANGO_DEBUG`.
  `.env.example` is committed with placeholder values only.
- Run with `uv run --env-file .env manage.py runserver`. `settings.py` reads values with `os.environ.get`.
- A missing key: the import page shows "OpenTripMap is not configured," and no request is attempted.
  The rest of the site is unaffected.

### Caching
- Geoname and radius results are cached in Django's `LocMemCache` for **600 seconds**. The key is built from the
  normalized (lowercased, trimmed) location, category, and radius.
- `xid` details aren't cached. Each import makes one call.
- **Errors are never cached**, so a failure can be retried right away.

### Permissions
- The import search page, results endpoint, and import endpoint require `is_staff`.
  - Anonymous users → redirect to login.
  - Authenticated non-staff → **403**.
- The import endpoint is POST-only and CSRF-protected. GET → 405.
- Django admin review and publishing are limited to staff (the Django default).

### Validation of imported data (reject safely)
A record is **rejected and nothing is saved** (the admin sees "Couldn't import: <reason>") if:
- `xid` or `name` is missing or blank
- `point.lat` / `point.lon` is missing, non-numeric, or out of range (lat outside −90..90, lon outside −180..180)
- the response isn't a JSON object

Non-essential fields that are bad or missing (image, extracts, URLs, unknown kinds) are **dropped or defaulted**,
never fatal. A non-http(s) `preview.source` is dropped, and unknown kinds → `other`.

### Tests (all offline; `responses` intercepts every request)

**Client: success**
1. `geoname` parses lat, lon, and country from a recorded fixture.
2. `radius` sends `format=json`, `limit=20`, `rate=2`, the correct `kinds`, radius in meters, and `apikey`
   (checked against the recorded request URL), and drops unnamed results.
3. `details` parses a full fixture and a minimal one (no preview or extracts).

**Client: failures**

4. Timeout → `Unavailable`; connection error → `Unavailable`; 500/503 → `Unavailable`.
5. 429 → `RateLimited`.
6. 401/403 → `NotConfigured`; a missing key → `NotConfigured` with **no** HTTP call made.
7. 404 on geoname/xid → `NotFound`; 400 → `BadResponse`.
8. Invalid JSON body → `BadResponse`; a JSON list where an object was expected (and vice versa) → `BadResponse`.
9. Every request passes `timeout=5`.

**Mapping**

10. Each category → its expected `kinds` string.
11. Precedence of `kinds` → category (for example `waterfalls,natural_springs,hot_springs` → Hot Spring;
    `natural,beaches,golden_sand_beaches` → Beach); empty or unknown → Other.
12. Description fallback: extracts → `info.descr` → blank. Image is set only from an http(s) `preview.source`.

**Import service**

13. A valid import creates one unpublished `opentripmap` Destination with mapped fields and a unique slug.
14. A duplicate `xid` → no new row and `created=False`, and the details API **isn't called**.
15. A race or bypass: an IntegrityError on the unique `otm_xid` is caught and treated as a duplicate.
16. Missing name, missing or invalid coordinates → rejected with a reason; 0 rows created.
17. An API error during import → 0 rows created; the exception surfaces as a message.

**Views and permissions**

18. Anonymous → login redirect; non-staff → 403, for both the search page and the import endpoint.
19. Staff search: HTMX → results partial showing "Import" and "Already Imported" correctly; non-HTMX → full page.
20. Staff import via HTMX → row partial in the "Imported" state; via a non-HTMX POST → redirect with a message.
21. Each `OpenTripMapError` subclass renders a friendly error partial with a 200 status and specific text, never a 500.
22. Import endpoint GET → 405; missing or blank `xid` → 400 or an error message, no API call.
23. The API key never appears in the rendered HTML or error messages.

**Caching**

24. The same search twice → one set of HTTP calls (checked with `responses.calls`); a different radius → new calls.
25. A failed search isn't cached; retrying makes the request again.

**Isolation**

26. Browse, detail, save, and trip views complete with `responses` active and **no registered URLs**, so any
    outbound call would fail the test.
27. A static check: no module outside `importer/services/` imports `requests`.

**Live smoke test (skipped by default)**

28. `@skipUnless(os.environ.get("OPENTRIPMAP_LIVE_TESTS") and OPENTRIPMAP_API_KEY)`: geoname "Reykjavik"
    → radius (waterfalls) → details of the first result. It checks the response shapes only, and is run manually
    before the demo.

**Rationale:** A narrow, mockable client and an import service keep the views simple and the API failure modes
contained. Recorded fixtures let tests run offline and match real data. Caching and the 20-result limit protect
the quota. Draft-then-publish keeps the public catalog high quality.

---

## D8 — Testing approach and continuous integration

**Question:** Which test runner and quality tools do we use, and what runs automatically?

**Options considered:**
- A. Django's built-in runner (`manage.py test`) with `TestCase`
- B. pytest + pytest-django

**Decision:** **A**, plus `coverage`, `ruff`, and GitHub Actions. All dev tools are installed with `uv add --dev`.

**Professor's requirements (as understood):** automated tests, direct tests of business rules, **browser
verification**, and working functionality. No required test framework or coverage percentage.
How browser verification is done is an open question, tracked in the grill-me queue.

### Tools
| Tool | Purpose | Command |
|---|---|---|
| Django test runner | all automated tests | `uv run manage.py test` |
| `responses` | mock OpenTripMap; any unmocked outbound `requests` call fails the test | used inside tests |
| `coverage` | measure what the tests run | `uv run coverage run manage.py test && uv run coverage report` |
| `ruff` | lint and format | `uv run ruff check .` · `uv run ruff format --check .` |

- **Coverage goal:** about **90%** on project code, with migrations, `manage.py`, and `asgi`/`wsgi` excluded via
  `[tool.coverage]` in `pyproject.toml`. **Meaningful tests come before the percentage.** Every business rule in
  D2–D7 gets a direct test, and we don't write tests just to touch lines.
- **Test data:** plain helper functions in each app's `tests/factories.py` (`make_user`, `make_destination`, …).
  No factory_boy.
- **Network:** tests never need internet access or an API key. Tests set `OPENTRIPMAP_API_KEY` to a dummy value
  with `override_settings`. The live smoke test (D7 #28) is skipped unless explicitly enabled.
- **Test-first:** in each phase, write the rule tests first and then the code. This is recorded in CLAUDE.md.

### GitHub Actions (`.github/workflows/ci.yml`)
- **Triggers:** `push` (all branches) and `pull_request`.
- **Permissions:** `contents: read` only.
- **Steps:**
  1. `actions/checkout`
  2. `astral-sh/setup-uv` (pinned major version, caching enabled)
  3. `uv python install` (reads `.python-version` → **3.14**, matching local)
  4. `uv sync --locked` (installs exactly what `uv.lock` specifies; **fails if the lockfile is stale**)
  5. `uv run ruff check .` and `uv run ruff format --check .`
  6. `uv run manage.py check`, then `uv run manage.py makemigrations --check --dry-run` (catches forgotten migrations)
  7. `uv run coverage run manage.py test`, then `uv run coverage report`
     (prints the percentage; **not** a failing gate, since meaningful tests come first)
- **Secrets:** **none used.** `DJANGO_SECRET_KEY` is set to an obviously fake CI-only value in the workflow `env`,
  `DJANGO_DEBUG=False`, and `OPENTRIPMAP_API_KEY` is unset. The repo is **public**, so no real key ever appears in
  the workflow, logs, or fixtures. Recorded API fixtures are scrubbed of `apikey` values before they're committed.
- **Versions:** Python comes from `.python-version` and Django from `uv.lock` (6.1.x), so CI and local always match.

### Prerequisites (Phase 0)
- Generate and **commit `uv.lock`**. It's currently missing.
- Resolve the uv warning `VIRTUAL_ENV=.venv does not match project environment path C:\Users\deana\.venv`
  (likely a `UV_PROJECT_ENVIRONMENT` setting), so local and CI use the same project-local `.venv`.
- Add a README badge showing the CI status.

**Rationale:** One built-in testing style that matches the Django docs and that graders can run with one command.
A lockfile-driven CI proves the tests pass on a clean machine with no secrets.

---

## D9 — Reordering stops within day groups (resolves a D4 conflict)

**Question:** D4 sorts stops by `(day_number, position)`, but ↑/↓ swapped `position` with the neighbor *in display order*.
When the neighbor is on a different day, the swap has no visible effect. How should reordering work?

**Options considered:**
- A. Reorder within a day group only; change days by editing the day number
- B. ↑/↓ crosses day boundaries and changes `day_number` automatically
- C. Drop day-based sorting; the day is only a label

**Decision:** **A.** This **replaces the reorder behavior in D4** (rules 15–16 are restated below).

### Display
- The trip detail page shows stops **grouped chronologically**: "Day 1," "Day 2," … in ascending order, then
  **"Unscheduled"** last (stops with `day_number = NULL`). Days with no stops aren't shown.
- Within a group, stops are ordered by `position`.
- When the trip has a start date, each day heading also shows its date (e.g. "Day 2 · Tue, Jun 16"), for display only.

### Reorder rules
- ↑/↓ swaps `position` with the **adjacent stop in the same group only**. It **never** changes `day_number`.
- The first stop in a group has ↑ **disabled**, and the last has ↓ **disabled**. A single-stop group has **both disabled**.
  Disabled buttons use the `disabled` attribute, so they're skipped by keyboard and screen-reader users.
- The server enforces the same rule. A move request that would cross a group boundary (or a crafted request on the
  first or last stop) is a **no-op** that returns the unchanged list. It never errors and never changes the day.
- The swap runs inside `transaction.atomic()`, using `select_for_update` on the two rows.
- **Changing days:** the user edits the stop's day number (a small form on the stop). The stop is placed at the
  **end** of its new group (`position = max(position in group) + 1`, or 1 if the group is empty).
- A new stop is placed at the end of its group (this replaces D4 rule 15, "next position").
- **Positions are scoped to the group.** They don't have to be contiguous, but they're unique within an
  itinerary and day group in practice. Rendering relies on their order, not their values.

### HTMX
- ↑/↓ are `<button>`s in small POST forms: `hx-post` to `/trips/<id>/stops/<item_id>/move/<up|down>/`,
  `hx-target="#itinerary-stops"`, `hx-swap="outerHTML"`.
- The response is the `trips/partials/item_list.html` partial (all groups). A non-HTMX POST redirects to the trip page.
- An `aria-live="polite"` status line announces "Moved <name> up/down." After the swap, focus returns to the
  moved stop's button (via `hx-on::after-swap`, or a `autofocus` marker in the partial), so keyboard users don't lose their place.

### Tests
1. Grouping: stops render under Day 1, Day 2, …, then Unscheduled last; empty days are omitted.
2. Within a group, order follows `position`.
3. Move up/down in the middle of a group swaps the two saved `position` values (re-read from the DB).
4. Group boundaries: ↑ on the first stop or ↓ on the last → no DB change, and `day_number` is unchanged.
5. Crossing days: ↓ on the last stop of Day 1 doesn't move it into Day 2 and doesn't change `day_number`.
6. A single-stop group: both buttons render `disabled`; POSTs for both directions → no change.
7. The Unscheduled group reorders correctly among NULL-day stops, and never swaps with a dated stop.
8. Changing a stop's day number moves it to the **end** of the new group, and its old group keeps its order.
9. HTMX POST → `item_list.html` partial only (no `<html>`); a non-HTMX POST → 302 to the trip page.
10. Ownership: moving a stop in **another user's** itinerary → 404, and nothing changes.
11. A mismatched stop and itinerary (the item id belongs to a different trip owned by the same user) → 404.
12. Anonymous → login redirect; GET on the move URL → 405; an invalid direction → 404.
13. Rendered buttons: middle stops have both enabled; first/last/single follow the rules above.

**Rationale:** Each control does exactly one predictable thing. Grouping by day makes the page read as a real
itinerary, and the server-side no-op rule keeps crafted requests from corrupting order or days.

---

## D10 — Changing trip dates when stops have day numbers

**Question:** What happens to existing stops when a trip's dates change so that some day numbers fall outside
the trip's length?

**Options considered:**
- A. Block the date change until the user fixes the affected stops
- B. Save the dates, move stops that no longer fit to Unscheduled, and tell the user
- C. Allow invalid day numbers to remain

**Decision:** **B.** The two extra rules in D9 are also confirmed: a stop that changes days goes to the end of its new
group, and cross-boundary reorder requests make no change.

### Rules
- **Trip length** applies only when **both** dates are set: `length = (end − start).days + 1`.
  With one date or none, there's no upper limit (D4).
- **Day numbers are relative to the start date.** Moving a whole trip (e.g. Jun 1–5 → Jun 3–7) keeps every stop
  on the same day number. Only the *length* matters.
- When an itinerary is saved and the new length is set, every stop with `day_number > length` gets
  `day_number = NULL` and is **appended to the end of Unscheduled**, keeping its previous relative order
  (sorted by old day, then old position).
- Stops whose day numbers are still valid are **not touched**: same day, same position.
- **Nothing is ever deleted** by a date change.
- **Removing dates** (either or both) changes no stops.
- **One transaction:** the itinerary update and all stop changes run inside a single `transaction.atomic()`, in a
  service function (`trips/services.py: update_itinerary_dates(itinerary, start, end) -> list[ItineraryItem]`),
  called by the edit view. If anything fails, nothing is saved.
- **Message** (Django messages framework, shown on the trip page after redirect):
  - none moved → the normal "Trip updated."
  - one or more → "Trip updated. 2 stops were moved to Unscheduled because they're outside the new dates:
    Half Dome, Glacier Point." The singular and plural forms are both correct.
- The existing validation still applies: `end_date < start_date` is rejected with nothing saved and no stops changed.

### Tests
1. **Shortening:** 5-day → 3-day trip with stops on Days 2, 4, 5 → Days 4 and 5 become Unscheduled; the Day 2 stop
   keeps the same day and position.
2. **Boundary:** shortening to exactly the last occupied day → no stops moved.
3. **Adding dates** to an undated trip with stops on Days 1, 3, 7 and a new length of 3 → only Day 7 moves.
4. **Removing dates** (both, or just one) → every `day_number` and `position` is unchanged.
5. **Moving the trip without changing length** → no stops moved.
6. **Lengthening** → no stops moved.
7. Moved stops are appended **after** existing Unscheduled stops, in old (day, position) order.
8. No `ItineraryItem` or `Destination` rows are deleted (counts before and after are equal).
9. **Message:** lists the correct count and names; singular and plural wording; no "moved" message when nothing moved.
10. **Atomicity:** force an error partway through (patch a stop save to raise) → the dates and every stop are unchanged.
11. **Invalid dates** (end before start) → form error; the itinerary and stops are unchanged.
12. **Ownership:** editing another user's itinerary → 404, and nothing changes; anonymous → login redirect.
13. **The service function** is tested directly (without the view), as well as through the edit view.

**Rationale:** Users can change their plans freely, no stop is lost, and the data always satisfies the day-number
rule. The change is reported, never silent.

---

## D11 — Unpublished destinations in saved lists and trips

**Question:** What do users see when an admin unpublishes a destination they've saved or added to a trip?

**Options considered:**
- A. Hide it everywhere
- B. Keep it visible, marked "No longer available"
- C. Block unpublishing while it's referenced

**Decision:** **B.** Also confirmed (D10): day numbers are relative to the start date.

### Rules
- In **My Saved** and on **trip pages**, an unpublished destination still appears, with:
  - a **muted** card (reduced opacity or grayscale image) and a **"No longer available"** badge (text, not color alone)
  - **no link** to the detail page (the name is plain text, not an `<a>`)
  - the **Remove** control still working: unsaving, and removing the stop from the trip
- Unpublished destinations **can't be newly saved or added to trips**:
  - They never appear as choices: the "Add to trip" pickers and the "add from saved" shortcut only offer published destinations.
  - **Server-side:** the save, toggle, and add-stop views look up the destination through
    `Destination.objects.published()`. An unpublished or nonexistent id → **404**, and nothing is created.
    This blocks crafted requests.
  - The heart toggle on an *already saved* unpublished destination is allowed only in the **unsave** direction.
- **Remove and unsave** look up the user's own `SavedDestination` or `ItineraryItem` by id (scoped to the user),
  **not** through the published queryset, so removal always works.
- Existing stops keep working: their position, day number, and the ↑/↓ reorder (D9) are unaffected.
- **Republishing** brings back the normal card, link, and actions automatically. The template decides by reading
  `destination.is_published` at render time, and no data is copied or flagged.
- Changing the publication status **never deletes** `SavedDestination` or `ItineraryItem` rows.
- Staff follow the same add/save rules (no special case). Staff can still preview unpublished detail pages (D5).

### Tests
1. An unpublished saved destination appears in My Saved with the badge, a muted class, and **no** `href` to its detail URL.
2. An unpublished destination on a trip appears in its day group with the badge and no detail link; reorder still works.
3. Save toggle POST for an unpublished destination the user **hasn't** saved → 404; no row created.
4. Save toggle POST for an unpublished destination the user **has** saved → unsaves (row deleted); the HTMX partial is returned.
5. An add-stop POST with an unpublished destination id (a crafted request) → 404 or form error; no `ItineraryItem` created.
6. The "Add to trip" form choices and the "add from saved" shortcut exclude unpublished destinations.
7. Removing an unpublished stop from a trip and unsaving an unpublished saved destination both succeed.
8. Unpublish then republish → the normal card and detail link return; row counts are unchanged throughout.
9. Unpublishing a destination doesn't change any `SavedDestination` or `ItineraryItem` counts.
10. Ownership still applies: removing another user's stop or saved entry → 404.
11. Accessibility: the badge text is present for screen readers (not only conveyed by styling).

**Rationale:** Honest with users, never sends them to a 404 from their own lists, keeps trips intact, and leaves
admins free to moderate.

---

## D12 — Destination images, attribution, and fallback

**Question:** Where do seed photos come from, how are licenses credited, and what happens when an image fails?

**Options considered:**
- A. Download seed photos into the repo (adds a second image field and selection logic)
- B. External URLs for all destinations, plus an `image_credit` field and a local fallback
- C. External URLs with no credit or fallback

**Decision:** **B.**

### Model change (adds to D5)
| Field | Type | Notes |
|---|---|---|
| `image_url` | URL (http/https only) | optional; same field for seed and imported destinations |
| `image_credit` | Char(300), blank | optional; e.g. "Photo: Jane Doe · CC BY-SA 4.0 · Wikimedia Commons" |

### Seed images (20–30 destinations)
- Use only images with **verified reuse permission**: Wikimedia Commons (CC0, public domain, CC BY, CC BY-SA)
  or US government works (NPS/USGS public domain). **Exclude** non-commercial-only (NC), no-derivatives (ND),
  and unclear licenses.
- Use the Commons **thumbnail URL at about 1200px wide** (`upload.wikimedia.org/.../thumb/.../1200px-…`), not the full original.
- For each seed record, store `image_url` and `image_credit` with the author, license, and source. Keep a **source
  log** (`docs/research/seed-images.md`) with the file page URL, license, and date checked for every image.
- An image with no credit requirement (CC0/PD) still gets a courtesy credit naming the source.

### Imported images (OpenTripMap)
- `image_url` comes from `preview.source` (http/https only, D7). OpenTripMap doesn't supply license data, so the import
  pre-fills `image_credit` as "Image via Wikimedia Commons (OpenTripMap); verify license" when the URL host is
  `wikimedia.org`, and leaves it blank otherwise.
- **Review checklist** (in the admin help text): before publishing, the admin verifies or replaces the image and fixes
  the credit, or clears the image so the placeholder is used. This is a documented process, not a DB constraint.

### Rendering and fallback
- **Missing URL:** a blank `image_url` renders `static/img/placeholder.svg` directly (server-side) with `alt=""`, and
  the visible name nearby.
- **Load failure:** every destination `<img>` has
  `onerror="this.onerror=null; this.src='{% static 'img/placeholder.svg' %}'"`. The `onerror=null` guard prevents a loop.
  The card's image box also has a sage background, so there's no layout jump while loading.
- This lives in **one partial** (`partials/destination_image.html`), used by cards, the detail page, saved items, and trip stops.
- `loading="lazy"`, plus explicit `width`/`height` or a CSS `aspect-ratio`, avoids layout shift.
- **Credits:** the detail page shows `image_credit` in a small caption under the photo when present. Cards don't show
  credits; they link to the detail page.
- The **hero photo** is a local static file (`static/img/hero.jpg`). Its credit appears in the footer.
- Note: inline `onerror` requires that we **don't** add a strict Content-Security-Policy that blocks inline handlers.
  If CSP is added later, move this into a small script in `static/js/`.

### Tests (automated)
1. Blank `image_url` → the placeholder `src` is rendered, with no external `src`.
2. Non-blank `image_url` → that URL is the `src`, and the `onerror` fallback attribute points to the placeholder static path.
3. The placeholder file exists in static files (`finders.find("img/placeholder.svg")`).
4. The detail page with `image_credit` shows the credit caption; without a credit, there's no empty caption element.
5. Cards, saved items, and trip stops all use the shared image partial (the template is used, and the fallback attribute is present).
6. A non-http(s) `image_url` (e.g. `javascript:`) is rejected by model validation.
7. An import from a Wikimedia `preview.source` pre-fills the credit; a non-Wikimedia source leaves it blank.
8. The hero image and footer credit render on the homepage.
9. A seed-data integrity test: every seed destination has an http(s) `image_url` **and** a non-empty `image_credit`.

### Browser verification (manual or automated, per the browser-verification decision)
- Set one destination's `image_url` to a URL that returns 404, load Browse and its detail page, and confirm the
  **placeholder appears** with no broken-image icon.
- Block `upload.wikimedia.org` in DevTools (request blocking), reload the homepage, and confirm the hero still shows
  and the cards show placeholders.

**Rationale:** One image approach for seed and imported places, licenses properly respected, and image-host
failures shown as tidy placeholders, with the homepage hero always local.

---

## D13 — Project layout, apps, and uv configuration

**Question:** Where do Django apps live, and how is the uv project configured?

**Options considered:**
- A. Standard Django layout (apps at the root); uv manages dependencies only (`package = false`)
- B. Apps inside `src/elsewhere/` as an installed package
- C. Apps at the root but keep the unused `src/` stub

**Decision:** **A**, with four apps.

### Layout
```
Elsewhere/
  manage.py  pyproject.toml  uv.lock  .python-version  .env.example  .gitignore  README.md  CLAUDE.md
  config/          # settings, urls, wsgi, asgi
  accounts/        # custom User, sign-up, auth templates wiring
  destinations/    # Destination, SavedDestination, home, browse/search/filter/sort, detail, save toggle, seed command
  trips/           # Itinerary, ItineraryItem, date-change service, day validation, reorder
  importer/        # services/ (OpenTripMap client, mapping, import service), staff import views; no models
  templates/  static/  docs/  .github/workflows/
```

### Verification before the change (2026-12-10, read-only)
- **`src/elsewhere` stub is unused:** the only references are `pyproject.toml` (`name = "elsewhere"` and the
  `[project.scripts] elsewhere = "elsewhere:main"` entry) and the stub itself (`print("Hello from elsewhere!")`).
  No Django code imports it. **It's safe to remove.**
- **Root cause of the uv warning and the missing `uv.lock`:** `C:\Users\deana\pyproject.toml` defines a
  **uv workspace** (`[tool.uv.workspace]`) whose members include `cidm3312/Elsewhere` and four other course projects.
  So uv treats Elsewhere as a workspace member:
  - It uses the **shared** environment `C:\Users\deana\.venv`, not `Elsewhere/.venv`, which explains the warning.
  - It uses the **shared** lockfile `C:\Users\deana\uv.lock`, which is why there's no `Elsewhere/uv.lock`.
  - Consequence: CI (`uv sync --locked`, D8) would fail, because a fresh clone has no lockfile, and Elsewhere's
    dependencies would be locked together with unrelated projects.

### Phase 0 changes (planned; not yet done)
1. **Detach Elsewhere from the home-directory workspace:** remove `"cidm3312/Elsewhere"` from `members` in
   `C:\Users\deana\pyproject.toml` (or add it to `exclude`). This file is **outside the repo**, so ask the
   user to confirm first. Other members are untouched.
2. In `Elsewhere/pyproject.toml`: delete `[build-system]` and `[project.scripts]`, add `[tool.uv] package = false`,
   and replace the placeholder `description`.
3. Delete `src/elsewhere/__init__.py` (and the `src/` directory).
4. Recreate the project environment in `Elsewhere/.venv` (`uv sync`), generate **`Elsewhere/uv.lock`** (`uv lock`), and commit it.
   Confirm `uv run python -c "import sys; print(sys.prefix)"` points to `Elsewhere\.venv` with no warning.
5. Add `.gitignore` (`.venv/`, `__pycache__/`, `*.pyc`, `db.sqlite3`, `.env`, `.coverage`, `htmlcov/`) and
   untrack the committed `__pycache__/*.pyc` files and `db.sqlite3` (`git rm --cached`; D3).
6. Keep `config/`, `manage.py`, `docs/`, and git history intact. Make the changes as normal commits, with no history rewriting.

### Tests and checks
- `uv sync --locked` succeeds from a fresh clone (verified in CI).
- `uv run manage.py check` passes with all four apps in `INSTALLED_APPS`.
- `git ls-files` contains no `.pyc`, `db.sqlite3`, or `.env`.

**Rationale:** Matches the Django tutorial and course conventions, keeps paths short, removes dead packaging setup,
and gives the repo its own lockfile so CI and local development install identical versions.

---

## D14 — Seed data loading

**Question:** How are the 20–30 curated destinations stored and loaded?

**Options considered:**
- A. Django fixture + `loaddata`
- B. Custom management command reading a JSON data file
- C. Data migration

**Decision:** **B**, `uv run manage.py seed_destinations`, which **preserves existing records by default**, plus an
explicit `--update` flag.

### Data file: `destinations/seed/destinations.json`
- 20–30 records, both US and international, mixing popular and unusual places across all categories.
- Each record has: `slug` (**explicit and stable**, the identity key), `name`, `category`, `country`, `region`,
  `description`, `latitude`, `longitude`, `image_url`, `image_credit`, `external_url`.
- `source` and `is_published` **aren't** in the file. The command sets `source="seed"`, and `is_published=True` only on create.
- **Never** contains user accounts, passwords, emails, or API keys.

### Command behavior
1. **Load and validate the whole file first.** Valid JSON, a list of objects, required keys present, no duplicate slugs
   *within the file*, and every record passes `Destination.full_clean()` (categories, coordinates, http(s) URLs, a
   non-blank description). **If any record is invalid, print every error (with record index and slug), write nothing,
   and exit with a nonzero code** (`CommandError`).
2. **Default mode (no flags), inside one transaction:**
   - The slug doesn't exist → **create** it (`source=seed`, `is_published=True`).
   - The slug exists (any source) → **leave it unchanged**. Admin edits are preserved.
3. **`--update` mode:**
   - The slug doesn't exist → create it.
   - It exists with `source="seed"` → **update** the fields from the file if any differ; otherwise count it as unchanged.
     **`is_published` is never changed**, so an admin's unpublish stays in place.
   - It exists with `source="opentripmap"` → **skip it, with a warning**. Imported records are never modified.
4. **Report:** `Created N · Updated N · Unchanged N · Skipped N (not seed-managed)`, where Skipped appears only when > 0.
5. The command is idempotent: running it again with no file changes → `Created 0 · Updated 0`.
6. An optional `--file PATH` argument points at a different data file. It's used by tests, so tests never depend on the real seed file.

### Tests (using small temporary JSON files)
1. **First run:** creates all records with `source=seed`, `is_published=True`; the report shows the correct counts.
2. **Repeated run:** creates no duplicates (the row count is the same); the report shows `Created 0`.
3. **Admin changes preserved:** edit a seeded description (or unpublish) → the default re-run leaves the edit intact.
4. **`--update`:** a changed field in the file updates the seed record; unchanged records count as unchanged; and
   **`is_published` is untouched** (an unpublished seed stays unpublished).
5. **`--update` with an OpenTripMap record on the same slug** → skipped with a warning; the record is byte-for-byte unchanged.
6. **The default run with an OpenTripMap record on the same slug** → unchanged; no duplicate created.
7. **Duplicate slugs within the file** → `CommandError`; 0 rows written.
8. **Invalid records** (bad category, lat > 90, a `javascript:` URL, blank description, a missing required key) →
   `CommandError` listing each problem; 0 rows written (atomic).
9. **Malformed JSON or a non-list top level** → `CommandError`; 0 rows written.
10. **The real seed file is valid:** loading `destinations/seed/destinations.json` passes validation, has 20–30 records,
    every category is represented, both US and non-US places are present, and every record has an http(s) image and a
    credit (D12 #9).
11. **No accounts:** the `User` count is unchanged after seeding.
12. **No secrets:** the seed file contains no `password`, `apikey`, or `api_key` keys.

**Rationale:** Safe to rerun, validates with the same model rules as admin, and respects admin edits and imported data.
Tests stay in full control of their own data.

---

## D15 — Deployment scope: local for v1, deployment-ready

**Question:** Does v1 run only locally or on a public host?

**Options considered:**
- A. Local only, deployment-ready settings
- B. Render or Railway + gunicorn + WhiteNoise + PostgreSQL
- C. PythonAnywhere (free-tier outbound allowlist would likely block OpenTripMap)

**Decision:** **A.** The professor requires a **public GitHub repository** and a **working application**. No hosted URL
requirement has been seen. **No hosting dependencies in v1:** no gunicorn, WhiteNoise, PostgreSQL, `dj-database-url`, or
platform config files.

### Environment variables (`config/settings.py` via `os.environ`)
| Variable | Required | Default if unset | Notes |
|---|---|---|---|
| `DJANGO_SECRET_KEY` | **yes** | none: `ImproperlyConfigured` with a clear message | the README shows how to generate one |
| `DJANGO_DEBUG` | no | **`False`** (safe default) | `.env.example` sets `True` for local development |
| `DJANGO_ALLOWED_HOSTS` | no | `localhost,127.0.0.1` | comma-separated |
| `OPENTRIPMAP_API_KEY` | no | empty → the import page shows "not configured" (D7) | the rest of the site works |

- `.env.example` (committed) has placeholder values only, e.g. `DJANGO_SECRET_KEY=change-me-generate-a-real-key`.
  `.env` is git-ignored (D13).
- The current hard-coded `SECRET_KEY` in `config/settings.py` (from `startproject`) is **removed** in Phase 0. It's in the
  public git history, so it's treated as **compromised** and never reused.

### README setup (fresh clone, Windows PowerShell and macOS/Linux shown)
1. Prerequisites: install `uv`. The Python version comes from `.python-version` (3.14), and uv installs it if needed.
2. `git clone …` and `cd Elsewhere`
3. `uv sync` (creates `.venv` from `uv.lock`)
4. `Copy-Item .env.example .env` / `cp .env.example .env`, then set `DJANGO_SECRET_KEY` (a one-line generator command is
   provided), plus optionally `OPENTRIPMAP_API_KEY` (with a link to register)
5. `uv run --env-file .env manage.py migrate`
6. `uv run --env-file .env manage.py createsuperuser` (needed for admin and import)
7. `uv run --env-file .env manage.py seed_destinations`
8. `uv run --env-file .env manage.py runserver` → http://127.0.0.1:8000/
9. Tests: `uv run --env-file .env manage.py test`; coverage and ruff commands (D8)
10. Optional live API smoke test (D7 #28) and the troubleshooting notes

### Intended production settings (documented, used only when `DEBUG=False`)
- `SECURE_*` / cookie settings: `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_SSL_REDIRECT`, HSTS, and
  `SECURE_CONTENT_TYPE_NOSNIFF` are set conditionally on `not DEBUG` and documented.
- `STATIC_ROOT = BASE_DIR / "staticfiles"` (git-ignored), so `collectstatic` works.
- `uv run --env-file .env manage.py check --deploy` is run with `DEBUG=False` near the end of the project, and the
  remaining warnings are listed with explanations in `docs/deployment.md`.

### Known limitations (documented in `docs/deployment.md`)
- **Static files with `DEBUG=False`:** `runserver` doesn't serve them. Use `runserver --insecure` for a local check, or
  add WhiteNoise when hosting.
- **SQLite** is fine for local and single-user demos. Most hosts need PostgreSQL, or a persistent disk.
- **Cache:** `LocMemCache` is per-process. Multiple workers on a host would each have their own search cache.
- **OpenTripMap free tier:** non-commercial use only, 5,000 requests/day. Some free hosts block outbound HTTP.
- **`runserver`** isn't a production server. Hosting would need gunicorn (or similar).
- No email backend, so there's no password reset (D3).

### Tests
1. Settings: a missing `DJANGO_SECRET_KEY` raises `ImproperlyConfigured` (tested in a subprocess, or with a factored
   `get_env_settings()` helper).
2. `DJANGO_DEBUG` unset → `False`; `"True"` / `"true"` / `"1"` → `True`; anything else → `False`.
3. `DJANGO_ALLOWED_HOSTS` is parsed (comma-separated, whitespace trimmed).
4. `.env.example` exists, contains every required variable name, and contains no real-looking key.
5. CI runs with `DJANGO_DEBUG=False` and a fake secret (D8), which proves the app and tests work in non-debug mode.

**Rationale:** Meets the stated requirements with the least moving parts, is reproducible from a fresh clone, and keeps
hosting as a small, separate future step.

---

## D16 — Git workflow

**Question:** How does work move from local development to `main`?

**Options considered:**
- A. Commit directly to `main`
- B. One branch and one PR per phase, merged after green CI and browser verification
- C. One big commit at the end

**Decision:** **B**, kept lightweight because of the deadline: **due Thursday 2026-12-10, 11:59 PM.**

### Rules
- **One branch per phase** (`phase-0-setup`, `phase-1-…`), branched from up-to-date `main`. No long-lived branches,
  no rebasing or force-pushing, no stacked PRs.
- **Small, meaningful commits.** One idea each, imperative mood ("Add Destination publish constraint",
  "Test duplicate xid import is rejected"). Tests and the code they cover may share a commit.
- **The PR description** covers what was built, which decisions (D-numbers) it implements, the test summary, the browser-
  verification checklist with results, and known gaps.
- **Merge gate:** local `ruff` and tests pass → CI is green on the PR → the phase's browser verification is complete → **the user
  personally approves and merges.** Claude may create branches, commits, pushes, and PRs **when asked**, and **never merges.**
- **Never commit:** `.env`, API keys, `db.sqlite3`, `__pycache__/`, `.coverage`, or API fixtures containing `apikey`.
  Before each commit, check `git status` and the staged diff for secrets.
- **`PROMPTS.md`** (prompt log) is preserved, and only ever appended to. *Status 2026-12-10 09:25: it doesn't exist in the repo
  yet; confirm whether it needs to be created or exists elsewhere.*
- **Implementation decisions** made during coding (deviations, discoveries) are appended to `docs/decisions.md` as
  short "D-impl" notes and mentioned in the PR.

### Deadline-driven efficiency
- Keep the number of phases small (target: Phase 0 plus 4 feature phases), with each phase merged before the next starts.
- **Prioritize a fully working, demonstrable app** over completeness of optional items. The implementation plan
  marks each item **Must** (required by the professor or the core flows) or **Cut-if-late**, and names a cut-off time for each.

**Rationale:** Keeps `main` always working, uses CI where it matters most, shows the process phase by phase, and adds
minimal overhead.

---

## D17 — Browser verification

**Question:** How do we satisfy the professor's browser-verification requirement for each phase?

**Options considered:**
- A. Manual checklist with recorded results and screenshots
- B. Automated Playwright tests (estimated several hours of setup; too costly for a same-day deadline)
- C. Manual checklist with Claude doing a first pass via Claude in Chrome, confirmed by the user

**Decision:** **C, falling back to A.**

**Browser access check (2026-12-10 ~09:30):** a tool search found **no Claude in Chrome tools** in this session, so
Claude **can't** drive the browser. **Fallback A is active:** Claude writes precise steps in
`docs/browser-verification.md`, the **user performs them and reports the results**, and Claude records exactly what
the user reports. Re-check for browser tools at the start of each phase; if they become available, Claude may do the
first pass, and the user still confirms the Must flows.

### Rules
- **No step is marked Pass unless someone actually performed it.** The results column records who checked it
  (User or Claude), the date, the browser and version, and the viewport. Unperformed steps stay `Not run`.
- Screenshots go in `docs/screenshots/phase-N-<flow>.png` and cover the important flows (home, browse with filters, save, trip
  with day groups, import results, an import error).
- **Every phase covers:**
  - the main flows as an anonymous user, a regular user, and a staff user
  - permissions (a non-staff user sees no Import link and gets 403 at `/import/`)
  - HTMX: the update happens with no full page reload
  - keyboard-only operation of the new controls
  - a **375px** viewport (DevTools device toolbar)
- **URL and history behavior:**
  - **Search, filter, sort, and pagination** update the URL (`hx-push-url`). Back/Forward restore the previous
    results, and reloading or sharing the URL reproduces the view.
  - **Save toggles, reorder, and import buttons** don't change the URL.
- **Failure cases verified in the browser:**
  - an unavailable image → placeholder (D12)
  - a duplicate import → "Already Imported" (D2)
  - OpenTripMap errors → a friendly message (D7). Simulated by a temporarily invalid key and by going offline in DevTools.
- The phase's PR includes its checklist results. **The user personally approves each phase before its merge** (D16).

**Rationale:** Real browser evidence at the lowest time cost on deadline day, with honest records and the user as
final approver.

---

# Final decision summary (grill-me complete, 2026-12-10)

| # | Topic | Decision |
|---|---|---|
| D1 | Data source | Hybrid: 20–30 curated seed destinations in the DB, plus **required** OpenTripMap import; no live API calls when browsing |
| D2 | Import access | Staff-only HTMX import page; Import / Already Imported per result; duplicates blocked by the DB and the view |
| D3 | Accounts | Built-in auth + sign-up; custom `accounts.User(AbstractUser)`; fresh DB; no email flows |
| D4 | Saving and trips | Separate wishlist (`SavedDestination`) and trips (`Itinerary`/`ItineraryItem`); referenced destinations PROTECTed |
| D5 | Destinations | 9 fixed categories; publish/review step (publishing requires a description); search, filter, sort (A–Z/Z–A/newest), 12 per page, HTMX |
| D6 | Front end | Bootstrap 5 + custom forest/cream/sage/sand theme; vendored assets; `django-htmx`; shared partials; WCAG AA |
| D7 | OpenTripMap | `requests` client in `importer/services/`; geoname → radius → xid; 5s timeouts; custom exceptions; 10-minute cache; drafts |
| D8 | Testing and CI | Django `TestCase`; `responses`; coverage (~90% goal); ruff; GitHub Actions with `uv sync --locked`, no secrets |
| D9 | Reordering | ↑/↓ within day groups only; boundary moves are no-ops; changing day → end of the new group |
| D10 | Trip date changes | Stops that no longer fit → Unscheduled (atomic, with a message); day numbers relative to the start date |
| D11 | Unpublished destinations | Stay in lists and trips as "No longer available"; can't be newly added; can always be removed |
| D12 | Images | External `image_url` + `image_credit`; licensed seed images; `onerror` placeholder; local hero |
| D13 | Layout | Standard Django layout; apps `accounts`, `destinations`, `trips`, `importer`; `package = false`; detach from the home uv workspace |
| D14 | Seed command | `seed_destinations`: validate everything first; create-only by default; `--update` affects seed records only |
| D15 | Deployment | Local only, deployment-ready env settings; no hosting dependencies; limitations documented |
| D16 | Git | Branch + PR per phase; small commits; user approves every merge; Must / Cut-if-late scope |
| D17 | Browser verification | Manual checklist (no browser tools available); never mark untested steps as passed |

## Remaining blockers and risks (as of 2026-12-10 ~09:30)

| # | Item | Impact | Resolution |
|---|---|---|---|
| B1 | **Deadline today at 11:59 PM** (about 14 hours left) | Scope risk | Time-boxed phases with Must / Cut-if-late items (`docs/implementation-plan.md`) |
| B2 | **OpenTripMap API key** not yet registered | Live research checklist and recorded fixtures are blocked | User registers at dev.opentripmap.org (about 5 minutes). Until then, tests use **spec-derived fixtures** labeled as such and replaced with recorded ones when available |
| B3 | **Editing `C:\Users\deana\pyproject.toml`** (outside the repo) to detach Elsewhere from the home workspace | CI can't run `uv sync --locked` without it | Needs explicit user approval at the start of Phase 0 |
| B4 | **`PROMPTS.md`** doesn't exist in the repo | Possible submission requirement | User confirms whether to create it (Phase 0) or where the existing one is |
| B5 | **No browser automation** in this session | The user must perform browser checks | Plan time for user verification at the end of each phase |
| B6 | **Seed image licensing research** (20–30 images) | Time-consuming | Prefer Wikimedia Commons / NPS public-domain images; reduce to 20 if late |
| B7 | Planning docs are **uncommitted** (`docs/`, `.claude/`) | Risk of losing work | Commit them on `main` or the Phase 0 branch once the user approves |

---

# Implementation notes (D-impl)

### D-impl-1 — Phase 0 (2026-12-10)
- **uv workspace:** with approval, removed `cidm3312/Elsewhere` (only) from `C:\Users\deana\pyproject.toml`. Elsewhere now
  uses `Elsewhere\.venv` and its own committed `uv.lock` (Django 6.1.4).
- **Vendored versions:** Bootstrap **5.3.9** and htmx **2.0.11**, the latest stable releases on npm. htmx 4.x is tagged `next`
  (pre-release), so it isn't used. Recorded in `static/vendor/VERSIONS.md`.
- **CI correction:** `astral-sh/setup-uv@v10` failed ("unable to find version v10"). That action publishes no moving major tag,
  so it's pinned to `v10.4.2`. `actions/checkout@v7` resolves normally.
- **`TIME_ZONE = "America/Chicago"`**, the university's local time, so trip dates and "newest" ordering read naturally.
- **Placeholder pages** for My Saved, My Trips, and Import exist in Phase 0, so the role-based nav and access rules (login-required,
  staff-only 403) are tested from the start. Later phases replace them.
- **`staff_required` decorator** lives in `accounts/decorators.py`: anonymous → login redirect, non-staff → `PermissionDenied` (403).
- **Grill-me skill** (`.claude/skills/grill-me/SKILL.md`) is not committed: the file has no license or distribution terms.
  `.claude/` is git-ignored.

---

## D18 — Explore: Pinterest-style discovery feed (user-directed change after the Phase 0 browser review)

**Status: APPROVED by the developer (2026-12-10)**, including newest-first ordering, 2 columns on mobile, and no random
shuffle. To be implemented in Phase 1, keeping the feed visual and discovery-first: imagery, category browsing, saving, and Load more.

**Trigger:** the developer's **actual Phase 0 browser review** (2026-12-10). The developer asked that discovery work like
"Pinterest for travel inspiration": a visually rich feed is the main experience, and search, sort, and filter are secondary.
This **changes parts of D5, D6, D17, and the phase plan.** Phase 0 authentication is unchanged and isn't rebuilt.

### What changes
| Area | Before | After (D18) |
|---|---|---|
| Nav label / URL | "Browse" → `/` placeholder | **"Explore"** → `/explore/` (`destinations:explore`) |
| Main layout | Uniform 1/2/3-column Bootstrap card grid | **Masonry feed** with varied image heights: **2 columns** on phones (including 375px), **3** at ≥768px, **4** at ≥1200px |
| First impression | A search form, then results | **The feed loads immediately** (newest-first, published destinations from the DB); search, sort, and filters sit in a collapsed **"Search & sort"** panel |
| Categories | A filter `<select>` | **Category chips** across the top of Explore (All, National Parks, Beaches, …), each a real link `?category=…` that HTMX enhances; the active chip has `aria-current="page"` |
| Pagination | Numbered pages via HTMX, URL pushed | **"Load more" button** (HTMX appends the next 12) **plus** normal `?page=N` links that work without JavaScript |
| Default sort | A–Z | **Newest first** (the seed file order is curated to mix categories); A–Z and Z–A remain options. An invalid sort → newest |
| Card content | Image, category badge, name, location | **Photo, name, country, Save button.** The whole card opens the detail page |
| Save button timing | Phase 2 | **Phase 1** (the heart is on every card). `SavedDestination` + toggle + My Saved move into Phase 1. Trips stay in Phase 2 |

### Design details
- **Masonry technique:** CSS multi-column layout (`column-count` + `break-inside: avoid`). No JavaScript library and no new
  dependency. Each "Load more" appends a **new masonry block** below the existing one, rather than inserting into the same
  columns, so **cards already on screen never jump** when more load.
- **Varied heights:** each card's image box gets one of three aspect ratios, **chosen deterministically from the destination's
  id** (`tall` 3:4, `square` 1:1, `portrait` 4:5), with `object-fit: cover`. That gives a Pinterest rhythm and **no layout shift**
  while images load, the same layout every visit, and something testable. A failed or missing image shows the local
  placeholder (D12) in the same box.
- **Card markup (accessible):** an `<article>` with the image, an `<h3>` whose `<a>` uses Bootstrap's `stretched-link` (so the
  whole card is clickable), the country, and a separate **Save `<button>`** layered above the link. A button inside a link would
  be invalid HTML, so it isn't nested. Tab order: card link → Save.
- **Save button:** signed in, it's the HTMX heart toggle (`aria-pressed`, "Save Zion" / "Remove Zion from saved"). Signed out, it's a
  link to `login?next=<current page>`. Unpublished destinations never appear in the feed (D5, D11).
- **Load more:**
  - Rendered as `<a class="btn" href="?page=N+1&<filters>" hx-get="…" hx-target="this" hx-swap="outerHTML"
    hx-push-url="false">Load more</a>`.
  - **With HTMX:** the response is the next masonry block plus a new Load more button (or "You've seen everything" at the end),
    which replaces the old button. **The URL doesn't change**, as on Pinterest; reloading starts at page 1.
  - **Without HTMX:** the same `href` loads the full page N, which shows **Previous / Page N of M / Next** links.
  - 12 per load, so Load more is demonstrable with 20–30 seeded destinations.
- **URL / history (updates D17):** **chips, search, and sort push the URL** (shareable; Back/Forward work). **Load more and Save
  don't** change the URL. Non-JS `?page=N` links naturally change it.
- **Search & sort panel:** a `<details>`/`<summary>` element with the `q` field and sort select (works without JS). It's **open
  automatically** when `q` or a non-default sort is active, so users always see why the results are filtered.
- **Home page:** the hero with its search field, the category chips, and the first feed block ("Fresh inspiration"), with an
  "Explore all" link. The hero search submits to `/explore/?q=…`.
- **Detail page:** unchanged from D5/D12, plus a **"More like this"** masonry row of up to 4 published destinations in the same
  category (**Cut-if-late**).
- **Data:** every card comes from `Destination.objects.published()`. No hard-coded or fake cards in templates.

### Tests (added to or replacing D5/D6 tests)
1. `/explore/` with no parameters returns 200 with the first 12 **published** destinations, newest first; drafts are excluded.
2. Card content: name, country, detail link, Save control; no category badge required.
3. Aspect class is deterministic: the same destination always gets the same class, and all three classes appear across ids.
4. Category chip link `?category=beach` filters; the active chip has `aria-current`; an invalid category → all.
5. Search and sort still work, and combine with category (AND). An invalid sort → newest.
6. **Load more (HTMX):** `HX-Request` + `?page=2` returns **only** the next block partial plus the next button (no `<html>`, no chips).
   The last page returns no Load more button and an end message.
7. **Load more (no HTMX):** `?page=2` returns the full page with Previous/Next links. An out-of-range or invalid page doesn't 500.
8. The Load more and pagination `href`s preserve `q`, `category`, and `sort`.
9. Chips and search responses for HTMX return the feed partial; non-HTMX returns the full page.
10. The Search & sort `<details>` is `open` only when `q` or a non-default sort is present.
11. Anonymous Save renders a login link with `next`; signed-in Save renders the toggle button with `aria-pressed`.
12. Home shows the hero, chips, and the first feed block from real DB data; the hero form action is `/explore/`.
13. Explore makes no outbound HTTP calls (D7 isolation).
14. Every card image uses the shared image partial with the placeholder `onerror` fallback (D12).

### Superseded parts
- D5 "Sort default A–Z" → default newest. D5 "Pagination: numbered links via HTMX" → Load more + non-JS links.
- D6 "Responsive 1/2/3 columns" and "Browse" label → masonry 2/3/4 and "Explore".
- D17 "Search, filter, sort and pagination update the URL" → chips, search, and sort do; **Load more doesn't**.
- Implementation plan: Save toggle and My Saved move from Phase 2 to Phase 1.

**Rationale:** Matches how the developer wants people to use Elsewhere (inspiration first) while keeping every D5 rule
(published-only, search, filter, sort, pagination) and working without JavaScript. CSS-only masonry adds no dependencies.
Appending blocks avoids layout jumps, and deterministic heights avoid layout shift.

### D-impl-2 — Phase 1 (2026-12-10)
- **Branching:** to avoid waiting on image research and Phase 0 review, `phase-1-explore` was branched from
  `phase-0-foundation` (PR #1 still open). Its PR is opened only **after** the developer merges PR #1, so each PR shows only
  its own phase (no stacked PRs).
- **Phase 0 verification server:** a git worktree of `phase-0-foundation` (in the session scratchpad) serves the exact PR #1
  code on **port 8002**, so the developer's Phase 0 browser checks aren't affected by Phase 1 changes. The developer's own
  `runserver` on port 8000 follows the working folder, which is now the Phase 1 branch.
- **Explore HTMX routing:** one view, three responses. `HX-Target: load-more` → `partials/feed_block.html` (next block + next
  button). Any other HTMX request (chips via `hx-boost`, search/sort form) → `partials/feed.html`. Otherwise the full page.
  `Vary: HX-Request, HX-Target`. Category chips are real links upgraded with `hx-boost`; an out-of-band hidden input keeps the
  search form's `category` in sync after a chip swap.
- **Seed order:** records are created in **reverse** file order, so the file's first record is the newest (top of the feed).
- **Seed numbers:** JSON floats are converted via `str()` before `Decimal`. The validator caught `63.4035` becoming a
  long binary fraction. Updates compare values, not text (`37.3 == 37.300000`).
- **Hero photo:** still the CSS gradient; a licensed local `hero.jpg` is pending (Wikimedia 429 block). See
  `docs/research/seed-images.md`.
- **Coverage on Windows:** this machine's Application Control policy blocks the `coverage.exe` launcher, so the documented
  command is `uv run python -m coverage ...`, which works on every OS. CI is unaffected.
- **Test results (2026-12-10):** 114 tests OK (35 Phase 0 + 79 Phase 1); the first run before the seed fix had 9 errors.
  Ruff clean, `makemigrations --check` clean, `manage.py check` clean, coverage 97%.
- **Known limitations:**
  - 21 of 25 seed images are **Pending** the developer's visual review. Only 4 were viewed by Claude.
  - The hero is a gradient, not a photo.
  - Images are hot-linked from Wikimedia, so the `onerror` placeholder covers outages.
  - Search uses `icontains`, so on SQLite it is accent- and case-sensitive for non-ASCII text (e.g. "Skogafoss" doesn't match
    "Skógafoss").
  - Phase 1 browser checks (1.1–1.17) are **Not run** until the developer reports results.


## D19 — Home redesign: cinematic hero and horizontal collections (developer's Phase 1 visual review)

**Status: DIRECTED by the developer (2026-12-10)** after personally reviewing the Phase 1 interface.
**Visual direction APPROVED by the developer (2026-12-10)** after personally reviewing the implemented homepage: "very
satisfied … exactly what I wanted"; no further major design changes. This approves the **aesthetic only**. The individual
functional browser checks (rows 1.1–1.23) stay Not run until the developer reports each one. This is a meaningful
design redirection. It **supersedes D18's masonry layout**. D18's newest-first order, chips, collapsible Search & sort,
HTMX Load more, and non-JS pagination all stay. It also **supersedes the developer's earlier suggestion of a transparent
navigation bar**. That earlier message never reached Claude's session; the clarification that superseded it did.

**What changed**
- **Hero:** the solid green / green-gradient background is removed. Behind the unchanged heading, description, and search bar,
  full-width destination photos crossfade every **5 s** in a loop (1.6 s fade). Each photo drifts with a slow Ken Burns pan and
  zoom (three CSS variants, 16 s, alternating).
  - A **neutral black overlay** (not green), darkest behind the text, keeps the white text readable; text also has a soft shadow.
  - A discreet **pause/play button** sits in the corner: a real `<button>` with `aria-pressed` = paused. Timers stop while the
    tab is hidden.
  - **Reduced motion:** the slideshow starts paused with no zoom. Pressing play gives crossfades only.
  - **No JS:** the first photo shows, still.
  - Hero size and layout are unchanged: min-height 440px and the same container.
  - The navbar is **unchanged**: green background, logo, links, not transparent.
- **Hero photos:** 8 seed destinations picked for variety: tropical beach (Navagio), snowy mountain (Matterhorn), colorful
  lakes (Moraine, Lake Hillier), waterfalls and forest (Plitvice, Skógafoss), unusual landscapes (Grand Prismatic, Antelope
  Canyon).
  - Photos and credits come from the **destination records**, so attribution has one source: `docs/research/seed-images.md`.
  - The caption shows the current photo's name and credit.
  - Missing or unpublished slugs are skipped. A photo that fails to load removes itself.
- **Home collections** (on the cream section): five horizontal rows. Each row has **independent ‹ › arrow buttons**
  (`aria-controls` its row; `disabled` at the ends; smooth scroll unless reduced motion).
  - Landscape 4:3 cards: about 4 visible at ≥1200px, 3 at ≥992px, 2 at ≥576px, and about 1.2 on phones.
  - Up to 12 cards per row, newest first. Rows overlap on purpose; an empty row is hidden.
  - Without JS the arrows stay hidden, and rows scroll natively (touch, trackpad, Shift+wheel, Tab).
  - Rows:

    | Row | Rule |
    |---|---|
    | Somewhere Warm | `climate = warm` |
    | Somewhere Cold | `climate = cold` |
    | By the Water | beach, lake, waterfall |
    | Views Worth the Trip | mountain, national park |
    | Somewhere Extraordinary | cave, hot spring, landmark |
- **Data:** one additive, optional field, `Destination.climate` (warm / cold / mild / blank). Migration `0002` adds it; the
  admin shows and filters it; `seed_destinations` loads it. The 25 seed places are 10 warm, 9 cold, 6 mild.
  - The other three rows reuse the existing categories, so there was **no backend rewrite**.
  - OpenTripMap imports default to blank climate. They still appear in the category rows once an admin publishes them.
- **Explore page:** keeps search, sort, category chips, HTMX Load more, and `?page=N` pagination. Results render as a
  **landscape card grid** (`.el-grid`, auto-fill, min 230px) instead of masonry. My Saved uses the same grid.
  `Destination.aspect_class` and the `el-ratio-*` classes were removed.

**Unchanged:** auth, saving rules (D4, D11), publish rules, ownership, the HTMX patterns (D18), the image partial with its
`onerror` placeholder (D12), and the cream background.

**Tests (written first; 14 failed before the code, all pass after):**
- **Collections:** membership, order, unpublished excluded, empty row hidden, two arrows per row with `aria-controls`, cap of 12.
- **Hero:** slides come only from published destinations; credits are rendered; the first slide is active without JS; the pause
  control is present, and absent when there are no slides.
- **Climate:** validation and choices.
- **Seed:** loads climate, rejects an invalid climate; every real record has one, with ≥5 warm and ≥5 cold.
- **Explore:** uses the grid, not masonry.

**Known limitations**
- The hero photos are hot-linked 1280px Wikimedia images. They may look slightly soft on very wide screens, and they need the
  network; without it the neutral background shows.
- 6 of the 8 hero photos are still **Pending** the developer's visual review (only Moraine Lake and Plitvice were viewed by
  Claude).
- `elsewhere.js` can't be syntax-checked automatically here (no Node.js). It was reviewed by hand and must be confirmed in the
  browser.

### D-impl-3 — Phase 2 Trips (2026-12-10)
- **Branching:** `phase-2-trips` was branched from `phase-1-explore`, which includes the D19 approval commit. PR #1 is still
  open. The Phase 2 PR is opened only after the Phase 1 PR is merged.
- **Models:** `Itinerary` has a `CheckConstraint` (end ≥ start) and `clean()`. `ItineraryItem` has
  `UniqueConstraint(itinerary, destination)`, a `CheckConstraint` (day ≥ 1 or NULL), and PROTECT on the destination.
  Default ordering is (day NULLS LAST, position, pk). Error messages are user-facing ("This destination is already in this
  trip.", "Day 6 is outside this 5-day trip…").
- **Services** (`trips/services.py`, plain functions):
  - `add_stop`, `set_stop_day`, `move_stop`, and `update_itinerary_dates` each run in `transaction.atomic()`.
  - `move_stop` locks rows with `select_for_update`.
  - `group_stops` builds the day groups for the template.
  - `moved_message` builds the singular or plural D10 message.
- **Add a stop:** a POST from the destination page to `/trips/add-stop/` with `itinerary`, `destination`, and an optional
  `day_number`.
  - The trip is looked up by owner (another user's trip → 404); the destination through `published()` (D11 → 404).
  - Validation errors are shown as messages on the destination page.
  - Non-numeric ids → 404, never 500.
- **HTMX:** move, set-day, and remove return `trips/partials/item_list.html`, which includes an `aria-live` status line.
  Without HTMX they redirect with a message. Trip create, edit, and delete are normal forms.
- **Cut, per the plan:** the "add from saved" shortcut on the trip page, dates on day headings, focus restore after a swap
  (the `aria-live` status is kept), D10 #10 as a view test (the atomicity test is kept at the service level), and per-stop notes
  in the UI (the field exists, admin only).
- **Test results:** 62 new trip tests, written first. The first run failed with import errors, as expected. After the code,
  one test failed because of the test itself: it matched the word "Unscheduled" in hidden help text instead of the heading. The
  test was tightened to match headings.
  - Final: **186 tests OK**, Ruff clean, `makemigrations --check` clean, `check` clean, coverage **97%** (trips 95–97%).
- **Browser checks:** Phase 2 rows 2.4–2.22 are **Not run**.

### D-impl-4 — Phase 3 OpenTripMap import (2026-12-10)
- **Branch:** `phase-3-import`, branched from `phase-2-trips`. Its PR is opened after the Phase 2 PR is merged.
- **No API key was available.** The test fixtures (`importer/tests/fixtures.py`) are **synthesized from `openapi.en.json`**
  and labeled that way, not recorded from live traffic. The live checklist in `docs/research/opentripmap.md` is **still
  pending**. Until it runs, these spec assumptions are unconfirmed: the 401/403/429 behavior, whether `address` exists, and the
  real `kinds` values.
- **Built as designed in D7:**
  - `opentripmap.py` is the only module importing `requests`, with `timeout=5`, a status → exception mapping, and safe
    `user_message`s (never the key or URL). It drops unnamed and malformed radius items.
  - `mapping.py` holds the kinds tables, precedence, field mapping, and an `ImportRejected` error with a reason.
  - `importing.py` does the cached search (600 s, errors not cached) and `import_place`: a duplicate check before the API
    call, `full_clean`, an atomic save, and an IntegrityError treated as a duplicate.
- **Implementation choices:**
  - Coordinates are rounded to 6 decimal places to fit the model.
  - Country is the **2-letter code** from geoname (e.g. "IS"); the admin should write the full name during review, along with
    region.
  - Imported images get a pre-filled credit, "Image via OpenTripMap preview. Verify the license before publishing." (D12).
  - The Import button swaps only its table cell (`hx-target="closest td"`).
  - Search pushes the URL, so results survive reload and Back.
  - A blank `xid` → 400 with no API call.
- **The static isolation check** parses real `import` statements with `ast`. A text search flagged a docstring that mentions
  requests, a false positive, so it was replaced.
- **Cut:** the management-command mirror (optional in D2). The live smoke test (#28) exists but is skipped unless
  `OPENTRIPMAP_LIVE_TESTS=1` and a key is set.
- **Test results:**
  - 44 new importer tests, written first; the first run failed with import errors because the code didn't exist yet.
  - Two test bugs were fixed: the race test recursed into its own patched `save`, and the static check had the docstring false
    positive.
  - Final: **230 tests OK, 1 skipped (live)**. Ruff clean, migrations check clean, `check` clean, coverage **97%**.
- **Browser checks:** rows 3.1–3.12 are **Not run**. 3.3–3.7 and 3.11 need a real API key.

### D-impl-5 — Phase 4 submission docs (2026-12-10)
- README updated: features, demo walkthrough, document links (D1–D19), and image attribution. `docs/deployment.md` added
  (production settings, what real hosting would need, known limitations, and cuts).
- No code changes in Phase 4. The fresh-clone run-through (browser rows 4.1–4.2) is for the developer to perform.


## D20 — Demonstration accounts (amends D14; approved by the developer 2026-12-10)
**Why:** Dr. Dana's instructions require "demonstration account access" in the README. D14 said seeding never creates users.
**Decision (developer-approved):** a **separate, opt-in** command, `create_demo_accounts`. `seed_destinations` still never
creates users.
- **Accounts:**
  - `demo` (regular): 5 saved destinations and a 3-day sample trip starting 30 days after the run date, with stops on Days 1–2
    and one Unscheduled. Stops are added through `trips.services.add_stop`, so the normal validation applies.
  - `demo-staff`: `is_staff`, **not** superuser. It has only `add/change/view_destination`, enough to import and to review and
    publish in the admin.
- **Safety:**
  - Refuses to run unless `DEBUG` is true, so the documented credentials can't be created in production.
  - Never modifies an existing username (password, data, and flags untouched).
  - Idempotent, atomic, and fails before creating anything if the seed data is missing.
- **Credentials** are documented in the README as local-only demo logins: `Explore-Demo-2026!` and `Import-Staff-2026!`. They
  aren't real secrets, and `.env` and real keys stay out of the repo.
- **Tests:** `accounts/tests/test_demo_accounts.py` (creation, sample data, idempotency, no overwrite, needs seed, refuses
  when DEBUG is off, seed still creates no users).

### D-impl-6 — Declared many-to-many relationships (F1, 2026-12-10)
- `Itinerary.destinations = ManyToManyField(Destination, through="ItineraryItem", related_name="itineraries")` and
  `Destination.saved_by = ManyToManyField(User, through="SavedDestination", related_name="saved_places")`.
- **Why:** the core requirement asks for a many-to-many relationship. The junction models already implemented two; declaring
  them makes that explicit and queryable (`trip.destinations`, `user.saved_places`).
- **Migrations** `destinations/0003` and `trips/0002` are **state-only** (`SeparateDatabaseAndState`, no database
  operations). On SQLite, the generated migration would have rebuilt both tables even though no column is added.
  - Verified: `sqlmigrate` emits no SQL, `makemigrations --check` is clean, and the local DB row counts and CHECK/UNIQUE
    constraints are identical before and after `migrate`.
- **Unchanged:** all rows are still created through the junction models (via services and views), so uniqueness, the day
  rules, the published-only rules, and ownership checks are unchanged. Tests: `trips/tests/test_relationships.py`.


## D21 — Flexible itineraries: generated days and a 60-day limit (Phase 5; approved by the developer 2026-12-10)
**Context.** The developer asked whether trips were limited to three days. They weren't: the demo trip is three days long.
But the trip page hid empty days, and trips without dates had no notion of how many days they had.

**Decision.**
- `group_stops` lists **every** day from 1 to `day_count`, including empty days ("Nothing planned yet"). Dated trips show each
  day's date. Unscheduled still comes last and appears only when it has stops (D9 is otherwise unchanged).
- `Itinerary.planned_days` (default 0) gives undated trips their days. `day_count` = the dates' length for dated trips;
  otherwise `max(planned_days, highest day used by a stop)`.
- **Add day** and **Remove last day** apply to undated trips only. Removing refuses if that day has stops, so no stop is
  ever lost. Dated trips change length by editing their dates (D10 still moves stops past the end to Unscheduled, atomically).
- Removing a trip's dates sets `planned_days` to the old length, so no day silently disappears.
- **`MAX_TRIP_DAYS = 60`**, enforced in `Itinerary.clean()` (trip length), a validator plus `CheckConstraint`
  (`planned_days`), and a validator on `ItineraryItem.day_number`.

**Alternatives.** No limit (one typo could render thousands of headings); a calendar view (too large for the deadline).
**Consequences.** Existing trips are unaffected (`planned_days` = 0; dated trips already have a length). Two Phase 2 tests
that asserted "empty days omitted" were updated to the new rule.

## D22 — Traveler Reviews (Phase 5; approved by the developer 2026-12-10)
**Decision.**
- `Review(user, destination, rating 1–5, body ≤ 2000, created_at, updated_at)`.
  - `UniqueConstraint(user, destination)` gives one review per traveler per place.
  - A `CheckConstraint` keeps the rating between 1 and 5.
  - The body is required and stripped in `clean()`.
  - The destination is `PROTECT`, like saves and stops (D11).
- **Reading is public**, with no login needed. The section shows the average (one decimal), the count, and each review's
  username, date ("edited" if changed), star rating (with an `aria-label`), and text (autoescaped).
- **Writing:** create requires login and a **published** destination (the published queryset, as for saves and stops).
  - Edit and delete load only `Review(destination, user=request.user)`. URLs are `/destinations/<slug>/reviews/mine/...`, so
    there is no review id to tamper with, and another user's review is unreachable (404).
  - Delete uses the user's own row, so it works even if the place is later unpublished (D11).
- **HTMX (D7):** create, edit, and delete swap only `#reviews`, with an `aria-live` status. Without JavaScript the forms post
  normally and redirect to `#reviews` (or re-render the full page with errors).
- **Star input:** five real radio buttons styled as stars (keyboard and no-JS friendly, visible focus).
  - Gold `#9a6700`: 4.87:1 on white, 4.52:1 on cream.
  - Sage and sand are used only for backgrounds and borders.
- **Staff moderation** happens in the Django admin only.

**Not built:** photos, likes, replies, sorting, or pagination of reviews (PRD §11).

### D-impl-7 — Phase 5 notes (2026-12-10)
- **Branching:** PR #5 was still open when work started, so `phase-5-enhancements` was branched from `phase-4-submission`. It
  was pushed only after PR #5 was merged.
- **Incident: the developer's local `db.sqlite3` was destroyed by Claude** while creating the branch.
  - **How:** `git checkout main` followed by a fast-forward of the stale local `main` (`dd4d082`, from before `db96c3f`
    stopped tracking the file). Git overwrites ignored files on checkout.
  - **Not recovered:** no backup or shadow copy existed.
  - **Recreated with the developer's approval:** seed data, the demo accounts, and the Tungufoss import, with its English
    description rewritten by Claude. A verified backup is now kept outside the repo.
  - **Rule from the developer:** never delete, overwrite, or reset the local database without explicit approval. Full account
    in PROMPTS 62–63.
- **Test results:** written first; the new modules failed with import errors before the code existed. Final: **293 tests OK,
  1 skipped**. See PR #6 for coverage and checks.

## D23 — Cinematic Dark redesign (Phase 6; approved by the developer 2026-12-10)
**Decision.** Restyle every page in **Cinematic Dark** (colors) on the **Luxury Editorial Refined** layout (structure and
behavior). Templates, CSS, and JavaScript only, plus two read-only views. **No model or migration changes.**

**How the design got here (developer feedback, in order; PROMPTS 64–75):**
1. *Luxury Editorial* prototype (cream, forest, gold serif) and *Cinematic Discovery* prototype (full-bleed photo cards).
   Both live in `docs/prototypes/`.
2. The developer chose a third, **Luxury Editorial Refined** prototype: an editorial layout with Cinematic cards and a
   quick-view pop-up.
3. A standalone **Traveler Experiences** prototype (laurels, rating distribution, review modal) was approved as designed.
4. Final direction: keep the Refined layout and behavior, but use the **Cinematic Dark** palette. Keep all four prototypes
   unchanged as history; the original site is preserved as tag `v1-original-design`.

**Palette and contrast (WCAG 2.2, measured):**

| Token | Hex | Used for | Contrast |
|---|---|---|---|
| Midnight navy | `#0B1019` | page background | white text 19.05:1 |
| Slate | `#141E2D` | panels, cards, modals | white 16.76:1 |
| Muted text | `#A9B4C6` | secondary text | 9.10:1 on navy, 8.00:1 on slate |
| Glacier | `#91B9FF` | links, eyebrows, accents | 9.60:1 on navy, 8.45:1 on slate |
| Electric blue | `#4379ED` | focus rings, bars, glows | white on it is only **4.04:1**, so never behind small text |
| Button blue | `#3567D6` | primary buttons | white 5.17:1 (adjusted shade of electric blue) |
| Gold | `#D8B46A` | stars and laurels (graphics) | 9.67:1 on navy |
| Error | `#FF9B9B` | form errors | 8.31:1 on slate |

**What changed:**
- **Fonts:** Cormorant Garamond (display) and Manrope (text) are vendored under `static/vendor/fonts/` with their OFL
  licenses. No CDN (D6).
- **Theme:** Bootstrap 5.3's dark mode (`data-bs-theme="dark"`) with CSS-variable overrides in `static/css/elsewhere.css`.
- **Navigation:** a glass bar. On home and detail it sits transparent over the photo until the page scrolls.
- **Home:** a full-height rotating hero (crossfade, slow drift, progress ticks, pause/play) with a frosted search:
  **Destination, Experience, Climate.**
- **Climate filter:** Explore gained a tested `?climate=` filter, so all three hero fields work. Invalid values are ignored,
  and the climate is kept in pagination and chip links.
- **Cards:** rounded and full-bleed, with the text inside the photo. Hover lifts the card, deepens its shadow, and zooms the
  photo.
- **Quick view:** clicking a card title opens a quick view, `GET <slug>/quick/`. It is a published-only, read-only HTMX
  partial in a native `<dialog>`.
  - The browser provides the focus trap and Esc.
  - Focus returns to the card on close.
  - Without JavaScript or HTMX, the link opens the full page.
  - **Explore destination** opens the full page.
- **Save sync:** Save controls for the same place (cards, rows, quick view, detail page) stay in step. Each form carries
  `data-save-for`, and JavaScript updates `aria-pressed`, `aria-label`, and the label text after an HTMX swap.
  - A polite toast confirms the change.
  - The server still decides the state (D11).
- **Detail page:**
  - A cinematic hero with the name, place, category, Save, and the photo credit.
  - Two columns: **About this place** and a prominent **Plan your visit** panel (trip, optional day, Add to trip, Create a
    new trip). The columns stack on mobile.
  - Planning only, with no booking or payment (PRD non-goal).
- **Traveler Experiences (amends D22's display only):**
  - Average rating with laurels, gold stars, and the count.
  - A five-row distribution. Each percentage is rounded **independently**, half-up in integer math:
    `(n*200 + total) // (2*total)`. The rows may not sum to exactly 100, and that is intended.
  - Reviewer cards with initials avatars.
  - A review modal with a live character counter.
  - Empty and logged-out states.
  - All numbers come from real `Review` rows in one grouped query.
  - The modal also opens without JavaScript via `?review=new`. Validation errors reopen it.
  - Permissions, validation, and HTMX routes are unchanged.
- **Every page** uses the same page head, panels, buttons, forms, and footer: Saved, Trips, itinerary, trip forms, auth,
  importer, 403, and placeholder.
- **Reduced motion:** turns off drift, lifts, zooms, and entrance animations. The hero starts paused, with Play still
  available.
- **Floating filter menus (refinement requested after the first review, 2026-12-10):** the hero's Experience and Climate
  selects and Explore's Climate and Sort selects open a custom menu instead of the native list. The menu has rounded
  frosted glass, glacier icons per option, and a checkmark on the selected option.
  - The closed controls look exactly as before: the trigger button reuses the select's own classes. The search bar and
    the Explore panel are unchanged.
  - Pattern: the ARIA select-only combobox (`role="combobox"` button, `role="listbox"` menu, `aria-activedescendant`).
    Keyboard: arrows, Home/End, Page Up/Down, Enter or Space, Esc, Tab, and type-ahead.
  - The real `<select>` stays in the form, hidden, and holds the value; choosing an option fires its `change` event, so
    form values and htmx triggers are unchanged. Without JavaScript the native select is shown.
  - Opt-in with `data-el-select`; the trip and importer selects are untouched.
  - Not clipped: the hero clips only its photo layer now, and the open filter bar is raised above later content. The menu
    prefers to open downward, opens upward when cramped, and caps its height to the space available, so it works on
    phones.

**Not changed:** business rules, auth and permissions, the 60-day maximum (D21), the OpenTripMap integration, URLs (one new
read-only URL), and data.

### D-impl-8 — Phase 6 notes (2026-12-10)
- **Worktrees:** `Elsewhere-original` (tag `v1-original-design`, port 8001) and `Elsewhere-phase6` (branch `phase-6-design`,
  port 8002). Both use independent, verified copies of the database. The developer's folder and port 8000 were not touched.
- **Tests first:** `destinations/tests/test_phase6.py` (31 tests) failed with an import error before the code existed.
  - It covers: the climate filter, the hero search, the distribution (zero, one, mixed, thirds, after edit, after delete,
    other destinations excluded), Traveler Experiences states, the quick view (partial, redirect without HTMX, drafts 404,
    saved state), Save variants, and the planning panel (own trips only, no booking words).
  - One Phase 5 test changed its expected text only: "Traveler Reviews" → "Traveler Experiences" and "No reviews yet" →
    "No experiences shared yet".
- **Results:** 330 tests OK (1 skipped, the live API test), coverage 97%, Ruff clean, `check` clean, no migrations.
- **Claude's own checks:** headless Edge screenshots at 1440 px and 500 px. Claude did not perform the developer's browser
  checks; those are rows 6.1–6.12 in `docs/browser-verification.md`.
- **Cut:** none of the requested items.
