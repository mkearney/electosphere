"""Join county-level presidential results (2024 + 2020) onto Census boundaries.

Inputs (in $RAW):  cb_2023_us_county_500k.geojson, ak_sldl.geojson,
                   2024_US_County_Level_Presidential_Results.csv, 2020_...csv
Outputs (in $OUT): us_counties.geojson (line-delimited features), us_counties_summary.json
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

RAW, OUT = sys.argv[1], sys.argv[2]

from states_meta import STATE_FIPS  # noqa: E402


def load(path):
    res = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            fips = r["county_fips"].zfill(5)
            res[fips] = {"name": r["county_name"], "rep": int(float(r["votes_gop"])), "dem": int(float(r["votes_dem"])),
                         "total": int(float(r["total_votes"]))}
    return res


r24 = load(os.path.join(RAW, "2024_US_County_Level_Presidential_Results.csv"))
r20 = load(os.path.join(RAW, "2020_US_County_Level_Presidential_Results.csv"))


def merge_dc(r):
    dc = [k for k in r if k.startswith("11")]
    if len(dc) > 1:
        tot = {"name": "District of Columbia", "rep": 0, "dem": 0, "total": 0}
        for k in dc:
            for f in ("rep", "dem", "total"):
                tot[f] += r[k][f]
            del r[k]
        r["11001"] = tot


merge_dc(r24)
merge_dc(r20)

feats = []
counties = json.load(open(os.path.join(RAW, "counties.geojson")))["features"]
for f in counties:
    p = f["properties"]
    fips = p["GEOID"]
    st = p["STATEFP"]
    if st not in STATE_FIPS or st == "02":
        continue
    a = r24.get(fips)
    if not a:
        print("no 2024 result for", fips, p["NAMELSAD"], file=sys.stderr)
        continue
    b = r20.get(fips)
    props = {"id": fips, "name": p["NAMELSAD"], "st": STATE_FIPS[st][0], "dem": a["dem"], "rep": a["rep"],
             "tot": a["total"], "aland": p.get("ALAND")}
    if b:
        props.update({"dem20": b["dem"], "rep20": b["rep"], "tot20": b["total"]})
    feats.append({"type": "Feature", "id": int(fips), "properties": props, "geometry": f["geometry"]})

# Alaska: results are by state house district; Census SLDL codes 001..040
for f in json.load(open(os.path.join(RAW, "ak_sldl.geojson")))["features"]:
    p = f["properties"]
    d = int(p["SLDLST"])
    key = "02%03d" % d
    a = r24.get(key)
    if not a:
        print("no AK result", key, file=sys.stderr)
        continue
    props = {"id": key, "name": f"State House District {d}", "st": "AK", "dem": a["dem"], "rep": a["rep"],
             "tot": a["total"], "aland": p.get("ALAND")}
    feats.append({"type": "Feature", "id": int(key), "properties": props, "geometry": f["geometry"]})

with open(os.path.join(OUT, "us_counties.geojson"), "w") as f:
    f.write('{"type":"FeatureCollection","features":[\n')
    f.write(",\n".join(json.dumps(x, separators=(",", ":")) for x in feats))
    f.write("\n]}\n")
print("counties written:", len(feats))
