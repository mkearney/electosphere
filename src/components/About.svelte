<script lang="ts">
  import { app } from '../lib/state.svelte';
  import { data } from '../lib/data';
  const n = Object.keys(data.world?.countries ?? {}).length;
</script>

<div class="backdrop" onclick={() => (app.aboutOpen = false)} role="presentation"></div>
<div class="modal glass scroll" role="dialog" aria-label="About Electosphere">
  <button class="x" onclick={() => (app.aboutOpen = false)} aria-label="Close">✕</button>
  <h2>About Electosphere</h2>
  <p>
    Electosphere puts the most recent national election in {n} countries and territories on a single globe. In the
    United States you can look at the 2026 midterms by House district, Senate and governor race, or switch to the 2024
    presidential race and zoom from states to counties to about 164,000 precincts.
  </p>

  <h3>What counts as the "main" election</h3>
  <p>
    For each country we find the latest presidential and the latest legislative election. Where a directly elected
    president runs the government (the US, France, Brazil, most of Latin America and Africa), the presidential race is
    the main one. Everywhere else it's the parliamentary election. You can switch between them with the
    <b>Election</b> control. On the globe, each country takes the color of the winning party, paler when the race was
    close. In parliamentary systems the "winner" is the party with the most seats, which isn't always the party that
    ends up governing.
  </p>

  <h3>Data sources</h3>
  <ul>
    <li><b>National results:</b> parsed from the election infoboxes of English Wikipedia articles, found through Wikipedia's national electoral calendars (2015 to today). Text is CC BY-SA 4.0. Generated {data.world?.generated}.</li>
    <li><b>US 2026 midterms:</b> House, Senate and governor results from Wikipedia's 2026 race tables and per-state results boxes (sourced to AP and state officials). District maps are the Census 2026 congressional districts, which include the mid-decade redraws. Some districts show only the winner until vote shares are published.</li>
    <li><b>US precincts (2024):</b> <a href="https://github.com/nytimes/presidential-precinct-map-2024" target="_blank" rel="noopener">The New York Times</a>, 49 states and DC. Alaska doesn't report usable precinct results, so it is shown by state house district.</li>
    <li><b>US counties (2024 and 2020):</b> <a href="https://github.com/tonmcg/US_County_Level_Election_Results_08-24" target="_blank" rel="noopener">Tony McGovern's compilation</a>. Connecticut 2020 used old counties, so its county shift isn't available.</li>
    <li><b>Boundaries:</b> <a href="https://www.naturalearthdata.com/" target="_blank" rel="noopener">Natural Earth</a> (countries), <a href="https://www.census.gov/geographies/mapping-files.html" target="_blank" rel="noopener">US Census</a> cartographic boundaries and TIGER/Line.</li>
    {#each data.sub.layers as l}
      <li><b>{data.meta[l.country]?.name ?? l.country} ({l.unit}):</b> <a href={l.source_url} target="_blank" rel="noopener">{l.source}</a></li>
    {/each}
    <li><b>Basemap:</b> <a href="https://openfreemap.org" target="_blank" rel="noopener">OpenFreeMap</a> with <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> data. Satellite imagery from Esri World Imagery. Terrain from the AWS Terrain Tiles open dataset.</li>
  </ul>

  <h3>Caveats</h3>
  <p>
    Wikipedia infoboxes list the main candidates and parties, not every one, so percentages may not add to 100. A few
    countries hold no direct national elections or don't publish results in a form we can read; those are gray. NYT
    precinct boundaries are sometimes estimated from voter-file locations, and the precinct panel says when that's the case.
  </p>

  <h3>How it works</h3>
  <p>
    Everything is static files on GitHub Pages. Boundaries are cut into vector tiles with tippecanoe and packed into
    single <a href="https://protomaps.com/docs/pmtiles" target="_blank" rel="noopener">PMTiles</a> archives, which the
    browser reads with HTTP range requests. The globe is <a href="https://maplibre.org" target="_blank" rel="noopener">MapLibre GL</a>
    with its globe projection, and the interface is Svelte 5. The build pipeline is in the repository and runs in GitHub Actions.
  </p>

  <h3>Keyboard</h3>
  <p class="muted"><kbd>/</kbd> search · <kbd>L</kbd> list · <kbd>1</kbd>–<kbd>4</kbd> color modes · <kbd>R</kbd> reset view · <kbd>Space</kbd> spin · <kbd>Esc</kbd> close</p>
</div>

<style>
  .backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); z-index: 50; }
  .modal { position: fixed; z-index: 51; top: 6vh; left: 50%; transform: translateX(-50%); width: min(680px, 94vw); max-height: 88vh; padding: 22px 26px; background: var(--panel-solid); line-height: 1.55; }
  h2 { font-family: var(--display); margin: 0 0 10px; }
  h3 { font-size: 13px; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); margin: 20px 0 6px; }
  p, li { color: #d3d8e3; }
  ul { padding-left: 18px; }
  li { margin-bottom: 6px; }
  .x { position: absolute; top: 14px; right: 16px; background: none; border: 0; color: var(--muted); font-size: 16px; }
</style>
