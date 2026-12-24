# White City

**Live page:** https://matanbe20.github.io/white-city/ (built from open data only, so many of its Tel Aviv heights are estimates)

An explorable 3D Tel Aviv in the browser, built with Three.js (WebGPU) from real geodata. Sister project of Concrete Jungle (Manhattan).

**Status: first milestone, in progress.** The whole city stands: Tel Aviv-Yafo, Ramat Gan and Givatayim in detail, the neighbouring cities as simpler buildings. You can fly, walk, search by address in Hebrew and English, take a tour and change the time of day. Landmarks by hand, traffic, people and driving are still to come. See [PROGRESS.md](PROGRESS.md).

## Run it
Needs Node 22, Python 3.12 with [uv](https://docs.astral.sh/uv/), and about 6 GB of disk. The city tiles are not in the repository: build them first.
```
npm install
uv sync
# put Geofabrik's israel-and-palestine extract at data/raw/israel.osm.pbf first
uv run python pipeline/osm_extract.py   # OpenStreetMap
uv run python pipeline/overture.py
uv run python pipeline/gba.py           # Microsoft building outlines
uv run python pipeline/terrain.py       # ground heights
uv run python pipeline/canopy.py        # tree heights
uv run python pipeline/muni.py          # Tel Aviv municipality layers (skip it, or set TLV_OPEN=1, for open data only)
uv run python pipeline/roads.py
uv run python pipeline/shore.py
uv run python pipeline/buildings.py
uv run python pipeline/tiles.py
uv run python pipeline/export.py
uv run python pipeline/far.py
uv run python pipeline/maps.py
uv run python pipeline/find.py
node pipeline/pack.mjs
uv run python tools/loader_art.py
npm run dev                             # http://localhost:5179
```
Use a desktop browser with WebGPU. Viewpoints: `?v=rothschild`, `beach`, `jaffa`, `ayalon`, `dizengoff`, `yarkon`, `ramatgan`, `givatayim`, `skyline`.

Tests: `node tests/sun.mjs`, `uv run python tests/accuracy.py` (published heights, ground levels, addresses), `node tests/ui.mjs` (needs the dev server and Chrome), `node tests/perf.mjs` (speed and memory).

Measured on 24 December 2026 on an RTX 5080, far above the mid-range target, in 2560 x 1440: 2 to 4 ms per frame at eight viewpoints, first picture after 5.3 s from localhost (86 MB), no memory growth over three flights across the city. Fast flights still have single hitches of 0.1 to 0.2 s. **No mid-range card has been tested yet.**

## Sources
| What | Source | Licence |
|---|---|---|
| Streets, parks, shore, places, buildings outside Tel Aviv | OpenStreetMap contributors | ODbL 1.0 |
| Buildings with measured heights, addresses, trees, canopies and lamps in Tel Aviv-Yafo | Tel Aviv-Yafo Municipality GIS | **No open licence found.** Used locally only |
| Building outlines missing from the map | Microsoft Global ML Building Footprints | ODbL 1.0 |
| Ground heights | GEDTM30, OpenGeoHub | CC BY 4.0 |
| Tree heights | Meta and World Resources Institute canopy height map | CC BY 4.0 |
| Heights of some towers outside Tel Aviv | Wikidata | CC0 |
| Street names and addresses, extra | Overture Maps Foundation | see their attribution page |
| Surface textures | Poly Haven | CC0 |

The municipality's data and everything built from it (`data/`, `public/tiles/`) are ignored by git. **Do not publish a build that contains them without settling the licence first.** The public page is built without them:
```
export TLV_OPEN=1                       # writes to data/work_open and data/site_open
cp data/work/osm_*.parquet data/work_open/
# then roads, shore, buildings, tiles, export, far, maps, find, pack and loader_art as above
node tools/publish.mjs                  # builds dist/ and refuses municipal data; --push puts it online
```

## Known inaccuracies
- **Heights.** In Tel Aviv-Yafo nearly all are measured (2019 survey, later buildings from their floors). In Ramat Gan about 85 % and in Givatayim about 93 % are estimates from the nearest known buildings of similar size. Tested on buildings we do know, half of the estimates are within 3.2 m and nine in ten within 13 to 16 m. The building card says when a height is an estimate.
- **Towers on podiums.** The survey gives a whole plot the height of its tallest part. Where the tower has no outline of its own, its place on the plot is a guess.
- **Building ages** are recorded for part of Tel Aviv; elsewhere they are guessed from the surroundings, and the style of the front with them.
- **Fronts** (windows, balconies, shutters) are generated in the local style, not photographed.
- **Addresses.** Tel Aviv has 51,000, Ramat Gan 3,000, Givatayim 1,100. There, search often finds only the street or the nearest known number.
- **Ground** comes from a 30 m model: half of the buildings are within 0.6 m of the survey, nine in ten within 2.2 m. Steps, retaining walls and underpasses are missing.
- **Trees.** In Tel Aviv-Yafo they follow the municipality's canopy outlines and tree survey. Elsewhere they come from a satellite height map that finds only about 3 in 10 of the real trees (checked against Tel Aviv), so Ramat Gan, Givatayim and the other cities look barer than they are. The kind of tree is known only for surveyed street trees.
