# Funding for a shop turned into a home: what the texts say

Checked on 2 Dec 2026 against the pinned official PDFs (`input/rulebook/sources.lock.json`; card
`ES-RD326-2026-funding-01` in `output/rules/rules.json`). Quotes are word for word; pages are the PDFs' own pages.
This is a reading of the texts, not legal advice.

## 1. State Housing Plan 2026–2030 (RD 326/2026, BOE consolidated, last modified 22 Oct 2026)

**Empty homes (art. 113, p. 62):** up to **30.000 € per home**, or 35.000 € in towns of 10,000 people or fewer.
- What it pays for: "el fomento de la rehabilitación de viviendas vacías que se vayan a destinar al alquiler social o
  asequible" (113.1).
- Conditions: the home has been empty "durante un plazo mínimo de dos años inmediatamente anteriores al momento de
  concesión de la ayuda", and is then let as social or affordable housing "durante un plazo mínimo de cinco años"
  (113.3).
- Where: "Las viviendas vacías situadas en edificios de tipología residencial de vivienda que se rehabiliten con los
  mismos requisitos técnicos previstos para la ayuda a la rehabilitación en las viviendas" (113.5 b).

**Rehabilitation in the promotion aids** (arts. 23, 51, 55, 61). The exact words "rehabilitación de edificios
existentes" appear **once, in art. 51** (p. 38). The other articles word it differently:

| art. | page | wording |
| --- | --- | --- |
| 23 | 30 | "rehabilitación de un edificio previamente existente" |
| 55 | 39 | "incluso procedentes de la rehabilitación de edificios"; ≤ 750 €/m² of useful area for rent |
| 61 | 42 | "actuaciones que procedan de la rehabilitación de edificios" |

**Annexes:**
- **Anexo I** (p. 84) is for *viviendas de nueva construcción* aided under arts. 24, 34, 51, 61, 90 and 140. Zone C:
  Cep,nren ≤ 25,6 kWh/m²·year.
- **Anexo II** (p. 85) pays rehabilitation per home: 13.000 € or 20.500 €, depending on the energy saving (45–60 % or
  ≥ 60 %). It also pays **per m² of "locales comerciales u otros usos"** (145 or 228 €/m²), which stay in another use.

**"Cambio de uso" appears 0 times** in the whole consolidated RD (full-text search; "cambio(s) de/del uso(s)").

## 2. Consorci de l'Habitatge de Barcelona, 2026

I found no separate "2026 rehabilitation bases" document. Two 2026 calls are pinned:

- **NextGenerationEU rehabilitation call**, consolidated after the amendment (BOPB 23-3-2026, CVE 202610053289): "subvencions per rehabilitar els edificis i millores de l’habitabilitat d'ús residencial de la ciutat de Barcelona"
  (p. 2). Conditions:
  - **The building**, not the dwelling, must be mainly residential: "Almenys el 50% de la seva superfície construïda
    sobre rasant, exclosa la planta baixa o plantes inferiors si té o tenen altres usos compatibles, tingui ús
    residencial d’habitatge." (p. 11; again p. 19)
  - The two extra grants (vulnerability and territorial cohesion) need the owner's home: "Ser propietari/ària o
    usufructuari/ària de l’habitatge afectat i que aquest constitueixi la seva residència habitual i permanent." (pp.
    14, 16)
  - Shops are paid as "locals comercials o altres usos (quantia per m2)" (p. 13).
- **Interior rehabilitation for the rental pool** (BOPB 12-2-2026, CVE 202610026614, BDNS 880145): "subvencions
  adreçades a propietaris d’habitatges d’ús residencial per actuacions a l’interior d’habitatges per incorporar a la
  Borsa d’Habitatges de Lloguer de Barcelona" (p. 2). **The dwelling must already be a dwelling** ("habitatges d’ús
  residencial"). The exact words "ús d'habitatge" do not appear; applications closed on 30 Nov 2026.

Neither call contains "canvi d'ús".

## 3. What is uncertain

1. **Is a former shop a "vivienda vacía" under art. 113?** It is not a home before the works, and it was not "empty for
   two years" *as a home*. The decree does not say; whether it counts is not stated anywhere in the text.
2. **Is the shop's building "de tipología residencial de vivienda"?** Most are: homes above a ground-floor shop. The
   Consorci's 50 % test also leaves the ground floor out.
3. **Does a conversion count as "rehabilitación" (arts. 23, 51, 55, 61) or as new homes ("nueva construcción",
   Anexo I)?** If it counts as new, the zone C limit would be Cep,nren ≤ 25,6, far below HE 0's 65 for a change of
   use.
4. **Catalonia's definition of an empty home** decides the "two years empty" test (113.4: "el que tuviera regulado la
   correspondiente comunidad autónoma"). It has not been checked here.

## 4. The question sent to the Agència de l'Habitatge de Catalunya

Sent on **1 Dec 2026** through the Generalitat contact form (ID **Z6TGS7D93**), in Spanish. It asks three things
(summarised here in English; the Spanish text is not kept in the repo):

1. Can converting an empty commercial premises into a home (a change of use) get aid under **any line of the Plan
   Estatal de Vivienda 2026–2030 or the Agència's programmes**? For example, does protected housing that comes from
   the **rehabilitation of existing buildings (arts. 51 and 55)** include it?
2. If so, **which energy requirement applies**: the Plan's **Anexo I** (zone C: Cep,nren ≤ 25,6 kWh/m²·year), or the
   **CTE DB-HE limits for a change of use** (zone C: Cep,nren,lim 65, Cep,tot,lim 90)?
3. Is there **any real case in Catalonia** of a shop-to-home conversion that received aid?

Until the answer comes, NOMAD shows funding as an **open question**, not as eligible.
