"""Germany, 2025 Bundestag election, by constituency (Wahlkreis). Source: Die Bundeswahlleiterin."""
import csv
import io
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(__file__))
from common import RAW, fetch, ogr_to_geojson, write_layer  # noqa: E402

D = os.path.join(RAW, "de")
BASE = "https://www.bundeswahlleiterin.de"
fetch(f"{BASE}/bundestagswahlen/2025/ergebnisse/opendata/btw25/csv/kerg2.csv", os.path.join(D, "kerg2.csv"))
fetch(f"{BASE}/dam/jcr/a3b60aa9-8fa5-4223-9fb4-0a3a3cebd7d1/btw25_geometrie_wahlkreise_vg250_shp_geo.zip", os.path.join(D, "wk_vg250.zip"))
with zipfile.ZipFile(os.path.join(D, "wk_vg250.zip")) as z:
    z.extractall(os.path.join(D, "vg250"))

PARTIES = {
    "UNION": {"name": "CDU/CSU", "color": "#18181c"},
    "AfD": {"name": "AfD", "color": "#009ee0"},
    "SPD": {"name": "SPD", "color": "#e3000f"},
    "GRÜNE": {"name": "Greens", "color": "#1aa037"},
    "Die Linke": {"name": "Die Linke", "color": "#be3075"},
    "BSW": {"name": "BSW", "color": "#7d254f"},
    "FDP": {"name": "FDP", "color": "#ffed00"},
    "SSW": {"name": "SSW", "color": "#003c8f"},
    "FREIE WÄHLER": {"name": "Free Voters", "color": "#f7a800"},
    "Volt": {"name": "Volt", "color": "#562883"},
}

text = open(os.path.join(D, "kerg2.csv"), encoding="utf-8-sig").read()
lines = text.splitlines()
start = next(i for i, l in enumerate(lines) if l.startswith("Wahlart;"))
rows = csv.DictReader(io.StringIO("\n".join(lines[start:])), delimiter=";")

wk = {}
for r in rows:
    if r["Gebietsart"] != "Wahlkreis":
        continue
    n = int(r["Gebietsnummer"])
    u = wk.setdefault(n, {"name": r["Gebietsname"], "s1": {}, "s2": {}, "el": None, "voters": None, "winner1": None})
    num = lambda s: float(s.replace(",", ".")) if s else None  # noqa: E731
    if r["Gruppenart"] == "System-Gruppe":
        if r["Gruppenname"] == "Wahlberechtigte":
            u["el"] = int(r["Anzahl"])
        elif r["Gruppenname"] == "Wählende":
            u["voters"] = int(r["Anzahl"])
            u["to"] = num(r["Prozent"])
        elif r["Gruppenname"] == "Gültige" and r["Stimme"] == "2":
            u["v"] = int(r["Anzahl"])
        continue
    key = r["Gruppenname"]
    if key in ("CDU", "CSU"):
        key = "UNION"
    pct = num(r["Prozent"])
    if pct is None:
        continue
    if r["Stimme"] == "2":
        u["s2"][key] = u["s2"].get(key, 0) + pct
    elif r["Stimme"] == "1":
        u["s1"][key] = u["s1"].get(key, 0) + pct

geo = ogr_to_geojson(os.path.join(D, "vg250", "btw25_geometrie_wahlkreise_vg250_shp_geo.shp"), os.path.join(D, "wk.geojson"))
features = []
for f in geo["features"]:
    n = int(f["properties"]["WKR_NR"])
    u = wk.get(n)
    if not u:
        continue
    s1 = sorted(u["s1"].items(), key=lambda kv: -kv[1])
    first = s1[0][0] if s1 else None
    pname = PARTIES.get(first, {}).get("name", first)
    props = {
        "name": f"{n} {u['name']}",
        "shares": {k: v for k, v in u["s2"].items() if v >= 0.5},
        "to": u.get("to"),
        "v": u.get("v"),
        "el": u["el"],
        "cand": f"{pname} · {s1[0][1]:.1f}%" if s1 else None,
        "cl": "Constituency (first) vote",
        "land": f["properties"].get("LAND_NAME"),
    }
    features.append((f["geometry"], props))

write_layer(
    id="de_btw2025", country="DEU", name="Germany", election="2025 Bundestag (second vote)", date="2025-02-23",
    unit="Constituency", features=features, parties=PARTIES, minzoom=4.6,
    source="Die Bundeswahlleiterin (dl-de/by-2-0)",
    source_url="https://www.bundeswahlleiterin.de/bundestagswahlen/2025/ergebnisse/opendata.html",
)
