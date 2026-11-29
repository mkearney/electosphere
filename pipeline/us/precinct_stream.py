"""Stream NYT precinct GeoJSON (gzipped, one feature per line) as compact line-delimited features."""
import glob
import gzip
import json
import math
import os
import sys

R = 6378137.0


def ring_area(ring):
    """Geodesic-ish ring area in m^2 (same formula as turf/d3)."""
    total = 0.0
    n = len(ring)
    if n < 3:
        return 0.0
    for i in range(n):
        lo1, la1 = ring[i][0], ring[i][1]
        lo2, la2 = ring[(i + 1) % n][0], ring[(i + 1) % n][1]
        total += math.radians(lo2 - lo1) * (2 + math.sin(math.radians(la1)) + math.sin(math.radians(la2)))
    return abs(total * R * R / 2)


def area_km2(geom):
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    a = 0.0
    for poly in polys:
        if not poly:
            continue
        a += ring_area(poly[0]) - sum(ring_area(h) for h in poly[1:])
    return round(a / 1e6, 4)


fid = 0
out = sys.stdout
for path in sorted(glob.glob(os.path.join(sys.argv[1], "*.geojson.gz"))):
    with gzip.open(path, "rt") as f:
        for line in f:
            line = line.strip().rstrip(",")
            if not line.startswith('{"type":"Feature"'):
                continue
            try:
                feat = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not feat.get("geometry"):
                continue
            p = feat["properties"]
            fid += 1
            props = {"g": p["GEOID"], "d": p.get("votes_dem") or 0, "r": p.get("votes_rep") or 0,
                     "t": p.get("votes_total") or 0, "o": 1 if p.get("official_boundary") else 0,
                     "a": area_km2(feat["geometry"])}
            out.write(json.dumps({"type": "Feature", "id": fid, "properties": props, "geometry": feat["geometry"]},
                                 separators=(",", ":")))
            out.write("\n")
print("precincts streamed:", fid, file=sys.stderr)
