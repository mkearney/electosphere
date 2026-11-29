"""Build data/world/elections.json: the latest major national election for every country.

Pipeline: el_calendar.py (find elections) -> this script (parse infoboxes, choose primary election).
"""
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import infobox  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
CAL = os.path.join(ROOT, ".cache", "world", "calendar.json")
OUT = os.path.join(ROOT, "public", "data", "world_elections.json")

# Countries where a directly-elected president is the dominant office; everything else defaults
# to the lower-house / general election as the "primary" result shown on the globe.
EXEC_PRIMARY = set("""
USA MEX GTM HND SLV NIC CRI PAN COL VEN ECU PER BOL BRA PRY URY ARG CHL DOM HTI
FRA RUS UKR BLR KAZ UZB TKM TJK KGZ AZE TUR IRN EGY DZA TUN CYP ROU SRB
NGA GHA KEN TZA UGA ZMB ZWE MWI MOZ NAM SEN CIV CMR GAB COG COD CAF TCD NER MLI BFA GIN SLE LBR GMB
GNB BEN MRT DJI SDN SSD RWA BDI MDG COM SYC GNQ STP CPV
IDN PHL KOR TWN LKA MDV AFG PLW KIR SOM
""".split())

# Manual article overrides where the calendar is ambiguous.
OVERRIDES = {
    "USA": {"exec": "2024 United States presidential election"},
}


def score(parsed):
    """How usable is a parsed infobox."""
    if not parsed or not parsed.get("entries"):
        return 0
    s = 0
    for e in parsed["entries"]:
        if e.get("votes") or e.get("pct") is not None or e.get("seats") is not None or e.get("electoral_votes"):
            s += 1
    return s


def summarize(parsed, kind, meta):
    entries = parsed["entries"]
    if kind == "leg" and any(e.get("seats") is not None for e in entries):
        ranked = sorted(entries, key=lambda e: (-(e.get("seats") or 0), -(e.get("pct") or 0)))
    elif any(e.get("electoral_votes") for e in entries):
        ranked = sorted(entries, key=lambda e: -(e.get("electoral_votes") or 0))
    elif any(e.get("pct") is not None for e in entries):
        ranked = sorted(entries, key=lambda e: -(e.get("pct") or 0))
    elif any(e.get("votes") for e in entries):
        ranked = sorted(entries, key=lambda e: -(e.get("votes") or 0))
    else:
        ranked = entries
    w = ranked[0]
    r2 = ranked[1] if len(ranked) > 1 else None
    margin = None
    if w.get("pct") is not None and r2 and r2.get("pct") is not None:
        # gap between the winner and the strongest rival by vote share (abs: the seat winner can trail in votes)
        rival = max((e.get("pct") or 0) for e in ranked[1:])
        margin = round(abs(w["pct"] - rival), 2)
    total_votes = sum(e.get("votes") or 0 for e in entries) or None
    total_seats = parsed["top"].get("seats_for_election")
    seats_n = None
    if total_seats:
        m = re.search(r"(?:all|All)?\s*(\d[\d,]*)\s*(?:of|seats|members|out)", total_seats) or re.search(r"(\d[\d,]*)", total_seats)
        if m:
            seats_n = int(m.group(1).replace(",", ""))
    top = parsed["top"]
    return {
        "kind": kind,
        "article": parsed["article"],
        "url": "https://en.wikipedia.org/wiki/" + parsed["article"].replace(" ", "_"),
        "date": meta["date"],
        "first_date": meta.get("first_date"),
        "title": top.get("title"),
        "type": top.get("type"),
        "turnout_pct": top.get("turnout_pct"),
        "turnout": top.get("turnout"),
        "registered": top.get("registered_n"),
        "seats_total": seats_n,
        "seats_for_election": total_seats,
        "majority_seats": infobox.parse_number(top.get("majority_seats")),
        "before": top.get("before_election"),
        "before_party": (top.get("before_party") or "").replace("Independent politician", "Independent") or None,
        "after": top.get("after_election"),
        "after_party": (top.get("after_party") or "").replace("Independent politician", "Independent") or None,
        "map_image": top.get("map_image"),
        "map_caption": top.get("map_caption"),
        "next_election": top.get("next_election"),
        "previous_election": top.get("previous_election"),
        "winner": {k: w.get(k) for k in ("name", "leader", "party", "color", "pct", "votes", "seats", "electoral_votes", "image", "name_link", "leader_link") if w.get(k) is not None},
        "margin_pct": margin,
        "total_votes_listed": total_votes,
        "entries": ranked,
        "extra_rows": parsed.get("extra_rows") or [],
    }


def main():
    cal = json.load(open(CAL))
    ne = {p["ADM0_A3"]: p for p in json.load(open(os.path.join(ROOT, ".cache", "world", "ne_admin0.json")))}
    out = {}

    def one(item):
        code, rec = item
        res = {"code": code, "name": ne.get(code, {}).get("ADMIN", rec["name"]), "dependent": rec["dependent"]}
        p = ne.get(code)
        if p:
            res["iso2"] = p.get("ISO_A2_EH") if p.get("ISO_A2_EH") not in (None, "-99") else None
            res["population"] = p.get("POP_EST")
            res["gdp_md"] = p.get("GDP_MD")
            res["income_group"] = p.get("INCOME_GRP")
            res["continent"] = p.get("CONTINENT")
            res["subregion"] = p.get("SUBREGION")
        els = rec["elections"]
        for kind in ("exec", "leg"):
            cands = [e for e in reversed(els) if kind in e["kinds"]]
            ov = OVERRIDES.get(code, {}).get(kind)
            if ov:
                cands = [{"article": ov, "date": next((e["date"] for e in els if e["article"] == ov), None), "kinds": [kind]}] + cands
            for e in cands[:3]:
                try:
                    parsed = infobox.parse_infobox(e["article"])
                except Exception as ex:  # noqa: BLE001
                    print("  ! parse failed", code, e["article"], ex)
                    continue
                if score(parsed) >= 1:
                    if parsed["top"].get("ongoing", "").lower().startswith("yes"):
                        continue
                    res[kind] = summarize(parsed, kind, e)
                    break
        if "exec" not in res and "leg" not in res:
            # fall back to upper-house elections (e.g. countries with only indirect elections listed)
            for e in [e for e in reversed(els) if "upper" in e["kinds"]][:2]:
                parsed = infobox.parse_infobox(e["article"])
                if score(parsed) >= 1:
                    res["leg"] = summarize(parsed, "leg", e)
                    break
        if "exec" not in res and "leg" not in res:
            print("  - no usable results", code, res["name"], flush=True)
            return None
        if "exec" in res and "leg" in res:
            # indirect presidential elections (Germany, India, Italy...) are never primary unless listed
            primary = "exec" if code in EXEC_PRIMARY else "leg"
        else:
            primary = "exec" if "exec" in res else "leg"
        res["primary"] = primary
        w = res[primary]["winner"]
        print(f"{code} {res['name'][:22]:22} {primary:4} {res[primary]['date']} {(w.get('name') or w.get('leader') or '')[:24]:24} {(w.get('party') or '')[:30]}", flush=True)
        return res

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=int(os.environ.get("WIKI_WORKERS", "4"))) as ex:
        for res in ex.map(one, sorted(cal.items())):
            if res:
                out[res["code"]] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    meta = {"generated": dt.date.today().isoformat(), "source": "Wikipedia (CC BY-SA 4.0), national electoral calendars and election article infoboxes",
            "countries": out}
    json.dump(meta, open(OUT, "w"), ensure_ascii=False, indent=0)
    print("total", len(out))


if __name__ == "__main__":
    main()
