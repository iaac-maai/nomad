# 9 · Energy

What existing Barcelona homes use today, as a reference for the energy rules of a shop becoming a home. The rule
cards themselves (CTE DB-HE HE0/HE1 for a change of use, funding) stay in `4_laws_and_rules/`.

- **Input:** `input/icaen/icaen_bcn_residential.csv`: ICAEN energy certificates (raw download, git-ignored, rebuilt by
  `icaen.py fetch`).
- **Code:** `code/icaen.py` (download and summary), tests in `code/test_icaen.py`.
- **Output:** `output/icaen_summary.json` (counts, joins and distributions only; no address or dwelling).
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
