"""United Kingdom, 2024 general election, by Westminster constituency.
Results: UK Parliament election results (electionresults.parliament.uk, Open Parliament Licence).
Boundaries: ONS Open Geography Portal (OGL v3)."""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import RAW, fetch, write_layer  # noqa: E402

D = os.path.join(RAW, "uk")
fetch("https://electionresults.parliament.uk/general-elections/6/candidacies.csv", os.path.join(D, "cand2024.csv"))
fetch("https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/"
      "Westminster_Parliamentary_Constituencies_July_2024_Boundaries_UK_BGC/FeatureServer/0/query"
      "?where=1%3D1&outFields=PCON24CD,PCON24NM&outSR=4326&f=geojson&resultRecordCount=2000",
      os.path.join(D, "pcon24.geojson"))

PARTIES = {
    "Lab": {"name": "Labour", "color": "#e4003b"},
    "Con": {"name": "Conservative", "color": "#0087dc"},
    "LD": {"name": "Liberal Democrats", "color": "#faa61a"},
    "RUK": {"name": "Reform UK", "color": "#12b6cf"},
    "Green": {"name": "Green", "color": "#02a95b"},
    "SNP": {"name": "SNP", "color": "#fdf38e"},
    "PC": {"name": "Plaid Cymru", "color": "#005b54"},
    "SF": {"name": "Sinn Féin", "color": "#326760"},
    "DUP": {"name": "DUP", "color": "#d46a4c"},
    "SDLP": {"name": "SDLP", "color": "#2aa82c"},
    "APNI": {"name": "Alliance", "color": "#f6cb2f"},
    "UUP": {"name": "UUP", "color": "#48a5ee"},
    "TUV": {"name": "TUV", "color": "#0c3a6a"},
    "WPB": {"name": "Workers Party", "color": "#770000"},
    "Spk": {"name": "Speaker", "color": "#cccccc"},
    "Ind": {"name": "Independent", "color": "#9a9aa5"},
    "Oth": {"name": "Other", "color": "#b0b0b0"},
}

seats = {}
with open(os.path.join(D, "cand2024.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        code = r["Constituency geographic code"]
        s = seats.setdefault(code, {"name": r["Constituency name"], "shares": {}, "el": int(r["Electorate"] or 0) or None,
                                    "v": int(r["Election valid vote count"] or 0) or None, "region": r["English region name"] or r["Country name"]})
        if r["Candidate is standing as Commons Speaker"] == "true":
            key = "Spk"
        elif r["Candidate is standing as independent"] == "true" or not r["Main party abbreviation"]:
            key = "Ind"
        else:
            key = r["Main party abbreviation"]
            if key not in PARTIES:
                key = "Oth"
        pct = float(r["Candidate vote share"] or 0) * 100
        s["shares"][key] = s["shares"].get(key, 0) + pct
        if r["Candidate result position"] == "1":
            s["w"] = key
            s["cand"] = f"{r['Candidate given name']} {r['Candidate family name']}".strip()

geo = json.load(open(os.path.join(D, "pcon24.geojson")))
features = []
for f in geo["features"]:
    code = f["properties"]["PCON24CD"]
    s = seats.get(code)
    if not s:
        print("no result", code, file=sys.stderr)
        continue
    to = round(100 * s["v"] / s["el"], 1) if s.get("el") and s.get("v") else None
    features.append((f["geometry"], {"name": s["name"], "shares": s["shares"], "el": s["el"], "v": s["v"], "to": to,
                                     "cand": s.get("cand"), "w": s.get("w"), "region": s["region"]}))

write_layer(
    id="uk_2024", country="GBR", name="United Kingdom", election="2024 general election", date="2024-07-04",
    unit="Constituency", features=features, parties=PARTIES, minzoom=4.4,
    source="UK Parliament election results & ONS (Open Parliament Licence / OGL)",
    source_url="https://electionresults.parliament.uk/general-elections/6",
)
