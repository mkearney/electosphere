"""US 2026 midterms: House by district (120th Congress maps), Senate and governor by state.

Results: Wikipedia race tables (2026 United States House/Senate/gubernatorial elections), CC BY-SA.
Boundaries: Census TIGER/Line 2026 congressional districts (cd120), clipped to land with the state outlines
from build_us.sh. Writes public/tiles/us2026.pmtiles and public/data/us2026.json.
"""
import json
import os
import re
import subprocess
import sys
import zipfile

import requests

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "world"))
import wiki  # noqa: E402
from states_meta import STATE_FIPS  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.path.join(ROOT, ".cache", "raw", "us", "cd120")
WORK = os.path.join(ROOT, ".cache", "work", "us")
TILES = os.path.join(ROOT, "public", "tiles")
DATA = os.path.join(ROOT, "public", "data")
os.makedirs(RAW, exist_ok=True)
ABBR = {v[0]: k for k, v in STATE_FIPS.items()}
NAME2ABBR = {v[1]: v[0] for v in STATE_FIPS.values()}
PARTY = {"Democratic": "D", "Republican": "R", "Independent": "I", "Libertarian": "L", "Green": "G"}
ORD = lambda n: "%d%s" % (n, "tsnrhtdd"[(n // 10 % 10 != 1) * (n % 10 < 4) * n % 10::4])  # noqa: E731


def strip_wiki(s):
    s = re.sub(r"\{\{(?:aye|Aye)\}\}", "", s)
    s = re.sub(r"\{\{Party stripe\|[^}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", s)
    s = re.sub(r"\{\{efn[^}]*\}\}", "", s)
    s = re.sub(r"'''?", "", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


LINE = re.compile(r"^[*|]\s*\{\{Party stripe\|[^}]*\}\}(.*)$", re.M)


def candidates(cell):
    out = []
    for m in LINE.finditer(cell):
        line = m.group(1)
        won = bool(re.search(r"\{\{[Aa]ye\}\}", line))
        line = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", line)  # links -> labels first
        pm = re.match(r"^(.*)\(([^()]+)\)([^()]*)$", line)
        if not pm:
            continue
        raw, party, tail = pm.groups()
        party = party.strip()
        if re.match(r"(DFL|Democratic)", party):
            party = "Democratic"
        num = re.search(r"([\d.]+)\s*%", tail)
        pct = num.group(1) if num else ("100" if re.search(r"uncontested|unopposed", tail, re.I) else None)
        out.append({"name": strip_wiki(raw), "party": party, "pct": float(pct) if pct else None, "won": won})
    return out


def result_note(row):
    m = re.search(r"((?:Incumbent|New seat|Open seat)[^|]*?)(?:\n\||\|style|$)", row, re.S)
    return strip_wiki(m.group(1)) if m else None


def summarize(cands, note):
    if not cands:
        return None
    has_pct = all(c["pct"] is not None for c in cands)
    win = next((c for c in cands if c["won"]), None)
    if win is None and (not has_pct or re.search(r"\{\{mby\}\}|runoff", note or "", re.I)):
        # race not called yet (or headed to a runoff)
        return {"w": "U", "win": None, "d": None, "r": None, "m": None, "unc": 0, "flip": 0,
                "note": (note or "") + " Not yet called.", "cands": "|".join(
                    f"{c['name']}~{PARTY.get(c['party'], c['party'])}~{c['pct'] if c['pct'] is not None else ''}" for c in cands[:6])}
    if win is None:
        win = max(cands, key=lambda c: c["pct"])
    if not has_pct:
        for c in cands:
            c["pct"] = None
    pv = lambda c: c["pct"] or 0  # noqa: E731
    d = sum(pv(c) for c in cands if c["party"] == "Democratic")
    r = sum(pv(c) for c in cands if c["party"] == "Republican")
    other = [c for c in cands if c is not win]
    ru = max(other, key=pv) if other else None
    flip = bool(note and re.search(r"\bgain\b", note, re.I))
    return {
        "w": PARTY.get(win["party"], "O"), "win": win["name"], "wp": win["pct"],
        "ru": ru["name"] if ru else None, "rup": ru["pct"] if ru else None,
        "rp": PARTY.get(ru["party"], "O") if ru else None,
        "d": round(d, 1) if has_pct else None, "r": round(r, 1) if has_pct else None,
        "m": (round(win["pct"] - (ru["pct"] if ru else 0), 1) if has_pct else None),
        "unc": 0 if ru else 1, "flip": 1 if flip else 0, "note": note,
        "cands": "|".join(f"{c['name']}~{PARTY.get(c['party'], c['party'])}~{c['pct'] if c['pct'] is not None else ''}" for c in cands[:6]),
    }


def parse_house():
    _, text = wiki.wikitext("2026 United States House of Representatives elections")
    text = text[text.find("\n==Alabama=="): text.find("==Non-voting delegates==")]
    out = {}
    for row in text.split("\n|-"):
        m = re.search(r"\{\{ushr\|([A-Z]{2})\|(AL|\d+)\|X\}\}", row)
        if not m:
            continue
        st, num = m.group(1), m.group(2)
        if st not in ABBR:
            continue
        cd = "00" if num == "AL" else num.zfill(2)
        inc = re.search(r"\{\{sortname\|([^|}]+)\|([^|}]+)", row)
        pvi = re.search(r"\{\{shading PVI\|([DR])\|(\d+)", row)
        s = summarize(candidates(row), result_note(row))
        if not s:
            continue
        s.update({"id": f"{st}-{cd}", "st": st, "cd": cd,
                  "name": f"{STATE_FIPS[ABBR[st]][1]}'s {'at-large district' if cd == '00' else ORD(int(cd)) + ' district'}",
                  "inc": f"{inc.group(1)} {inc.group(2)}" if inc else None,
                  "pvi": f"{pvi.group(1)}+{pvi.group(2)}" if pvi else None})
        out[s["id"]] = s
    return out


def parse_statewide(article, header):
    _, text = wiki.wikitext(article)
    i = text.find(header)
    table = text[i: text.find("\n|}", i)] if i >= 0 else ""
    out = {}
    for row in table.split("\n|-"):
        m = re.search(r"^\s*!\s*\[\[[^|\]]*\|([^\]]+)\]\]", row.strip("\n"), re.M)
        if not m:
            continue
        state = re.sub(r"\s*\(.*?\)", "", m.group(1)).strip()
        st = NAME2ABBR.get(state)
        if not st or st in out:
            continue
        inc = re.search(r"\{\{sortname\|([^|}]+)\|([^|}]+)", row)
        s = summarize(candidates(row), result_note(row))
        if s:
            s.update({"st": st, "name": state, "inc": f"{inc.group(1)} {inc.group(2)}" if inc else None,
                      "special": 1 if "special" in m.group(1).lower() or "(special)" in row[:200].lower() else 0})
            out[st] = s
    return out


def parse_state_boxes(st, state_name):
    """District general-election boxes from '2026 United States House of Representatives elections in <State>'."""
    _, text = wiki.wikitext(f"2026 United States House of Representatives elections in {state_name}")
    out = {}
    if not text:
        return out
    for bm in re.finditer(r"\{\{Election box begin(.*?)\}\}(.*?)\{\{Election box end", text, re.S):
        title = bm.group(1)
        if re.search(r"primary|runoff|convention", title, re.I):
            continue
        dm = re.search(r"(\d+)(?:st|nd|rd|th) congressional district", title) or re.search(r"(at-large) congressional district", title, re.I)
        if not dm:
            continue
        cd = "00" if dm.group(1).lower() == "at-large" else dm.group(1).zfill(2)
        body = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", bm.group(2))
        body = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", body, flags=re.S)
        gen = [(title, body)]
        cands = []
        for m in re.finditer(r"\{\{Election box (?:candidate|winning candidate)[^|]*\|(.*?)\}\}\s*\n", gen[-1][1], re.S):
            args = dict(re.findall(r"(\w+)\s*=\s*([^|]*)", m.group(1)))
            party = args.get("party", "")
            pk = "Democratic" if re.search(r"Democratic|DFL", party) else "Republican" if "Republican" in party else party.split("(")[0].strip()
            try:
                votes = int(re.sub(r"[^\d]", "", args.get("votes", "")) or 0)
            except ValueError:
                votes = 0
            pm = re.search(r"[\d.]+", args.get("percentage", ""))
            name = strip_wiki(re.sub(r"\(incumbent\)", "", args.get("candidate", "")))
            if name:
                cands.append({"name": name, "party": pk, "votes": votes, "pct": float(pm.group(0)) if pm else None})
        tot = sum(c["votes"] for c in cands)
        if tot and any(c["pct"] is None for c in cands):
            for c in cands:
                c["pct"] = round(100 * c["votes"] / tot, 1)
        if cands and all(c["pct"] is not None for c in cands):
            out[f"{st}-{cd}"] = {"cands": cands, "total": tot}
    return out


def fill_from_state_articles(house):
    for st in sorted({k[:2] for k in house}):
        try:
            boxes = parse_state_boxes(st, STATE_FIPS[ABBR[st]][1])
        except Exception as e:  # noqa: BLE001
            print("state article failed", st, e, file=sys.stderr)
            continue
        for key, b in boxes.items():
            h = house.get(key)
            if not h or h["w"] == "U":
                continue
            cands = b["cands"]
            if h.get("d") is None:
                d = sum(c["pct"] for c in cands if c["party"] == "Democratic")
                r = sum(c["pct"] for c in cands if c["party"] == "Republican")
                ranked = sorted(cands, key=lambda c: -c["pct"])
                h.update({"d": round(d, 1), "r": round(r, 1), "m": round(ranked[0]["pct"] - (ranked[1]["pct"] if len(ranked) > 1 else 0), 1),
                          "cands": "|".join(f"{c['name']}~{PARTY.get(c['party'], c['party'])}~{c['pct']}" for c in ranked[:6])})
                if ranked:
                    h["wp"] = ranked[0]["pct"]
            if b["total"]:
                h["votes"] = b["total"]


house = parse_house()
fill_from_state_articles(house)
senate = parse_statewide("2026 United States Senate elections", "Elections leading to the next Congress")
gov = parse_statewide("2026 United States gubernatorial elections", "=== States ===")
print(f"house {len(house)} senate {len(senate)} governor {len(gov)}", file=sys.stderr)
if len(house) < 420:
    raise SystemExit("too few House races parsed")

# ---- district geometry
feats = []
s = requests.Session()
s.headers["User-Agent"] = "electosphere-data-builder"
for fips, (st, _name) in STATE_FIPS.items():
    if st == "DC":
        continue
    z = os.path.join(RAW, f"tl_2026_{fips}_cd120.zip")
    if not os.path.exists(z):
        r = s.get(f"https://www2.census.gov/geo/tiger/TIGER2026/CD/tl_2026_{fips}_cd120.zip", timeout=120)
        r.raise_for_status()
        open(z, "wb").write(r.content)
    gj = os.path.join(WORK, f"cd120_{fips}.geojson")
    if os.path.exists(gj):
        os.remove(gj)
    subprocess.run(["ogr2ogr", "-f", "GeoJSON", "-t_srs", "EPSG:4326", "-simplify", "0.0003", gj, f"/vsizip/{z}"], check=True)
    for f in json.load(open(gj))["features"]:
        cd = f["properties"]["CD120FP"]
        key = f"{st}-{cd}"
        p = house.get(key) or (house.get(f"{st}-00") if cd in ("00", "01") and len([k for k in house if k.startswith(st + '-')]) == 1 else None)
        if not p:
            print("no result for", key, file=sys.stderr)
            continue
        feats.append({"type": "Feature", "id": len(feats) + 1, "properties": p, "geometry": f["geometry"]})
raw_path = os.path.join(WORK, "cd120_raw.geojson")
json.dump({"type": "FeatureCollection", "features": feats}, open(raw_path, "w"))
clipped = os.path.join(WORK, "cd120.geojson")
mapshaper = ["node", "--max-old-space-size=8000", subprocess.check_output(["which", "mapshaper"]).decode().strip()]
subprocess.run(mapshaper + [raw_path, "-clip", os.path.join(WORK, "us_states_final.geojson"), "-o", clipped, "format=geojson"], check=True)
subprocess.run(mapshaper + [clipped, "-points", "inner", "-o", os.path.join(WORK, "cd120_points.geojson"), "format=geojson"], check=True)

# ---- statewide races on state polygons
states = json.load(open(os.path.join(WORK, "us_states_final.geojson")))
for race, table, fname in (("senate", senate, "senate26.geojson"), ("gov", gov, "gov26.geojson")):
    out = []
    for f in states["features"]:
        st = f["properties"]["st"]
        props = {"st": st, "name": f["properties"]["name"]}
        if st in table:
            props.update(table[st])
            props["race"] = 1
        else:
            props["race"] = 0
        out.append({"type": "Feature", "id": f["id"], "properties": props, "geometry": f["geometry"]})
    json.dump({"type": "FeatureCollection", "features": out}, open(os.path.join(WORK, fname), "w"))

# re-attach stable ids lost by mapshaper
for path in (clipped, os.path.join(WORK, "cd120_points.geojson")):
    d = json.load(open(path))
    for i, f in enumerate(d["features"], 1):
        f["id"] = i
    json.dump(d, open(path, "w"))

subprocess.run(["tippecanoe", "-q", "-f", "-o", os.path.join(TILES, "us2026.pmtiles"), "-Z2", "-z11",
                "--detect-shared-borders", "--simplification=4", "--no-tile-size-limit",
                "-L", json.dumps({"file": clipped, "layer": "house"}),
                "-L", json.dumps({"file": os.path.join(WORK, "cd120_points.geojson"), "layer": "house_points", "minzoom": 4}),
                "-L", json.dumps({"file": os.path.join(WORK, "senate26.geojson"), "layer": "senate", "maxzoom": 9}),
                "-L", json.dumps({"file": os.path.join(WORK, "gov26.geojson"), "layer": "gov", "maxzoom": 9})], check=True)


def tally(rows):
    t = {}
    for r in rows:
        if r["w"] != "U":
            t[r["w"]] = t.get(r["w"], 0) + 1
    return t


summary = {
    "house": {"seats": tally(house.values()), "flips": sum(r["flip"] for r in house.values()), "total": len(house)},
    "senate": {"races": tally(senate.values()), "flips": sum(r["flip"] for r in senate.values()), "total": len(senate),
               "states": senate},
    "gov": {"races": tally(gov.values()), "flips": sum(r["flip"] for r in gov.values()), "total": len(gov), "states": gov},
    "house_districts": {k: {kk: v[kk] for kk in ("name", "w", "m", "win", "flip")} for k, v in house.items()},
    "source": "Wikipedia 2026 race tables (CC BY-SA); Census TIGER/Line 2026 districts",
}
json.dump(summary, open(os.path.join(DATA, "us2026.json"), "w"), separators=(",", ":"), ensure_ascii=False)
search = []
for f in json.load(open(os.path.join(WORK, "cd120_points.geojson")))["features"]:
    p = f["properties"]
    search.append({"n": f"{p['name']} ({p['id']})", "k": "region", "c": "USA", "p": [round(x, 3) for x in f["geometry"]["coordinates"]],
                   "extra": "House district"})
json.dump(search, open(os.path.join(DATA, "us2026_search.json"), "w"), separators=(",", ":"), ensure_ascii=False)
print("house seats", summary["house"]["seats"], "flips", summary["house"]["flips"])
print("senate", summary["senate"]["races"], "gov", summary["gov"]["races"])
