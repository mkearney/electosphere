"""Mexico, 2024 presidential election, by state. Polling-station results from INE's official
cómputos distritales, summed to states. Boundaries: Natural Earth admin-1."""
import csv
import io
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(__file__))
from common import RAW, fetch, ogr_to_geojson, write_layer  # noqa: E402

D = os.path.join(RAW, "mx")
fetch("https://computos2024.ine.mx/20240608_2030_COMPUTOS.zip", os.path.join(D, "computos.zip"))
NE1 = fetch("https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_1_states_provinces.zip",
            os.path.join(RAW, "world", "ne_10m_admin_1_states_provinces.zip"))

PARTIES = {
    "CSP": {"name": "Claudia Sheinbaum (Morena–PT–PVEM)", "color": "#a50021"},
    "XG": {"name": "Xóchitl Gálvez (PAN–PRI–PRD)", "color": "#0059a8"},
    "JAM": {"name": "Jorge Álvarez Máynez (MC)", "color": "#ff8300"},
}
CAND = {"PAN": "XG", "PRI": "XG", "PRD": "XG", "PAN_PRI_PRD": "XG", "PAN_PRI": "XG", "PAN_PRD": "XG", "PRI_PRD": "XG",
        "PVEM": "CSP", "PT": "CSP", "MORENA": "CSP", "PVEM_PT_MORENA": "CSP", "PVEM_PT": "CSP", "PVEM_MORENA": "CSP",
        "PT_MORENA": "CSP", "MC": "JAM"}
ISO = ["AGU", "BCN", "BCS", "CAM", "COA", "COL", "CHP", "CHH", "CMX", "DUR", "GUA", "GRO", "HID", "JAL", "MEX", "MIC",
       "MOR", "NAY", "NLE", "OAX", "PUE", "QUE", "ROO", "SLP", "SIN", "SON", "TAB", "TAM", "TLA", "VER", "YUC", "ZAC"]

with zipfile.ZipFile(os.path.join(D, "computos.zip")) as outer:
    inner = zipfile.ZipFile(io.BytesIO(outer.read(next(n for n in outer.namelist() if "PRES" in n))))
text = inner.read("PRES_2024.csv").decode("latin-1").splitlines()
start = next(i for i, l in enumerate(text) if l.startswith("CLAVE_CASILLA"))
states = {}
for r in csv.DictReader(text[start:], delimiter="|"):
    sid = int(r["ID_ENTIDAD"].strip('="'))
    s = states.setdefault(sid, {"name": r["ENTIDAD"], "v": {k: 0 for k in PARTIES}, "total": 0, "ln": 0})
    for col, cand in CAND.items():
        try:
            s["v"][cand] += int(r[col])
        except (ValueError, TypeError):
            pass
    try:
        s["total"] += int(r["TOTAL_VOTOS_CALCULADOS"])
        s["ln"] += int(r["LISTA_NOMINAL"])
    except (ValueError, TypeError):
        pass

geo = ogr_to_geojson(f"/vsizip/{NE1}", os.path.join(D, "ne1_mx.geojson"), ["-where", "adm0_a3 = 'MEX'"])
by_iso = {}
for f in geo["features"]:
    code = (f["properties"].get("iso_3166_2") or "").replace("MX-", "")
    by_iso["CMX" if code == "DIF" else code] = f
features = []
for sid, s in sorted(states.items()):
    f = by_iso.get(ISO[sid - 1])
    if not f:
        print("no shape for", sid, s["name"], file=sys.stderr)
        continue
    valid = sum(s["v"].values())
    features.append((f["geometry"], {
        "name": {"Distrito Federal": "Mexico City"}.get(f["properties"]["name"], f["properties"]["name"]), "shares": {k: 100 * n / valid for k, n in s["v"].items()},
        "v": valid, "el": s["ln"] or None, "to": round(100 * s["total"] / s["ln"], 1) if s["ln"] else None,
    }))

write_layer(
    id="mx_2024", country="MEX", name="Mexico", election="2024 presidential election", date="2024-06-02",
    unit="State", features=features, parties=PARTIES, minzoom=3.6,
    source="Instituto Nacional Electoral (INE), cómputos distritales 2024",
    source_url="https://computos2024.ine.mx/presidencia/nacional/candidatura",
)
