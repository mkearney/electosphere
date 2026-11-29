"""Shared helpers for sub-national (district-level) result layers.

Each country adapter produces features with:
    name  - unit name
    shares - {party_key: percent}
    extra props: to (turnout %), v (valid votes), el (electorate), cand (elected candidate), w (winner override)
and calls write_layer(), which colours units, tiles them and registers the layer in
public/data/subnational/index.json.
"""
import json
import os
import subprocess
import sys

import requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(ROOT, ".cache", "raw")
WORK = os.path.join(ROOT, ".cache", "work", "sub")
TILES = os.environ.get("TILES", os.path.join(ROOT, "public", "tiles"))
DATA = os.path.join(ROOT, "public", "data", "subnational")
for d in (WORK, TILES, DATA):
    os.makedirs(d, exist_ok=True)

UA = {"User-Agent": "Mozilla/5.0 (compatible; electosphere-data-builder/1.0; +https://github.com/mkearney/electosphere)"}


def fetch(url, dest, **kw):
    """Download url to dest (cached)."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return dest
    print("fetch", url, file=sys.stderr)
    with requests.get(url, headers=UA, timeout=180, stream=True, **kw) as r:
        r.raise_for_status()
        tmp = dest + ".part"
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    os.replace(tmp, dest)
    return dest


def ogr_to_geojson(src, dest, extra=None):
    """Convert anything GDAL reads to WGS84 GeoJSON."""
    if os.path.exists(dest):
        os.remove(dest)
    cmd = ["ogr2ogr", "-f", "GeoJSON", "-lco", "RFC7946=YES", "-t_srs", "EPSG:4326", "-makevalid", dest, src] + (extra or [])
    subprocess.run(cmd, check=True)
    return json.load(open(dest))


def _hex_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, t):
    A, B = _hex_rgb(a), _hex_rgb(b)
    return "#" + "".join("%02x" % round(A[i] + (B[i] - A[i]) * t) for i in range(3))


def shade(color, margin):
    """Same rule as the frontend's winnerShade: paler when close."""
    color = color or "#9a9aa5"
    if margin is None:
        return _mix(color, "#d9d9df", 0.15)
    t = max(0.0, min(1.0, margin / 30.0))
    r, g, b = [x / 255 for x in _hex_rgb(color)]
    lum = 0.2126 * r ** 2.2 + 0.7152 * g ** 2.2 + 0.0722 * b ** 2.2
    if lum < 0.03:  # keep near-black party colours dark
        return _mix("#77737f", color, 0.45 + 0.55 * t)
    return _mix("#e6e3ea", color, 0.35 + 0.65 * t)


def write_layer(*, id, country, name, election, date, unit, features, parties, minzoom, source, source_url,
                maxzoom=11, simplification=4):
    """features: list of (geometry, props) where props has 'name' and 'shares'."""
    out = []
    search = []
    for i, (geom, p) in enumerate(features, 1):
        shares = {k: v for k, v in (p.pop("shares") or {}).items() if v is not None}
        ranked = sorted(shares.items(), key=lambda kv: -kv[1])
        w = p.get("w") or (ranked[0][0] if ranked else None)
        m = p.pop("m", None)
        if m is None:
            m = round(ranked[0][1] - ranked[1][1], 2) if len(ranked) > 1 else None
        props = {k: v for k, v in p.items() if v is not None}
        props["w"] = w
        if m is not None:
            props["m"] = m
        props["top"] = "|".join(f"{k}:{round(v, 2)}" for k, v in ranked[:7])
        props["c"] = shade(parties.get(w, {}).get("color"), m)
        out.append({"type": "Feature", "id": i, "properties": props, "geometry": geom})
    path = os.path.join(WORK, f"{id}.geojson")
    with open(path, "w") as f:
        json.dump({"type": "FeatureCollection", "features": out}, f, separators=(",", ":"))
    # search entries: representative point + bbox
    try:
        from shapely.geometry import shape
        for ft in out:
            g = shape(ft["geometry"])
            pt = g.representative_point()
            b = g.bounds
            search.append({"n": ft["properties"]["name"], "k": "region", "c": country, "p": [round(pt.x, 3), round(pt.y, 3)],
                           "bbox": [round(x, 3) for x in b], "extra": unit})
    except Exception as e:  # noqa: BLE001
        print("search index failed", e, file=sys.stderr)
    tiles = os.path.join(TILES, f"sub_{id}.pmtiles")
    subprocess.run(["tippecanoe", "-q", "-f", "-o", tiles, "-l", "units", f"-Z{max(0, int(minzoom) - 2)}", f"-z{maxzoom}",
                    "--detect-shared-borders", f"--simplification={simplification}", "--no-tile-size-limit", path], check=True)
    # register
    idx_path = os.path.join(DATA, "index.json")
    idx = json.load(open(idx_path)) if os.path.exists(idx_path) else {"layers": []}
    idx["layers"] = [l for l in idx["layers"] if l["id"] != id]
    used = {f["properties"]["w"] for f in out} | {k for f in out for k in [x.split(":")[0] for x in f["properties"]["top"].split("|") if x]}
    idx["layers"].append({"id": id, "country": country, "name": name, "election": election, "date": date, "unit": unit,
                          "file": f"sub_{id}.pmtiles", "minzoom": minzoom, "source": source, "source_url": source_url,
                          "parties": dict(sorted(((k, v) for k, v in parties.items() if k in used),
                                                 key=lambda kv: -sum(1 for f in out if f["properties"]["w"] == kv[0]))),
                          "count": len(out)})
    idx["layers"].sort(key=lambda l: l["country"])
    json.dump(idx, open(idx_path, "w"), ensure_ascii=False, indent=1)
    s_path = os.path.join(DATA, "search.json")
    allsearch = json.load(open(s_path)) if os.path.exists(s_path) else []
    allsearch = [s for s in allsearch if not (s["c"] == country and s.get("extra") == unit)] + search
    json.dump(allsearch, open(s_path, "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"[{id}] {len(out)} units -> {tiles} ({os.path.getsize(tiles) // 1024} KB)")
