"""Look inside the energy inputs and outputs (read only)."""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / "Bars's files" / "9_energy"

csv = E / "input" / "icaen" / "icaen_bcn_residential.csv"
df = pd.read_csv(csv, nrows=5000, low_memory=False)
print("ICAEN columns:")
for c in df.columns:
    print(f"  {c:35s} e.g. {df[c].dropna().iloc[0] if df[c].notna().any() else '-'}")

en = json.load(open(E / "output" / "energy.json", encoding="utf-8"))
print("\nenergy.json top-level keys:", list(en.keys()) if isinstance(en, dict) else type(en))
if isinstance(en, dict):
    for k, v in en.items():
        if isinstance(v, list) and v:
            print(f"  {k}: list of {len(v)}, first item ->", json.dumps(v[0], ensure_ascii=False)[:600])
        elif isinstance(v, dict):
            first = next(iter(v.items()), None)
            print(f"  {k}: dict of {len(v)}, first ->", json.dumps(first, ensure_ascii=False)[:600])
        else:
            print(f"  {k}:", str(v)[:200])