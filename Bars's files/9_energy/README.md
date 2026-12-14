# 9 · Energy

What existing Barcelona homes use today, as a reference for the energy rules of a shop becoming a home. The rule
cards themselves (CTE DB-HE HE0/HE1 for a change of use, funding) stay in `4_laws_and_rules/`.

- **Input** (git-ignored): `input/icaen/icaen_bcn_residential.csv`: ICAEN energy certificates (`icaen.py fetch`);
  `input/barris/BarcelonaCiutat_Barris.csv` (`icaen.py barris`); the Catastro CAT file and the census, read in place.
- **Code:** `code/icaen.py` (download and summary), tests in `code/test_icaen.py`; `co2.py`, `ground_floor.py`,
  `energy_ground.py`, `energy_bill.py`, `validate_real.py`, `converted.py`, `energy_poverty.py`, `cost.py`, `savings.py`,
  `icaen_systems.py`, `energy_class.py` (sections below). `run_all.bat` reruns the whole chain (energy, noise,
  sustainability) after the site's funnel changes.
- **Output:** `output/icaen_summary.json` (counts, joins and distributions only; no address or dwelling).
  `output/energy.json`: ENERGY v1.1 per shop (comparable homes, HE0 label, reduction needed; no m²).
  `co2.json`, `ground_floor.json`, `energy_ground.json`, `energy_bill.json`, `validation_real.json`, `converted.json`,
  `energy_poverty.json`, `cost.json`, `savings.json`, `fuel_and_renovation.json` (sections below).
- **Used by:** `10_sustainability/` (SUSTAINABILITY v1.3), the HE0 card's context.
- **Funnel:** the live site's answers (`Alvaro's files/app/data/premises.json`, column `ans`), synced on 14 Dec 2026:
  **1,258 candidates** (modelled) and **2,431 likely candidates** (estimated shape: `not modelled` with estimated homes,
  `hest > 0`). On 14 Dec 2026 NOMAD stopped using the retail rule "keep it a shop", because it did not work well; before
  that the funnel had 1,187 and 2,198. Values per shop did not change, only the candidate totals.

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

## ENERGY v1.1: comparable homes for each empty shop (Dec 2026)

`python "Bars's files/9_energy/code/icaen.py" shops --cat <CAT file> --census <census CSV>` → `output/energy.json`,
keyed by `shop_idx` (the row of `5_daylight/output/daylight_vsc_v2.csv`; `key` = ref|x|y). No model is trained:
every number comes from real ICAEN certificates. Use the cadaster env's Python 3.12 (see "Known issue" below).

**Per shop:** district, barri, building reference, the building's **age band** (Catastro CAT file, record 13: the
year of the construction unit with the most housing; only the band is published), facade bearing and VSC class
(VSC v2), the funnel answer (Bhavini's `premises.json`, VSC v2 funnel), and from comparable homes: non-renewable
primary energy **p25 / median / p75** (kWh/m²·year), share of class **A–B** and **E–G**, the **level** used and **n**;
then the **reduction needed** to meet HE0 and its **band** (below).

**Comparable homes** (latest certificate per dwelling): the first level with enough certificates:
a) the same building (14-character cadastral reference), **≥ 5** (v1.1; v1 asked 20); b) the same barri and age band,
c) the same district and age band, d) the city and age band, **≥ 20** each. Barris: Open Data BCN
`BarcelonaCiutat_Barris.csv` (CC BY 4.0), git-ignored in `input/barris/` (`icaen.py barris`); names are compared
without accents, spaces or hyphens ("el Poble Sec" = "el Poble-sec"). Without a building year only level a) can match.

**HE0 scope** (card `CTE-HE0-change-of-use-01`: HE0 applies to a change of use only above 50 m² useful). The shop's
built areas come from the CAT file exactly as the Annex 4 tool picks the unit (`energy_cards.cat_areas`), in memory
only: **outside** = even the largest candidate, basement included, is ≤ 50 m² built; **applies** = ground-floor built
× 0.75 > 50 m²; **uncertain** = in between; **unknown** = no CAT area. Useful / built = 0.75–0.90 is our assumption,
not law. **Limit:** 65 kWh/m²·year in zone C; 70 for the 3 shops in zone D2.

**Label:** *likely meets* = median ≤ limit · *needs improvement* = limit < median ≤ 2 × limit · *needs deep
retrofit* = median > 2 × limit · *no HE0 limit (useful area ≤ 50 m²)* · *no comparables*.

**Reduction needed to meet HE0** (v1.1): `cut_p25`, `cut_p50`, `cut_p75` = (q − limit) / q, in % of the energy of
comparable homes today, for q = p25, median, p75; **0** if already at or below the limit; **null** without an HE0 limit
(useful area ≤ 50 m²) or without comparables. `cut_band`, from the median: **< 30 %**, **30–60 %**, **> 60 %**.
A higher p75 gives a larger cut, so read the three together as a range.

**Energy today** (for policy makers, ranges): Σ p25 × built × 0.75 to Σ p75 × built × 0.90, for shops with a CAT
area and comparables; exact duplicate premises counted once (6,072).

| | premises | deep retrofit | improvement | likely meets | no HE0 limit | no comparables | with area | built m² | MWh/year |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **All empty shops** | 6,072 | 5,192 | 186 | 6 | 621 | 67 | 5,303 | 862,100 | 92,770–170,720 |
| **Funnel candidates** | 1,258 | 1,099 | 33 | 2 | 122 | 2 | 1,096 | 156,800 | 16,690–29,960 |
| **Likely candidates (estimated shape)** | 2,431 | | | | | | | | 39,580–73,290 |

**Reduction needed (band from the median):**

| | < 30 % | 30–60 % | > 60 % | no HE0 limit or no comparables |
| --- | ---: | ---: | ---: | ---: |
| **All empty shops** (6,072) | 16 | 1,309 | 4,059 | 688 |
| **Funnel candidates** (1,258) | 4 | 234 | 896 | 124 |

Median of `cut_p50` across shops: 63 % (0–83 %).

HE0 scope, all: applies 2,392 · uncertain 2,292 · outside 621 · unknown 767 (candidates: 671 · 303 · 122 · 162).
**Levels used** (6,072 premises): building **2,642** (v1: 378) · barri 3,321 · district 40 · city 1 · none 68; for
the candidates: building 435 · barri 815 · district 5 · city 1 · none 2. By `shop_idx` (6,149 rows, duplicates
included) 2,642 shops match their own building. Building year known for 6,046 of 6,149. Medians across shops:
178 kWh/m²·year (27–382; v1: 54–259, the same-building level reaches more extreme buildings).

| District | premises | deep retrofit | improvement | likely meets | no HE0 limit | cut < 30 / 30–60 / > 60 % | MWh/year |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ciutat Vella | 602 | 523 | 23 | 0 | 50 | 0 / 65 / 481 | 11,500–21,630 |
| Eixample | 1,209 | 1,091 | 57 | 2 | 56 | 4 / 486 / 660 | 16,400–29,640 |
| Gràcia | 567 | 497 | 10 | 0 | 58 | 0 / 55 / 452 | 4,950–8,800 |
| Horta-Guinardó | 483 | 387 | 8 | 2 | 83 | 2 / 37 / 358 | 4,990–9,170 |
| Les Corts | 301 | 255 | 17 | 0 | 29 | 0 / 93 / 179 | 3,520–6,420 |
| Nou Barris | 448 | 372 | 2 | 0 | 70 | 1 / 25 / 348 | 3,400–5,850 |
| Sant Andreu | 475 | 398 | 7 | 0 | 65 | 1 / 52 / 352 | 8,050–14,210 |
| Sant Martí | 704 | 589 | 23 | 2 | 62 | 7 / 151 / 456 | 20,510–39,130 |
| Sants-Montjuïc | 664 | 567 | 13 | 0 | 71 | 0 / 96 / 484 | 14,590–26,800 |
| Sarrià-Sant Gervasi | 619 | 513 | 26 | 0 | 77 | 1 / 249 / 289 | 4,870–9,060 |

Candidates and likely candidates by district: `summary` in `output/energy.json` and `output/co2.json`.

**Why 5 for the same building.** Homes in the shop's own building share its walls, age and orientation, so a few of
them are a closer match than 20 homes of the same age elsewhere in the barri. With 5 certificates the range (p25–p75)
is wide; `n` is in every row so a reader can see it.

**Limits.** An estimate from neighbouring certificates, **not a certificate of this shop**. Certificates exist only
for dwellings sold, let or renovated, so they are not a random sample. Ground floors usually perform worse than the
building average (more exposed floor, shopfronts), so the shop itself is likely at or above these values. "Energy
today" is what homes like these use, applied to the shop's built area: a size of the stock, not a forecast. The
labels compare existing homes with the limit a conversion project must meet; meeting it is the project's job.
`energy.json` holds no per-shop m² (CAT licence): only the scope label and the totals.

**Known issue.** On this PC the polygon loop sometimes crashed the interpreter (segfault in Python 3.12, corrupted
objects in Python 3.14) with no change in the data. With a bounding-box filter, three full runs gave the same file
(v1 sha256 067564a2…). ENERGY v1.1: two runs on 2 Dec 2026 gave the same file (sha256 98a3b830…); check the hash
of a new run against a second one.

## CO2 (Dec 2026)

`code/co2.py` -> `output/co2.json`: CO2 per shop (kg CO2/m²·yr, p25/median/p75) = the energy v1.1 range × the median
CO2/energy ratio of ICAEN homes of the same age band (latest certificate per dwelling; 218,245 dwellings). City ratio
0.209 kg CO2 per kWh of non-renewable primary energy (0.184–0.210 by age band).

| | MWh/yr today | t CO2/yr today |
|---|---|---|
| All empty shops (5,303 with an area) | 92,770–170,720 | 19,384–35,671 |
| Funnel candidates (1,258) | 16,690–29,960 | 3,487–6,260 |
| Likely candidates (2,431, estimated shape) | 39,580–73,290 | 8,270–15,314 |

Median shop: 37 kg CO2/m²·yr. An estimate from neighbouring homes, not a certificate of the shop.

## Ground floor (ENERGY v1.2, Dec 2026)

`code/ground_floor.py` (fetch, report) -> `output/ground_floor.json`: ICAEN dwellings with their floor (`pis`). In 5,519
buildings with both a ground-floor home and upper-floor homes (7,486 pairs), the ground-floor home uses ×1.08
non-renewable primary energy and ×1.15 heating demand (medians; 1.00–1.10 by age band, smaller in newer buildings).
`code/energy_ground.py` -> `output/energy_ground.json`: the energy range × the ratio of the shop's age band; cut needed
recomputed. `energy.json` (v1.1) is unchanged.

| Cut needed | v1.1 all | v1.2 all | v1.1 candidates | v1.2 candidates |
|---|---|---|---|---|
| < 30 % | 16 | 14 | 4 | 4 |
| 30–60 % | 1,309 | 557 | 234 | 97 |
| > 60 % | 4,059 | 4,813 | 896 | 1,033 |

Energy today with the ground-floor ratio: all shops 100,284–184,548 MWh/yr, candidates 18,042–32,387 MWh/yr.

## Energy bill (Dec 2026)

`code/energy_bill.py` -> `output/energy_bill.json`. Final energy = the ENERGY v1.2 range × the ICAEN ratio final /
non-renewable primary energy by age band (city 0.807). Prices: Eurostat, Spain, households, all taxes, 2026-S1:
electricity 0.2509 EUR/kWh (nrg_pc_204, 2,500–4,999 kWh), gas 0.0787 EUR/kWh (nrg_pc_202, 20–199 GJ). The fuel mix is
unknown, so the bill is a range from all-gas to all-electric. The ICAEN field `cost_anual_aproximat_d_energia` is not
used (median 11.5 EUR per dwelling per year: not a real bill).

Median shop: 152 kWh/m²·yr final energy, 12–38 EUR/m²·yr: a 50 m² home 600–1,911 EUR/yr, a 70 m² home 839–2,675
EUR/yr. Heating, hot water and cooling only (the certificate's scope), before any retrofit. An estimate, not a bill.

## Validation against metered energy (Dec 2026)

`code/validate_real.py compare` -> `output/validation_real.json`. Barcelona's metered domestic energy in 2024 (ICAEN
open data: electricity 8idm-becu "USOS DOMESTICS" 1,914 GWh; piped gas qvqg-zag8 "DOMÈSTIC" 1,519 GWh, PCS/1.11 -> PCI)
over its residential units and area (Catastro, Open Data BCN est-cadastre-carrecs-us 2026: 707,269 units,
68.4 M m²):

| | Metered (all uses) | Certificates (heating, hot water, cooling) |
|---|---|---|
| kWh per dwelling per year | 4,854 | 10,591 (mean), 8,529 (median) |
| kWh per m² per year | 50 | 132 (median) |

Metered use is about 46 % of the certificates, although it covers more uses (a performance gap / prebound effect).
Limits: the units include empty and second homes; LPG, district heating and heat pumps are not separated.
Consequence: legal compliance (HE0) stays on the certificate basis, the same method the law uses; bills and CO2 from
certificates are "standard use" and real use is likely about half.

Metered-use ranges (`validate_real.py apply`): bills, CO2 and MWh × 0.46 are added next to the standard-use values in
`energy_bill.json`, `co2.json` and `energy_ground.json`. A 50 m² home: 600–1,911 EUR/yr standard, 276–879 metered.
Candidates: 3,487–6,260 t CO2/yr standard, 1,604–2,880 metered.

## Likely real conversions (Dec 2026)

`code/converted.py` (fetch, report) -> `output/converted.json`. Ground-floor dwellings in Barcelona buildings older
than 1980 whose certificate uses a CTE construction rule, i.e. the home was rebuilt to the current code: likely
conversions or full rebuilds (not certain). ICAEN, latest certificate per dwelling; "new building" certificates of
ground floors in old buildings are almost absent (1), so the construction rule is the signal.

| Group | n | Median kWh/m²·yr | Meets 65 |
|---|---|---|---|
| Other ground-floor homes (pre-1980 rules) | 6,247 | 208 | 0.6 % |
| Rebuilt to CTE 2006 | 23 | 135 | 8.7 % |
| Rebuilt to CTE 2013 | 59 | 115 | 11.9 % |
| Rebuilt to CTE 2019 (HE0 change-of-use limits apply) | 69 | 77 | 31.9 % |

The ~60 % cut that ENERGY v1.2 asks for is what real recent conversions achieve, but only a third reach the limit.
Some of these homes may be 50 m² or smaller (outside HE0), so the share is a lower bound of compliance.

## Energy poverty risk (Dec 2026)

`code/energy_poverty.py` -> `output/energy_poverty.json`. The yearly bill of a 50 m² home (energy_bill.json; standard
use and metered use = × 0.46) over the disposable household income per person of the shop's **own census section**,
2023 (Open Data BCN, renda-disponible-llars-bcn, CC BY 4.0; section polygons BarcelonaCiutat_SeccionsCensals.csv,
CC BY 4.0; all 6,046 shops with a bill fall in a section). Until 3 Dec 2026 the barri mean was used; it hid about
8 % of the shops at risk (candidates 214 -> 228, all shops 1,001 -> 1,082). Scenario: a one-person household.
Indicator: bill over 10 % of income (the "10 % rule", Boardman).

| | Median share of income | Candidates over 10 % (of 1,256) | All shops over 10 % (of 6,004) |
|---|---|---|---|
| Metered use (gas – electric) | 1.1 % – 3.5 % | 0 | 1 |
| Standard use, all electric | – | 239 | 1,082 |

Highest shares among candidates (metered, all electric, by barri): la Trinitat Vella, el Bon Pastor, les Roquetes, Verdun, el Carmel,
la Prosperitat, el Raval (5–7 %). Limits: a section mean still hides the poorest households; part of the gap between
metered and standard use is homes heated below comfort (hidden energy poverty), so a low bill is not always good news.

## Conversion cost (Dec 2026)

`code/cost.py` -> `output/cost.json`. Built m² (Catastro, NOMAD estimate; the "energy today" totals of `energy.json`)
× cost per m² of works.

| Scenario | EUR/m² | Source |
|---|---|---|
| Official | 536–670 | Ajuntament de Barcelona, ICIO 2026, Group VI 1,125.86 × 0.4–0.5, × 1.19 for contractor overheads (13 %) and profit (6 %), RGLCAP art. 131; excl. VAT and fees |
| Market | 600–800 + VAT | OCU 2026, full reform in Barcelona |

| | Built m² | Works, official | Works, market |
|---|---|---|---|
| All empty shops (5,303 with an area) | 862,100 | 462–578 M€ | 517–690 M€ |
| Funnel candidates (1,096 with an area) | 156,800 | 84–105 M€ | 94–125 M€ |

Likely candidates (estimated shape) and districts: `totals` in `output/cost.json`. The two independent sources overlap,
which supports the range. A 50 m² home: works 26,800–40,000 € + change-of-use fee (1,200–1,500 €) + architect
(4,000–10,000 €) + ICIO (2–4 % of works) = **32,500–53,100 €**. Upper reference: new build 1,058 €/m² (ATC 2026).
Deep energy retrofit (200–450 €/m², market guides) is not added: insulation and windows are inside the conversion
budget. Both scenarios exclude VAT. Totals only; no per-shop m² is published.

## Avoided energy and CO2 (Dec 2026)

`code/savings.py` -> `output/savings.json`. A shop converted to a home that meets the rules, compared with a typical
existing home like its neighbours (ENERGY v1.2). **Not a saving on today's use**: an empty shop uses no energy, so a
conversion adds use; this is the energy a rule-compliant conversion avoids compared with the existing stock.
After conversion: 65 kWh/m²·yr (HE0 limit) or 77 (median of 69 ground-floor homes rebuilt to CTE 2019, `converted.json`).
CO2 with the ICAEN city ratio (0.209 kg/kWh).

| Funnel candidates (1,258) | Avoided MWh/yr | Avoided t CO2/yr | Avoided MWh/yr vs metered use |
|---|---|---|---|
| To the legal limit (65) | 10,398–23,214 | 2,172–4,849 | 655–5,725 |
| As real conversions (77) | 8,987–21,521 | 1,877–4,496 | −756–4,032 |

All empty shops (legal limit): 58,257–134,115 MWh/yr, 12,170–28,017 t CO2/yr. Against metered use the gap is much
smaller: today's homes use about half of their certificate energy (prebound effect, many are heated below comfort),
so much of the gain is comfort rather than lower bills. CO2 keeps today's fuel mix; an all-electric home would avoid
more. Totals only; no per-shop m².

## Heating fuel and real renovations (Dec 2026)

`code/icaen_systems.py` (fetch, explore, report) -> `output/fuel_and_renovation.json`. ICAEN certificates (j6ii-t3w2).
**Fuel:** heating CO2 / heating energy per certificate (kg per kWh of non-renewable primary energy) clusters at
0.212 (natural gas; LPG 0.211 cannot be told apart), 0.169 (electricity) and 0.264 (heating oil), the IDAE/RITE 2016
factors used by every certificate since 2016; anything else is a mixed system. City (latest per dwelling, 217,997):
gas 65.5 %, electric 16.7 %, mixed or other 17.6 %, oil 0.1 %; electric share by entry year 12.9 % (2016) -> 20.7 % (2026).
Per shop: the fuel shares of comparable homes (same building ≥ 5, else barri) and the expected bill, the bill range
weighted by the gas / electric share: median 17.5 EUR/m²·yr standard use (range 12–38 before).

**Real renovations:** 1,336 dwellings certified twice, the later one marked as an energy renovation.
| Works | n | Median change | p25 – p75 |
|---|---|---|---|
| All | 1,336 | −27.5 % | −52 % – −8 % |
| Windows only | 325 | −9.9 % | −21 % – −4 % |
| Windows + installations | 191 | −35.6 % | −52 % – −20 % |
| Installations only | 99 | −52.3 % | −68 % – −33 % |
| Insulation + windows + installations | 195 | −54.1 % | −71 % – −29 % |
392 entries use numeric codes whose meaning is not documented (−22 %), shown apart. A conversion needs about a
60 % cut; even the full package reaches −54 % at the median, and new heating systems do most of the work.

## Can a shop get a certificate letter? (Dec 2026)

`code/energy_class.py explore`: class limits seen in 184,656 ICAEN certificates (flats in blocks, zone C, latest per
dwelling). E/F and F/G are clear (about 212 and 241 kWh/m²·yr), but A–D overlap widely (class C spans about
44–192), because the Spanish scale rates each home against a reference for its own building. A letter from the
energy value alone would be wrong for A–D, so the site shows the class shares of comparable homes instead
(`share_ab`, `share_efg`).