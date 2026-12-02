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
