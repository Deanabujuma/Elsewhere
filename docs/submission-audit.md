# Final submission audit (2026-12-10)

**Source of requirements.** The original final-project instructions are **not in this repository**, and Claude has not read
them. This audit checks the requirements the developer stated during the project (quoted in `PROMPTS.md`, Prompts 1, 10, 17,
18, and 20, plus the reflection mentioned in Prompt 30). **Re-check it against the official instructions before
submitting.**

Status key:
- **Done:** complete and checked (by automated tests, CI, or the developer in a browser, as noted).
- **Implemented, not manually verified:** code and automated tests pass, but the developer hasn't confirmed it in a browser yet.
- **Pending:** not done yet, or needs the developer.

| Requirement (as stated by the developer) | Evidence | Status |
|---|---|---|
| Question-driven design (grill-me) before implementation | `PROMPTS.md` Prompts 1–19; `docs/decisions.md` D1–D17 | Done |
| Research findings, prototype, PRD, CLAUDE.md, phased plan | `docs/research/`, `prototype/index.html`, `docs/PRD.md`, `CLAUDE.md`, `docs/implementation-plan.md` | Done |
| `PROMPTS.md` documenting AI-assisted development | `PROMPTS.md`: exact prompts plus labeled summaries | Done (append-only; keep it updated through submission) |
| Django + uv project, reproducible from a fresh clone | `pyproject.toml`, `uv.lock`, README setup | Implemented. **Fresh-clone run (browser row 4.1) pending: developer** |
| Public GitHub repository | https://github.com/Deanabujuma/Elsewhere (visibility PUBLIC) | Done |
| Branch + PR per phase, merged by the developer | PR #1 open; Phase 1–4 branches local | **Pending: developer merges** |
| Automated tests, including business rules | 230 tests (1 live test skipped by default), coverage 97% | Done (local). CI passed on PR #1; later phases run CI when pushed |
| Ruff / CI on every push | `.github/workflows/ci.yml`; PR #1 checks passed | Done for PR #1; pending for later PRs |
| Browser verification | `docs/browser-verification.md` | Partly. Phase 0: 6 rows Pass (developer). **All other rows Not run: developer** |
| Working app: browse/discover destinations | Home collections, Explore, detail | Implemented, not manually verified. The D19 visual design was **approved** by the developer |
| Search, filtering, sorting, pagination (explicitly required) | Explore: `q`, category, sort, Load more + `?page=N` | Implemented, not manually verified (rows 1.4–1.10) |
| Save places | Save toggle, My Saved | Implemented, not manually verified (1.14–1.15) |
| Trip planning (itineraries, dates, days, reorder, ownership) | `trips/`; tests for D4, D9, D10, D11 | Implemented, not manually verified (2.4–2.22) |
| Extra feature 1: OpenTripMap API | `importer/`; mocked tests | Implemented with **spec-based fixtures**. **Live API verification pending: needs a key (3.3–3.11)** |
| Extra feature 2: HTMX | Save toggle, Load more, chips/search, reorder, import | Implemented, not manually verified |
| Authentication and permissions | Sign-up/login/logout; staff-only import; 404 for other users' trips | Partly. Login, logout, and validation verified (Phase 0, developer); the rest is not verified yet |
| Secrets never committed | `.gitignore`; `.env.example` placeholders; staged-diff checks before each commit | Done. The old Django key in early public history is treated as compromised and was replaced |
| Image licensing and attribution | `docs/research/seed-images.md`, credits on detail pages and hero | Implemented. **21 of 25 photos still Pending the developer's visual review** |
| README with setup, testing, features | `README.md` | Done (on `phase-4-submission`) |
| Personal reflection | — | **Pending: developer writes it** (Claude won't draft it) |

## Known gaps and cuts
See `docs/deployment.md` → "Known limitations" and `docs/decisions.md` → D-impl-2 to D-impl-5.

## Possibly required but unconfirmed (check the official instructions)
- A demo video or screenshots, and where the reflection goes (a repo file or a separate upload).
- Whether a hosted URL is required. The developer understood it isn't (D15).
- A required filename or format for the reflection or a submission form.
