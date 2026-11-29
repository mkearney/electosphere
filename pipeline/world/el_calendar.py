"""Parse Wikipedia's national electoral calendars into per-country election lists.

Output: .cache/world/calendar.json -> {ISO3: {"name":..., "elections":[{date, article, label, kind}]}}
"""
import datetime as dt
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(__file__))
import wiki  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
OUT = os.path.join(ROOT, ".cache", "world")
os.makedirs(OUT, exist_ok=True)

TODAY = dt.date.fromisoformat(os.environ.get("ELECTOSPHERE_TODAY", dt.date.today().isoformat()))
YEARS = range(2015, TODAY.year + 1)

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], 1)}

ALIASES = {
    "republic of ireland": "IRL", "ireland": "IRL", "united states": "USA", "serbia": "SRB",
    "tanzania": "TZA", "ivory coast": "CIV", "cote d'ivoire": "CIV", "eswatini": "SWZ", "swaziland": "SWZ",
    "east timor": "TLS", "timor-leste": "TLS", "bahamas": "BHS", "the bahamas": "BHS", "gambia": "GMB",
    "the gambia": "GMB", "republic of the congo": "COG", "congo": "COG",
    "democratic republic of the congo": "COD", "georgia (country)": "GEO", "georgia": "GEO",
    "cape verde": "CPV", "czech republic": "CZE", "czechia": "CZE",
    "federated states of micronesia": "FSM", "micronesia": "FSM",
    "sao tome and principe": "STP", "vatican city": "VAT", "north korea": "PRK", "south korea": "KOR",
    "macedonia": "MKD", "republic of macedonia": "MKD", "north macedonia": "MKD", "burma": "MMR",
    "myanmar": "MMR", "kyrgyzstan": "KGZ", "laos": "LAO", "russia": "RUS", "syria": "SYR",
    "taiwan": "TWN", "vietnam": "VNM", "hong kong": "HKG", "macau": "MAC", "palestine": "PSX",
    "state of palestine": "PSX", "kosovo": "KOS", "somaliland": "SOL", "northern cyprus": "CYN",
    "united kingdom": "GBR", "the netherlands": "NLD", "netherlands": "NLD", "the philippines": "PHL",
    "philippines": "PHL", "the maldives": "MDV", "the comoros": "COM", "comoros": "COM",
    "the seychelles": "SYC", "the solomon islands": "SLB", "the marshall islands": "MHL",
    "the central african republic": "CAF", "the dominican republic": "DOM",
    "the united arab emirates": "ARE", "the united states": "USA", "the united kingdom": "GBR",
    "brunei": "BRN", "iran": "IRN", "bolivia": "BOL", "venezuela": "VEN", "moldova": "MDA",
    "turkey": "TUR", "turkiye": "TUR", "the faroe islands": "FRO", "faroe islands": "FRO",
    "aland": "ALD", "aland islands": "ALD", "the cook islands": "COK", "the isle of man": "IMN",
    "the cayman islands": "CYM", "the british virgin islands": "VGB",
    "the united states virgin islands": "VIR", "united states virgin islands": "VIR",
    "the northern mariana islands": "MNP", "the falkland islands": "FLK", "the turks and caicos islands": "TCA",
    "saint barthelemy": "BLM", "collectivity of saint martin": "MAF", "saint martin": "MAF",
    "curacao": "CUW", "sint maarten": "SXM", "pitcairn islands": "PCN", "wallis and futuna": "WLF",
    "saint pierre and miquelon": "SPM", "niue": "NIU", "tokelau": None, "bonaire": None,
    "abkhazia": None, "south ossetia": None, "transnistria": None, "artsakh": None,
    "european union": None, "puerto rico": "PRI", "guam": "GUM", "american samoa": "ASM",
    "greenland": "GRL", "bermuda": "BMU", "gibraltar": "GIB", "jersey": "JEY", "guernsey": "GGY",
    "new caledonia": "NCL", "french polynesia": "PYF", "saint helena, ascension and tristan da cunha": "SHN",
    "montserrat": "MSR", "anguilla": "AIA", "norfolk island": "NFK", "aruba": "ABW",
}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s.strip().lower())


def load_ne():
    path = os.path.join(ROOT, ".cache", "world", "ne_admin0.json")
    feats = json.load(open(path))
    names = {}
    for p in feats:
        for k in ("ADMIN", "NAME", "NAME_LONG", "FORMAL_EN", "BRK_NAME", "GEOUNIT", "SUBUNIT", "NAME_SORT", "NAME_ALT"):
            v = p.get(k)
            if v:
                names.setdefault(norm(v), p["ADM0_A3"])
    return names


def country_code(target, label, names):
    t = re.sub(r"^(elections|elections and political parties|politics) (in|of) ", "", norm(target))
    cands = [t, norm(label), re.sub(r"^the ", "", t)]
    for c in cands:
        if c in ALIASES:
            return ALIASES[c]
    for c in cands:
        if c in names:
            return names[c]
    return "??"


def parse_date(s, year):
    s = norm(re.sub(r"<.*?>", "", s))
    # take the last "day month" pair in the string
    m = re.findall(r"(\d{1,2})\s*(?:[–\-]\s*\d{1,2}\s*)?(january|february|march|april|may|june|july|august|september|october|november|december)", s)
    if not m:
        m2 = re.findall(r"(january|february|march|april|may|june|july|august|september|october|november|december)", s)
        if m2:
            return dt.date(year, MONTHS[m2[-1]], 28)
        return None
    d, mon = m[-1]
    try:
        return dt.date(year, MONTHS[mon], int(d))
    except ValueError:
        return None


LINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]+))?\]\]")

SKIP = re.compile(r"referend|plebiscite|recall|central american parliament|european parliament|assembly of experts|"
                  r"local|municipal|regional|provincial|gubernatorial|mayor|primar|by-election|leadership|"
                  r"indirect|electoral college|constitutional convention|primary|sejmik|cantonal|county|state election|"
                  r"council of states|house of lords|national council of provinces|house of councillors|"
                  r"supreme court|judicial|judges|prosecutor|ombudsman", re.I)
EXEC = re.compile(r"president|presidential|head of state", re.I)
UPPER = re.compile(r"senate|upper house|senators|house of councillors|bundesrat|council of the federation|"
                   r"national council \(slovakia\)|federation council|house of elders|meshrano", re.I)
LEG = re.compile(r"parliament|national assembly|house of representatives|chamber of deputies|house of the people|"
                 r"house of commons|legislative|general election|congress|assembly|duma|majlis|diet|knesset|"
                 r"riksdag|storting|bundestag|sejm|folketing|althing|eduskunta|saeima|seimas|riigikogu|"
                 r"cortes|chamber|lok sabha|national council|parliamentary|federal election|house of assembly|"
                 r"house of keys|states assembly|landsting|inatsisartut|legislature|national people|shura|"
                 r"jatiya sangsad|verkhovna|mazhilis|jogorku|oliy|hural|khural|tweede kamer|house of delegates|"
                 r"council", re.I)


def classify(article, label):
    s = f"{article} | {label}"
    if SKIP.search(s) and not re.search(r"general election|presidential election|legislative election|parliamentary election|federal election", article, re.I):
        return set()
    if SKIP.search(label) and not EXEC.search(label):
        return set()
    kinds = set()
    if EXEC.search(label) or re.search(r"presidential election", article, re.I):
        if not re.search(r"vice[- ]president|president of the (senate|assembly|parliament|council|chamber)", s, re.I):
            kinds.add("exec")
    lab_wo_pres = re.sub(r"president(ial)?", "", label, flags=re.I)
    if LEG.search(lab_wo_pres) or re.search(r"(legislative|parliamentary|general|federal) election", article, re.I):
        lab_wo_upper = UPPER.sub("", lab_wo_pres)
        if LEG.search(lab_wo_upper) or not UPPER.search(label) or re.search(r"(general|parliamentary|federal) election", article, re.I):
            kinds.add("leg")
    if UPPER.search(label) and not kinds:
        kinds.add("upper")
    return kinds


def main():
    names = load_ne()
    out = {}
    unknown = set()
    for year in YEARS:
        title, text = wiki.wikitext(f"{year} national electoral calendar")
        if not text:
            print("no calendar", year)
            continue
        text = re.sub(r"<ref[^>]*/>", "", text)
        text = re.sub(r"<ref.*?</ref>", "", text, flags=re.S)
        cur_date = None
        for line in text.split("\n"):
            if not line.startswith("*"):
                continue
            depth = len(line) - len(line.lstrip("*"))
            body = line.lstrip("*").strip()
            dependent = body.startswith("''") or "''[[" in body[:40]
            body_clean = body.replace("''", "")
            m = re.match(r"^([^\[\]:]{3,40}?):\s*(.*)$", body_clean)
            rest = body_clean
            if depth == 1 and m and parse_date(m.group(1), year):
                cur_date = parse_date(m.group(1), year)
                rest = m.group(2)
            elif depth == 1 and m is None and parse_date(body_clean, year) and "[[" not in body_clean:
                cur_date = parse_date(body_clean, year)
                continue
            if not cur_date or not rest.strip():
                continue
            links = LINK.findall(rest)
            if len(links) < 2:
                continue
            ctarget, clabel = links[0]
            code = country_code(ctarget, clabel or ctarget, names)
            if code is None:
                continue
            if code == "??":
                unknown.add(ctarget)
                continue
            for art, lab in links[1:]:
                art = art.strip()
                if re.match(r"(Election schedule|Elections in|List of)", art):
                    continue
                kinds = classify(art, lab or art)
                if not kinds:
                    continue
                rec = out.setdefault(code, {"name": clabel or ctarget, "dependent": dependent, "elections": {}})
                e = rec["elections"].setdefault(art, {"article": art, "label": lab or art, "kinds": set(), "dates": set()})
                e["kinds"] |= kinds
                e["dates"].add(cur_date.isoformat())
    # finalise
    final = {}
    for code, rec in out.items():
        els = []
        for e in rec["elections"].values():
            dates = sorted(d for d in e["dates"] if d <= TODAY.isoformat())
            if not dates:
                continue
            els.append({"article": e["article"], "label": e["label"], "kinds": sorted(e["kinds"]),
                        "date": dates[-1], "first_date": dates[0]})
        els.sort(key=lambda x: x["date"])
        if els:
            final[code] = {"name": rec["name"], "dependent": rec["dependent"], "elections": els}
    json.dump(final, open(os.path.join(OUT, "calendar.json"), "w"), indent=1, ensure_ascii=False)
    print("countries:", len(final))
    print("unknown:", sorted(unknown))


if __name__ == "__main__":
    main()
