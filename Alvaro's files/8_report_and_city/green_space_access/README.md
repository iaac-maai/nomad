# Green space access (step 8, report and city)

For **any address in Barcelona** (171,799 postal addresses) and for NOMAD's 6,149 empty ground-floor premises: the
nearest public green space of at least 0.5 ha, the time to walk and to bike to it along real streets, how many small
squares are within a 5-minute walk, and how much green space can be reached in 5, 10 and 15 minutes. Each address gets
a grade from A (very accessible: WHO / 3-30-300 distance) to D (more than a 15-minute walk). Published as the artifact
*Barcelona Green Space Access* (version 4, 1 Dec 2026). Part of it is meant to move into the NOMAD app, so that any
typed address shows these figures.

## Structure

```
8_report_and_city/green_space_access/
├── README.md
├── code/
│   ├── green_access.py   # the whole test: baseline, network, site (and its geometry helpers)
│   ├── green_access_city.py  # every building NOT under NOMAD: its address's results -> app/data/green_city/
│   └── page.html         # the published page (reads the data files below)
├── input/                # local only (size, ODbL); see "Sources"
│   ├── green_raw/        # Open Data BCN: 2019 parks and isochrones, trees, small gardens, bike lanes
│   └── osm_raw/          # OpenStreetMap via Overpass (28 Nov 2026): streets.json (90 MB), green.json
└── output/               # local only, rebuilt by the script
    ├── baseline_*.json   # version 1: Ajuntament data only (official walking bands, trees within 30 m)
    ├── points.json       # the 6,149 premises (the city map and the checks)
    ├── parks.json        # 1,848 green spaces and 358 small squares (the maps)
    ├── summary.json      # every figure the page quotes
    ├── addr/             # every postal address: index.json (streets) + a00..a23.json (loaded street by street)
    └── site/             # page + data, ready to publish
```

Addresses and street names come from `../../0_shared_input/addresses/` (shared with `../housing_prices`).

## How to run

From the repo root (needs `numpy` only; the network step takes about 5 minutes):

```
python "Alvaro's files/8_report_and_city/green_space_access/code/green_access.py" baseline
python "Alvaro's files/8_report_and_city/green_space_access/code/green_access.py" network
python "Alvaro's files/8_report_and_city/green_space_access/code/green_access.py" site
python "Alvaro's files/8_report_and_city/green_space_access/code/green_access.py" app     # the NOMAD app's step 6
python "Alvaro's files/8_report_and_city/green_space_access/code/green_access_city.py"   # any other building (after network)
```

`app` writes `Alvaro's files/app/data/green.json` (every empty shop, warehouse and office) and `green_parks.json`
(the map), which the NOMAD app's step 6 "Green spaces" reads. `green_access_city.py` gives every other building of the
3D city the results of its own postal address (inside its footprint; else the nearest within 30 m) in
`Alvaro's files/app/data/green_city/g_X.json` (by the first character of the cadastral reference: 10 files; seconds to run). Then publish `output/site/` to the artifact (index.html plus `points.json`, `parks.json`, `summary.json`, `addr/`).

## Results (1 Dec 2026)

- **Grades, every address:** A 129,364 · B 28,670 · C 9,203 · D 4,562 (171,799 addresses).
- **Every other building (3 Dec, green_access_city.py):** 59,797 of 59,893 buildings not under NOMAD measured (50,429 from an
  address inside, 9,368 from one within 30 m; 96 not measured), 8.2 MB in 10 files.
- **Grades, NOMAD premises:** A 4,094 (67 %) · B 1,379 · C 546 · D 130.
- **Typical premises:** nearest green space in 4.1 min on foot and 1.8 min by bike; in 10 minutes it reaches 7.9 ha on
  foot and 107.5 ha by bike.
- **Check against the Ajuntament:** on the same 190 parks at the same 4 km/h, our street times give the same official
  walking band for 79.4 % of premises and are within one band for 99.8 %.
- **Speeds (ours):** walking 4 km/h (adults) and 2 km/h (children, older people), the Ajuntament's isochrone speeds; bike
  one average 15 km/h including stops, footways at 5 km/h, one-way streets respected, no slopes.

## Sources and licences

| Source | Used for | Licence |
|---|---|---|
| Open Data BCN: espais-verds-publics, proximitat-espais-verds (2019), parks and gardens list, block-interior gardens, trees (2026), carril-bici (Nov 2026) | green spaces, official bands, trees, bike lanes | CC BY 4.0 |
| Open Data BCN: adreces postals elementals (Nov 2024), carrerer (Dec 2026) | every address and its street name | CC BY 4.0 |
| OpenStreetMap (Overpass, 28 Nov 2026) | streets and paths, parks, gardens, woods, beaches, Collserola | ODbL: credit; derived data shared under ODbL |
| WHO Europe (2016), Konijnendijk 2023 (3-30-300), European Commission 2018 | the grade's thresholds | cited |

Combining the standards into A to D, the speeds and the 25 m entrance rule are our choices. The Copernicus elevation
model was used in version 2 and dropped (it measured rooftops and trees as slopes).

## Limits and next steps

- The Ajuntament's green-space layers are from 2019; newer parks come only from OpenStreetMap (volunteer data).
- Bike times assume flat streets and one speed; traffic lights, hills and e-bikes are not modelled.
- A park reached at a corner counts whole; small squares have no area; quality (shade, benches, play) is not measured.
- Next: move the address lookup into the NOMAD app; bare-ground terrain (ICGC) if slopes come back; real park gates.
- Earlier versions: version 1 is the `baseline` command; version 2 (slope model) lives only in the artifact's history.
