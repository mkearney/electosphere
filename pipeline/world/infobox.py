"""Parse election infoboxes from Wikipedia wikitext into structured results."""
import re
import sys
import os

import mwparserfromhell as mw

sys.path.insert(0, os.path.dirname(__file__))
import wiki  # noqa: E402

FIELD_ALIASES = {
    "candidate": "name", "nominee": "name", "leader": "leader", "party": "party", "alliance": "alliance",
    "colour": "color", "color": "color", "popular_vote": "votes", "votes": "votes", "vote": "votes",
    "percentage": "pct", "seats": "seats", "seats_after": "seats", "seats_before": "seats_before",
    "seat_change": "seat_change", "swing": "swing", "image": "image", "electoral_vote": "electoral_votes",
    "states_carried": "states_carried", "running_mate": "running_mate", "home_state": "home_state",
    "last_election": "last_election", "first_round": "first_round_raw", "second_round": "second_round_raw",
}

TOP_FIELDS = ["election_name", "election_date", "turnout", "registered", "title", "before_election",
              "before_party", "after_election", "after_party", "type", "seats_for_election",
              "majority_seats", "map_image", "map_caption", "country", "ongoing", "next_election",
              "previous_election", "elected_mps", "posttitle"]


def _strip_noise(text):
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<ref[^>]*/>", "", text)
    text = re.sub(r"<ref[^>]*>.*?</ref>", "", text, flags=re.S)
    return text


def _remove_templates(code, names):
    for t in code.filter_templates(recursive=True):
        n = str(t.name).strip().lower()
        if n in names:
            try:
                code.remove(t)
            except ValueError:
                pass


def find_infobox(text):
    code = mw.parse(_strip_noise(text))
    for t in code.filter_templates(recursive=False):
        n = str(t.name).strip().lower()
        if n.startswith("infobox") and ("election" in n or "referendum" not in n):
            if "election" in n:
                return t
    return None


IMG_RE = re.compile(r"(?:Image\s*=\s*|File:|Image:)?\s*([^|\[\]{}=]+?\.(?:jpe?g|png|svg|gif|webp|tiff?))", re.I)


def extract_image(raw):
    if not raw:
        return None
    m = IMG_RE.search(raw)
    if m:
        return m.group(1).strip()
    return None


def to_plain(s):
    """wikitext (already template-expanded) -> plain text."""
    if s is None:
        return None
    s = re.sub(r"<br\s*/?>", " ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\[\[(?:File|Image):[^\]]*\]\]", "", s, flags=re.I)
    s = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+\s([^\]]+)\]", r"\1", s)
    s = re.sub(r"'''?", "", s)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = s.replace("&nbsp;", " ").replace("&ndash;", "–").replace("&minus;", "−")
    s = re.sub(r"\s+", " ", s).strip()
    return s or None


def first_link(s):
    if not s:
        return None
    m = re.search(r"\[\[([^\]|#]+)", s)
    return m.group(1).strip() if m else None


def parse_number(s):
    if not s:
        return None
    m = re.search(r"\d[\d,\.\s]*", s.replace(" ", "").replace("\xa0", " "))
    if not m:
        return None
    raw = m.group(0).strip()
    raw = re.sub(r"[\s,]", "", raw)
    if raw.count(".") > 1:  # european thousands
        raw = raw.replace(".", "")
    try:
        if "." in raw:
            v = float(raw)
            return v
        return int(raw)
    except ValueError:
        return None


def parse_pct(s):
    if not s:
        return None
    m = re.search(r"(\d+(?:[\.,]\d+)?)\s*%", s)
    if m:
        return float(m.group(1).replace(",", "."))
    v = parse_number(s)
    if isinstance(v, (int, float)) and v <= 100:
        return float(v)
    return None


HEX = re.compile(r"#?([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})\b")
NAMED = {"red": "#d62728", "blue": "#1f77b4", "green": "#2ca02c", "orange": "#ff7f0e", "purple": "#9467bd",
         "yellow": "#f2c80f", "grey": "#888888", "gray": "#888888", "black": "#333333", "white": "#dddddd",
         "pink": "#e377c2", "brown": "#8c564b", "navy": "#1f3a93", "darkred": "#8b0000", "darkblue": "#00008b",
         "lightblue": "#7fb3d5", "teal": "#008080", "gold": "#d4af37", "maroon": "#800000", "crimson": "#dc143c"}


def parse_color(s):
    if not s:
        return None
    s = s.replace("&#35;", "#")
    m = HEX.search(s)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return "#" + h.lower()
    k = re.sub(r"[^a-z]", "", s.lower())
    return NAMED.get(k)


def parse_infobox(article):
    title, text = wiki.wikitext(article)
    if not text:
        return None
    box = find_infobox(text)
    if box is None:
        return {"article": title, "error": "no infobox"}
    code = mw.parse(str(box))
    for t in code.filter_templates(recursive=True)[1:]:
        n = str(t.name).strip().lower()
        if n.startswith(("efn", "refn", "notetag", "sfn", "ref ", "cn", "citation needed", "clarify", "dubious",
                         "increase", "decrease", "steady", "gain", "loss", "hold")) or n in ("nbsp", "ref"):
            try:
                code.remove(t)
            except ValueError:
                pass
    box = code.filter_templates(recursive=False)[0]
    raw = {}
    for p in box.params:
        k = str(p.name).strip()
        v = str(p.value).strip()
        if v:
            raw[k] = v
    # Some infoboxes (e.g. Switzerland) embed the real results in a nested "module" infobox.
    if not any(re.match(r"^(party|candidate|leader|nominee)\d+$", k) for k in raw):
        for mk in ("module", "module1", "embed1"):
            if mk not in raw:
                continue
            for sub in mw.parse(raw[mk]).filter_templates(recursive=False):
                if str(sub.name).strip().lower().startswith("infobox"):
                    for p in sub.params:
                        k = str(p.name).strip()
                        v = str(p.value).strip()
                        if v and k != "embed":
                            raw.setdefault(k, v) if k in ("election_date",) else raw.__setitem__(k, v)
                    break
            break
    # group indexed params
    rows = {}
    extra_rows = {}
    for k, v in raw.items():
        m = re.match(r"^([a-z_]+?)(\d+)$", k)
        if m and m.group(1) in FIELD_ALIASES:
            rows.setdefault(int(m.group(2)), {})[FIELD_ALIASES[m.group(1)]] = v
            continue
        m = re.match(r"^(\d+)(data|blank)(\d*)$", k)
        if m:
            extra_rows.setdefault(m.group(1), {})[m.group(2) + m.group(3)] = v
    # "Nblank = Votes" + "Ndata1 = ..." style rows: fold them into the candidate entries
    for rk, r in extra_rows.items():
        label = re.sub(r"<[^>]+>|'+|\[\[|\]\]", "", (r.get("blank") or "").lower())
        field, overwrite = None, False
        if re.search(r"second round|runoff|run-off|2nd round", label):
            field, overwrite = "votes", True
        elif re.search(r"first round|1st round", label):
            field = "votes"
        elif re.search(r"votes?", label) and "electoral" not in label:
            field = "votes"
        elif re.search(r"percent|^%|share", label):
            field = "pct"
        elif re.search(r"seats", label):
            field = "seats"
        elif re.search(r"running mate", label):
            field = "running_mate"
        elif re.search(r"electoral vote", label):
            field = "electoral_votes"
        if not field:
            continue
        for k, v in r.items():
            m = re.match(r"^data(\d+)$", k)
            if not m or int(m.group(1)) not in rows:
                continue
            i = int(m.group(1))
            if field == "votes" and "%" in v:
                pm = re.search(r"(\d+(?:[\.,]\d+)?)\s*%", v)
                if pm and (overwrite or "pct" not in rows[i]):
                    rows[i]["pct"] = pm.group(1) + "%"
                v = re.sub(r"\(.*?\)", "", v)
            if overwrite or field not in rows[i]:
                rows[i][field] = v
    # values needing expansion
    to_expand = []
    keys = []
    for i, r in rows.items():
        for f, v in r.items():
            if f == "image":
                continue
            if "{{" in v:
                keys.append(("row", i, f))
                to_expand.append(v)
    for f in TOP_FIELDS:
        if f in raw and "{{" in raw[f] and f not in ("map_image",):
            keys.append(("top", None, f))
            to_expand.append(raw[f])
    for rk, r in extra_rows.items():
        for f, v in r.items():
            if "{{" in v:
                keys.append(("extra", rk, f))
                to_expand.append(v)
    # party colours from party names when colour missing
    for i, r in rows.items():
        if "color" not in r:
            pname = first_link(r.get("party")) or (to_plain(r.get("party")) if r.get("party") and "{{" not in r.get("party") else None)
            if pname:
                keys.append(("pcolor", i, "color"))
                to_expand.append("{{party color|%s}}" % pname)
    expanded = wiki.expand(to_expand, title=title)
    for (kind, i, f), val in zip(keys, expanded):
        if kind == "row":
            rows[i][f + "__x"] = val
        elif kind == "top":
            raw[f + "__x"] = val
        elif kind == "extra":
            extra_rows[i][f + "__x"] = val
        elif kind == "pcolor":
            rows[i]["color__x"] = val

    def g(r, f):
        return r.get(f + "__x", r.get(f))

    entries = []
    for i in sorted(rows):
        r = rows[i]
        name_raw = g(r, "name")
        leader_raw = g(r, "leader")
        party_raw = g(r, "party")
        e = {
            "name": to_plain(name_raw),
            "name_link": first_link(r.get("name")),
            "leader": to_plain(leader_raw),
            "leader_link": first_link(r.get("leader")),
            "party": to_plain(party_raw) if party_raw and "[[" in party_raw else (to_plain(party_raw) if party_raw else None),
            "party_link": first_link(r.get("party")) or (party_raw.strip() if party_raw and "[[" not in party_raw and "{{" not in party_raw else None),
            "alliance": to_plain(g(r, "alliance")),
            "color": parse_color(g(r, "color")),
            "votes": parse_number(to_plain(g(r, "votes"))),
            "pct": parse_pct(to_plain(g(r, "pct"))),
            "seats": parse_number(to_plain(g(r, "seats"))),
            "seats_before": parse_number(to_plain(g(r, "seats_before"))),
            "seat_change": to_plain(g(r, "seat_change")),
            "swing": to_plain(g(r, "swing")),
            "electoral_votes": parse_number(to_plain(g(r, "electoral_votes"))),
            "running_mate": to_plain(g(r, "running_mate")),
            "image": extract_image(r.get("image")),
        }
        # Party names in infoboxes are often bare link targets like "Labour Party (UK)"
        if e["party"]:
            e["party"] = re.sub(r"\s*\((?:[A-Z][A-Za-z\. ]{1,30}|\d{4}|party|political party)\)$", "", e["party"])
        if e["party"]:
            e["party"] = re.sub(r"^Independent politician$", "Independent", e["party"])
        if not (e["name"] or e["party"] or e["leader"]):
            continue
        entries.append({k: v for k, v in e.items() if v not in (None, "")})
    extras = []
    for rk in sorted(extra_rows):
        r = extra_rows[rk]
        label = to_plain(g(r, "blank"))
        vals = {k: to_plain(g(r, k)) for k in r if k.startswith("data") and not k.endswith("__x")}
        if label:
            extras.append({"label": label, "values": vals})
    top = {f: to_plain(raw.get(f + "__x", raw.get(f))) for f in TOP_FIELDS if f in raw}
    top["map_image"] = extract_image(raw.get("map_image"))
    top["after_election_link"] = first_link(raw.get("after_election"))
    top["turnout_pct"] = parse_pct(top.get("turnout"))
    top["registered_n"] = parse_number(top.get("registered"))
    return {"article": title, "top": {k: v for k, v in top.items() if v not in (None, "")},
            "entries": entries, "extra_rows": extras}


if __name__ == "__main__":
    import json
    for a in sys.argv[1:]:
        print(json.dumps(parse_infobox(a), indent=1, ensure_ascii=False))
