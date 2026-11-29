"""Australia, 2025 federal election, House of Representatives by division. Source: Australian Electoral Commission."""
import csv
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(__file__))
from common import RAW, fetch, ogr_to_geojson, write_layer  # noqa: E402

D = os.path.join(RAW, "au")
B = "https://results.aec.gov.au/31496/Website/Downloads/"
FILES = ["HouseFirstPrefsByCandidateByVoteTypeDownload-31496.csv", "HouseMembersElectedDownload-31496.csv",
         "HouseTcpByCandidateByVoteTypeDownload-31496.csv", "HouseTurnoutByDivisionDownload-31496.csv"]
for f in FILES:
    fetch(B + f, os.path.join(D, f))
fetch("https://www.aec.gov.au/Electorates/files/2025/AUS-March-2025-esri.zip", os.path.join(D, "aus2025.zip"))

PARTIES = {
    "ALP": {"name": "Labor", "color": "#de3533"},
    "LP": {"name": "Liberal", "color": "#1c4f9c"},
    "LNP": {"name": "Liberal National", "color": "#1c4f9c"},
    "NP": {"name": "Nationals", "color": "#006644"},
    "CLP": {"name": "Country Liberal", "color": "#f37021"},
    "GRN": {"name": "Greens", "color": "#10c25b"},
    "IND": {"name": "Independent", "color": "#3fb8af"},
    "ON": {"name": "One Nation", "color": "#f36c21"},
    "KAP": {"name": "Katter's Australian", "color": "#b50204"},
    "CA": {"name": "Centre Alliance", "color": "#ff6300"},
    "OTH": {"name": "Other", "color": "#a0a0a0"},
}
ALIAS = {"GVIC": "GRN", "XEN": "CA", "LNQ": "LNP"}


def key(ab):
    ab = ALIAS.get(ab, ab)
    return ab if ab in PARTIES else ("IND" if ab in ("IND", "") else "OTH")


def rows(name):
    with open(os.path.join(D, name), encoding="utf-8-sig") as f:
        lines = f.read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith(("StateAb", "DivisionID", "DivisionNm")))
    return list(csv.DictReader(lines[start:]))


div = {}
for r in rows(FILES[0]):
    d = div.setdefault(r["DivisionNm"], {"votes": {}, "total": 0})
    v = int(r["TotalVotes"])
    if r["Surname"].lower() == "informal":
        continue
    k = key(r["PartyAb"])
    d["votes"][k] = d["votes"].get(k, 0) + v
    d["total"] += v
for r in rows(FILES[1]):
    d = div.setdefault(r["DivisionNm"], {"votes": {}, "total": 0})
    d["w"] = key(r["PartyAb"])
    d["cand"] = f"{r['GivenNm']} {r['Surname'].title()}"
tcp = {}
for r in rows(FILES[2]):
    tcp.setdefault(r["DivisionNm"], []).append(int(r["TotalVotes"]))
for r in rows(FILES[3]):
    if r["DivisionNm"] in div:
        div[r["DivisionNm"]].update({"el": int(r["Enrolment"]), "to": float(r["TurnoutPercentage"])})

with zipfile.ZipFile(os.path.join(D, "aus2025.zip")) as z:
    z.extractall(os.path.join(D, "shp"))
geo = ogr_to_geojson(os.path.join(D, "shp", "AUS_ELB_region.shp"), os.path.join(D, "aus.geojson"), ["-simplify", "0.0004", "-dim", "XY"])
features = []
for f in geo["features"]:
    p = f["properties"]
    nm = p.get("Sortname") or p.get("Elect_div")
    d = div.get(nm) or next((v for k, v in div.items() if k.lower() == nm.lower()), None)
    if not d:
        print("no result", nm, p, file=sys.stderr)
        continue
    t = tcp.get(nm, [])
    m = round(abs(t[0] - t[1]) / (t[0] + t[1]) * 100, 2) if len(t) == 2 else None
    shares = {k: 100 * v / d["total"] for k, v in d["votes"].items()} if d["total"] else {}
    features.append((f["geometry"], {"name": nm, "shares": shares, "w": d.get("w"), "cand": d.get("cand"), "m": m,
                                     "el": d.get("el"), "to": d.get("to"), "v": d["total"], "state": p.get("State")}))

write_layer(
    id="au_2025", country="AUS", name="Australia", election="2025 federal election (House)", date="2025-05-03",
    unit="Division", features=features, parties=PARTIES, minzoom=3.6,
    source="Australian Electoral Commission", source_url="https://results.aec.gov.au/31496/Website/HouseDefault-31496.htm",
)
