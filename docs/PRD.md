# Elsewhere — Product Requirements Document (v1)

**Course:** CIDM 3312 Final Project · **Author:** Deana Abujuma · **Date:** 2026-12-10 · **Due:** 2026-12-10, 11:59 PM
**Status:** Approved design (grill-me complete), revised after the Phase 0 browser review (D18: Pinterest-style Explore).
Detailed rationale: [`decisions.md`](decisions.md) (D1–D18).

## 1. Summary
Elsewhere is a travel-discovery and trip-planning web app. Visitors browse a curated catalog of destinations, from
popular national parks to hidden beaches, waterfalls, hot springs, caves, and unusual landmarks. Registered users save
favorites and build simple day-by-day itineraries. Staff grow the catalog by importing places from the **OpenTripMap API**,
reviewing them, and publishing them. Interactions use **HTMX** for fast in-place updates.

## 2. Goals
1. A reliable, polished app that meets every course requirement **without unnecessary complexity**.
2. Discovery that works even when the external API is down (all browsing is database-backed).
3. Two additional features from the proposal: the **OpenTripMap integration** and **HTMX**.
4. Business rules enforced in the database and forms, and **tested directly**.

**Non-goals (v1):** maps, "near me" and distance search, social login, email verification and password reset,
public hosting, user-submitted destinations, reviews and ratings, sharing trips, drag-and-drop.

## 3. Users and roles
| Role | Can |
|---|---|
| **Visitor** (anonymous) | Explore the feed, browse categories, search, sort, and load more published destinations; view details; sign up or log in |
| **Registered user** | Everything a visitor can do, plus save and unsave destinations (My Saved) and create, edit, and delete their own trips and stops |
| **Staff** | Everything above, plus search OpenTripMap and import drafts; review and publish in Django admin; preview unpublished pages |

Staff status is granted only in Django admin or with `createsuperuser` (D3).

## 4. Functional requirements

### 4.1 Accounts (D3)
- FR-A1: Sign up with username and password; the user is logged in afterward. New users are never staff.
- FR-A2: Log in and log out (logout is POST). No email flows.
- FR-A3: Saved and trip pages require login. Users can access only their own data (others' → 404).

### 4.2 Destinations and discovery (D5, D12, D14)
- FR-D1: A destination has a name, unique slug, one of 9 categories (National Park, Beach, Waterfall, Hot Spring, Mountain,
  Lake, Cave, Landmark, Other), country, optional region, optional climate (warm/cold/mild, D19), description, coordinates, image URL, image credit,
  external URL, source (seed or opentripmap), OpenTripMap `xid` (unique), and a published flag.
- FR-D2: Only **published** destinations are visible to non-staff. Publishing requires a non-blank description.
- FR-D0 (**D19**): **Home** has a cinematic hero: destination photos crossfade every 5 s with a slow pan/zoom, behind the
  unchanged heading, description, and search bar. It has a neutral overlay, a pause/play button, respects reduced motion, and
  shows a photo credit. The green navbar is unchanged. Below, on cream, there are five **horizontal collections**: Somewhere
  Warm, Somewhere Cold, By the Water, Views Worth the Trip, and Somewhere Extraordinary. Each row has independent left/right
  arrows and landscape cards.
- FR-D3 (**revised by D18, layout revised by D19**): **Explore** (`/explore/`) opens directly into a feed of published
  destinations (newest first) shown as a **landscape card grid** (the D18 masonry was replaced by D19). **Category chips** let users explore by category.
  Search (name, region, country, description) and sort (newest, A–Z, Z–A) are secondary, in a collapsible "Search & sort"
  panel, and everything combines. An **HTMX "Load more"** button appends the next 12 without a reload; normal `?page=N` links
  work without JS. Chips, search, and sort push the URL; Load more doesn't.
- FR-D3a: Each card shows a photo, name, country, and Save button; clicking the card opens the detail page. All cards come from
  the database (no hard-coded cards).
- FR-D4: A detail page shows the image (with credit), description, location, category, and external link, plus Save and Add to trip.
- FR-D5: A missing or broken image shows a local placeholder. The homepage hero image is local.
- FR-D6: `manage.py seed_destinations` loads 20–30 curated, licensed destinations: validate everything first,
  create-only by default, and `--update` affects seed records only. It never creates users or secrets.

### 4.3 Saved destinations (D4, D11)
- FR-S1: A heart toggle saves or unsaves, with an HTMX in-place swap and `aria-pressed`. A user can save a destination only once.
- FR-S2: My Saved lists the user's saves. Unpublished entries show "No longer available" (muted, no link) and can still be removed.

### 4.4 Trips (D4, D9, D10, D11)
- FR-T1: CRUD for trips: title, optional start/end dates (end ≥ start), notes.
- FR-T2: Add any published destination as a stop, at most once per trip, with an optional day number
  (1…trip length when both dates are set) and notes.
- FR-T3: Stops are grouped Day 1…N, then Unscheduled. ↑/↓ (HTMX) reorders within a group only. Boundary buttons are disabled,
  and crafted cross-group moves are no-ops.
- FR-T4: Changing a stop's day puts it at the end of the new group.
- FR-T5: Changing the dates so stops fall outside the trip moves those stops to Unscheduled, atomically, with a message
  naming them. Removing dates changes nothing. Day numbers count from the start date.
- FR-T6: Deleting a trip deletes its stops. Destinations referenced by saves or stops can't be deleted (PROTECT).

### 4.5 OpenTripMap import (D2, D7)
- FR-I1: A staff-only page (anonymous → login; non-staff → 403) searches by location, category, and radius (10/50/100 km).
- FR-I2: Flow: `geoname` → `radius` (`format=json`, `limit=20`, `rate=2`, mapped `kinds`). Results render via HTMX, with
  **Import** or **Already Imported** per row.
- FR-I3: Import calls `xid` details, validates (name and coordinates required), maps the fields, and creates an **unpublished
  draft**. Duplicate `xid`s are blocked (view check plus unique constraint; no API call for known `xid`s).
- FR-I4: Errors (missing or invalid key, timeout, connection, 404, 429, 5xx, bad JSON, malformed data) show a friendly message:
  never a 500, never a partial record, never the API key.
- FR-I5: Searches are cached for 10 minutes; errors are not cached. No other page makes network calls.

## 5. Non-functional requirements
| Area | Requirement |
|---|---|
| Reliability | All browsing works with the API down; seed data available offline |
| Accessibility | WCAG AA contrast (verified palette); skip link; landmarks; labels; visible focus; `aria-live` on HTMX regions; keyboard-operable |
| Responsive | Usable at a 375px width; 1/2/3-column card grid |
| Security | Secrets via env vars (`.env` git-ignored); CSRF on all POSTs, including HTMX; ownership checks (404); staff checks (403); old `SECRET_KEY` considered compromised |
| Performance | Live search debounced by 300 ms; paginated queries; images lazy-loaded with fixed aspect ratios |
| Quality | Django `TestCase` suite with direct business-rule tests, ~90% coverage goal; ruff clean; CI green |
| Reproducibility | Fresh clone → README → running app; `uv.lock` committed; Python 3.14, Django 6.1 |
| Licensing | Seed images credited per license; OpenStreetMap/OpenTripMap attribution shown |

## 6. Data model (summary)
```
User 1──* SavedDestination *──1 Destination (PROTECT)
User 1──* Itinerary 1──* ItineraryItem *──1 Destination (PROTECT)
```
Constraints: unique(user, destination); unique(itinerary, destination); end ≥ start; published ⇒ description non-blank;
unique `otm_xid` (NULL allowed); unique slug.

## 7. Key screens
Home (**rotating photo hero** + search + chips + **five horizontal collections**, D19) · **Explore (search, filter, sort, card grid; D18/D19)** · Destination detail · Sign up / Log in · My Saved ·
My Trips · Trip detail (day groups, reorder, add stop) · Trip form · Import (staff) · Django admin (review and publish).
See the prototype: [`../prototype/index.html`](../prototype/index.html).

## 8. Acceptance criteria
v1 is complete when:
1. Every Must item in [`implementation-plan.md`](implementation-plan.md) is merged to `main`.
2. CI is green on `main` (ruff, check, migrations check, tests).
3. The business-rule tests listed in D2–D16 exist and pass.
4. The browser verification log has results for every Must flow, performed by a person.
5. A fresh clone runs by following the README.
6. No secrets are in the repo.

## 9. Risks
See "Remaining blockers and risks" in `decisions.md`: the same-day deadline, the API key not yet registered, the outside-repo
workspace edit, PROMPTS.md status, manual-only browser verification, and seed image licensing time.

## 10. Scope changes (what changed and why)
| Change | When | Why | Record |
|---|---|---|---|
| Explore became a discovery-first feed with search/sort in a collapsible panel; **Save moved from Phase 2 to Phase 1** | After the Phase 0 browser review | The developer wanted browsing to feel like Pinterest, not a search form | D18; PROMPTS 21–22 |
| Home redesigned: rotating photo hero plus five horizontal collections; Explore and My Saved use a landscape grid instead of masonry | After the developer's Phase 1 visual review | The masonry home didn't feel cinematic enough; the developer specified the new design | D19; PROMPTS 26–28 |
| Added optional `Destination.climate` | With D19 | Needed for the Somewhere Warm / Somewhere Cold collections | D19 |
| **Cut:** "add from saved" shortcut on the trip page, dates on day headings, focus restore after reorder (an `aria-live` status is kept), per-stop notes in the UI (admin only) | Phase 2 | The deadline; these were marked Cut in the plan | D-impl-3 |
| **Cut:** import management command | Phase 3 | Optional in D2; the deadline | D-impl-4 |
| OpenTripMap built and tested against the **official spec**, not live traffic | Phase 3 | No API key was available during development | D-impl-4; `docs/research/opentripmap.md` |
| Live OpenTripMap verified with the developer's key (smoke test and a staff import) | End of Phase 3 | A key became available on 2026-12-10 | PROMPTS 55–58 |
| **Added (Phase 5): flexible itineraries.** Dated trips show every day, including empty ones, with dates; undated trips get **Add day / Remove last day**; trips are capped at **60 days** | After PR #5, at the developer's request | Empty days were hidden and undated trips had no day count; the cap stops a typo from rendering thousands of days | D21; PROMPTS 61–62 |
| **Added (Phase 5): Traveler Reviews.** 1–5 stars and text, one review per user per destination, public reading, edit/delete own | After PR #5, at the developer's request | The developer wanted travelers to share experiences and tips | D22; PROMPTS 61–62 |
| **Phase 6: Cinematic Dark redesign.** Every page restyled (dark palette, vendored fonts, glass navigation, rounded photo cards); card **quick view** in an accessible modal; Save sync across repeated cards; two-column detail page with a **Plan your visit** panel; **Traveler Experiences** (laurels, five-bar distribution, review modal); a **climate** filter on Explore and the hero search. No data model changes, no booking | After PR #6, at the developer's request, from three prototypes | The developer wanted the site to feel like an established travel-tech platform, not a starter template | D23; PROMPTS 64–76 |

## 11. Future enhancements (not in v1 scope)
- **Review extras:** photos on reviews, likes/helpful votes, replies, sorting and pagination of reviews. Deliberately left
  out of Phase 5 (D22).
- **Travel Journals / Traveler Stories:** the developer's idea, recorded 2026-12-10. Phase 5's Traveler Reviews are a
  smaller, text-only feature and don't replace this idea.
  - Users share personal experiences, photographs, recommendations, and travel tips tied to destinations, and other users can
    interact with these stories.
  - **Not implemented and not in current scope.** It would need file uploads (media storage), moderation, and new
    ownership rules, and would get its own grill-me and design pass.
