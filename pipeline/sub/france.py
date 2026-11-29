"""France, 2024 legislative election, by constituency (circonscription).
Results: Ministère de l'Intérieur via data.gouv.fr (1st round for seats decided outright, 2nd round otherwise).
Boundaries: data.gouv.fr "Contours géographiques des circonscriptions législatives".

The source host is unreachable from some sandboxes, so this adapter finds columns by pattern and refuses to
write a layer unless nearly every constituency matches."""
import csv
import io
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(__file__))
from common import RAW, fetch, write_layer  # noqa: E402

D = os.path.join(RAW, "fr")
S = "https://static.data.gouv.fr/resources/"
T1 = fetch(S + "elections-legislatives-des-30-juin-et-7-juillet-2024-resultats-definitifs-du-1er-tour/20240710-171413/"
           "resultats-definitifs-par-circonscriptions-legislatives.csv", os.path.join(D, "t1.csv"))
T2 = fetch(S + "elections-legislatives-des-30-juin-et-7-juillet-2024-resultats-definitifs-du-2nd-tour/20240710-170728/"
           "resultats-definitifs-par-circonscription.csv", os.path.join(D, "t2.csv"))
GEO = fetch(S + "contours-geographiques-des-circonscriptions-legislatives/20240613-191506/circonscriptions-legislatives-p20.geojson",
            os.path.join(D, "circ.geojson"))

PARTIES = {
    "UG": {"name": "New Popular Front (UG)", "color": "#e4032e"},
    "FI": {"name": "La France insoumise", "color": "#cc2443"},
    "SOC": {"name": "Socialist", "color": "#ff8080"},
    "ECO": {"name": "Ecologists", "color": "#00c000"},
    "VEC": {"name": "Ecologists", "color": "#00c000"},
    "COM": {"name": "Communist", "color": "#dd0000"},
    "DVG": {"name": "Miscellaneous left", "color": "#ffc0c0"},
    "ENS": {"name": "Ensemble", "color": "#ffd600"},
    "HOR": {"name": "Horizons", "color": "#0aa1e6"},
    "DVC": {"name": "Miscellaneous centre", "color": "#fac577"},
    "UDI": {"name": "UDI", "color": "#00ffff"},
    "LR": {"name": "The Republicans", "color": "#0066cc"},
    "DVD": {"name": "Miscellaneous right", "color": "#74c2c3"},
    "RN": {"name": "National Rally", "color": "#0d378a"},
    "UXD": {"name": "Far-right union (Ciotti)", "color": "#404080"},
    "REC": {"name": "Reconquête", "color": "#5a3a1a"},
    "EXD": {"name": "Far right", "color": "#404040"},
    "EXG": {"name": "Far left", "color": "#bb0000"},
    "REG": {"name": "Regionalist", "color": "#dcbfa3"},
    "DIV": {"name": "Other", "color": "#aaaaaa"},
    "DSV": {"name": "Souverainist right", "color": "#8040c0"},
}


def strip(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()


def read(path):
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    delim = ";" if text.count(";") > text.count(",") else ","
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    return rows[0], rows[1:]


ZCODES = {"ZA": "971", "ZB": "972", "ZC": "973", "ZD": "974", "ZM": "976", "ZN": "988", "ZP": "987", "ZS": "975",
          "ZW": "986", "ZX": "977", "ZZ": "99"}


def key(dep, circ):
    dep = dep.strip().upper()
    dep = ZCODES.get(dep, dep).lstrip("0") or "0"
    c = re.sub(r"\D", "", circ)[-2:].zfill(2)
    return f"{dep}-{c}"


def parse(path):
    head, rows = read(path)
    h = [strip(x) for x in head]
    idx = lambda pat: next(i for i, x in enumerate(h) if re.search(pat, x))  # noqa: E731
    i_dep, i_circ = idx(r"^code departement"), idx(r"^code circonscription")
    i_name = idx(r"^libelle circonscription")
    i_ins, i_vot = idx(r"^inscrits"), idx(r"^votants")
    i_exp = idx(r"^exprimes")
    cand = {}
    for i, x in enumerate(h):
        m = re.match(r"^(nuance candidat|voix|% voix/exprimes|elu|nom candidat|prenom candidat) (\d+)$", x)
        if m:
            cand.setdefault(int(m.group(2)), {})[m.group(1)] = i
    out = {}
    for r in rows:
        if len(r) <= i_exp:
            continue
        k = key(r[i_dep], r[i_circ])
        u = {"name": f"{r[i_name]}", "shares": {}, "el": int(r[i_ins] or 0), "voters": int(r[i_vot] or 0)}
        best = None
        for n, c in sorted(cand.items()):
            if "nuance candidat" not in c or c["nuance candidat"] >= len(r) or not r[c["nuance candidat"]]:
                continue
            nu = r[c["nuance candidat"]].strip()
            nu = nu if nu in PARTIES else "DIV"
            pct = float((r[c.get("% voix/exprimes", 0)] or "0").replace(",", ".").replace("%", "") or 0)
            u["shares"][nu] = u["shares"].get(nu, 0) + pct
            elected = "elu" in c and strip(r[c["elu"]]).startswith("elu")
            name = f"{r[c['prenom candidat']]} {r[c['nom candidat']]}".strip() if "nom candidat" in c else None
            if elected or (best is None or pct > best[0]):
                if elected or not (best and best[2]):
                    best = (pct, nu, elected, name)
        if best:
            u["w"], u["elected"], u["cand"] = best[1], best[2], best[3]
        out[k] = u
    return out


r1, r2 = parse(T1), parse(T2)
merged = {}
for k, u in r1.items():
    if k in r2:
        merged[k] = {**r2[k], "round": 2}
    elif u.get("elected"):
        merged[k] = {**u, "round": 1}
geo = json.load(open(GEO))
features, missing = [], []
for f in geo["features"]:
    p = f["properties"]
    dep = next((str(v) for k, v in p.items() if re.search(r"dep", k, re.I) and re.search(r"code", k, re.I)), None)
    circ = next((str(v) for k, v in p.items() if re.search(r"circ", k, re.I) and re.search(r"code|num", k, re.I)), None)
    if dep is None or circ is None:
        continue
    u = merged.get(key(dep, circ))
    if not u:
        missing.append((dep, circ))
        continue
    features.append((f["geometry"], {"name": u["name"], "shares": u["shares"], "w": u.get("w"), "cand": u.get("cand"),
                                     "el": u["el"], "to": round(100 * u["voters"] / u["el"], 1) if u["el"] else None,
                                     "cl": f"Elected in round {u['round']}"}))
print(f"france: {len(features)} matched, {len(missing)} missing, sample missing {missing[:5]}", file=sys.stderr)
if len(features) < 555:
    raise SystemExit("france: too few constituencies matched; not writing a layer")

write_layer(
    id="fr_2024", country="FRA", name="France", election="2024 legislative election", date="2024-07-07",
    unit="Constituency", features=features, parties=PARTIES, minzoom=4.6,
    source="Ministère de l'Intérieur (data.gouv.fr)",
    source_url="https://www.data.gouv.fr/fr/datasets/elections-legislatives-des-30-juin-et-7-juillet-2024-resultats-definitifs-du-2nd-tour/",
)
