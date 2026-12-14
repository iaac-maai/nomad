# 10 · Sustainability

**Funnel since 14 Dec 2026:** NOMAD no longer uses the retail rule "keep it a shop", because it did not work well. The
output now has 1,258 candidates and follows the live site. The v1 tables below (1,157 candidates) are the run of 2 Dec 2026.

SUSTAINABILITY v1 (Dec 2026): daylight, energy and (later) glass for each of the 6,149 empty shops, in one file, with
one plain-English sentence per shop and city and district totals.

- **Input** (all in the repo): `5_daylight/output/daylight_vsc_v2.csv` (VSC v2), `9_energy/output/energy.json`
  (ENERGY v1.1), `Bhavini's files/app/data/premises.json` (her funnel, VSC v2 daylight step).
- **Code:** `code/build_sustainability.py`, tests in `code/test_build_sustainability.py`.
- **Output:** `output/sustainability.json`, keyed by `shop_idx` (the same keys as `daylight_vsc_v2.csv` and
  `energy.json`). No per-shop m² (CAT licence).

```
python "Bars's files/10_sustainability/code/build_sustainability.py"
python -m pytest "Bars's files/10_sustainability/code/test_build_sustainability.py" -q
```

**Join.** Row `shop_idx` of the three sources, checked on the key `ref|x|y` in each (the funnel's `ref`, `x`, `y`);
if a key or the row count differs, the script stops. Two runs on 2 Dec 2026 gave the same file (sha256 7d5d8f5d…).

## Fields (`cols`, one list per shop)

| Field | Meaning | From |
| --- | --- | --- |
| `key` | cadastral reference (14) \| x \| y (ETRS89 UTM 31N, m) | VSC v2 |
| `district`, `barri` | Ajuntament names | census 2024 via VSC v2 |
| `funnel` | the live site's funnel answer: candidate, not modelled, not liveable (shown on the site as "Keep as a shop"), not allowed | `energy.json` |
| `vsc` | Vertical Sky Component at the best street facade, % (BRE method, CIE overcast sky) | VSC v2 |
| `light` | **good** ≥ 27 % · **borderline** 15–27 % · **daylight risk** < 15 % · **not checked** (no street facade found). BRE guidance, not law | VSC v2 |
| `bearing` | the best facade's outward direction, degrees from north | VSC v2 |
| `sun_h_day` | winter sun at that facade, hours a day on average from 21 Sep to 21 Mar (182 days): sun in front of the facade, above the obstructions and direct normal irradiance > 120 W/m² (WMO definition), TMYx Barcelona | VSC v2 `sun_h_wmo` / 182 |
| `n_facades` | street facades found for the shop (separate directions within 15 m; party walls excluded) | VSC v2 |
| `p25`, `p50`, `p75` | non-renewable primary energy of comparable homes today, kWh/m²·year | ENERGY v1.1 |
| `he0_scope` | does the HE0 limit for a change of use apply: applies, uncertain, outside (useful area ≤ 50 m²), unknown | ENERGY v1.1 |
| `cut_p25`, `cut_p50`, `cut_p75` | reduction needed to meet the HE0 limit (65 kWh/m²·year in zone C, 70 in D2), % of today's energy: (q − limit) / q; 0 if already below; null without a limit or without comparables | ENERGY v1.1 |
| `cut_band` | from `cut_p50`: < 30 %, 30–60 %, > 60 % | ENERGY v1.1 |
| `level` | where the comparable homes come from: building (≥ 5 certificates), barri, district, city (≥ 20, same age band), none | ENERGY v1.1 |
| `glass` | null for now: **pending Radiance (window size trade-off)** | — |
| `summary` | one sentence, e.g. "Good daylight, about 3 h winter sun a day; needs a 60–70 % energy cut to meet the change-of-use limit." The cut range is `cut_p25`–`cut_p75`, rounded to 5 % | built here |

## Totals: light class × energy band (`totals`)

Exact duplicate premises counted once (6,072 premises; 1,157 candidates). Energy band from the median cut;
"none" = no HE0 limit (useful area ≤ 50 m²) or no comparable certificates.

**All empty shops (6,072)**

| light \ cut needed | < 30 % | 30–60 % | > 60 % | none |
| --- | ---: | ---: | ---: | ---: |
| good | 6 | 295 | 698 | 112 |
| borderline | 7 | 533 | 1,491 | 246 |
| daylight risk | 2 | 370 | 1,607 | 230 |
| not checked | 1 | 111 | 263 | 100 |

**Funnel candidates (1,157)**

| light \ cut needed | < 30 % | 30–60 % | > 60 % | none |
| --- | ---: | ---: | ---: | ---: |
| good | 0 | 37 | 96 | 14 |
| borderline | 2 | 87 | 282 | 37 |
| daylight risk | 1 | 92 | 433 | 55 |
| not checked | 1 | 4 | 12 | 4 |

So 37 candidates have good daylight and need at most a 60 % energy cut: a short list to start from.

**By district** (all in `totals`, `district:<name>` and `candidates:<name>`):

| District | premises | good light | good light, cut ≤ 60 % | daylight risk, cut > 60 % | candidates | good light | good light, cut ≤ 60 % | daylight risk, cut > 60 % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ciutat Vella | 602 | 49 | 3 | 355 | 131 | 13 | 1 | 86 |
| Eixample | 1,209 | 210 | 93 | 175 | 253 | 40 | 20 | 41 |
| Gràcia | 567 | 48 | 9 | 284 | 141 | 8 | 2 | 89 |
| Horta-Guinardó | 483 | 105 | 11 | 89 | 102 | 20 | 3 | 31 |
| Les Corts | 301 | 57 | 25 | 69 | 29 | 4 | 2 | 9 |
| Nou Barris | 448 | 100 | 12 | 88 | 98 | 14 | 1 | 29 |
| Sant Andreu | 475 | 132 | 18 | 81 | 85 | 16 | 2 | 17 |
| Sant Martí | 704 | 239 | 68 | 74 | 75 | 10 | 1 | 22 |
| Sants-Montjuïc | 664 | 112 | 33 | 224 | 141 | 14 | 2 | 64 |
| Sarrià-Sant Gervasi | 619 | 59 | 29 | 168 | 102 | 8 | 3 | 45 |

## Sources

- Daylight: VSC v2 (`5_daylight`), building heights from ICGC Territorial LiDAR v3.1 (2021–2023), CC BY 4.0,
  © Institut Cartogràfic i Geològic de Catalunya; weather: Barcelona TMYx (climate.onebuilding.org).
- Energy: ICAEN energy certificates, Dades Obertes de Catalunya `j6ii-t3w2`, Llicència oberta d'ús d'informació -
  Catalunya ("Generalitat de Catalunya. Departament de Territori, Habitatge i Transició Ecològica. Institut Català
  d'Energia (ICAEN)"); building age band and HE0 scope from the Catastro CAT file (Dirección General del Catastro,
  accessed 11 Nov 2026; only the band and scope label are published).
- Funnel and census: Cens de locals en planta baixa 2024, Ajuntament de Barcelona, Open Data BCN (CC BY 4.0), through
  Bhavini's `premises.json`.

## Limits

- **Estimates, not certificates.** The energy numbers are what comparable existing homes use (ICAEN certificates of
  the same building, barri or district and age band), not a rating of the shop. A ground floor usually does worse
  than its building's average. The cut is the size of the gap a conversion project must close, not a design.
- **VSC is a screening.** It measures the sky seen at the window, not the room's depth or the window's size. A
  Radiance simulation of the shortlist will check the liveable depth and the window size; "daylight risk" is a
  label, never a reason to drop a shop.
- **Glass is not done.** The window-size trade-off (more glass: more light, more heat loss) waits for Radiance.
- Building heights, facades and winter sun come from VSC v2 and carry its limits (`5_daylight/README.md`).

## v1.2 (Dec 2026)

`code/build_sustainability_v12.py` rewrites `output/sustainability.json`: light from v1 (VSC v2), energy with the
ground-floor ratio (9_energy ENERGY v1.2, `energy_ground.json`) and CO2 (`co2.json`, × the same ratio). Run it after
`build_sustainability.py`. New columns: gf_factor, co2_p25/p50/p75; the summary sentence includes CO2.

Candidates, light × energy cut: good daylight and cut ≤ 60 %: 15 (v1: 37). Most candidates need a cut over 60 %
(1,033 of 1,258), whatever their daylight.

## SUSTAINABILITY v1.3 (Dec 2026)

`code/build_sustainability_v13.py` adds to `output/sustainability.json` (run after v12): per shop, the energy bill
(`final_kWh_m2`, `EUR_m2_low_gas`, `EUR_m2_high_electric`; a 50 m² home's yearly bill, standard and metered use,
gas and electric) and the energy poverty share (bill / barri income per person, 2023; risk above 10 %), from
`9_energy/output/energy_bill.json` and `energy_poverty.json`. The summary block `energy_extra` holds the bill,
energy poverty and conversion cost totals (`9_energy/output/cost.json`). Cost is totals only: a per-shop cost
needs per-shop m², which is not published. 37 columns, 6,149 shops; two runs give the same file.