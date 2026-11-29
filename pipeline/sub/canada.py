"""Canada, 2025 federal election, by electoral district (riding). Source: Elections Canada."""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import RAW, fetch, ogr_to_geojson, write_layer  # noqa: E402

D = os.path.join(RAW, "ca")
fetch("https://www.elections.ca/res/rep/off/ovrGE45/62/data_donnees/table_tableau12.csv", os.path.join(D, "t12.csv"))
fetch("https://www.elections.ca/res/rep/off/ovrGE45/62/data_donnees/table_tableau11.csv", os.path.join(D, "t11.csv"))
fetch("https://ftp.maps.canada.ca/pub/elections_elections/Electoral-districts_Circonscription-electorale/"
      "federal_electoral_districts_boundaries_2023/FED_CA_2023_EN-SHP.zip", os.path.join(D, "fed2023.zip"))

PARTIES = {
    "LPC": {"name": "Liberal", "color": "#d71920"},
    "CPC": {"name": "Conservative", "color": "#1a4782"},
    "NDP": {"name": "New Democratic", "color": "#f37021"},
    "BQ": {"name": "Bloc Québécois", "color": "#33b2cc"},
    "GPC": {"name": "Green", "color": "#3d9b35"},
    "PPC": {"name": "People's Party", "color": "#4e2c87"},
    "IND": {"name": "Independent", "color": "#8c8c8c"},
    "OTH": {"name": "Other", "color": "#a0a0a0"},
}
MATCH = [("NDP-New Democratic Party", "NDP"), ("Green Party", "GPC"), ("Liberal", "LPC"), ("Conservative", "CPC"),
         ("Bloc Québécois", "BQ"), ("People's Party - PPC", "PPC"), ("Independent", "IND"), ("No Affiliation", "IND")]


def party_of(s):
    s = s.split("/")[0].strip()
    for name, key in MATCH:
        if s.endswith(name):
            return key, s[: -len(name)].strip()
    return "OTH", s


ridings = {}
with open(os.path.join(D, "t12.csv"), encoding="utf-8-sig") as f:
    for row in list(csv.reader(f))[1:]:
        num = int(row[2])
        key, cand = party_of(row[3])
        r = ridings.setdefault(num, {"name": row[1], "shares": {}, "best": (0, None, None)})
        pct = float(row[7] or 0)
        r["shares"][key] = r["shares"].get(key, 0) + pct
        if pct > r["best"][0]:
            r["best"] = (pct, cand, key)
with open(os.path.join(D, "t11.csv"), encoding="utf-8-sig") as f:
    for row in list(csv.reader(f))[1:]:
        num = int(row[2])
        if num in ridings:
            ridings[num].update({"el": int(row[4]), "v": int(row[6]), "to": float(row[11])})

geo = ogr_to_geojson(f"/vsizip/{D}/fed2023.zip", os.path.join(D, "fed.geojson"), ["-simplify", "25"])
features = []
for f in geo["features"]:
    p = f["properties"]
    r = ridings.get(int(p["FED_NUM"]))
    if not r:
        print("no result for", p["FED_NUM"], p["ED_NAMEE"], file=sys.stderr)
        continue
    features.append((f["geometry"], {
        "name": r["name"], "shares": dict(r["shares"]), "el": r.get("el"), "v": r.get("v"), "to": r.get("to"),
        "cand": (r["best"][1] or "").rstrip(" *") or None, "w": r["best"][2],
    }))

write_layer(
    id="ca_2025", country="CAN", name="Canada", election="2025 federal election", date="2025-04-28",
    unit="Riding", features=features, parties=PARTIES, minzoom=3.4,
    source="Elections Canada", source_url="https://www.elections.ca/res/rep/off/ovrGE45/home.html",
)
