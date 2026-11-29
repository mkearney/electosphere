"""India, 18th Lok Sabha (elected 2024), winning party by constituency.
Members: Wikipedia "List of members of the 18th Lok Sabha" (CC BY-SA; current members, so by-elections are
reflected). Boundaries: DataMeet parliamentary constituencies (CC BY 2.5 IN)."""
import difflib
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "world"))
from common import RAW, fetch, write_layer  # noqa: E402
import wiki  # noqa: E402

D = os.path.join(RAW, "in")
fetch("https://raw.githubusercontent.com/datameet/maps/master/parliamentary-constituencies/india_pc_2019_simplified.geojson",
      os.path.join(D, "pc.geojson"))


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)", "", s)
    s = s.replace("&", "and")
    return re.sub(r"[^a-z]", "", s)


# The page as it stood just after the 2024 results (later edits track by-elections and party splits).
title = "List of members of the 18th Lok Sabha"
rev = wiki._get({"action": "query", "prop": "revisions", "titles": title, "rvlimit": 1, "rvdir": "older",
                 "rvstart": "2024-07-20T00:00:00Z", "rvprop": "content|timestamp", "rvslots": "main"})
page = rev["query"]["pages"][0]["revisions"][0]
text = page["slots"]["main"]["content"]
print("using revision of", page["timestamp"], file=sys.stderr)
members = []  # (state, no, constituency, member, party)
state = None
party, party_left = None, 0
for block in re.split(r"\n(?===[^=])", text):
    m = re.match(r"==\s*\[\[[^|\]]*\|?([^\]]*)\]\]\s*==|==\s*([^=]+?)\s*==", block)
    if m:
        state = (m.group(1) or m.group(2) or "").strip()
        party, party_left = None, 0
    for row in block.split("\n|-")[1:]:
        lines = [l.strip() for l in row.strip().split("\n") if l.strip()]
        num = next((re.sub(r"\D", "", l) for l in lines if l.startswith("!")), "")
        cells = [l[1:].strip() for l in lines if l.startswith("|") and not l.startswith("|}")]
        if not num or len(cells) < 2:
            continue
        cm = re.search(r"\[\[([^|\]]+)\|?([^\]]*)\]\]", cells[0])
        if not cm:
            continue
        const = (cm.group(2) or cm.group(1)).replace(" Lok Sabha constituency", "")
        mem = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", cells[1])
        pc = next((c for c in cells[2:] if re.search(r"party name with colou?r|party color cell", c, re.I)
                   and "Alliance" not in c and "Others" not in c), None)
        if pc:
            pm = re.search(r"\|\s*([^|}]+?)\s*(\||\}\})", pc)
            party = pm.group(1) if pm else None
            rs = re.search(r"rowspan\s*=\s*\"?(\d+)", pc)
            party_left = int(rs.group(1)) - 1 if rs else 0
        elif len(cells) >= 4 and re.search(r"\[\[[^\]]+\]\]", cells[3]) and re.search(r"bgcolor|background", cells[2]):
            # old-style: a colour cell, then a plain [[Party]] link cell
            pm = re.search(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", cells[3])
            party = pm.group(1).strip()
            rs = re.search(r"rowspan\s*=\s*\"?(\d+)", cells[3])
            party_left = int(rs.group(1)) - 1 if rs else 0
        elif party_left > 0:
            party_left -= 1
        else:
            party = "Vacant" if "vacant" in mem.lower() else party
        members.append((state, int(num), const, mem.strip(), party))
print("members parsed:", len(members), file=sys.stderr)

parties = sorted({m[4] for m in members if m[4]})
cols = wiki.expand([f"{{{{party color|{p}}}}}" for p in parties], title=title)
ABBR = {"Bharatiya Janata Party": "BJP", "Indian National Congress": "INC", "Samajwadi Party": "SP",
        "All India Trinamool Congress": "AITC", "Dravida Munnetra Kazhagam": "DMK", "Telugu Desam Party": "TDP",
        "Janata Dal (United)": "JD(U)", "Shiv Sena (Uddhav Balasaheb Thackeray)": "SS(UBT)",
        "Nationalist Congress Party – Sharadchandra Pawar": "NCP(SP)", "Shiv Sena": "SHS"}
PARTIES = {}
for p, c in zip(parties, cols):
    hexm = re.search(r"(?:#|&#35;)([0-9A-Fa-f]{6})", c)
    PARTIES[p] = {"name": ABBR.get(p, p) if len(p) > 24 else p, "color": "#" + hexm.group(1).lower() if hexm else "#999999"}

by_name = {}
for st, no, const, mem, party in members:
    by_name.setdefault(norm(const), []).append((st, no, const, mem, party))
geo = json.load(open(os.path.join(D, "pc.geojson")))
features, missing = [], []
for f in geo["features"]:
    p = f["properties"]
    cands = by_name.get(norm(p["pc_name"]), [])
    hit = next((c for c in cands if norm(c[0])[:6] == norm(p["st_name"])[:6]), cands[0] if len(cands) == 1 else None)
    if not hit:  # spelling differences (Gauhati/Guwahati): best fuzzy match within the state
        same = [m for m in members if norm(m[0])[:6] == norm(p["st_name"])[:6]]
        scored = sorted(((difflib.SequenceMatcher(None, norm(p["pc_name"]), norm(m[2])).ratio(), m) for m in same), key=lambda x: -x[0])
        if scored and scored[0][0] >= 0.6:
            hit = scored[0][1]
    if not hit:
        missing.append(f"{p['st_name']}/{p['pc_name']}")
        continue
    st, no, const, mem, party = hit
    features.append((f["geometry"], {"name": f"{const}, {p['st_name'].title()}", "shares": {}, "w": party, "cand": mem,
                                     "cl": "Member of Parliament"}))
print("unmatched:", len(missing), missing[:20], file=sys.stderr)

write_layer(
    id="in_2024", country="IND", name="India", election="2024 general election (Lok Sabha)", date="2024-06-04",
    unit="Constituency", features=features, parties=PARTIES, minzoom=4.0,
    source="Wikipedia (members of the 18th Lok Sabha) and DataMeet boundaries",
    source_url="https://en.wikipedia.org/wiki/List_of_members_of_the_18th_Lok_Sabha",
)
