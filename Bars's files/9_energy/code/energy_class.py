"""NOMAD - can a shop get a likely certificate class (A-G) from its energy alone? Checked on real ICAEN
certificates (Barcelona, flats in blocks, climate zone C, latest per dwelling). Answer (3 Dec 2026): only partly.
E/F/G sit on clear limits (about 212 and 241 kWh/m2.yr), but A-D overlap widely, because the Spanish scale rates
each home against a reference for its own building. So the site shows the class shares of comparable homes
(share_ab, share_efg in energy.json), not a letter.
  python "Bars's files\\9_energy\\code\\energy_class.py" explore
"""
import sys
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "input" / "icaen" / "icaen_bcn_residential.csv"
CLASSES = list("ABCDEFG")


def explore():
    d = pd.read_csv(RAW, low_memory=False)
    d["ep"] = pd.to_numeric(d.energia_prim_ria_no_renovable, errors="coerce")
    d = d[(d.ep > 0) & (d.ep < 5000) & d.zona_climatica.astype(str).str.upper().str.startswith("C")
          & d.us_edifici.astype(str).str.lower().str.contains("bloc")]
    d = d.sort_values("data_entrada").drop_duplicates("referencia_cadastral", keep="last")
    d["cls"] = d.qualificaci_de_consum_d.astype(str).str.strip().str.upper()
    print(f"{d.cls.isin(CLASSES).sum():,} dwellings")
    for a, b in zip(CLASSES, CLASSES[1:]):
        lo, hi = d[d.cls == a].ep.quantile(.99), d[d.cls == b].ep.quantile(.01)
        print(f"  {a}/{b}: p99 {a} = {lo:6.1f}   p1 {b} = {hi:6.1f}   {'OVERLAP' if lo > hi else 'clear'}")


if __name__ == "__main__":
    {"explore": explore}[sys.argv[1]]()