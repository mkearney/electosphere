"""Finalise state polygons/points and write small JSON summaries used by the UI."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from states_meta import EV, EV_SPLIT, STATE_FIPS  # noqa: E402

WORK, DATA = sys.argv[1], sys.argv[2]
by_abbr = {v[0]: (k, v[1]) for k, v in STATE_FIPS.items()}
abbr_by_name = {v[1]: v[0] for v in STATE_FIPS.values()}

# 2020 state totals straight from the county CSV (boundary changes in CT/AK break the geometric join)
import csv  # noqa: E402
RAW = sys.argv[3] if len(sys.argv) > 3 else None
s20 = {}
if RAW:
    with open(os.path.join(RAW, "2020_US_County_Level_Presidential_Results.csv")) as f:
        for r in csv.DictReader(f):
            st = abbr_by_name.get(r["state_name"])
            if not st:
                continue
            t = s20.setdefault(st, {"dem20": 0, "rep20": 0, "tot20": 0})
            t["dem20"] += int(float(r["votes_dem"]))
            t["rep20"] += int(float(r["votes_gop"]))
            t["tot20"] += int(float(r["total_votes"]))


def enrich(p):
    fips, name = by_abbr[p["st"]]
    p["id"] = fips
    p["name"] = name
    p["ev"] = EV[p["st"]]
    if p["st"] in s20:
        p.update(s20[p["st"]])
    if p["st"] in EV_SPLIT:
        p["ev_r"], p["ev_d"] = EV_SPLIT[p["st"]]
    elif p["rep"] > p["dem"]:
        p["ev_r"], p["ev_d"] = EV[p["st"]], 0
    else:
        p["ev_r"], p["ev_d"] = 0, EV[p["st"]]
    return int(fips)


summary = {"states": {}, "national": {"dem": 0, "rep": 0, "tot": 0, "dem20": 0, "rep20": 0, "tot20": 0, "ev_d": 0, "ev_r": 0}}
for src, dst in (("us_states.geojson", "us_states_final.geojson"), ("us_state_points.geojson", "us_state_points_final.geojson")):
    d = json.load(open(os.path.join(WORK, src)))
    for f in d["features"]:
        f["id"] = enrich(f["properties"])
        if src == "us_states.geojson":
            p = f["properties"]
            summary["states"][p["st"]] = {k: p.get(k) for k in ("id", "name", "st", "dem", "rep", "tot", "dem20", "rep20", "tot20", "ev", "ev_d", "ev_r")}
            from shapely.geometry import shape
            geom = shape(f["geometry"])
            parts = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
            main = max(parts, key=lambda x: x.area)
            keep = [x for x in parts if x.area > main.area * 0.01 and x.distance(main) < 8]
            b = [min(x.bounds[0] for x in keep), min(x.bounds[1] for x in keep), max(x.bounds[2] for x in keep), max(x.bounds[3] for x in keep)]
            summary["states"][p["st"]]["bbox"] = [round(v, 3) for v in b]
            for k in summary["national"]:
                summary["national"][k] += p.get(k) or 0
    json.dump(d, open(os.path.join(WORK, dst), "w"), separators=(",", ":"))

# search index: states + counties with a representative point
search = []
for f in json.load(open(os.path.join(WORK, "us_state_points_final.geojson")))["features"]:
    p = f["properties"]
    search.append({"n": p["name"], "k": "state", "c": "USA", "st": p["st"], "id": p["id"], "p": [round(x, 3) for x in f["geometry"]["coordinates"]], "bbox": summary["states"][p["st"]]["bbox"]})
county_names = {}
for f in json.load(open(os.path.join(WORK, "us_county_points.geojson")))["features"]:
    p = f["properties"]
    county_names[p["id"]] = p["name"]
    search.append({"n": p["name"], "k": "county", "c": "USA", "st": p["st"], "id": p["id"], "p": [round(x, 3) for x in f["geometry"]["coordinates"]]})
json.dump(summary, open(os.path.join(DATA, "us_summary.json"), "w"), separators=(",", ":"))
json.dump(search, open(os.path.join(DATA, "us_search.json"), "w"), separators=(",", ":"), ensure_ascii=False)
json.dump(county_names, open(os.path.join(DATA, "us_county_names.json"), "w"), separators=(",", ":"), ensure_ascii=False)
print("national", summary["national"])
