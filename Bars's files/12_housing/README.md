# 12 · Housing need

`code/housing.py` -> `output/housing.json`. For a 50 m² home in each empty shop (the size used for the bill and the
cost): the barri rent of new contracts and the registered second-hand sale price (Alvaro's
`app/data/prices.json`, Generalitat; nothing estimated or filled in), against the barri income per person (Open
Data BCN, 2023, via `9_energy/output/energy_poverty.json`) and the conversion cost (`9_energy/output/cost.json`).

| 14 Dec 2026 funnel snapshot | Candidates (1,258) | All empty shops (6,149) |
|---|---|---|
| Rent of a 50 m² home, median | 830 €/month | 830 €/month |
| Rent / income, one-person household, median | 39 % | 38 % |
| Rent over 30 % of income | 1,131 | 5,313 |
| Sale value of a 50 m² home, median | 242,956 € | 244,204 € |
| Payback of the works (cost / yearly rent) | 3.3–5.3 years | 3.3–5.3 years |
| Sale value / cost of the works | 4.6–7.5 × | 4.6–7.5 × |

On 14 Dec 2026 NOMAD stopped using the retail rule "keep it a shop", because it did not work well: candidates 1,187 -> 1,258.

**How to read it.** Conversion pays back fast, but the price of the shop itself is unknown and left out, so the
real payback is much longer. Affordability is the issue: at market rent a converted home takes about 39 % of a
one-person household's income in its barri. Rent is the barri mean of all new contracts, so a ground-floor home
would likely rent for less (an upper bound). 30 % is a common affordability line, shown as a reference.

**Licence.** The Generalitat price files are "not checked" in Alvaro's README; until they are, `housing.json` is
not added to `sustainability.json` or the public site.s