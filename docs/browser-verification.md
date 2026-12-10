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

Environment: Browser/version: **Microsoft Edge 158.0.4370.61 (Official build, 64-bit)**, reported by the developer 2026-12-10 (applies to the checks performed that day) · Server: `uv run --env-file .env manage.py runserver` (port 8002 = PR #1 copy for early checks; port 8000 for the rest)
(PR #1 branch `phase-0-foundation`)

Results for rows marked "User" are **as reported by the developer** after their manual review on 2026-12-10. Claude recorded
them and didn't perform them. Where the report covered only part of a step, the step is split, and the unreported part stays `Not run`.

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 0.1a | Open http://127.0.0.1:8000/ | Themed navbar (forest), cream background | **Pass** | User | "I also like the existing forest-green and cream styling." |
| 0.1b | Scroll to the footer | Footer credits OpenStreetMap contributors and OpenTripMap | **Pass** | User | 2026-12-10, on port 8002 (PR #1 code). "I visually verified that the footer displays the correct OpenStreetMap and OpenTripMap attribution." Screenshot held by the developer. Browser version not yet recorded |
| 0.2a | Open **Sign up** | The password rules are shown | **Pass** | User | "the sign-up page displays the required password rules" |
| 0.2b | Submit sign-up with a weak or invalid password | Form rejects it with errors; no account created | **Pass** | User | "password validation works" |
| 0.2c | Complete sign-up as a new regular user | Account created; redirected and logged in | **Pass** | User | 2026-12-10. "I also created a separate regular user account to test registration, which worked successfully." The port 8002 database shows accounts created through sign-up at 17:10 and 17:13 (usernames `demo`, `demo-staff`, both regular). The planned username `alice` was never created, so the developer's `alice` login attempt failed as expected; this is not an app defect |
| 0.2d | While logged in as a regular user, check the navbar | Log out, My Saved, My Trips shown; **no Import** link | **Pass** | User | 2026-12-10, port 8000, as `demo`. "I confirmed that the regular demo account does not display Import in the navigation bar." |
| 0.3 | Click **Log out** | Logged out; navbar shows Log in / Sign up | **Pass** | User | "logout works" |
| 0.4 | Log in with a wrong password | Error message; still logged out | **Pass** | User | "an incorrect password is rejected" |
| 0.5a | Log in as the staff (superuser) account | Login succeeds | **Pass** | User | "The administrator login works" |
| 0.5b | While logged in as staff, check the navbar and click **Import** | **Import** shown; the import page opens (on port 8000 this is the real Phase 3 import page, not the Phase 0 placeholder) | **Pass** | User | 2026-12-10, port 8000, as superuser `dabujuma`. "The Import link, location field, category selector, radius selector, and Search button are visible." Screenshot held by the developer. The page loads only; the **live API search was not tested**. The `demo-staff` account's access is still unverified. Reconfirmed after the 403 investigation: "When logged in as dabujuma, the Import link appears and successfully opens the Import from OpenTripMap page, including the Location, Category, and Radius fields." |
| 0.5c | Logged in as `demo` (regular), go directly to http://127.0.0.1:8000/import/ | **403 Forbidden** | **Pass** | User | 2026-12-10, port 8000 (Group B1). "While logged in as demo, directly accessing /import/ returns 403 Forbidden." |
| 0.6 | Keyboard: press Tab from the top of the page | First stop is "Skip to main content"; focus ring visible on every link and button | **Pass** (User retest) | User | 2026-12-10, port 8000, home page retest: skip link appears on Tab; Enter activates it; focus bypasses the navbar; focused buttons and links have visible outlines; search is operable without a mouse. **History:** the first B3 attempt was reported as a partial **Fail** ("the subsequent keyboard navigation did not work as expected"); no code was changed between the two attempts. Known minor issue: the home page has 107 tab stops because each collection card is 2 stops, which may be tedious for keyboard users (not fixed; the developer chose no further changes) |
| 0.7 | 375px viewport | Navbar collapses to a hamburger; menu opens with Enter/Space; no page-wide horizontal scroll | **Pass** | User | 2026-12-10, port 8000, Edge 158. "Verified the mobile layout at exactly 375px, the hamburger menu opens and displays its links, and there is no page-wide horizontal scrolling." History: Group C2 was Partial (only the preview and ☰ seen) |
| 0.8 | DevTools → Network, reload | Bootstrap and HTMX load from `/static/vendor/`; **no CDN requests** | **Pass** | User | 2026-12-10, port 8000, Edge 158. "Verified that HTMX loads from http://127.0.0.1:8000/static/vendor/htmx.min.js with status 200 OK. Filtering the Network panel for cdn returned no requests." History: Group C3 was Partial |

## Phase 1 — Destinations, Explore feed, and saving (D18)

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 1.1 | Home page | Green navbar unchanged (not transparent); hero heading, description, and search bar stay put; chips; **five collections** in order: Somewhere Warm, Somewhere Cold, By the Water, Views Worth the Trip, Somewhere Extraordinary; "Explore all" (D19) | **Pass** | User | 2026-12-10, port 8000, Edge 158, logged out (Group D). D1: navbar remains solid green; heading and search box stationary; all five collections appear in the correct order |
| 1.2 | Click **Explore** in the navbar | Results show **immediately** (no search needed) as a grid of landscape cards; each card has a photo, name, country, Save (D19) | **Pass** | User | 2026-12-10, port 8000, Edge 158.0.4370.61 (Group E). E1: cards appear immediately with photo, name, country, and Save button |
| 1.3 | Resize the window, or check at 1200px+, ~1000px, ~600px, and 375px | Collections show about 4 / 3 / 2 / 1.2 cards across; the Explore grid reflows; no page-wide horizontal scroll at 375px | **Pass** | User | 2026-12-10, port 8000, Edge 158, logged out (Group D). D4: collections show about 4 / 3 / 2 cards at 1200 / 1000 / 600 px. 375px with no page-wide scroll is covered by 0.7. **Not checked:** Explore grid reflow and ~1.2 collection cards at 375px. **Completed** 2026-12-10, port 8000, Edge 158.0.4370.61 (Group E). E0c: at 375px each home row shows about one card and part of the next. E1: Explore grid adjusts between 1200px and 600px. Now fully passed |
| 1.4 | Click **Load more** | 12 more cards appear below **without a reload** (Network: XHR with `HX-Request`); cards already on screen don't move; **URL unchanged** | **Pass** | User | 2026-12-10, port 8000, Edge 158.0.4370.61 (Group E). E2: Load more adds 12 cards; no page reload; address unchanged |
| 1.5 | Keep clicking Load more to the end | An end message replaces the button | **Pass** | User | 2026-12-10, port 8000, Edge 158.0.4370.61 (Group E). E2: continuing to the end, an end message replaces the button |
| 1.6 | **No JS:** DevTools → Settings → Debugger → *Disable JavaScript*, reload Explore, click Load more | Page 2 loads as a full page with **Previous / Page 2 of N / Next** links | **Partial** | User | **Not verified in the browser.** 2026-12-10, Edge 158: the DevTools "Disable JavaScript" setting became unchecked after refreshing, so the fallback could not be tested. **Claude's HTTP check (not a browser check):** Load more is a real link (`href="?page=2"` plus `hx-get`); a plain GET of `?page=2` returns a full page (200) with "← Previous", "Page 2 of 3", and a Load more link to `?page=3`. Note: on page 2 the forward link is that **Load more** link; there is no separate "Next" label in the pagination bar. **Browser result (User, 2026-12-10, Edge 158):** "I successfully accessed page two directly and navigated back to page one, where the Load more button appeared again." **Not verified:** Load more with JavaScript actually disabled (Edge setting could not be applied reliably) |
| 1.7 | Click the **Beaches** chip | Feed filters **without a reload**; URL becomes `?category=beach`; the chip is highlighted | **Pass** | User | 2026-12-10, port 8000, Edge 158.0.4370.61 (Group E). E3: Beaches filters without a reload; address contains ?category=beach; chip highlighted |
| 1.8 | Open **Search & sort**, type "falls", choose Z–A | Feed updates; URL includes `q` and `sort`; the panel stays open on reload | **Pass** | User | 2026-12-10, port 8000, Edge 158.0.4370.61 (Group E). E4: "falls" + Z–A; address contains q and sort; Search & sort panel stays open after refresh |
| 1.9 | Press **Back** twice, then **Forward** | Back restores the previous filter states, then the unfiltered feed; Forward re-applies them | **Pass** | User | 2026-12-10, port 8000, Edge 158.0.4370.61 (Group E). E5: Back twice then Forward; previous filters restored in order |
| 1.10 | Search "zzzz" | Friendly empty-state message | **Pass** | User | 2026-12-10, port 8000, Edge 158.0.4370.61 (Group E). E6: "zzzz" shows a friendly nothing-found message |
| 1.11 | Click a card (anywhere except Save) | Opens the detail page: large image, description, location, image credit, external link | **Pass** | User | 2026-12-10, port 8000, Edge 158.0.4370.61 (Group E). E7: large image, description, location, photo credit, and external link appear |
| 1.12 | **Image failure:** in admin, set one destination's image URL to `https://upload.wikimedia.org/does-not-exist.jpg`; view it on Explore and its detail page | **Local placeholder**, no broken-image icon | **Pass** | User | 2026-12-10, port 8000, Edge 158 (Group G2), on Antelope Canyon: "G1 and G2 passed during my manual browser verification." Claude then confirmed the original image URL was restored exactly (Wikimedia `USA_Antelope-Canyon.jpg`) |
| 1.13 | **Host blocked:** DevTools → Network request blocking → add `upload.wikimedia.org`, reload Home | Hero falls back to a neutral dark background with readable text and a working search; cards show placeholders (D19) | **Not verified** | User | 2026-12-10, Edge 158: "the browser request-blocking rule did not successfully block the images", so the fallback was not observed. Automated coverage only: the image `onerror` placeholder markup is tested (the hero fallback is not); behavior in a browser with the host blocked is unverified (known limitation) |
| 1.14 | Logged out, click **Save** on a card | Goes to log in; after logging in, returns to the page | **Pass** | User | 2026-12-10, port 8000, Edge 158.0.4370.61 (Group E). E8: logged out, Save redirects to login; after logging in as demo, returns to the previous page |
| 1.15 | As `alice`, click **Save** on a card, then open **My Saved**, then click Save again there | Heart fills **without a reload** and the URL doesn't change; the card appears in My Saved; unsaving removes it | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` instead of `alice` (Group F). F1: Save on Antelope Canyon fills the heart without reloading or changing the URL; it appears in My Saved; clicking Save again there removes it |
| 1.16 | Keyboard-only on Explore | Tab: chip → … → card link → Save → next card; Enter opens the card; Space/Enter toggles Save; Load more works; focus visible | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` instead of `alice` (Group F). F2: Tab moves between destination links and Save buttons; Enter opens a destination; Space/Enter toggles Save; Tab + Enter activates Load more. Visible focus was confirmed separately in 0.6; chips-first order not separately reported |
| 1.17 | As a non-staff user, visit an unpublished destination URL | 404 page | **Pass** | User | 2026-12-10, port 8000, Edge 158 (Group G1). Antelope Canyon unpublished in admin by `dabujuma`; as `demo` its page returned **404 Not Found**. As `dabujuma` (staff) the page showed the yellow draft warning that it is not visible to the public. Afterwards Claude found the record still unpublished (`is_published=0`) and asked the developer to re-publish it. **Re-checked by Claude after the developer re-published it:** `is_published=1`, logged-out detail page 200, shown in Explore search |
| 1.18 | **Hero slideshow:** watch the home hero for ~20 s | Photos of varied scenery **crossfade every ~5 s** (no abrupt cuts) and slowly pan/zoom; **no green tint**; heading, description, and search bar don't move; the caption shows the place and photo credit | **Pass** | User | 2026-12-10, port 8000, Edge 158, logged out (Group D). D1: photos change about every 5 s, slowly zoom and crossfade, no green tint; heading and search box stationary. **Not reported:** the caption showing the place and photo credit. **Completed** 2026-12-10, port 8000, Edge 158.0.4370.61 (Group E). E0a: each rotating photo displays the destination name and photo credit. Now fully passed |
| 1.19 | Read the hero text over several photos | White text stays readable on every photo (neutral dark overlay) | **Pass** | User | 2026-12-10, port 8000, Edge 158, logged out (Group D). D1: "White text remains readable." |
| 1.20 | Tab to the round **pause** button (bottom-right of the hero), press Enter, then press it again | Visible focus; it pauses (motion and rotation stop; icon becomes ▶), then resumes | **Pass** | User | 2026-12-10, port 8000, Edge 158, logged out (Group D). D2: Tab reaches the round pause button; Enter pauses and shows the play icon; Enter again resumes |
| 1.21 | **Reduced motion:** turn on *Reduce motion* (Windows: Settings → Accessibility → Visual effects → Animation effects **Off**), reload Home | Hero starts **paused** with no zoom; pressing play crossfades without pan/zoom | **Not verified** (incomplete) | User | 2026-12-10, Edge 158: "G5 was not fully verified." Reduced-motion behavior is unverified in the browser (known limitation) |
| 1.22 | **Collection arrows:** in two different rows, click ›, then ‹ | Only that row scrolls; ‹ is disabled at the start, › at the end; keyboard Tab and Enter work on the arrows | **Pass** | User | 2026-12-10, port 8000, Edge 158, logged out (Group D). D3: › and ‹ work in two different collections; only the selected collection moves; arrows disabled at the beginning and end. **Not reported:** operating the arrows with keyboard Tab/Enter. **Completed** 2026-12-10, port 8000, Edge 158.0.4370.61 (Group E). E0b: Tab to a collection's right arrow, Enter scrolls the row (keyboard part now verified) |
| 1.23 | Use the hero search: type "falls" and press Search | Explore opens with `?q=falls` and the matching results | **Pass** | User | 2026-12-10, port 8000, Edge 158, logged out (Group D). D5: searching "falls" opens Explore with ?q=falls; results match the search |

## Phase 2 — Trips

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 2.1–2.3 | *(moved to Phase 1 rows 1.14–1.15 by D18)* | | | | |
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
| 2.18 | As `alice`, open a destination page (e.g. Skógafoss), choose a trip, day 1, and click **Add** | Message "Added … to … (Day 1)"; the stop appears on the trip page | Not run | | |
| 2.19 | On the trip page, click **Remove** on a stop | Stop disappears **without a reload**; the status line says "Removed …" | Not run | | |
| 2.20 | Edit the trip title and notes | Saved; message "Trip updated." | Not run | | |
| 2.21 | Delete a trip (confirm page → **Delete trip**) | Back on My Trips; the trip is gone; destinations still exist | Not run | | |
| 2.22 | Check that Phase 1 still works: Home hero and collections, Explore, Save, My Saved | Unchanged from the approved D19 design | Not run | | |

## Phase 3 — OpenTripMap import

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 3.1 | As a regular user, visit `/import/` | 403 page | **Pass** | User | Same check as 0.5c, performed as `demo` (regular) instead of `alice`, 2026-12-10, port 8000 |
| 3.2 | Logged out, visit `/import/` | Redirected to log in with `?next=/import/` | **Pass** (User retest) | User | 2026-12-10, port 8000, Group C1: "After logging out, accessing the same URL redirects to the login page." **History:** first attempt (Group B2) reported **Fail** (403 while believed logged out). Likely cause: the bare default 403 page had no Log out button, so the session stayed `demo`; `templates/403.html` added (commit `8347497`). **Observation:** in C1 the developer still saw the **generic** 403 page. Cause verified by Claude: the developer's two `runserver` processes on 8000 started before `403.html` existed. The dev server caches a missing template, and its reloader ignores newly created files. A fresh server on port 8003 (same code) served the custom page ("You're signed in as demo", status 403). **Restart the server, then re-check the custom 403 page** |
| 3.2a | Logged in as a regular user, visit `/import/` | **Custom** 403 page: "Access denied (403)", "You're signed in as …", Log out button, site navbar | **Pass** (User browser verification, after stale server stopped) | User | 2026-12-10, port 8000, Edge: logged out → redirected to `/accounts/login/?next=/import/` (Pass); as `demo` → **generic** 403 page. **Claude's investigation (direct, not a browser check):** two processes listen on 8000, PID 23028 (started 11:05, before `403.html` was created at 11:50) and PID 15340 (started 12:11). 10 of 10 requests as `demo` were answered by the old process: status 403, generic page. A fresh server on the same code (port 8003) served the custom page. Template settings are correct (`DIRS=[BASE_DIR/'templates']`, no `handler403` override). **Action:** stop PID 23028, then re-check. **Update (Claude, HTTP check, not a browser check):** at the developer's request Claude stopped PIDs 23028 and 11340; only PID 15340 listens on 8000. As `demo`, 10 of 10 requests returned status 403 with the custom page ("Access denied (403)", "You're signed in as demo", Log out button, site navbar); anonymous → 302 to `/accounts/login/?next=/import/`. Browser confirmation of the custom page still pending. **Browser result (User, 2026-12-10, port 8000, Edge 158):** "After the stale server was stopped, I refreshed /import/ while logged in as demo. The customized Access denied (403) page appears correctly, identifies my account as demo, explains the staff-only restriction, and displays the Log out and Back to Elsewhere buttons. The normal navbar is preserved." History above kept: first seen as the generic page (stale server) |
| 3.3 | As staff: location "Reykjavik", category Waterfall, radius 50 km, Search | Results appear **without a reload** (one XHR); names, categories, distances | Not run | | |
| 3.4 | Click **Import** on one result | The row changes to "Imported – review in admin" **without a reload** | Not run | | |
| 3.5 | Search again | The same place shows **"Already Imported"**, with no button | Not run | | |
| 3.6 | Public Explore feed | The imported draft is **not** visible | Not run | | |
| 3.7 | In admin, add a description and credit, then publish | Visible on Explore; detail shows OpenStreetMap/OpenTripMap attribution | Not run | | |
| 3.8 | In admin, clear the description of a published place and save | Validation error; not saved | Not run | | |
| 3.9 | **API error:** set `OPENTRIPMAP_API_KEY=invalid` in `.env`, restart, search | Friendly "key missing or invalid" message; no crash | Not run | | |
| 3.10 | **Offline:** DevTools can't block server-side calls, so disconnect Wi-Fi (or unset the key), then search | Friendly "unavailable" / "not configured" message; Explore still works | Not run | | |
| 3.11 | Search for "qwxzzy" | "Location not found" message | Not run | | |
| 3.12 | Keyboard-only and 375px on the import page | Operable; results readable | Not run | | |

## Phase 4 — Final regression (fresh clone)

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 4.1 | Fresh clone → follow the README exactly | App runs; seed loads 20–30 destinations | Not run | | |
| 4.2 | Repeat the key flows: 1.2, 1.4, 1.12, 1.15, 2.9, 2.12, 3.4, 3.5, 3.9 | As above | Not run | | |
| 4.3 | Log in with the README demo accounts (`demo`, `demo-staff`) | Both log in | **Pass** (authentication only) | User | 2026-12-10. "I successfully logged in using both the demo and demo-staff accounts." The server wasn't stated. **Staff access is NOT verified:** on port 8002 `demo-staff` is a regular account created through sign-up; the staff demo account exists only on port 8000 |
