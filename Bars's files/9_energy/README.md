# 9 · Energy

What existing Barcelona homes use today, as a reference for the energy rules of a shop becoming a home. The rule
cards themselves (CTE DB-HE HE0/HE1 for a change of use, funding) stay in `4_laws_and_rules/`.

- **Input** (git-ignored): `input/icaen/icaen_bcn_residential.csv`: ICAEN energy certificates (`icaen.py fetch`);
  `input/barris/BarcelonaCiutat_Barris.csv` (`icaen.py barris`); the Catastro CAT file and the census, read in place.
- **Code:** `code/icaen.py` (download and summary), tests in `code/test_icaen.py`.
- **Output:** `output/icaen_summary.json` (counts, joins and distributions only; no address or dwelling).
  `output/energy.json`: ENERGY v1 per shop (comparable homes, HE0 label; no m²).
- **Used by:** `10_sustainability/` (planned), the HE0 card's context.

## ICAEN energy certificates (Dec 2026)

Source: *Certificats d'eficiència energètica d'edificis*, Dades Obertes de Catalunya, dataset `j6ii-t3w2`
(analisi.transparenciacatalunya.cat), updated weekly. Licence: Llicència oberta d'ús d'informació - Catalunya
(see `docs/LICENCES.md`). Attribution: "Generalitat de Catalunya. Departament de Territori, Habitatge i Transició
Ecològica. Institut Català d'Energia (ICAEN)", with the date of the last update.

Only Barcelona (`codi_poblacio` 08019) and residential certificates (every `us_edifici` except Terciari/Terciario)
are downloaded through the Socrata API, never the whole of Catalonia. Columns kept: certificate id, street and
number, postcode, cadastral reference, climate zone, Catastro m², year built, building use, construction standard,
energy and emissions class, non-renewable primary energy (kWh/m²·year), CO2 emissions (kg/m²·year), final energy,
reason, procedure, UTM x/y, entry date. Floor, staircase and door are not downloaded.

```
python "Bars's files/9_energy/code/icaen.py" fetch     # the download, ~255,000 rows, a few minutes
python "Bars's files/9_energy/code/icaen.py" report    # output/icaen_summary.json
python -m pytest "Bars's files/9_energy/code/test_icaen.py" -q
```

### Results (downloaded 2 Dec 2026; dataset last updated 30 Nov 2026)

**255,536** residential certificates in Barcelona (entries 28 Nov 2016 to 27 Nov 2026) → **219,212 dwellings**
(latest certificate per 20-character cadastral reference); 219,193 with a valid non-renewable primary energy.

| Join (by the building part of the cadastral reference, 14 characters) | count |
| --- | ---: |
| dwellings with a valid reference | 218,619 |
| … in a building of our 3D city (69,741 buildings) | 215,533 dwellings in 46,690 buildings |
| … in a building of an empty shop (5,372 buildings of the 6,149 shops) | 31,591 dwellings in 4,573 buildings |

**Non-renewable primary energy, kWh/m²·year, and the share at or under the HE0 limit for a change of use**
(Cep,nren,lim = 65, zone C; card `CTE-HE0-change-of-use-01`). Zone C certificates: 218,773; **1.8 % meet 65**.

| Built | dwellings | p25 | median | p75 | meets 65 |
| --- | ---: | ---: | ---: | ---: | ---: |
| before 1900 | 8,058 | 137 | 177 | 224 | 1.5 % |
| 1900-1939 | 35,683 | 144 | 185 | 230 | 1.3 % |
| 1940-1959 | 22,162 | 148 | 185 | 228 | 1.0 % |
| 1960-1979 | 99,885 | 147 | 183 | 224 | 0.7 % |
| 1980-2006 | 27,691 | 126 | 160 | 201 | 2.0 % |
| 2007-2013 | 4,966 | 89 | 119 | 158 | 8.2 % |
| 2014 and later | 2,953 | 82 | 135 | 188 | 19.0 % |
| year missing or invalid | 17,795 | 140 | 186 | 237 | 5.2 % |

| District | dwellings | median | meets 65 |
| --- | ---: | ---: | ---: |
| Ciutat Vella | 16,643 | 185 | 1.4 % |
| Eixample | 39,285 | 169 | 1.7 % |
| Sants-Montjuïc | 23,464 | 181 | 1.1 % |
| Les Corts | 10,737 | 166 | 2.2 % |
| Sarrià-Sant Gervasi | 21,989 | 165 | 3.1 % |
| Gràcia | 18,320 | 181 | 1.9 % |
| Horta-Guinardó | 21,117 | 194 | 1.4 % |
| Nou Barris | 19,761 | 198 | 0.5 % |
| Sant Andreu | 16,674 | 184 | 1.3 % |
| Sant Martí | 27,724 | 175 | 1.8 % |
| outside the district polygons (coordinates missing or off) | 3,479 | 177 | 12 % |

Dwellings in the buildings of the empty shops: median 176, 1.3 % meet 65. Energy classes: A 775, B 1,195,
C 2,757, D 14,686, E 136,016, F 27,303, G 36,461. Median by district and age band: `output/icaen_summary.json`.

**How to read it.** A shop turned into a home over 50 m² useful must reach 65 kWh/m²·year in its project; almost no
existing Barcelona home does (1.8 %), and only 19 % of those built since 2014. Certificates exist only for
dwellings sold, let or renovated, so they are not a random sample. They rate the dwelling as it is, with the
certification tools' assumptions; this is a reference for the size of the gap, not a check of any shop.

## ENERGY v1: comparable homes for each empty shop (Dec 2026)

`python "Bars's files/9_energy/code/icaen.py" shops --cat <CAT file> --census <census CSV>` → `output/energy.json`,
keyed by `shop_idx` (the row of `5_daylight/output/daylight_vsc_v2.csv`; `key` = ref|x|y). No model is trained:
every number comes from real ICAEN certificates. Use the cadaster env's Python 3.12 (see "Known issue" below).

**Per shop:** district, barri, building reference, the building's **age band** (Catastro CAT file, record 13: the
year of the construction unit with the most housing; only the band is published), facade bearing and VSC class
(VSC v2), the funnel answer (Bhavini's `premises.json` after PR #29), and from comparable homes: non-renewable primary
energy **p25 / median / p75** (kWh/m²·year), share of class **A–B** and **E–G**, the **level** used and **n**.

**Comparable homes** (latest certificate per dwelling): the first level with **≥ 20** certificates of
a) the same building (14-character cadastral reference), b) the same barri and age band, c) the same district and
age band, d) the city and age band. Barris: Open Data BCN `BarcelonaCiutat_Barris.csv` (CC BY 4.0), git-ignored in
`input/barris/` (`icaen.py barris`); names are compared without accents, spaces or hyphens ("el Poble Sec" =
"el Poble-sec"). Without a building year only level a) can match.

**HE0 scope** (card `CTE-HE0-change-of-use-01`: HE0 applies to a change of use only above 50 m² useful). The shop's
built areas come from the CAT file exactly as the Annex 4 tool picks the unit (`energy_cards.cat_areas`), in memory
only: **outside** = even the largest candidate, basement included, is ≤ 50 m² built; **applies** = ground-floor built
× 0.75 > 50 m²; **uncertain** = in between; **unknown** = no CAT area. Useful / built = 0.75–0.90 is our assumption,
not law. **Limit:** 65 kWh/m²·year in zone C; 70 for the 3 shops in zone D2.

**Label:** *likely meets* = median ≤ limit · *needs improvement* = limit < median ≤ 2 × limit · *needs deep
retrofit* = median > 2 × limit · *no HE0 limit (useful area ≤ 50 m²)* · *no comparables*.

**Energy today** (for policy makers, ranges): Σ p25 × built × 0.75 to Σ p75 × built × 0.90, for shops with a CAT
area and comparables; exact duplicate premises counted once (6,072).

| | premises | deep retrofit | improvement | likely meets | no HE0 limit | no comparables | with area | built m² | MWh/year |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **All empty shops** | 6,072 | 5,325 | 58 | 1 | 621 | 67 | 5,303 | 862,100 | 91,840–172,800 |
| **Funnel candidates** | 1,157 | 1,032 | 15 | 0 | 109 | 1 | 1,002 | 143,600 | 14,950–27,990 |

HE0 scope, all: applies 2,392 · uncertain 2,292 · outside 621 · unknown 767 (candidates: 620 · 273 · 109 · 155).
Levels used: barri 5,584 · building 378 · district 41 · city 1 · none 68. Building year known for 6,046 of 6,149.
Medians across shops: 178 kWh/m²·year (54–259).

| District | premises | HE0 applies / uncertain / unknown | deep retrofit | improvement | no HE0 limit | MWh/year | candidates | of which deep retrofit | candidates' MWh/year |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ciutat Vella | 602 | 213 / 179 / 160 | 539 | 7 | 50 | 11,430–21,920 | 131 | 123 | 1,560–3,090 |
| Eixample | 1,209 | 609 / 412 / 132 | 1,142 | 8 | 56 | 16,180–30,350 | 253 | 240 | 4,920–9,250 |
| Gràcia | 567 | 209 / 159 / 141 | 507 | 0 | 58 | 4,810–9,000 | 141 | 129 | 1,410–2,660 |
| Horta-Guinardó | 483 | 145 / 227 / 28 | 393 | 4 | 83 | 4,930–9,250 | 102 | 84 | 1,030–1,870 |
| Les Corts | 301 | 134 / 123 / 15 | 263 | 9 | 29 | 3,460–6,520 | 29 | 28 | 400–740 |
| Nou Barris | 448 | 119 / 219 / 40 | 374 | 0 | 70 | 3,370–5,940 | 98 | 83 | 1,060–1,890 |
| Sant Andreu | 475 | 200 / 175 / 35 | 403 | 2 | 65 | 8,020–14,350 | 85 | 70 | 910–1,660 |
| Sant Martí | 704 | 268 / 249 / 125 | 594 | 19 | 62 | 20,460–39,260 | 75 | 66 | 990–1,820 |
| Sants-Montjuïc | 664 | 287 / 254 / 52 | 574 | 6 | 71 | 14,490–26,990 | 141 | 122 | 1,620–2,980 |
| Sarrià-Sant Gervasi | 619 | 208 / 295 / 39 | 536 | 3 | 77 | 4,700–9,190 | 102 | 87 | 1,040–2,020 |

(The one "likely meets" shop is in Sant Martí.)

**Limits.** An estimate from neighbouring certificates, **not a certificate of this shop**. Certificates exist only
for dwellings sold, let or renovated, so they are not a random sample. Ground floors usually perform worse than the
building average (more exposed floor, shopfronts), so the shop itself is likely at or above these values. "Energy
today" is what homes like these use, applied to the shop's built area: a size of the stock, not a forecast. The
labels compare existing homes with the limit a conversion project must meet; meeting it is the project's job.
`energy.json` holds no per-shop m² (CAT licence): only the scope label and the totals.

**Known issue.** On this PC the polygon loop sometimes crashed the interpreter (segfault in Python 3.12, corrupted
objects in Python 3.14) with no change in the data. With a bounding-box filter, three full runs gave the same file
(sha256 067564a2…); check the hash of a new run against a second one.
