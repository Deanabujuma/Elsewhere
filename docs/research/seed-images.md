# Seed destination images: source log (D12, D14)

Checked **2026-12-10**. 25 destinations: 9 in the United States, 16 international.
By category: beach 4, cave 3, hot_spring 3, lake 3, landmark 3, mountain 3, national_park 3, waterfall 3.

## Method
- Candidates came from each place's English Wikipedia article lead image, requested with `pilicense=free` (free licenses only).
- **License, author, and credit were copied from each file's Wikimedia Commons metadata** (`extmetadata`: `LicenseShortName`,
  `LicenseUrl`, `Artist`, `Credit`, `AttributionRequired`), not assumed from public availability.
- Accepted licenses (D12): **CC0, Public domain, CC BY, CC BY-SA**. Rejected: NC, ND, other or unclear licenses, missing authors,
  and 'source assumed' provenance.
- `image_url` is the Commons **1280px standard thumbnail** on `upload.wikimedia.org` (or the original if narrower). The app hotlinks
  it from the visitor's browser; the server never downloads images.
- **Visual check:** `Claude` = the thumbnail was actually viewed by Claude. `Pending` = **not yet seen**. Wikimedia's robot policy
  (HTTP 429) blocked further scripted downloads from this machine after 6 images, so the developer reviews the rest in
  `seed-images-review.html` (opens in a normal browser). **No image is marked as visually checked unless it was viewed.**
- **Attribution shown in the app** (detail-page caption): `Photo: <author> · <license> · via Wikimedia Commons`, linking to the
  Commons file page. For CC BY / BY-SA this provides the author, the license (linked via the file page), and the source. Cards crop images
  with CSS `object-fit` for display only; the file isn't modified or redistributed.
- **Research access note:** Wikipedia and Commons APIs rate-limited direct scripted requests (HTTP 429), so the batched API
  responses were read through Claude Code's web-fetch tool, and the values were copied verbatim.

## Selected (seed set)

| # | Destination | Category | Country / region | License | Author (attribution) | Size | Visual | Commons file |
|---|---|---|---|---|---|---|---|---|
| 1 | [Zion National Park](https://en.wikipedia.org/wiki/Zion_National_Park) | national_park | United States, Utah | CC BY-SA 3.0 | Diliff | 1000x1025 | Pending | [file](https://commons.wikimedia.org/wiki/File:Zion_angels_landing_view.jpg) |
| 2 | [Torres del Paine National Park](https://en.wikipedia.org/wiki/Torres_del_Paine_National_Park) | national_park | Chile, Magallanes | CC BY 4.0 | Karen Chan 16 and Miguel.v (originals); Jorge Morales Piderit (montage) | 1920x2430 | Pending | [file](https://commons.wikimedia.org/wiki/File:Torres_del_Paine_y_cuernos_del_Paine%2C_montaje.jpg) |
| 3 | [Plitvice Lakes National Park](https://en.wikipedia.org/wiki/Plitvice_Lakes_National_Park) | national_park | Croatia, Lika-Senj | CC BY-SA 4.0 | Zysko serhii | 2437x3459 | Claude | [file](https://commons.wikimedia.org/wiki/File:View_in_Plitvice_Lakes_National_Park.jpg) |
| 4 | [Navagio Beach](https://en.wikipedia.org/wiki/Navagio_Beach) | beach | Greece, Zakynthos | CC BY-SA 4.0 | Wilnel José Verdú Guerrero | 4032x3024 | Pending | [file](https://commons.wikimedia.org/wiki/File:Navagio%2C_Zante_01.jpg) |
| 5 | [Glass Beach](https://en.wikipedia.org/wiki/Glass_Beach_(Fort_Bragg,_California)) | beach | United States, California | CC BY-SA 4.0 | Gustavo Gerdel (Ggerdel) | 1200x797 | Pending | [file](https://commons.wikimedia.org/wiki/File:Glass_Beach_Fort_Bragg.jpg) |
| 6 | [Reynisfjara Black Sand Beach](https://en.wikipedia.org/wiki/Reynisfjara) | beach | Iceland, South Region | CC BY-SA 4.0 | Strwiki2017 | 5472x3648 | Pending | [file](https://commons.wikimedia.org/wiki/File:Reynisfjara_Beach_Looking_West_Towards_Dyrh%C3%B3laey.jpg) |
| 7 | [Praia da Marinha](https://en.wikipedia.org/wiki/Praia_da_Marinha) | beach | Portugal, Algarve | CC BY-SA 3.0 | Klugschnacker | 2848x4288 | Pending | [file](https://commons.wikimedia.org/wiki/File:Praia_da_Marinha_%282012-09-27%29%2C_by_Klugschnacker_in_Wikipedia_%2886%29.JPG) |
| 8 | [Skógafoss](https://en.wikipedia.org/wiki/Sk%C3%B3gafoss) | waterfall | Iceland, South Region | CC BY-SA 3.0 | Hansueli Krapf | 1992x3517 | Pending | [file](https://commons.wikimedia.org/wiki/File:2008-05-24_35_Sk%C3%B3gafoss.jpg) |
| 9 | [Havasu Falls](https://en.wikipedia.org/wiki/Havasu_Falls) | waterfall | United States, Arizona | CC BY-SA 3.0 | Gonzo fan2007 | 2472x3296 | Pending | [file](https://commons.wikimedia.org/wiki/File:New_havasu_falls.JPG) |
| 10 | [Multnomah Falls](https://en.wikipedia.org/wiki/Multnomah_Falls) | waterfall | United States, Oregon | CC BY 2.0 | John Fowler (Placitas, NM, USA) | 4912x7360 | Pending | [file](https://commons.wikimedia.org/wiki/File:Multnomah_Falls_on_2_August_2012.jpg) |
| 11 | [Grand Prismatic Spring](https://en.wikipedia.org/wiki/Grand_Prismatic_Spring) | hot_spring | United States, Wyoming | CC BY-SA 4.0 | Carsten Steger | 4800x3400 | Pending | [file](https://commons.wikimedia.org/wiki/File:Aerial_image_of_Grand_Prismatic_Spring_%28view_from_the_south%29.jpg) |
| 12 | [Pamukkale](https://en.wikipedia.org/wiki/Pamukkale) | hot_spring | Türkiye, Denizli | CC BY-SA 4.0 | Biologg | 5760x3840 | Pending | [file](https://commons.wikimedia.org/wiki/File:Pamukkale%2C_Denizli_2026_68.jpg) |
| 13 | [Strokkur Geyser](https://en.wikipedia.org/wiki/Strokkur) | hot_spring | Iceland, Haukadalur | CC BY-SA 2.0 | Christoph Strässler (Oberdorf BL, Schweiz) | 1343x1793 | Pending | [file](https://commons.wikimedia.org/wiki/File:Strokkur_Geysir_%2814135319580%29_%28cropped%29.jpg) |
| 14 | [Mount Fuji](https://en.wikipedia.org/wiki/Mount_Fuji) | mountain | Japan, Shizuoka / Yamanashi | CC BY-SA 4.0 | Suicasmo | 4231x2068 | Claude | [file](https://commons.wikimedia.org/wiki/File:View_of_Mount_Fuji_from_%C5%8Cwakudani_20211202.jpg) |
| 15 | [Matterhorn](https://en.wikipedia.org/wiki/Matterhorn) | mountain | Switzerland, Valais | CC BY-SA 3.0 | chil (Camptocamp.org); derivative work: Zacharie Grossen | 1610x1073 | Pending | [file](https://commons.wikimedia.org/wiki/File:Matterhorn_from_Domh%C3%BCtte_-_2.jpg) |
| 16 | [Mount Rainier](https://en.wikipedia.org/wiki/Mount_Rainier) | mountain | United States, Washington | CC0 | Caleb Riston | 5611x3741 | Pending | [file](https://commons.wikimedia.org/wiki/File:Rainier20200906.jpg) |
| 17 | [Moraine Lake](https://en.wikipedia.org/wiki/Moraine_Lake) | lake | Canada, Alberta | Public domain | Gorgo | 2048x1536 | Claude | [file](https://commons.wikimedia.org/wiki/File:Moraine_Lake_17092005.jpg) |
| 18 | [Lake Hillier](https://en.wikipedia.org/wiki/Lake_Hillier) | lake | Australia, Western Australia | CC BY-SA 4.0 | Aussie Oc | 4000x3000 | Pending | [file](https://commons.wikimedia.org/wiki/File:Lake_Hillier_2_Middle_Island_Recherche_Archipelago_NR_IV-2011.JPG) |
| 19 | [Crater Lake](https://en.wikipedia.org/wiki/Crater_Lake) | lake | United States, Oregon | CC BY-SA 2.0 | John Manard | 6000x4000 | Claude | [file](https://commons.wikimedia.org/wiki/File:Crater_Lake_National_Park_%282023%29.jpg) |
| 20 | [Hang Sơn Đoòng](https://en.wikipedia.org/wiki/Hang_S%C6%A1n_%C4%90o%C3%B2ng) | cave | Vietnam, Quảng Bình | CC BY-SA 2.0 | Doug Knuth (Woodstock, IL) | 2700x3426 | Pending | [file](https://commons.wikimedia.org/wiki/File:Son_Doong_Cave_5.jpg) |
| 21 | [Reed Flute Cave](https://en.wikipedia.org/wiki/Reed_Flute_Cave) | cave | China, Guangxi (Guilin) | CC BY-SA 4.0 | Fremantle99 | 3072x2304 | Pending | [file](https://commons.wikimedia.org/wiki/File:Stone_curtains_on_display_at_Reed_Flute_Cave.JPG) |
| 22 | [Fingal's Cave](https://en.wikipedia.org/wiki/Fingal%27s_Cave) | cave | United Kingdom, Scotland (Staffa) | Public domain | Unknown author (Photochrom print, c. 1900; Library of Congress ppmsc.07617) | 3553x2626 | Pending | [file](https://commons.wikimedia.org/wiki/File:Scotland-Staffa-Fingals-Cave-1900.jpg) |
| 23 | [Antelope Canyon](https://en.wikipedia.org/wiki/Antelope_Canyon) | landmark | United States, Arizona | Public domain | Lucas Löffler | 1704x2272 | Pending | [file](https://commons.wikimedia.org/wiki/File:USA_Antelope-Canyon.jpg) |
| 24 | [Giant's Causeway](https://en.wikipedia.org/wiki/Giant%27s_Causeway) | landmark | United Kingdom, Northern Ireland | CC BY-SA 2.0 | code poet (Flickr) | 2048x1536 | Pending | [file](https://commons.wikimedia.org/wiki/File:Causeway-code_poet-4.jpg) |
| 25 | [The Wave](https://en.wikipedia.org/wiki/The_Wave_(Arizona)) | landmark | United States, Arizona | CC0 | Gb11111 | 1613x1051 | Pending | [file](https://commons.wikimedia.org/wiki/File:TheWave_1600pixels.jpg) |

### Notes per image

- **Zion National Park**: Original is 1000 px wide: fine for cards, slightly soft on the detail page.
- **Torres del Paine National Park**: This is a montage of two photos; confirm it reads well as one card image.
- **Plitvice Lakes National Park**: Lush, vivid, portrait.
- **Glass Beach**: Original is 1200 px wide.
- **Strokkur Geyser**: A geyser; the OpenTripMap kinds 'geysers' map to Hot Spring (D7).
- **Mount Fuji**: Very wide (about 2:1); the masonry crop will center the peak.
- **Mount Rainier**: CC0: no attribution required; a courtesy credit is still shown.
- **Moraine Lake**: Released into the public domain by the author; courtesy credit.
- **Lake Hillier**: Pink lake; a hidden gem.
- **Crater Lake**: Vivid blue.
- **Hang Sơn Đoòng**: The world's largest known cave passage; a hidden gem.
- **Reed Flute Cave**: Colorfully lit formations.
- **Fingal's Cave**: A vintage c. 1900 photochrom, PD due to age. It may look stylistically different from the modern photos; swap if desired.
- **Antelope Canyon**: Released into the public domain by the author.
- **The Wave**: CC0; courtesy credit.

### Required attribution text (as stored in `image_credit`)

- `zion-national-park`: Photo: Diliff · CC BY-SA 3.0 · via Wikimedia Commons
- `torres-del-paine`: Photo: Karen Chan 16 and Miguel.v (originals); Jorge Morales Piderit (montage) · CC BY 4.0 · via Wikimedia Commons
- `plitvice-lakes`: Photo: Zysko serhii · CC BY-SA 4.0 · via Wikimedia Commons
- `navagio-beach`: Photo: Wilnel José Verdú Guerrero · CC BY-SA 4.0 · via Wikimedia Commons
- `glass-beach-fort-bragg`: Photo: Gustavo Gerdel (Ggerdel) · CC BY-SA 4.0 · via Wikimedia Commons
- `reynisfjara`: Photo: Strwiki2017 · CC BY-SA 4.0 · via Wikimedia Commons
- `praia-da-marinha`: Photo: Klugschnacker · CC BY-SA 3.0 · via Wikimedia Commons
- `skogafoss`: Photo: Hansueli Krapf · CC BY-SA 3.0 · via Wikimedia Commons
- `havasu-falls`: Photo: Gonzo fan2007 · CC BY-SA 3.0 · via Wikimedia Commons
- `multnomah-falls`: Photo: John Fowler (Placitas, NM, USA) · CC BY 2.0 · via Wikimedia Commons
- `grand-prismatic-spring`: Photo: Carsten Steger · CC BY-SA 4.0 · via Wikimedia Commons
- `pamukkale`: Photo: Biologg · CC BY-SA 4.0 · via Wikimedia Commons
- `strokkur`: Photo: Christoph Strässler (Oberdorf BL, Schweiz) · CC BY-SA 2.0 · via Wikimedia Commons
- `mount-fuji`: Photo: Suicasmo · CC BY-SA 4.0 · via Wikimedia Commons
- `matterhorn`: Photo: chil (Camptocamp.org); derivative work: Zacharie Grossen · CC BY-SA 3.0 · via Wikimedia Commons
- `mount-rainier`: Photo: Caleb Riston · CC0 · via Wikimedia Commons
- `moraine-lake`: Photo: Gorgo · Public domain · via Wikimedia Commons
- `lake-hillier`: Photo: Aussie Oc · CC BY-SA 4.0 · via Wikimedia Commons
- `crater-lake`: Photo: John Manard · CC BY-SA 2.0 · via Wikimedia Commons
- `son-doong-cave`: Photo: Doug Knuth (Woodstock, IL) · CC BY-SA 2.0 · via Wikimedia Commons
- `reed-flute-cave`: Photo: Fremantle99 · CC BY-SA 4.0 · via Wikimedia Commons
- `fingals-cave`: Photo: Unknown author (Photochrom print, c. 1900; Library of Congress ppmsc.07617) · Public domain · via Wikimedia Commons
- `antelope-canyon`: Photo: Lucas Löffler · Public domain · via Wikimedia Commons
- `giants-causeway`: Photo: code poet (Flickr) · CC BY-SA 2.0 · via Wikimedia Commons
- `the-wave-arizona`: Photo: Gb11111 · CC0 · via Wikimedia Commons

## Rejected or backup candidates

| Candidate | File | License | Reason |
|---|---|---|---|
| Salar de Uyuni (Bolivia) | Salar_Uyuni_au01.jpg | FAL (Free Art License) | License not in the approved set (CC0/PD/CC BY/CC BY-SA), and only 856×642 px. The thumbnail was viewed and looks good, but it's excluded on license and size grounds. |
| Kaieteur Falls (Guyana) | GuyanaKaieteurFalls2004.jpg | CC BY-SA 3.0 | Commons notes 'No machine-readable source provided. Own work assumed.' Provenance is assumed, not verified. Backup only. (The thumbnail was viewed and is striking.) |
| Waitomo Glowworm Cave (New Zealand) | Glowworm_Grotto,_Waitomo_Glowworm_Cave.jpg | CC BY 2.5 | Historical photograph (Auckland Libraries Heritage Collections 1902-009); not suited to a modern photo feed. Reed Flute Cave used instead. |
| Eisriesenwelt (Austria) | Eisriesenwelt_Werfen_Austria_02.jpg | CC BY-SA 3.0 | No Artist or Credit in the file metadata, so attribution can't be satisfied. |
| Carlsbad Caverns (USA) | Carlsbad_Interior_Formations.jpg | CC BY-SA 3.0 | Only 800×546 px. |
| Blue Grotto, Capri (Italy) | Grotta_azzurra.jpg | CC BY 3.0 | Only 670×458 px. Backup if Fingal's Cave is swapped out. |
| Kirkjufellsfoss (Iceland) | - | - | No English Wikipedia article under that title; not researched further. |
| Benagil Cave, Marble Caves | - | - | No English Wikipedia article under those titles; not researched further. |

## Machine-readable data
`seed-images.json` has every selected record (slug, name, category, country, region, coordinates from Wikipedia,
external_url, Commons file and page, license and URL, artist, credit, image_url, image_credit, visual_check). Phase 1's
`destinations/seed/destinations.json` is built from it, adding hand-written descriptions.

## Developer instructions on image research (2026-12-10)
- If Wikimedia returns HTTP 429, **don't retry repeatedly or try to bypass it**. Research stopped at the first block.
- Use alternative sources with verified reusable licenses where needed; keep the source, author, license, and attribution documented.
- Images that can't be retrieved or verified use the **local placeholder**.
- Image research must **not delay** the implementation phases.
- Unverified images stay marked **Pending** (the `visual_check` column); none is claimed as reviewed.
- **Hero photo:** a local, licensed `static/img/hero.jpg` (D6) couldn't be downloaded because of the 429 block. Until one is
  added, the hero uses the forest-green gradient already defined in `elsewhere.css`. This is pending.

## Hero slideshow photos (D19, 2026-12-10)
The home hero reuses 8 of the seed photos above, with **the same files, licenses, and credits**. It reads them from the
destination records, and the hero caption shows each photo's credit: Navagio Beach, Matterhorn, Moraine Lake, Plitvice Lakes,
Grand Prismatic Spring, Lake Hillier, Skógafoss, Antelope Canyon.
- Visual check: Moraine Lake and Plitvice were viewed by Claude. The other 6 are **Pending** the developer's review.
- No new images were fetched, and no further Wikimedia requests were made.
