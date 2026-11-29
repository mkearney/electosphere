"""Brazil, 2026 presidential runoff, by municipality.
Results: Tribunal Superior Eleitoral (TSE) open data. Boundaries: IBGE malha municipal 2022.
TSE uses its own municipality codes; a public crosswalk maps them to IBGE codes."""
import csv
import io
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(__file__))
from common import RAW, fetch, ogr_to_geojson, write_layer  # noqa: E402

D = os.path.join(RAW, "br")
TSE = "https://cdn.tse.jus.br/estatistica/sead/odsele/"
fetch(TSE + "votacao_candidato_munzona/votacao_candidato_munzona_2026.zip", os.path.join(D, "votos2026.zip"))
fetch(TSE + "detalhe_votacao_munzona/detalhe_votacao_munzona_2026.zip", os.path.join(D, "detalhe2026.zip"))
fetch("https://raw.githubusercontent.com/betafcc/Municipios-Brasileiros-TSE/master/municipios_brasileiros_tse.csv",
      os.path.join(D, "tse_ibge.csv"))
fetch("https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_municipais/municipio_2022/"
      "Brasil/BR/BR_Municipios_2022.zip", os.path.join(D, "mun2022.zip"))

PARTIES = {
    "PT": {"name": "Lula (PT)", "color": "#cc0000"},
    "PL": {"name": "Flávio Bolsonaro (PL)", "color": "#1d3f8f"},
}

xwalk = {}
with open(os.path.join(D, "tse_ibge.csv"), encoding="utf-8") as f:
    for r in csv.DictReader(f):
        xwalk[r["codigo_tse"].zfill(5)] = r["codigo_ibge"]


def read_zip_csv(zpath, member_filter):
    with zipfile.ZipFile(zpath) as z:
        for name in z.namelist():
            if member_filter(name):
                with z.open(name) as fh:
                    yield from csv.DictReader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter=";")


votes = {}
cands = {}
for r in read_zip_csv(os.path.join(D, "votos2026.zip"), lambda n: n.endswith("_BR.csv")):
    if r["CD_CARGO"] != "1" or r["NR_TURNO"] != "2" or r["SG_UF"] in ("ZZ", "BR"):
        continue
    ibge = xwalk.get(r["CD_MUNICIPIO"].zfill(5))
    if not ibge:
        continue
    party = r["SG_PARTIDO"]
    cands[party] = r["NM_URNA_CANDIDATO"].title()
    m = votes.setdefault(ibge, {})
    m[party] = m.get(party, 0) + int(r["QT_VOTOS_NOMINAIS"] or 0)

turnout = {}
for r in read_zip_csv(os.path.join(D, "detalhe2026.zip"), lambda n: n.endswith("_BR.csv")):
    if r.get("CD_CARGO") != "1" or r.get("NR_TURNO") != "2":
        continue
    ibge = xwalk.get(r["CD_MUNICIPIO"].zfill(5))
    if not ibge:
        continue
    t = turnout.setdefault(ibge, [0, 0])
    t[0] += int(r.get("QT_APTOS") or 0)
    t[1] += int(r.get("QT_COMPARECIMENTO") or 0)

with zipfile.ZipFile(os.path.join(D, "mun2022.zip")) as z:
    z.extractall(os.path.join(D, "mun"))
shp = next(os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(D, "mun")) for f in fs if f.endswith(".shp"))
geo = ogr_to_geojson(shp, os.path.join(D, "mun.geojson"), ["-simplify", "0.002"])

for k in PARTIES:
    if k in cands:
        PARTIES[k]["name"] = f"{cands[k]} ({k})"

features = []
missing = 0
for f in geo["features"]:
    p = f["properties"]
    code = p["CD_MUN"]
    v = votes.get(code)
    if not v:
        missing += 1
        continue
    tot = sum(v.values())
    el, comp = turnout.get(code, [0, 0])
    features.append((f["geometry"], {
        "name": f"{p['NM_MUN']}, {p['SIGLA_UF']}",
        "shares": {k: 100 * n / tot for k, n in v.items()},
        "v": tot, "el": el or None, "to": round(100 * comp / el, 1) if el else None,
    }))
print("municipalities without results:", missing, file=sys.stderr)

write_layer(
    id="br_2026", country="BRA", name="Brazil", election="2026 presidential runoff", date="2026-10-25",
    unit="Municipality", features=features, parties=PARTIES, minzoom=4.2, simplification=6, maxzoom=10,
    source="Tribunal Superior Eleitoral (TSE) and IBGE",
    source_url="https://dadosabertos.tse.jus.br/dataset/resultados-2026",
)
