# Research: OpenTripMap API

Status: **desk research complete (2026-12-09); live verification pending**, which needs an API key.
This file is the source for the client design in decision D7 (`docs/decisions.md`).

## Sources

| Source | URL | Result |
|---|---|---|
| OpenAPI 3.0 spec (official, machine-readable) | https://dev.opentripmap.org/openapi.en.json | Read: endpoints, parameters, schemas |
| Category catalog (official) | https://dev.opentripmap.org/catalog.en.json | Read: `kinds` identifiers |
| Product page | https://dev.opentripmap.org/product | Read: endpoint overview, ODbL license |
| Pricing page | https://dev.opentripmap.org/price | Read: free-tier limits |
| Terms summary | https://dev.opentripmap.org/legal/short-offer | Read: license obligations |
| Docs UI | https://dev.opentripmap.org/docs | Renders client-side; the spec above is its data |

Note: `opentripmap.io` redirects to a third-party domain (travelredirect.com). **Use only `dev.opentripmap.org`
for documentation and `api.opentripmap.com` for API calls.**

## Service facts

- **Base URL:** `https://api.opentripmap.com/0.1/{lang}/places/`. Elsewhere uses `lang=en`.
- **Auth:** query parameter `apikey`. Free key from registering at dev.opentripmap.org.
- **Free tier:** 5,000 requests/day, 10 requests/sec, **non-commercial use** (OK for coursework).
- **License:** data is ODbL (OpenStreetMap-derived) plus Wikidata/Wikipedia. Storing and caching are permitted.
  The terms require following the data licenses, "most specifically OpenStreetMap's ODbL." **Elsewhere will show
  "Data © OpenStreetMap contributors (ODbL), via OpenTripMap"** in the footer and on imported destination pages,
  linking to the record's `otm` URL when available.

## Endpoints used

### 1. `GET /en/places/geoname`: place name → coordinates

| Param | Req | Notes |
|---|---|---|
| `name` | yes | place name |
| `country` | no | ISO-3166 alpha-2 filter (not used in v1) |

- **200:** `{name, country, lat, lon, timezone, population, partial_match}`. `country` is a 2-letter code.
- **404:** "Placename is not found" → show "Location not found" to the admin (not an error page).

### 2. `GET /en/places/radius`: places near a point

| Param | Req | Elsewhere value |
|---|---|---|
| `radius` | yes | meters: `10000`, `50000`, or `100000` (admin's choice of 10/50/100 km) |
| `lat`, `lon` | yes | from geoname |
| `kinds` | no | comma-separated, **OR** logic; from the category → kinds table below |
| `rate` | no | `2` (enum `1,2,3,1h,2h,3h`; higher = more notable). Tune during live testing |
| `format` | no | **`json`.** The default is `geojson`, so it must be set explicitly |
| `limit` | no | **`20`.** The API default is 500 |

- **200 (`format=json`):** an array of `{xid, name, kinds, osm, wikidata, dist, point:{lon,lat}}`.
  There's no `rate`, image, or description here, which is why an import needs the `xid` call.
- **400:** "Error in query parameters."
- Results with an empty `name` are dropped (OpenTripMap returns some unnamed objects).

### 3. `GET /en/places/xid/{xid}`: full place details (only on Import)

- **200:** `{xid, name, kinds, point:{lon,lat}, rate, wikidata, osm, url, otm, image, preview:{source,width,height},
  wikipedia, wikipedia_extracts:{title,text,html}, info:{descr,...}, sources, bbox}`.
- **404:** "Object is not found in OpenTripMap."
- **There's no `address` object in the spec.** Country therefore comes from the geoname step, and `region`
  is left blank for the admin to fill in during review. If the live API does return `address`, use it.

### Mapping an OpenTripMap response to a Destination

| Destination | From |
|---|---|
| `otm_xid` | `xid` |
| `name` | `name` (stripped; required) |
| `latitude`, `longitude` | `point.lat`, `point.lon` (required; validated ranges) |
| `category` | `kinds` → category mapping (below) |
| `country` | geoname `country` from the search, passed through with the import |
| `region` | blank (admin fills in) |
| `description` | `wikipedia_extracts.text`, else `info.descr`, else blank. **Pre-filled but unpublished** until admin review |
| `image_url` | `preview.source` if it's an http(s) URL, else blank |
| `external_url` | `wikipedia`, else `url`, else `otm` |
| `source` / `is_published` | `opentripmap` / `False` |

## Category ↔ kinds (verified against catalog.en.json)

**Search (category → `kinds` query parameter):**

| Category | `kinds` sent |
|---|---|
| National Park | `national_parks` |
| Beach | `beaches` |
| Waterfall | `waterfalls` |
| Hot Spring | `hot_springs,geysers` |
| Mountain | `mountain_peaks,volcanoes` |
| Lake | `crater_lakes,rift_lakes,salt_lakes,other_lakes,lagoons` |
| Cave | `caves` |
| Landmark | `monuments_and_memorials,historic_architecture,towers,bridges,lighthouses` |
| Any | `natural,architecture,historic` |

There's no `lakes` or `landmarks` kind in the catalog. The lists above are our interpretation.

**Import (`kinds` string → one category).** A place has many kinds, so check in this **precedence order**, most
specific first, and take the first match:

1. `hot_springs`, `geysers`, `natural_springs` → Hot Spring
2. `waterfalls` → Waterfall
3. `caves` → Cave
4. `crater_lakes`, `rift_lakes`, `salt_lakes`, `other_lakes`, `lagoons` → Lake
5. `beaches` (or any `*_beaches`) → Beach
6. `mountain_peaks`, `volcanoes` → Mountain
7. `national_parks` → National Park
8. `monuments_and_memorials`, `monuments`, `historic_architecture`, `architecture`, `towers`, `bridges`,
   `lighthouses`, `historic` → Landmark
9. anything else / empty → Other

## Errors and gaps

| Case | Documented? | Elsewhere handling |
|---|---|---|
| 400 bad parameters | yes | `BadResponse` |
| 404 geoname / xid | yes | "Location not found" / "Place no longer available" |
| 401/403 bad key | **no** | Treat as `NotConfigured` ("API key missing or invalid"). Confirm live |
| 429 rate limit | **no** | `RateLimited` ("Too many requests, try again shortly"). Confirm live |
| 5xx, timeout, connection | n/a | `Unavailable` |
| Non-JSON / wrong shape | n/a | `BadResponse` |

The spec has inconsistencies: `xid` lists `kind` as required but the property is `kinds`, and `SimpleFeature`
has no `rate`. **The spec may not match the live API exactly.**

## Live verification checklist (needs a key)

- [ ] Register at dev.opentripmap.org; put the key in `.env`
- [ ] `geoname?name=Reykjavik` → save as `fixtures/geoname_ok.json`; nonsense name → `geoname_404.json`
- [ ] `radius` (Reykjavik, 50 km, `kinds=waterfalls`, `rate=2`, `format=json`, `limit=20`) → `radius_ok.json`;
      an empty area → `radius_empty.json`
- [ ] `xid/<one result>` → `xid_ok.json`; a place without a preview/extract → `xid_minimal.json`; a bogus xid → `xid_404.json`
- [ ] A bad key → record the status code and body (401? 403?)
- [ ] Check whether `address` appears in the `xid` responses
- [ ] Check that `rate=2` returns enough results for each category; adjust if needed
- [ ] Check that every kind in the tables above appears in at least one real result
- [ ] Update this file with what was observed

## Status (2026-12-10, Phase 3)
- Implemented against this research. **No live calls have been made**, because no key was available. Test fixtures are
  synthesized from the spec.
- Every live checklist item above is still **unchecked**. Run it once a key is in `.env`, then replace the fixtures with
  scrubbed recordings (remove `apikey` from any URL).
