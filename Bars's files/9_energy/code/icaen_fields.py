"""Print the field names of one ICAEN certificate (read only), to find the floor field."""
import json
import urllib.parse
import urllib.request

URL = "https://analisi.transparenciacatalunya.cat/resource/j6ii-t3w2.json"
q = urllib.parse.urlencode({"$limit": 3, "$where": "codi_poblacio='08019' AND us_edifici like 'Habitatge individual%'"})
with urllib.request.urlopen(f"{URL}?{q}", timeout=60) as r:
    rows = json.load(r)
for k in sorted(rows[0]):
    print(f"{k:40s} {[row.get(k) for row in rows]}")