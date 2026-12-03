# 11 · Noise

`code/noise.py` (fetch, inspect, report) -> `output/noise.json`. Noise at the building facade of each empty shop,
Barcelona Strategic Noise Map 2017, noise by facade (Open Data BCN, `facanes-mapa-estrategic-soroll`, CC BY 4.0).
Joined by the building's cadastral reference: 6,077 of 6,149 shops. Raw GPKG in `input/` (git-ignored, 174 MB).
Official viewer: https://ajuntament.barcelona.cat/mapes-dades-ambientals/soroll/ca/

**Per shop:** Ld, Le, Ln, Lden (dB(A)) of the loudest facade of its building (a ground-floor shop opens to the
street: our assumption), the main night source, the quietest facade's Ld (often the courtyard), the night band
(5 dB steps, for the map) and the Catalan quality target it meets (Decret 176/2009, annex A: residential A4
60/60/50, mixed use B1 65/65/55 dB Ld/Le/Ln; the street's zone from the acoustic capacity map is not joined yet).
WHO 2018 road traffic (Lnight 45 dB) is a health reference, not law.

**How to read it.** The targets are for planning areas; they do not forbid a conversion. A noisy street means
better facade insulation and windows (CTE DB-HR), so it is a liveability and cost signal, not a legal block.

| 3 Dec 2026 snapshot | shops | meets residential | mixed use only | above both | median Ln | quieter side (≥ 10 dB) |
|---|---|---|---|---|---|---|
| All empty shops | 6,077 | 698 | 1,197 | 4,182 | 59.1 | 4,189 |
| Funnel candidates | 1,185 | 186 | 298 | 701 | 57.1 | 842 |

Per-shop values do not depend on the funnel; group totals are a snapshot of the site's funnel on that date
(the team is still changing it) and are refreshed with `9_energy/code/run_all.bat`. The quieter side is usually
the darker one: noise and daylight pull in opposite directions in the layout.

## The street's acoustic zone (Dec 2026)

`noise.py fetch_zones` + `report`: the nearest street section (≤ 60 m from the shop's census point) of the acoustic
capacity map 2022 (Open Data BCN, `capacitat-mapa-estrategic-soroll`, CC BY 4.0) gives each shop its official zone;
its facade levels are compared with that zone's target (Decret 176/2009, annex A). 6,084 of 6,149 shops get a zone.

| Funnel candidates (3 Dec 2026 snapshot, 1,185 with noise) | shops |
|---|---|
| Zone A4 residential / B1 mixed / B2 / ZUT | 622 / 505 / 46 / 12 |
| Meets its zone target | 221 (19 %) |
| Up to 5 dB over | 392 (33 %) |
| More than 5 dB over | 560 (47 %) |
| No verified target yet (ZUT) | 12 |

Only zones with a value in Decret 176/2009 are compared (A2–A4, B1–B3, C1). The values for C2, C3, ZUT, A1 and N/D
are in Barcelona's Environment Ordinance (OMA) annex and are not checked yet (open question). The 5 dB step is ours
(the band width of noise maps), not law. Half the candidates are more than 5 dB over their street's target, but 71 %
have a facade at least 10 dB quieter: bedrooms at the back, good windows on the street side.