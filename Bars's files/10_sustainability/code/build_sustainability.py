"""NOMAD - SUSTAINABILITY v1: daylight, energy and (later) glass for each empty shop, in one file.

In (all in the repo, nothing downloaded):
  5_daylight/output/daylight_vsc_v2.csv          VSC v2 per shop (shop_idx, key = ref|x|y), winter sun hours, facades
  9_energy/output/energy.json                    ENERGY v1.1 per shop (keyed by shop_idx), comparable ICAEN homes vs HE0
  Bhavini's files/app/data/premises.json         her funnel answer per premises row (same order as shop_idx)
Out: output/sustainability.json, keyed by shop_idx; no per-shop m2 (CAT licence). The join is by shop_idx and is
checked on the key ref|x|y in every source: a mismatch stops the script.
Glass (window size trade-off) is null until the Radiance shortlist is done.
Totals: city and district counts of light class x energy band, for all shops and for the funnel candidates; the 77
exact duplicate premises (duplicate_of in the VSC CSV) are counted once, as in energy.json (6,072 premises).
Run from the repo root:  python "Bars's files/10_sustainability/code/build_sustainability.py"
"""
import csv
import json
from pathlib import Path

BARS = Path(__file__).resolve().parents[2]
ROOT = BARS.parent
VSC = BARS / "5_daylight" / "output" / "daylight_vsc_v2.csv"
ENERGY = BARS / "9_energy" / "output" / "energy.json"
FUNNEL = ROOT / "Bhavini's files" / "app" / "data" / "premises.json"
OUT = BARS / "10_sustainability" / "output" / "sustainability.json"
WINTER_DAYS = 182              # 21 Sep - 21 Mar, the period of sun_h_wmo in daylight_vsc_v2.csv
LIGHT = {"good": "good", "borderline": "borderline", "poor": "daylight risk", "no facade data": "not checked"}
BANDS = ("< 30 %", "30-60 %", "> 60 %")
NO_BAND = "no HE0 limit or no comparables"
COLS = ["key", "district", "barri", "funnel",
        "vsc", "light", "bearing", "sun_h_day", "n_facades",
        "p25", "p50", "p75", "he0_scope", "cut_p25", "cut_p50", "cut_p75", "cut_band", "level",
        "glass", "summary"]


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def premises_key(row):
    """ref|x|y as in daylight_vsc_v2.csv, from a premises.json row (ref, x, y)."""
    return f"{row['ref']}|{int(row['x'])}|{int(row['y'])}"


def join(vsc_rows, energy, premises):
    """One record per shop_idx. vsc_rows: dicts from the VSC CSV; energy: energy.json; premises: premises.json.
    Raises if the three sources do not line up on shop_idx and key."""
    ec = energy["cols"]
    pc = premises["cols"]
    prem = [dict(zip(pc, r)) for r in premises["rows"]]
    if not (len(vsc_rows) == len(energy["shops"]) == len(prem)):
        raise ValueError(f"row counts differ: VSC {len(vsc_rows)}, energy {len(energy['shops'])}, funnel {len(prem)}")
    out = {}
    for r in vsc_rows:
        i = r["shop_idx"]
        e = dict(zip(ec, energy["shops"][i]))
        p = prem[int(i)]
        if not (r["key"] == e["key"] == premises_key(p)):
            raise ValueError(f"shop_idx {i}: keys differ: VSC {r['key']}, energy {e['key']}, funnel {premises_key(p)}")
        sun = _num(r["sun_h_wmo"])
        rec = {"key": r["key"], "district": r["district"], "barri": r["barri"], "funnel": p["ans"],
               "vsc": _num(r["vsc_best"]), "light": LIGHT[r["status"]], "bearing": _num(r["bearing_best"]),
               "sun_h_day": round(sun / WINTER_DAYS, 1) if sun is not None else None,
               "n_facades": int(r["n_facades"] or 0),
               "p25": e["p25"], "p50": e["p50"], "p75": e["p75"], "he0_scope": e["he0_scope"],
               "cut_p25": e["cut_p25"], "cut_p50": e["cut_p50"], "cut_p75": e["cut_p75"], "cut_band": e["cut_band"],
               "level": e["level"], "glass": None}
        rec["summary"] = summary_line(rec)
        out[i] = rec
    return out


def _r5(x):
    return int(5 * round(x / 5))


def summary_line(s):
    """One plain-English sentence per shop: daylight, winter sun, energy cut."""
    light = {"good": "Good daylight", "borderline": "Borderline daylight",
             "daylight risk": "Daylight risk (check with Radiance)",
             "not checked": "Daylight not checked (no street facade found)"}[s["light"]]
    sun = s["sun_h_day"]
    if sun is not None:
        light += ", little or no winter sun" if sun < 0.5 else f", about {sun:.1f} h winter sun a day".replace(".0 h", " h")
    if s["he0_scope"] == "outside":
        energy = "no change-of-use energy limit applies (useful area 50 m² or less)"
    elif s["cut_p50"] is None:
        energy = "no comparable energy certificates nearby"
    elif s["cut_p75"] == 0:
        energy = "comparable homes already meet the change-of-use energy limit"
    else:
        lo, hi = _r5(s["cut_p25"]), _r5(s["cut_p75"])
        cut = f"about a {hi} %" if lo == hi else f"up to a {hi} %" if lo == 0 else f"a {lo}–{hi} %"
        energy = f"needs {cut} energy cut to meet the change-of-use limit"
    return f"{light}; {energy}."


def totals(shops, skip=()):
    """{group: {"premises": n, "light_x_band": {light: {band: n}}}} for all, candidates, district:X, candidates:X;
    shop_idx in skip (exact duplicates) are left out."""
    lights = list(dict.fromkeys(LIGHT.values()))
    out = {}
    for i, s in shops.items():
        if i in skip:
            continue
        cand = s["funnel"] == "candidate"
        for g in ("all", f"district:{s['district']}") + (("candidates", f"candidates:{s['district']}") if cand else ()):
            t = out.setdefault(g, {"premises": 0, "light_x_band": {l: {b: 0 for b in BANDS + (NO_BAND,)} for l in lights}})
            t["premises"] += 1
            t["light_x_band"][s["light"]][s["cut_band"] or NO_BAND] += 1
    return dict(sorted(out.items()))


def main():
    vsc_rows = list(csv.DictReader(open(VSC, encoding="utf-8")))
    energy = json.load(open(ENERGY, encoding="utf-8"))
    premises = json.load(open(FUNNEL, encoding="utf-8"))
    shops = join(vsc_rows, energy, premises)
    dups = {r["shop_idx"] for r in vsc_rows if r.get("duplicate_of")}
    res = {"about": "SUSTAINABILITY v1: daylight (VSC v2), energy (ENERGY v1.1) and, later, glass for each empty shop. "
                    "Estimates for screening, not certificates. Built by Bars's files/10_sustainability/code/"
                    "build_sustainability.py.",
           "sources": {"vsc": str(VSC.relative_to(ROOT)), "energy": str(ENERGY.relative_to(ROOT)),
                       "funnel": str(FUNNEL.relative_to(ROOT)), "icaen": energy["sources"]["icaen"],
                       "lidar": "ICGC Territorial LiDAR v3.1 (2021-2023), CC BY 4.0",
                       "census": "Cens de locals en planta baixa 2024, Ajuntament de Barcelona, Open Data BCN (CC BY 4.0)"},
           "glass": "pending Radiance (window size trade-off)",
           "totals": totals(shops, dups),
           "cols": COLS,
           "shops": {i: [rec[c] for c in COLS] for i, rec in shops.items()}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{len(shops)} shops -> {OUT.relative_to(ROOT)}")
    for g in ("all", "candidates"):
        t = res["totals"][g]
        print(g, t["premises"], json.dumps(t["light_x_band"], ensure_ascii=False))


if __name__ == "__main__":
    main()
