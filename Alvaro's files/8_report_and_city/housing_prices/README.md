# Housing prices (step 8, report and city)

Where a home sits against Barcelona's rent and sale prices, from official sources only: average rent of new contracts
by city, district and all 73 barris (2000 to mid-2026), registered second-hand sale prices by barri (2019 to 2025),
rent by postcode (Tax Agency), household income, and older series used as checks. Every number keeps its source;
nothing is estimated or filled in. Published as the artifact *Barcelona Housing Price Sources* (version 3, 29 Nov 2026).

## Structure

```
8_report_and_city/housing_prices/
├── README.md
├── code/
│   ├── prices.py      # the whole test: sales, data, site, v1 (and a tiny .xlsx reader)
│   └── page.html      # the published page (reads v3.json and lookup.json)
├── input/             # local only (downloads; several licences not checked yet)
│   ├── gencat_xlsx/   # Generalitat: rent by district and barri (yearly, quarterly), contracts, O-HB tables
│   ├── sale_pdf/      # Generalitat: registered sales by barri, yearly PDFs 2019-2025 (+ their text)
│   ├── data_raw/      # Open Data BCN (income, asking prices, cadastral values), INE, Tax Agency pages
│   └── ohb_raw/       # O-HB pages saved while looking for the files
└── output/            # local only, rebuilt by the script
    ├── sale_bcn.json  # sales by barri, each row with its PDF and page
    ├── v3.json        # the page's data
    ├── lookup.json    # each NOMAD premises -> district, barri, postcode (nearest postal address)
    ├── prices_v1.json # version 1's data, kept for the record
    └── site/          # page + data, ready to publish
```

Addresses come from `../../0_shared_input/addresses/` (shared with `../green_space_access`).

## How to run

From the repo root (`sales` needs `pdftotext`, which comes with Git for Windows):

```
python "Alvaro's files/8_report_and_city/housing_prices/code/prices.py" sales
python "Alvaro's files/8_report_and_city/housing_prices/code/prices.py" data
python "Alvaro's files/8_report_and_city/housing_prices/code/prices.py" site
python "Alvaro's files/8_report_and_city/housing_prices/code/prices.py" app     # the NOMAD app's step 7
```

`app` writes `Bhavini's files/app/data/prices.json` (every area, rent by postcode, and the barri, district and postcode
of every empty shop, warehouse and office) and `districts.json` (the ten district outlines from
`../../0_shared_input/districts/`, Open Data BCN, CC BY 4.0), which the NOMAD app's steps 6 and 7 read.

## Results

- **Enough to build:** rent by barri (€/month and €/m², every year 2000 to 2025 and the first half of 2026) and
  second-hand sale prices by barri (€/m², 2019 to 2025).
- **Partly:** postcode level has rent only (Tax Agency, 2024); sales by postcode exist at the notaries but cannot be
  downloaded.
- **Address lookup:** with the full address list (1 Dec 2026) each premises snaps to its nearest postal address at a
  median 4.1 m, and the official barri agrees with NOMAD's own list for 5,982 of 6,149. Republished on 1 Dec 2026
  (artifact version 7): 75 premises got a corrected barri, district or postcode compared with the 29 Nov page, which
  used a partial address file.

## Sources and licences

| Source | What | Licence |
|---|---|---|
| Generalitat (Secretaria d'Habitatge, from INCASÒL deposits) | rent of new contracts by district and barri | not checked |
| Generalitat (property registrars, yearly PDFs) | registered sales by barri | not checked |
| Tax Agency (homes declared in IRPF) | rent by postcode, 2024 | not stated (check) |
| O-HB (Observatori Metropolità de l'Habitatge) | income vs prices since 2000, rent cap reports | not checked |
| Open Data BCN: household income, asking prices (2009-2015), cadastral values, postal addresses | checks and the lookup | CC BY 4.0 |
| INE: IPVA rent index | check | INE terms (not checked) |

## Limits and next steps

- Three rent sources mean three different things (new contracts, all contracts, an index): never mixed on one axis.
- Sale history by barri starts in 2019 (earlier years not found as files); small barris have few sales a year.
- Postcodes and barris do not line up; figures are means, not medians.
- **Before anything goes on the public NOMAD site:** check the Generalitat, Tax Agency, INE and O-HB terms.
- Next: ask the Generalitat for 2013-2018 sales by barri; re-download the rent files every quarter.
