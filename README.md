# Electosphere

A zoomable globe of election results. Every country shows its most recent national election. The United States opens on the 2026 midterms, with every House district, Senate race and governor race. Switch to 2024 and you can zoom from states to counties to about 164,000 precincts from the presidential race. Eight more countries break down further: Canada, the United Kingdom, Germany, France, Australia and India by electoral district, Brazil by municipality, and Mexico by state.

It's a static site. Boundaries are packed into [PMTiles](https://protomaps.com/docs/pmtiles) archives that the browser reads with HTTP range requests, so GitHub Pages can host the whole thing.

## What's on the map

At the world level, each country takes the color of the party that won its main election, paler when the race was close. "Main" means the presidential race where a directly elected president runs the government, and the legislative race everywhere else. The Election control switches between the two.

There are three palettes: Modern (the default, built for the dark globe), Classic red and blue, and a colorblind-safe purple and orange. The color modes are Winner, Turnout (registered voters who voted), Shift (change in the US margin since 2020) and Density (US votes cast per square kilometer). There are also bubbles sized by raw vote margin, 3D extrusion by vote density, terrain, and dark, light or satellite basemaps.

Click anything for details: candidate photos, full results, a seat chart for parliaments, the change of power, and for the US, comparisons with the county, state and 2020. Search covers countries, US states and counties, and every district layer. The list view (press `L`) sorts every country by date, margin or turnout and exports to CSV. The URL updates as you move, so any view can be shared.

## Data

| Layer | Source | License |
| --- | --- | --- |
| National results, all countries | English Wikipedia infoboxes, found through the national electoral calendars | CC BY-SA 4.0 |
| US House, Senate and governors, 2026 | Wikipedia race tables and per-state results boxes (sourced to AP and state officials), Census TIGER/Line 2026 congressional districts (120th Congress maps) | CC BY-SA, public domain |
| US precincts, 2024 | [The New York Times](https://github.com/nytimes/presidential-precinct-map-2024) (49 states and DC) | see repo |
| US counties, 2024 and 2020 | [Tony McGovern](https://github.com/tonmcg/US_County_Level_Election_Results_08-24) | see repo |
| US boundaries | US Census cartographic boundaries, TIGER/Line (Alaska house districts) | public domain |
| Canada, 2025 ridings | Elections Canada results and boundaries | Open Government Licence – Canada |
| UK, 2024 constituencies | [UK Parliament election results](https://electionresults.parliament.uk), ONS boundaries | Open Parliament Licence, OGL v3 |
| Germany, 2025 constituencies | Die Bundeswahlleiterin | dl-de/by-2-0 |
| Australia, 2025 divisions | Australian Electoral Commission | CC BY 4.0 |
| France, 2024 legislative constituencies | Ministère de l'Intérieur via data.gouv.fr | Licence Ouverte |
| Brazil, 2026 runoff by municipality | TSE open data, IBGE boundaries, [TSE–IBGE code crosswalk](https://github.com/betafcc/Municipios-Brasileiros-TSE) | open data |
| Mexico, 2024 presidential by state | INE cómputos distritales (polling-station level, summed), Natural Earth states | open data |
| India, 2024 Lok Sabha by constituency | Wikipedia member list as of July 2024 (winner only), [DataMeet](https://github.com/datameet/maps) boundaries | CC BY-SA, CC BY 2.5 IN |
| Countries | Natural Earth | public domain |
| Basemap | OpenFreeMap / OpenStreetMap, Esri World Imagery, AWS Terrain Tiles | various |

About 200 of the 2026 House districts, mostly in California, Texas and New York, show the winner without vote shares because Wikipedia hasn't published those numbers yet; the weekly rebuild fills them in as they appear. Gold outlines mark seats that changed party. Alaska doesn't publish usable precinct results, so it's shown by state house district. India's boundaries predate Assam's 2023 redrawing, so four Assam seats are missing, and India shows the winning party only, without vote shares. Wikipedia infoboxes list the main candidates and parties, not all of them, so shares may not add to 100.

## Running it

You need Node 22. To work on the frontend with data you've already built:

```sh
npm install
npm run dev
```

The data pipeline needs `tippecanoe`, `gdal-bin`, `mapshaper` and Python 3 with `requests`, `mwparserfromhell` and `shapely`. On Ubuntu:

```sh
sudo apt-get install tippecanoe gdal-bin
npm install -g mapshaper
pip install requests mwparserfromhell shapely
bash pipeline/build_all.sh              # tiles + data into public/
REFRESH_WORLD=1 bash pipeline/build_all.sh  # also re-scrape Wikipedia
```

The first full build downloads about 2 GB and takes 15 to 20 minutes, most of it the precinct tiles.

## Layout

```
pipeline/world/   Wikipedia calendar + infobox scraper, country tiles
pipeline/us/      states, counties, precincts
pipeline/sub/     one script per country with district results (common.py does the tiling)
src/              Svelte 5 + MapLibre GL 6 frontend
public/data/      world_elections.json is committed; everything else is built
```

Adding a country means writing one script in `pipeline/sub/` that yields features with a name and party vote shares, then calling `write_layer()`. The frontend picks up new layers from `public/data/subnational/index.json` without code changes.

## Deployment

`.github/workflows/deploy.yml` builds the data and the site and publishes to GitHub Pages on every push to `main`. Built tiles are cached between runs, keyed on the pipeline code, so a frontend-only change deploys in a couple of minutes. A weekly scheduled run re-scrapes Wikipedia so new elections show up without a commit. In the repository settings, Pages needs its source set to "GitHub Actions".
