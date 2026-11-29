#!/usr/bin/env bash
# Build US election tiles: states, counties (2024 + 2020) and 2024 precincts (NYT).
# Requires: curl, ogr2ogr (gdal), tippecanoe, node + mapshaper, python3.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
RAW="${RAW:-$ROOT/.cache/raw/us}"
WORK="${WORK:-$ROOT/.cache/work/us}"
TILES="${TILES:-$ROOT/public/tiles}"
DATA="${DATA:-$ROOT/public/data}"
mkdir -p "$RAW/nyt" "$WORK" "$TILES" "$DATA"
MAPSHAPER="node --max-old-space-size=8000 $(command -v mapshaper)"

fetch() { # url dest
  [ -s "$2" ] || { echo "fetch $1"; curl -sSfL --retry 4 --retry-delay 5 -o "$2.part" "$1" && mv "$2.part" "$2"; }
}

TONMCG=https://raw.githubusercontent.com/tonmcg/US_County_Level_Election_Results_08-24/master
fetch "$TONMCG/2024_US_County_Level_Presidential_Results.csv" "$RAW/2024_US_County_Level_Presidential_Results.csv"
fetch "$TONMCG/2020_US_County_Level_Presidential_Results.csv" "$RAW/2020_US_County_Level_Presidential_Results.csv"
fetch https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_county_500k.zip "$RAW/cb_2023_us_county_500k.zip"
fetch https://www2.census.gov/geo/tiger/TIGER2024/SLDL/tl_2024_02_sldl.zip "$RAW/tl_2024_02_sldl.zip"

NYT=https://int.nyt.com/newsgraphics/elections/map-data/2024/national
STATES="AL AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY"
for s in $STATES; do echo "$NYT/$s-precincts-with-results.geojson.gz $RAW/nyt/$s.geojson.gz"; done |
  xargs -P 6 -n 2 sh -c '[ -s "$1" ] || { curl -sSfL --retry 4 --retry-delay 5 -o "$1.part" "$0" && mv "$1.part" "$1"; }'

# ---- counties ---------------------------------------------------------------
rm -f "$RAW/counties.geojson" "$RAW/ak_sldl.geojson"
ogr2ogr -f GeoJSON -lco RFC7946=YES -t_srs EPSG:4326 "$RAW/counties.geojson" "/vsizip/$RAW/cb_2023_us_county_500k.zip"
ogr2ogr -f GeoJSON -lco RFC7946=YES -t_srs EPSG:4326 -simplify 0.0005 "$RAW/ak_sldl.geojson" "/vsizip/$RAW/tl_2024_02_sldl.zip"
python3 "$HERE/build_counties.py" "$RAW" "$WORK"

# states = dissolved counties, carrying summed results
$MAPSHAPER "$WORK/us_counties.geojson" \
  -dissolve st sum-fields=dem,rep,tot,dem20,rep20,tot20 \
  -o "$WORK/us_states.geojson" format=geojson
# county / state label + bubble points
$MAPSHAPER "$WORK/us_counties.geojson" -points inner -o "$WORK/us_county_points.geojson" format=geojson
$MAPSHAPER "$WORK/us_states.geojson" -points inner -o "$WORK/us_state_points.geojson" format=geojson
python3 "$HERE/build_states.py" "$WORK" "$DATA" "$RAW"

tippecanoe -q -f -o "$TILES/us.pmtiles" -Z2 -z10 --detect-shared-borders --simplification=4 \
  --no-tile-size-limit \
  -L'{"file":"'"$WORK"'/us_states_final.geojson","layer":"states","minzoom":2,"maxzoom":8}' \
  -L'{"file":"'"$WORK"'/us_counties.geojson","layer":"counties"}' \
  -L'{"file":"'"$WORK"'/us_county_points.geojson","layer":"county_points","minzoom":4}' \
  -L'{"file":"'"$WORK"'/us_state_points_final.geojson","layer":"state_points"}'

# ---- precincts (NYT 2024) ---------------------------------------------------
if [ ! -s "$TILES/us_precincts.pmtiles" ] || [ -n "${FORCE_PRECINCTS:-}" ]; then
  python3 "$HERE/precinct_stream.py" "$RAW/nyt" |
    tippecanoe -q -f -o "$TILES/us_precincts.pmtiles" -l precincts -Z7 -z12 \
      --detect-shared-borders --simplification=6 --no-tile-size-limit --use-attribute-for-id=fid
fi
ls -la "$TILES"
