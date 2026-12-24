# White City

**Live page:** https://matanbe20.github.io/white-city/ (built from open data only, so many of its Tel Aviv heights are estimates)

An explorable 3D Tel Aviv in the browser, built with Three.js (WebGPU) from real geodata. Sister project of Concrete Jungle (Manhattan).

**Status: third milestone.** The whole city stands: Tel Aviv-Yafo, Ramat Gan and Givatayim in detail, the neighbouring cities as simpler buildings. You can fly, walk, search by address in Hebrew and English, take a tour and change the time of day. Azrieli Center, Shalom Meir Tower, Habima and its square, the Jaffa clock tower, St. Peter's Church, Reading's chimney, the old lighthouse, Dizengoff fountain, the art museum's Amir wing and Carmel Market are modelled by hand. Traffic, people and driving are still to come. See [PROGRESS.md](PROGRESS.md).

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
uv run python pipeline/ortho.py         # the municipality's aerial photo, for roofs (about 40 minutes, one piece at a time; skip it for open data only)
uv run python pipeline/roads.py
uv run python pipeline/shore.py
uv run python pipeline/buildings.py
uv run python pipeline/tiles.py
uv run python pipeline/landmarks.py     # where the hand-made models stand
uv run python pipeline/export.py
uv run python pipeline/far.py
uv run python pipeline/maps.py
uv run python pipeline/find.py
node pipeline/pack.mjs
uv run python tools/loader_art.py
npm run dev                             # http://localhost:5179
```
After a change to the buildings or tiles, `bash tools/rebuild.sh` runs everything from `buildings.py` on (about 4 minutes).
Use a desktop browser with WebGPU. Viewpoints: `?v=rothschild`, `beach`, `jaffa`, `ayalon`, `dizengoff`, `yarkon`, `ramatgan`, `givatayim`, `skyline`.

Tests: `node tests/sun.mjs`, `uv run python tests/accuracy.py` (published heights, ground levels, addresses), `node tests/ui.mjs` (needs the dev server and Chrome), `node tests/perf.mjs` (speed and memory).

Measured on 24 December 2026 on an RTX 5080, far above the mid-range target, in 2560 x 1440: 2 to 4.2 ms per frame at eight viewpoints, first picture after 5.5 s from localhost (87 MB), no memory growth over three flights across the city. Fast flights still have single hitches of up to 0.28 s. **No mid-range card has been tested yet.**

## Sources
| What | Source | Licence |
|---|---|---|
| Streets, parks, shore, places, buildings outside Tel Aviv | OpenStreetMap contributors | ODbL 1.0 |
| Buildings with measured heights, addresses, trees, canopies and lamps in Tel Aviv-Yafo | Tel Aviv-Yafo Municipality GIS | **No open licence found.** Used locally only |
| Which roofs are tiled, and the tone of flat ones, in Tel Aviv-Yafo | Tel Aviv-Yafo Municipality GIS, aerial photo of 2023 | **No open licence found.** Used locally only |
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
bash tools/build_open.sh                # all the steps above, from open data only
node tools/publish.mjs                  # builds dist/ and refuses municipal data; --push puts it online
```

## Known inaccuracies
- **Heights.** In Tel Aviv-Yafo nearly all are measured (2019 survey, later buildings from their floors). In Ramat Gan about 85 % and in Givatayim about 93 % are estimates from the nearest known buildings of similar size. Tested on buildings we do know, half of the estimates are within 3.2 m and nine in ten within 13 to 16 m. The building card says when a height is an estimate.
- **Towers on podiums.** The survey gives a whole plot the height of its tallest part. Where the tower has no outline of its own, its place on the plot is a guess.
- **Building ages** are recorded for part of Tel Aviv; elsewhere they are guessed from the surroundings, and the style of the front with them.
- **Landmarks** are modelled from their mapped outlines, published heights and photographs; details that no photograph showed are simplified. The Amir wing's folds follow its character, not its exact geometry. Only the market street itself has stalls, not the side alleys.
- **Fronts** (windows, balconies, shutters, doors) are generated in the local style, not photographed. Shop signs are invented on purpose. Wall colours are real only where the map records them.
- **Roofs.** In the local build, tiled roofs and the tone of flat ones are read from the municipality's aerial photo of 2023. On 289 roofs whose shape is mapped, 2 % of the flat ones passed for tiled, and 55 % of the pitched ones were found (the rest are shaded, covered in panels, or not tiled). The slopes follow the house's bounding rectangle, not its real ridges. On the public page every second small house of Neve Tzedek has tiles, about the share the photo shows, but which ones is a guess; elsewhere only mapped pitched roofs have them.
- **Old quarters.** All low houses on Old Jaffa's hill are drawn in stone, and old low houses of Neve Tzedek and Kerem HaTeimanim in the eclectic style. The municipality's preservation list gives the style of some 900 more houses (local build only). Arches, mouldings and shutter colours are typical, not each house's own. Stairs in the alleys are drawn as slopes.
- **Street widths** come from the number of lanes and the usual parking, corrected where surveyed lamps and trees stand on both kerbs. A lamp or tree that still lands on the asphalt is moved to the kerb.
- **Addresses.** Tel Aviv has 51,000, Ramat Gan 3,000, Givatayim 1,100. There, search often finds only the street or the nearest known number.
- **Ground** comes from a 30 m model: half of the buildings are within 0.6 m of the survey, nine in ten within 2.2 m. Steps, retaining walls and underpasses are missing.
- **Trees.** In Tel Aviv-Yafo they follow the municipality's canopy outlines and tree survey. Elsewhere they come from a satellite height map that finds only about 3 in 10 of the real trees (checked against Tel Aviv), so Ramat Gan, Givatayim and the other cities look barer than they are. The kind of tree is known only for surveyed street trees.
