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

**Shops outside HE 0 (useful area ≤ 50 m²)**, `energy_cards.py small`:
- Area source: the Catastro-derived area of each premises' cut shape in Bhavini's `app/data/cut_shells.json` (read
  only; `2_building/code/shop_data.py`). It is a **built** area: the Catastro unit's built area with its share of
  common parts. The team copy rounds it to 10 m².
- Coverage: 2,971 of the 6,149 premises rows have it; 3,178 have none.
- Useful area is not in the Catastro. Two estimates:
  - **surely ≤ 50 m² useful: 540 shops.** The rounded built area is ≤ 40 m², so the true built area is ≤ 45 m². Useful
    area is always below built area, so no ratio is needed.
  - **possibly ≤ 50 m² useful: up to 1,093 shops** with useful = built × 0.80–0.90, or up to 1,321 with × 0.75–0.90.
    The ratio is **our assumption, not law**.
- So between 540 and about 1,100 of the 2,971 shops with an area are outside HE 0. HE 1 applies to all of them.
