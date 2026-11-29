"""Slim Natural Earth countries for tiling and write per-country metadata (label point, main bbox)."""
import json
import sys

from shapely.geometry import shape

src, out_geo, out_meta, out_props = sys.argv[1:5]
d = json.load(open(src))
feats, meta, props = [], {}, []
for f in d["features"]:
    p = f["properties"]
    a3 = p["ADM0_A3"]
    props.append(p)
    g = shape(f["geometry"])
    parts = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
    main = max(parts, key=lambda x: x.area)
    # include parts that are reasonably big and near the main part (keeps e.g. Japan's islands, drops French Guiana)
    keep = [x for x in parts if x.area > main.area * 0.02 and x.distance(main) < 15]
    minx = min(x.bounds[0] for x in keep); miny = min(x.bounds[1] for x in keep)
    maxx = max(x.bounds[2] for x in keep); maxy = max(x.bounds[3] for x in keep)
    meta[a3] = {"name": p["ADMIN"], "iso2": p["ISO_A2_EH"] if p["ISO_A2_EH"] != "-99" else None,
                "label": [round(p["LABEL_X"], 3), round(p["LABEL_Y"], 3)],
                "bbox": [round(minx, 2), round(miny, 2), round(maxx, 2), round(maxy, 2)],
                "pop": p["POP_EST"], "gdp_md": p["GDP_MD"], "continent": p["CONTINENT"],
                "subregion": p["SUBREGION"], "income": p["INCOME_GRP"], "sov": p["SOV_A3"], "type": p["TYPE"]}
    feats.append({"type": "Feature", "id": len(feats) + 1, "properties": {"a3": a3, "name": p["ADMIN"]}, "geometry": f["geometry"]})
json.dump({"type": "FeatureCollection", "features": feats}, open(out_geo, "w"), separators=(",", ":"))
json.dump(meta, open(out_meta, "w"), separators=(",", ":"), ensure_ascii=False)
json.dump(props, open(out_props, "w"))
print("countries", len(feats))
