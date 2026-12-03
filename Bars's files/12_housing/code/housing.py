"""NOMAD - housing need: what a converted shop would rent or sell for, who could afford it, and how fast the
works pay back. Reads Alvaro's price data as it is (no new prices, nothing estimated or filled in):

  Alvaro's files/app/data/prices.json  (built by Alvaro's housing_prices/code/prices.py app)
    areas    : city, districts and barris; rent of new contracts (EUR/month and EUR/m2.month, by year,
               Generalitat, INCASOL deposits) and registered second-hand sale prices (EUR/m2, by year,
               Generalitat, property registrars)
    premises : district, barri and postcode of each empty shop, same row order as premises.json (shop_idx)
  Bars's files/9_energy/output/energy_poverty.json : barri income per person, 2023 (Open Data BCN, CC BY 4.0)
  Bars's files/9_energy/output/cost.json           : conversion cost of a 50 m2 home (official + market)

Per shop (50 m2 home, the same size as the bill and cost):
  rent_month      = barri rent EUR/m2.month (latest full year) x 50
  rent_share      = rent_month x 12 / barri income per person (one-person household, as for energy poverty);
                    over 30 % is a common affordability line (also the line of Spain's Ley 12/2023 for
                    stressed areas), shown as a reference
  sale_value      = barri sale EUR/m2 (latest year) x 50
  payback_years   = conversion cost / yearly rent (low = cheapest cost, high = dearest), before tax and upkeep
  value_over_cost = sale_value / conversion cost (works only; the price of the shop itself is unknown)
Licence: the Generalitat price files are 'not checked' in Alvaro's README; check before publishing.

  python "Bars's files\\12_housing\\code\\housing.py"
"""
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PRICES = ROOT / "Alvaro's files" / "app" / "data" / "prices.json"
PREMISES = ROOT / "Alvaro's files" / "app" / "data" / "premises.json"
POVERTY = ROOT / "Bars's files" / "9_energy" / "output" / "energy_poverty.json"
COST = ROOT / "Bars's files" / "9_energy" / "output" / "cost.json"
OUT = ROOT / "Bars's files" / "12_housing" / "output" / "housing.json"
HOME_M2 = 50
AFFORD = 0.30


def latest(series, full_years=True):
    """(year, value) of the latest year with a value; full_years skips half-year keys like '2026H1'."""
    ys = sorted((k for k, v in (series or {}).items() if v is not None and (k.isdigit() or not full_years)),
                reverse=True)
    return (ys[0], series[ys[0]]) if ys else (None, None)


def sale_key(area):
    return next((k for k in area if "sale" in k.lower() and "m2" in k.lower()), None) or \
        next((k for k in area if "sale" in k.lower()), None)


def funnel(p):
    c = p["cols"]
    i, h = c.index("ans"), c.index("hest")
    return ["likely candidate (estimated shape)" if r[i] == "not modelled" and (r[h] or 0) > 0 else r[i]
            for r in p["rows"]]


def main():
    pr = json.loads(PRICES.read_text(encoding="utf-8"))
    areas, look = pr["areas"], pr["premises"]
    ans = funnel(json.loads(PREMISES.read_text(encoding="utf-8")))
    assert len(look) == len(ans), f"prices.json premises {len(look)} != premises.json rows {len(ans)}"
    print("area keys (barri example):", list(next(a for a in areas.values() if a.get("lvl") == "barri")))
    pov = json.loads(POVERTY.read_text(encoding="utf-8"))
    ip = pov["cols"].index("income_per_person")
    home = json.loads(COST.read_text(encoding="utf-8"))["per_home"]
    cost_lo, cost_hi = home["total_EUR"]

    cols = ["barri", "rent_year", "rent_m2_month", "rent_month", "income_per_person", "rent_share",
            "sale_year", "sale_m2", "sale_value", "payback_years", "value_over_cost"]
    shops, groups = {}, defaultdict(list)
    for i, (lk, a) in enumerate(zip(look, ans)):
        di, bi = lk[0], lk[1]
        area = areas.get(bi) or areas.get(di) or {}
        ry, rm2 = latest(area.get("rent_m2"))
        sk = sale_key(area)
        sy, sm2 = latest(area.get(sk)) if sk else (None, None)
        row = pov["shops"].get(str(i))
        inc = row[ip] if row else None
        rent = round(rm2 * HOME_M2) if rm2 else None
        share = round(rent * 12 / inc, 3) if rent and inc else None
        sale = round(sm2 * HOME_M2) if sm2 else None
        pay = [round(cost_lo / (rent * 12), 1), round(cost_hi / (rent * 12), 1)] if rent else None
        voc = [round(sale / cost_hi, 1), round(sale / cost_lo, 1)] if sale else None
        rec = [area.get("name"), ry, rm2, rent, inc, share, sy, sm2, sale, pay, voc]
        shops[str(i)] = rec
        for g in ("all", {"candidate": "candidates", "likely candidate (estimated shape)": "likely_candidates"}.get(a)):
            if g:
                groups[g].append(rec)

    def med(vals):
        v = [x for x in vals if x is not None]
        return round(statistics.median(v), 2) if v else None

    summary = {}
    for g, recs in groups.items():
        summary[g] = {"shops": len(recs),
                      "median_rent_month_50m2": med(r[3] for r in recs),
                      "median_rent_share": med(r[5] for r in recs),
                      "rent_over_30pct_of_income": sum(1 for r in recs if r[5] is not None and r[5] > AFFORD),
                      "median_sale_value_50m2": med(r[8] for r in recs),
                      "median_payback_years": [med(r[9][0] for r in recs if r[9]), med(r[9][1] for r in recs if r[9])],
                      "median_value_over_cost": [med(r[10][0] for r in recs if r[10]),
                                                 med(r[10][1] for r in recs if r[10])],
                      "barris": len(Counter(r[0] for r in recs))}
    res = {"about": ("Housing need for a 50 m2 home in each empty shop: barri rent of new contracts and registered "
                     "sale prices (Alvaro's prices.json, Generalitat), against barri income per person (Open Data BCN) "
                     "and the conversion cost (cost.json). Rent share for a one-person household; 30 % shown as a "
                     "reference line. Payback before tax and upkeep; value over cost leaves out the price of the shop."),
           "sources": {"prices": f"{PRICES.relative_to(ROOT)} ({pr.get('source')}); licence of the Generalitat "
                                 "files not checked yet (Alvaro's README)",
                       "income": str(POVERTY.relative_to(ROOT)), "cost": str(COST.relative_to(ROOT))},
           "home_m2": HOME_M2, "affordability_line": AFFORD, "cost_per_home_EUR": [cost_lo, cost_hi],
           "summary": summary, "cols": cols, "shops": shops}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print("written", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()