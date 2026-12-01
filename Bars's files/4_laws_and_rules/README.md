# 4 · Laws and rules

- **Input:** official law PDFs kept locally under ignored `nomad/02_Code/data/`; pinned versions are recorded in `input/rulebook/sources.lock.json`.
- **Code:** scripts in `code/` build and verify the rule cards.
- **Output:** checked `rules.json` and `annex4.json` in `output/rules/`; `annex4_cards.py` also refreshes `app/data/nomad.json`.
- **Used by:** Bars's previous site. Run `python "Bars's files/4_laws_and_rules/code/check_quotes.py"` from repo root to verify quotes.

## Energy and funding cards (Dec 2026)

`code/energy_cards.py` writes three cards into `output/rules/rules.json` from the pinned PDFs and stops unless every
quote is found word for word on its page (`code/test_energy_cards.py`, 18 tests). Sources pinned with
`get_rulebook.py --add` (URL, version date, sha256): CTE DB-HE and its commented version DccHE, RD 326/2026 (BOE
consolidated, last modified 22 Oct 2026), and two Consorci de l'Habitatge de Barcelona calls (BOPB, see FUNDING.md).

| Card | What it says | Where |
| --- | --- | --- |
| `CTE-HE0-change-of-use-01` | HE 0 applies to a change of use only when the useful area is **over 50 m²**, and then to the unit that changes use. Zone C, change of use to private residential: Cep,nren,lim **65**, Cep,tot,lim **90** kWh/m²·year. Barcelona is **C2 up to 250 m** of altitude | DB-HE p. 9, 10, 46; DccHE p. 9 |
| `CTE-HE1-change-of-use-01` | HE 1 applies to **every** change of use. Zone C: Klim 0,73 (V/A ≤ 1) to 0,81 W/m²K (V/A ≥ 4) | DB-HE p. 15, 16 |
| `ES-RD326-2026-funding-01` | Empty-home aid ≤ 30.000 € per home (art. 113); the decree never says "cambio de uso" (0 hits): open question | RD 326/2026 p. 62 and others |

**Shops outside HE 0 (useful area ≤ 50 m²)**, `energy_cards.py small --cat <CAT file>`.

*Area source:* the built area of each premises' unit in the Catastro CAT file (records 14, 15). The unit is picked
exactly as in Bars's Annex 4 tool (`6_check_the_shop/code/annex4_grup.py`: by door, the only candidate, or several
candidates that give the same group), counted per unique premises (`ref|x|y`, 6,072). 5,305 have an area. 767 have
none, the same as Annex 4's "unknown": the Catastro records the ground floor as housing (558), no ground-floor
construction (78), parcel not in the CAT file (49), candidates that disagree (75), data mismatch (7). The m² stay on
this computer (CAT licence); only these counts are published.

*Useful area* is not in the Catastro. Two estimates:
- **surely ≤ 50 m²**: no ratio needed. Even the largest candidate unit's built area, its own basement included, is
  ≤ 50 m², and useful area is always below built area.
- **up to**: useful = the unit's ground-floor built area × 0.90, or × 0.75. The ratio range is **our assumption, not
  law**.

| district | premises | with area | surely | up to (× 0.90) | up to (× 0.75) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ciutat Vella | 602 | 442 | 50 | 188 | 229 |
| Eixample | 1,209 | 1,077 | 56 | 412 | 468 |
| Gràcia | 567 | 426 | 58 | 194 | 217 |
| Horta-Guinardó | 483 | 455 | 83 | 280 | 310 |
| Les Corts | 301 | 286 | 29 | 122 | 152 |
| Nou Barris | 448 | 408 | 70 | 255 | 289 |
| Sant Andreu | 475 | 440 | 65 | 203 | 240 |
| Sant Martí | 704 | 579 | 62 | 269 | 311 |
| Sants-Montjuïc | 664 | 612 | 71 | 275 | 325 |
| Sarrià-Sant Gervasi | 619 | 580 | 77 | 332 | 372 |
| **all** | **6,072** | **5,305** | **621** | **2,530** | **2,913** |

**Result:** between 621 and about 2,900 of the 5,305 shops with an area are outside HE 0. "Surely" is low because
most premises have several candidate units, and the largest one counts. HE 1 applies to all of them.

*Cross-check* with Bhavini's `app/data/cut_shells.json` (read only), which covers 2,883 of these premises. Her cut
areas are built areas with the share of common parts, rounded to 10 m², and a median 21 m² larger than the CAT
ground-floor area. Only 28 % agree within 10 m², and 68 % fall on the same side of 50 m². So the two sources differ a
lot for single shops. The CAT figure is used here because it is the unit's own registered area.
