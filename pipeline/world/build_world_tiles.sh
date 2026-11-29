#!/usr/bin/env bash
# Country polygons (Natural Earth 10m) -> public/tiles/world.pmtiles + public/data/countries_meta.json
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
RAW="${RAW:-$ROOT/.cache/raw/world}"; WORK="$ROOT/.cache/work/world"
TILES="${TILES:-$ROOT/public/tiles}"; DATA="${DATA:-$ROOT/public/data}"
mkdir -p "$RAW" "$WORK" "$TILES" "$DATA" "$ROOT/.cache/world"
NE=https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip
[ -s "$RAW/ne_10m_admin_0_countries.zip" ] || curl -sSfL --retry 4 -o "$RAW/ne_10m_admin_0_countries.zip" "$NE"
rm -f "$WORK/ne10.geojson"
ogr2ogr -f GeoJSON -lco RFC7946=YES "$WORK/ne10.geojson" "/vsizip/$RAW/ne_10m_admin_0_countries.zip"
python3 "$HERE/countries_meta.py" "$WORK/ne10.geojson" "$WORK/countries.geojson" "$DATA/countries_meta.json" "$ROOT/.cache/world/ne_admin0.json"
tippecanoe -q -f -o "$TILES/world.pmtiles" -l countries -Z0 -z7 --detect-shared-borders \
  --simplification=3 --no-tile-size-limit --no-tiny-polygon-reduction "$WORK/countries.geojson"
ls -la "$TILES/world.pmtiles"
