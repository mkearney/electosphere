#!/usr/bin/env bash
# Build every data product the site needs into public/tiles and public/data.
#   REFRESH_WORLD=1  re-scrape Wikipedia for national results (otherwise the committed JSON is used)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE/.."

echo "== world boundaries"
bash pipeline/world/build_world_tiles.sh

if [ -n "${REFRESH_WORLD:-}" ] || [ ! -s public/data/world_elections.json ]; then
  echo "== world election results (Wikipedia)"
  python3 pipeline/world/el_calendar.py
  python3 pipeline/world/build_world.py
fi

echo "== United States"
bash pipeline/us/build_us.sh
echo "== US 2026 midterms"
python3 pipeline/us/build_2026.py || echo "WARNING: 2026 midterm build failed; skipping"

echo "== district-level layers"
rm -f public/data/subnational/index.json public/data/subnational/search.json
for s in pipeline/sub/[a-z]*.py; do
  case "$(basename "$s")" in common.py) continue ;; esac
  echo "-- $s"
  python3 "$s" || echo "WARNING: $s failed; skipping that layer"
done
du -sh public/tiles public/data
