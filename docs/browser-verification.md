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
| 2.4 | Create a trip "Iceland" Jun 1–5 | Trip page with no stops | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P1: trip created with valid dates; trip page shows its days |
| 2.5 | Try end date before start date | Form error; nothing saved | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P1: end date before start date rejected with an error; nothing saved |
| 2.6 | Add 3 destinations to Day 1 and 1 with no day | "Day 1" group with 3 stops; "Unscheduled" group last | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P2: two stops on Day 1 and one Unscheduled |
| 2.7 | Add the same destination again | Error: already in this trip | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P2: adding the same destination again shows a message; no duplicate |
| 2.8 | Day 6 on a 5-day trip | Error: outside trip dates | Not run (skipped) | | Deliberately skipped on 2026-12-10 to meet the deadline (edge case or recheck); covered by automated tests only |
| 2.9 | Click ↓ on the first Day 1 stop | Swaps with the second **without a reload**; the status message announces the move | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P3: ↓ swaps the two Day 1 stops without a page reload |
| 2.10 | Check button states | First stop ↑ disabled; last ↓ disabled; single-stop group both disabled | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P3: boundary ↑/↓ buttons disabled |
| 2.11 | Change a stop to Day 2 | It moves to the end of Day 2 | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P3: setting the Unscheduled stop to Day 2 moves it under Day 2 |
| 2.12 | Edit the trip to Jun 1–1 (1 day) with a stop on Day 2 | Saved; message names the stop moved to Unscheduled | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P4: shortening the trip to 1 day moved the Day 2 stop to Unscheduled with a message |
| 2.13 | Remove the dates | Day numbers unchanged | Not run (skipped) | | Deliberately skipped on 2026-12-10 to meet the deadline (edge case or recheck); covered by automated tests only |
| 2.14 | As `bob`, open `alice`'s trip URL | 404 | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P6: as `demo-staff`, opening `demo`'s trip /trips/1/ returned **404 Not Found** (performed with demo-staff/demo instead of bob/alice) |
| 2.15 | As staff in admin, unpublish a destination `alice` saved; view as `alice` | Muted card, "No longer available," no link, Remove works | Not run (skipped) | | Deliberately skipped on 2026-12-10 to meet the deadline (edge case or recheck); covered by automated tests only |
| 2.16 | Keyboard-only: heart toggle and ↑/↓ | Operable; focus stays near the moved stop | Not run (skipped) | | Deliberately skipped on 2026-12-10 to meet the deadline (edge case or recheck); covered by automated tests only |
| 2.17 | 375px viewport on My Saved and the trip page | Readable; buttons large enough to tap | Not run (skipped) | | Deliberately skipped on 2026-12-10 to meet the deadline (edge case or recheck); covered by automated tests only |
| 2.18 | As `alice`, open a destination page (e.g. Skógafoss), choose a trip, day 1, and click **Add** | Message "Added … to … (Day 1)"; the stop appears on the trip page | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P2: destinations added to the trip from their detail pages |
| 2.19 | On the trip page, click **Remove** on a stop | Stop disappears **without a reload**; the status line says "Removed …" | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P5: Remove deletes a stop |
| 2.20 | Edit the trip title and notes | Saved; message "Trip updated." | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P5: trip title edited |
| 2.21 | Delete a trip (confirm page → **Delete trip**) | Back on My Trips; the trip is gone; destinations still exist | **Pass** | User | 2026-12-10, port 8000, Edge 158, as `demo` (the developer reported "P1–P6 passed"). P5: trip deleted through the confirmation page |
| 2.22 | Check that Phase 1 still works: Home hero and collections, Explore, Save, My Saved | Unchanged from the approved D19 design | Not run (skipped) | | Deliberately skipped on 2026-12-10 to meet the deadline (edge case or recheck); covered by automated tests only |

## Phase 3 — OpenTripMap import

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 3.1 | As a regular user, visit `/import/` | 403 page | **Pass** | User | Same check as 0.5c, performed as `demo` (regular) instead of `alice`, 2026-12-10, port 8000 |
| 3.2 | Logged out, visit `/import/` | Redirected to log in with `?next=/import/` | **Pass** (User retest) | User | 2026-12-10, port 8000, Group C1: "After logging out, accessing the same URL redirects to the login page." **History:** first attempt (Group B2) reported **Fail** (403 while believed logged out). Likely cause: the bare default 403 page had no Log out button, so the session stayed `demo`; `templates/403.html` added (commit `8347497`). **Observation:** in C1 the developer still saw the **generic** 403 page. Cause verified by Claude: the developer's two `runserver` processes on 8000 started before `403.html` existed. The dev server caches a missing template, and its reloader ignores newly created files. A fresh server on port 8003 (same code) served the custom page ("You're signed in as demo", status 403). **Restart the server, then re-check the custom 403 page** |
| 3.2a | Logged in as a regular user, visit `/import/` | **Custom** 403 page: "Access denied (403)", "You're signed in as …", Log out button, site navbar | **Pass** (User browser verification, after stale server stopped) | User | 2026-12-10, port 8000, Edge: logged out → redirected to `/accounts/login/?next=/import/` (Pass); as `demo` → **generic** 403 page. **Claude's investigation (direct, not a browser check):** two processes listen on 8000, PID 23028 (started 11:05, before `403.html` was created at 11:50) and PID 15340 (started 12:11). 10 of 10 requests as `demo` were answered by the old process: status 403, generic page. A fresh server on the same code (port 8003) served the custom page. Template settings are correct (`DIRS=[BASE_DIR/'templates']`, no `handler403` override). **Action:** stop PID 23028, then re-check. **Update (Claude, HTTP check, not a browser check):** at the developer's request Claude stopped PIDs 23028 and 11340; only PID 15340 listens on 8000. As `demo`, 10 of 10 requests returned status 403 with the custom page ("Access denied (403)", "You're signed in as demo", Log out button, site navbar); anonymous → 302 to `/accounts/login/?next=/import/`. Browser confirmation of the custom page still pending. **Browser result (User, 2026-12-10, port 8000, Edge 158):** "After the stale server was stopped, I refreshed /import/ while logged in as demo. The customized Access denied (403) page appears correctly, identifies my account as demo, explains the staff-only restriction, and displays the Log out and Back to Elsewhere buttons. The normal navbar is preserved." History above kept: first seen as the generic page (stale server) |
| 3.3 | As staff: location "Reykjavik", category Waterfall, radius 50 km, Search | Results appear **without a reload** (one XHR); names, categories, distances | **Pass** | User | 2026-12-10, port 8000, Edge 158, live OpenTripMap key (developer reported "Q1–Q5 worked successfully"). Q1: staff search Reykjavik / waterfall / 50 km returned results |
| 3.4 | Click **Import** on one result | The row changes to "Imported – review in admin" **without a reload** | **Pass** | User | 2026-12-10, port 8000, Edge 158, live OpenTripMap key (developer reported "Q1–Q5 worked successfully"). Q2: Tungufoss imported |
| 3.5 | Search again | The same place shows **"Already Imported"**, with no button | **Pass** | User | 2026-12-10, port 8000, Edge 158, live OpenTripMap key (developer reported "Q1–Q5 worked successfully"). Q2: searching again showed it as already imported |
| 3.6 | Public Explore feed | The imported draft is **not** visible | **Pass** | User | 2026-12-10, port 8000, Edge 158, live OpenTripMap key (developer reported "Q1–Q5 worked successfully"). Q3: the imported draft was not visible publicly before publishing |
| 3.7 | In admin, add a description and credit, then publish | Visible on Explore; detail shows OpenStreetMap/OpenTripMap attribution | **Pass** | User | 2026-12-10, port 8000, Edge 158, live OpenTripMap key (developer reported "Q1–Q5 worked successfully"). Q4: Tungufoss reviewed in admin, given a photo and country name (Iceland), and published; it appears on Explore and automatically in the By the Water collection. **Claude's HTTP check:** the detail page (200) shows the OpenStreetMap contributors and OpenTripMap attribution, and the photo URL returns an image. **However, `image_credit` is empty**, so no photo credit is shown on the detail page; the credit needs to be added from the file's Wikimedia Commons page. **Credit added by the developer and re-checked by Claude:** the detail page now shows "Photo: Bromr, CC BY-SA 4.0, via Wikimedia Commons" with the license link |
| 3.8 | In admin, clear the description of a published place and save | Validation error; not saved | Not run (skipped) | | Deliberately skipped on 2026-12-10 to meet the deadline; covered by automated tests only (keyboard and 375px were checked on other pages in 0.6/0.7) |
| 3.9 | **API error:** set `OPENTRIPMAP_API_KEY=invalid` in `.env`, restart, search | Friendly "key missing or invalid" message; no crash | Not run (skipped) | | Deliberately skipped on 2026-12-10 to meet the deadline; covered by automated tests only (keyboard and 375px were checked on other pages in 0.6/0.7) |
| 3.10 | **Offline:** DevTools can't block server-side calls, so disconnect Wi-Fi (or unset the key), then search | Friendly "unavailable" / "not configured" message; Explore still works | Not run (skipped) | | Deliberately skipped on 2026-12-10 to meet the deadline; covered by automated tests only (keyboard and 375px were checked on other pages in 0.6/0.7) |
| 3.11 | Search for "qwxzzy" | "Location not found" message | **Pass** | User | 2026-12-10, port 8000, Edge 158, live OpenTripMap key (developer reported "Q1–Q5 worked successfully"). Q5: searching "qwxzzy" returned the friendly Location not found message |
| 3.12 | Keyboard-only and 375px on the import page | Operable; results readable | Not run (skipped) | | Deliberately skipped on 2026-12-10 to meet the deadline; covered by automated tests only (keyboard and 375px were checked on other pages in 0.6/0.7) |

## Phase 4 — Final regression (fresh clone)

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 4.1 | Fresh clone → follow the README exactly | App runs; seed loads 20–30 destinations | **Pass** | User | **Developer's fresh clone, 2026-12-10:** `git clone --branch phase-6-design` into a separate folder (`Elsewhere-freshclone`), own `.env` and database; dependencies installed (`uv sync`), all migrations applied, **25 destinations seeded**, both demo accounts created, `manage.py test` ran **332 tests (331 passed, 1 skipped)**, and the site launched on port 8003. Earlier, separate automated run by Claude (not a developer check): 2026-12-10, Claude's automated run: `git clone` of `phase-4-submission` into a temp folder (no `.env`, `db.sqlite3`, `.coverage`, or `__pycache__` tracked) → `uv sync` → copy `.env.example`, generate `DJANGO_SECRET_KEY` → `migrate` → `seed_destinations` (Created 25) → `create_demo_accounts` (both created) → `manage.py test` **243 OK, 1 skipped** → `runserver` on a temp port: Home, Explore, login, and `/static/vendor/htmx.min.js` returned 200; `demo` logged in and My Trips listed "Iceland Ring Road (demo)". `createsuperuser` was skipped (interactive). Temp folder deleted afterwards |
| 4.2 | Repeat the key flows: 1.2, 1.4, 1.12, 1.15, 2.9, 2.12, 3.4, 3.5, 3.9 | As above | **Partial** | User | **Fresh-clone verification (developer, 2026-12-10, port 8003):** 1.2 (Explore) and 1.4 (Load more) passed. **Not repeated on the fresh clone** (the developer's decision): 1.12, 1.15, 2.9, 2.12, 3.4, and 3.5 were verified earlier during development on port 8000 (Pass, User; see those rows). 3.9 was not run in either setting; it is covered by automated tests only. |
| 4.3 | Log in with the README demo accounts (`demo`, `demo-staff`) | Both log in | **Pass** (authentication only) | User | 2026-12-10. "I successfully logged in using both the demo and demo-staff accounts." The server wasn't stated. **Staff access is NOT verified:** on port 8002 `demo-staff` is a regular account created through sign-up; the staff demo account exists only on port 8000 |


## Phase 5 — Flexible itineraries and Traveler Reviews (D21, D22)

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 5.1 | As `demo`, open **My Trips → Iceland Ring Road (demo)** | Day 1–3 each with a date; empty Day 3 says "Nothing planned yet"; Unscheduled last | Pass | User | Retest after Ctrl+F5 (2026-12-10): Pass. Earlier report: "Day 3 still appears to be the maximum" (investigation below; no code defect found). |
| 5.2 | Edit the trip's end date to make it 10 days, save | Days 1–10 listed; existing stops stay on their days | Pass | User | Retest (2026-12-10): Pass, extending and shortening. |
| 5.3 | Create an undated trip; click **+ Add day** twice, then **Remove last day** | Day 1 and Day 2 appear without a page reload, then Day 2 is removed | Pass | User | Retest (2026-12-10): Pass. |
| 5.4 | Try a trip longer than 60 days | A friendly error mentioning 60 days; nothing saved | Pass | User | Confirmed by the developer (2026-12-10). |
| 5.5 | Logged out, open a destination page and scroll to **Traveler Reviews** | Section visible with empty state or reviews; a **Log in** link to write one; no form | Pass | User | Confirmed by the developer (2026-12-10). |
| 5.6 | As `demo`, pick 4 stars with the keyboard (Tab, arrow keys), write a tip, **Post review** | Review appears without a page reload; average and "1 review" shown; visible focus on stars | Pass | User | Confirmed by the developer (2026-12-10). |
| 5.7 | **Edit** the review (change stars and text), then **Delete** it (confirm) | Changes saved in place; after delete the empty state returns | Pass | User | Confirmed by the developer (2026-12-10). |
| 5.8 | As `demo-staff` (InPrivate), view the same page | `demo`'s review shows with **no** Edit/Delete; a form to write their own | Pass | User | Confirmed by the developer (2026-12-10). |

**Investigation of "Day 3 still appears to be the maximum" (Claude, 2026-12-10, no browser):**
- **Port 8000 runs the Phase 5 code.** The listener (PID 6632) serves the Traveler Reviews markup and the new add-day URL.
  Two older `runserver` processes (PIDs 17776 and 3332, started 5:05 PM) also exist but aren't listening on 8000.
- **Your data is correct.** A read-only look at `db.sqlite3` shows "Iceland Ring Road (demo)" with dates Feb 24 to Mar 24,
  2027, and the undated "someday" trip with 1 planned day.
- **The current code shows every day.** Rendering the demo trip page from a *copy* of the database lists Day 1 to Day 29, with
  "Nothing planned yet" on the 27 empty days. The stop day inputs allow up to 29, and the Add-to-trip Day field has no
  maximum.
- **No hard-coded three-day limit** exists in `trips/` or the templates. The only day limits are the trip's own length
  (dated trips, D10) and 60 (D21).
- **Regression tests added:** `ExtendTripRegressionTests` (6 tests) follows these steps through the real views:
  - extend a 3-day trip to 10 days, then check Day 10 is listed, the day inputs allow 10, and Add-to-trip accepts Day 10;
  - check that Day 4 on a 3-day trip gets the clear "outside this 3-day trip" message;
  - check that the Add-to-trip field has no fixed maximum;
  - check that an undated trip grows to 5 days and shrinks back.

  All pass, and the full suite passes (299 tests, 1 skipped).
- **Conclusion:** no code defect reproduced. Likely causes:
  - the page was viewed **before** the end date was saved (a 3-day trip correctly refuses Day 4); or
  - a cached page was shown.

  The developer retested 5.1–5.3 after a hard refresh (Ctrl+F5); all passed.

## Phase 6 — Cinematic Dark redesign (D23)

Run on **http://127.0.0.1:8002/** (the `Elsewhere-phase6` worktree with its own copy of the database). The original design is at http://127.0.0.1:8001/ for comparison. Claude's headless screenshots are **not** recorded as results here.

| # | Steps | Expected | Result | By | Notes |
|---|---|---|---|---|---|
| 6.1 | Open **http://127.0.0.1:8002/** at desktop width | Full-height photo hero; transparent nav turns to glass on scroll; photos crossfade with progress ticks; credit updates; pause/play works | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.2 | Hero search: type `ice`, pick **Waterfall** and **Cold**, **Search** | Explore opens filtered by all three; the climate select shows Cold; chips and Load more keep the filters | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.3 | On Explore, press **Tab** to a card title and **Enter** | Quick view opens with photo, facts, and description; focus is inside; Tab stays in the dialog; **Esc** closes it and focus returns to the card | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.4 | In the quick view (as `demo`), click **Save**, then close | The pill shows Saved, a toast appears, and the card's heart is filled too, without reloading | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.5 | In the quick view, click **Explore destination** | The full destination page opens | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.6 | Destination page as `demo`: use **Plan your visit** to add the place to a trip on a day | Added; the trip shows it on that day; **Create a new trip** opens the trip form | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.7 | Scroll to **Traveler Experiences** on a place with reviews | Average with laurels and gold stars; count; five bars whose percentages match the reviews | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.8 | As `demo` on a place you haven't reviewed: **Write a review**, submit with no stars, then with stars and text | The modal opens; the error shows inside the modal; then the review appears without a reload and the numbers update; the counter counts characters | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.9 | **Edit** then **Delete** your review | Edit opens the modal with your values; changes save; after delete the empty state returns | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.10 | Logged out, open a destination page | **Join the Elsewhere community** invite with Log in and Create account; no review form; Plan panel says to log in | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.11 | Resize to phone width (about 400 px): home, Explore, detail, My Trips, login | Menu button works; search fields stack; detail columns stack; nothing overflows sideways | Pass | User | 2026-12-10: the developer reviewed the mobile layout and is satisfied with its appearance, and confirmed that the mobile navigation menu opens and closes (section 5 of their verification results). |
| 6.12 | Turn on Windows **Settings → Accessibility → Visual effects → Animation effects: Off**, reload home and Explore | No drift, zoom, or lift animations; the hero starts paused and Play still works | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.13 | On home, click **Experience**, then **Climate**; pick an option in each and **Search** | A rounded frosted menu opens below the field (not cut off), with icons and a checkmark on the current choice; it fades and closes smoothly; Explore opens with both filters | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.14 | Keyboard: Tab to Explore **Climate**, press ↓ to open, arrows to move, **Enter** to choose; reopen and press **Esc**; type `c` while closed | The highlighted option moves; Enter selects and the feed updates; Esc closes without changing; typing picks Cold; focus stays on the control | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.15 | Phone width: open the hero **Climate** menu and Explore **Sort** menu, tap an option | The menu fits the screen with large touch targets and the choice applies | Pass | User | Reported passed by the developer (2026-12-10). |
| 6.16 | Disable JavaScript (Edge: Settings → Cookies and site permissions → JavaScript), reload home and Explore | The original native dropdowns appear and filtering still works | Pass | User | Reported passed by the developer (2026-12-10). |

**Design approval (2026-12-10):** the developer approved the final Cinematic Dark design, including the custom dropdown
menus, and asked for no further aesthetic changes. This approves the look; it does not mark the functional rows above as
passed. Rows still **Not run**: 6.1–6.10 and 6.12–6.16.

**Functional verification (2026-12-10):** the developer reported completing the remaining manual checks, all passing, and
approved Phase 6 aesthetically and functionally. Their "22 manual verification checks" are individual observations drawn
from rows 6.1–6.10 and 6.12–6.16, not extra tests; those 15 rows are recorded as **Pass**. Row 6.11 is **Pass**: the
developer confirmed the mobile layout and that the mobile navigation opens and closes. Claude recorded no observations
of its own as results.
