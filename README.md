# White City

**Live page:** https://matanbe20.github.io/white-city/ (built from open data only, so many of its Tel Aviv heights are estimates)

An explorable 3D Tel Aviv, and Jerusalem 55 km away in the same world, in the browser, built with Three.js (WebGPU) from real geodata. Sister project of Concrete Jungle (Manhattan).

**Status: nineteenth milestone; Jerusalem is the second city of the same world.** The whole city stands: Tel Aviv-Yafo, Ramat Gan and Givatayim in detail, the neighbouring cities as simpler buildings. You can fly, walk, drive a car, search by address in Hebrew and English, take a tour and change the time of day. Azrieli Center, Shalom Meir Tower, Habima and its square, the Jaffa clock tower, St. Peter's Church, Reading's chimney, the old lighthouse, Dizengoff fountain, the art museum's Amir wing and Carmel Market are modelled by hand, and so are the tall towers (Azrieli Spiral, ToHa 1 and 2, Moshe Aviv, Sapir, Menora, Harel, Icon, Atrium, Azrieli Sarona, Electra), some twenty more towers of the Diamond Exchange district (Leonardo, Gibor Sport, Ayalon, Diamond Tower, Shimshon, Crystal House, ONE and others), the four railway stations, 40 filling stations, the Ussishkin and Yehudit bridges, the Gruner building, Ramat Gan stadium, Ayalon Mall, Bialik Mall, twelve hotels of the seafront, Rabin Square with the city hall and Tumarkin's monument, Century Tower, and the lake house, Century Fountain and tents of Ramat Gan National Park. Elephants, giraffes, zebras, lions, rhinos, hippos, oryx, ostriches and flamingos live in the Safari. The beaches have their lifeguard huts, parasols and loungers, the harbours their boats. Cars and taxis follow the mapped streets and wait at red lights, buses run on their real lines with the number on the front and call at their stops (click a stop to see its lines), people walk the pavements, and trains and trams run on their tracks. See [PROGRESS.md](PROGRESS.md).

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
uv run python pipeline/muni_rg.py       # Ramat Gan's building list, house numbers, tree canopies and aerial photo (skip it for open data only)
uv run python pipeline/ortho.py         # the municipalities' aerial photos, for roofs (about 40 minutes, one piece at a time; skip it for open data only)
uv run python pipeline/roads.py
uv run python pipeline/shore.py
uv run python pipeline/buildings.py
uv run python pipeline/tiles.py
uv run python pipeline/stops.py         # bus stops
uv run python pipeline/traffic.py       # bus lines, street network, parked cars, pavements people walk on, railway tracks
uv run python pipeline/wires.py         # overhead line of railway and tram
uv run python pipeline/landmarks.py     # where the hand-made models stand
uv run python pipeline/zoo.py           # the Safari's animals and fences
uv run python pipeline/export.py
uv run python pipeline/far.py
uv run python pipeline/maps.py
uv run python pipeline/find.py
node pipeline/pack.mjs
uv run python tools/loader_art.py
npm run dev                             # http://localhost:5179
```
Jerusalem and the land between the cities: put the same extract to use with `bash tools/build_jerusalem.sh` (about 15 minutes, all open data; `bash tools/build_jerusalem.sh tiles` starts at a later step).

After a change to the buildings or tiles, `bash tools/rebuild.sh` runs everything from `buildings.py` on (about 6 minutes).
Use a desktop browser with WebGPU. Viewpoints: `?v=rothschild`, `beach`, `jaffa`, `ayalon`, `dizengoff`, `yarkon`, `ramatgan`, `givatayim`, `skyline`, `rabin`, `safari`, `lunapark`, `superland`. The animals' shapes are made by `node tools/animals.mjs` (already in the repository).

Tests: `node tests/world.mjs` (flies between the two cities by search and by hand), `uv run python tests/jerusalem.py` (its published coordinates and elevations), `node tests/sun.mjs`, `uv run python tests/accuracy.py` (published heights, ground levels, addresses), `node tests/ui.mjs`, `node tests/traffic.mjs` (watches cars and people at five places), `node tests/drive.mjs` and `node tests/parks.mjs` (rides and coasters against published figures) (these four need the dev server and Chrome), `uv run python tests/streets.py` (the drawn road surface and everything solid along every lane of the city), `node tests/roads.mjs` (an autopilot drives your car through streets all over the city; dev server and Chrome), `node tests/perf.mjs` (speed and memory).

Measured on 25 December 2026 on an RTX 5080, far above the mid-range target, in 2560 x 1440: 5 to 8.5 ms per frame at ten viewpoints with traffic and people (Rothschild Boulevard is the heaviest), first picture after 7 s from localhost (106 MB), no memory growth over three flights across the city, longest single hitch 74 ms with the frame rate uncapped. Other programs using the graphics card at the same time can double the frame time. **No mid-range card has been tested yet.** One with a third of this card's speed would probably fall below 60 frames per second in the busiest streets at this size; there are lower quality settings in the menu.

## Sources
| What | Source | Licence |
|---|---|---|
| Streets, parks, shore, places, buildings outside Tel Aviv | OpenStreetMap contributors | ODbL 1.0 |
| Buildings with measured heights, addresses, trees, canopies and lamps in Tel Aviv-Yafo | Tel Aviv-Yafo Municipality GIS | **No open licence found.** Used locally only |
| Which roofs are tiled, and the tone of flat ones, in Tel Aviv-Yafo | Tel Aviv-Yafo Municipality GIS, aerial photo of 2023 | **No open licence found.** Used locally only |
| Floors, years, addresses and outlines of buildings, tree canopies and roofs (photo of 2019) in Ramat Gan | Ramat Gan Municipality, layers it shares on ArcGIS Online | **No open licence found.** Used locally only |
| Building outlines missing from the map | Microsoft Global ML Building Footprints | ODbL 1.0 |
| Ground heights | GEDTM30, OpenGeoHub | CC BY 4.0 |
| Tree heights | Meta and World Resources Institute canopy height map | CC BY 4.0 |
| Heights of some towers outside Tel Aviv | Wikidata | CC0 |
| Street names and addresses, extra | Overture Maps Foundation | see their attribution page |
| Modelled heights of buildings in Jerusalem | GlobalBuildingAtlas LoD1, TU Munich | CC BY-NC 4.0: **not for commercial use** |
| Land between the cities: terrain | Copernicus WorldDEM-30, © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved | free with this notice |
| Land between the cities: colours | Contains modified Copernicus Sentinel data 2026 (Sentinel-2, 16 September 2026) | free with this notice |
| Towns between the cities, for their lights | © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium | CC BY 4.0 |
| Surface textures | Poly Haven | CC0 |
| People | Microsoft Rocketbox avatars ([licence](public/licenses/microsoft-rocketbox.txt)) | MIT |

The municipalities' data and everything built from them (`data/`, `public/tiles/`) are ignored by git. **Do not publish a build that contains them without settling the licence first.** The public page is built without them:
```
export TLV_OPEN=1                       # writes to data/work_open and data/site_open
cp data/work/osm_*.parquet data/work_open/
bash tools/build_open.sh                # all the steps above, from open data only
node tools/publish.mjs                  # builds dist/ and refuses municipal data; --push puts it online
```

## Known inaccuracies
- **Heights.** In Tel Aviv-Yafo nearly all are measured (2019 survey, later buildings from their floors). In Ramat Gan the local build takes them from the floors in the city's own list; about one building in seven is still an estimate. In Givatayim about 93 % are estimates from the nearest known buildings of similar size, and on the public page most of Ramat Gan too. Tested on buildings we do know, half of the estimates are within 3.2 m and nine in ten within 10 to 16 m. The building card says when a height is an estimate.
- **Towers on podiums.** The survey gives a whole plot the height of its tallest part. Where the map has no outline of the tower itself, its place on the plot is a guess.
- **Building ages** are recorded for part of Tel Aviv; elsewhere they are guessed from the surroundings, and the style of the front with them.
- **Landmarks** are modelled from their mapped outlines, published heights and photographs; details that no photograph showed are simplified. The Azrieli Spiral and ToHa 2 are shown finished, as designed.
- **Ground on the public page.** It comes from a global height model alone, which is several metres too high between houses: Rabin Square lies at 11 to 18.5 m there instead of about 10 m and is not level, the ground under the Azrieli towers varies by 6 m, and the promenade stands only about 1.4 m above the sand instead of 2.6 m. The local build is corrected with surveyed heights. Three checks of `tests/accuracy.py` fail on the public data for this reason.
- **ToHa.** The first tower follows the architects' published plans, section and elevation, fitted to the mapped outline; the second its published height and renderings.
- **Diamond Exchange district.** Outlines are mapped; heights and storeys are the published ones where there are any (Hebrew Wikipedia, Skyscraper Center), otherwise judged from the floors. Fronts, crowns and colours were read from photographs. Backs that no photograph shows, plant on the roofs and the exact place of the Leonardo tower on its podium are judged. Beyond, Hi Tower and the Exchange towers were photographed while still under construction, so their finished tops follow those photos and renderings.
- **Streets.** Bends are rounded: the map has corners there, and the street leaves the mapped line by up to 0.7 m, at right angles by 2.3 m. Surveyed houses that reach into a lane are cut back to it (about 2,700, on average by 9 m²), and 61 small buildings that stood mostly in the road are left out (4 on the public page). One-way streets too narrow for parking on both sides lost one side or both. Where a street gains a lane, the kerb widens over 15 m; that length is assumed. In two alleys of 3 m in Kerem HaTeimanim (Rabbi Meir, Nahliel) a car still gets stuck at a right-angled corner. Parked cars keep 12 m away from junctions, as the law asks. Traffic lights stand at the line where cars wait, on the right-hand pavement; the map gives the junctions, not the poles.
- **Filling stations.** The canopies were measured on aerial photos, so their place and size are real. Heights, pumps, price signs, prices and the brands (invented on purpose) are not. Three stations under houses and those inside car parks are left out, as are most in the neighbouring cities.
- **Railway stations.** Platforms are mapped, roofs and halls were measured on the aerial photo; their heights are judged from photographs. Stairs, gates and the inside are missing. Where a mapped platform reached into a track it was trimmed.
- **Rabin Square** is a building site of the light rail; it is drawn open, as it was before the works, without the old lily pond. The ground heights were measured while it was a pit, so the square is stretched evenly between the streets around it. The roof garden of the shopping centre next to it is missing.
- **Ibn Gabirol's arcades.** The street has shops behind pillars on both sides, but no source says which houses have them. Every house standing on the street line gets one (130 houses); a few in reality have none.
- **Jerusalem: data.** The city's own map servers refuse automated access, so everything there comes from open data. Most heights are floor counts from OpenStreetMap or modelled ones from a satellite atlas, which is several metres off for many houses and worst in the Old City, where houses stand on each other. Building ages are unknown. Search knows about 23,000 addresses; many houses have none.
- **Jerusalem: ground.** From the 30 m model. The Temple Mount, its platform and the Western Wall plaza are made level by hand (738, 742 and 721 m), and so is the foot of the walls. The steep bank on the west side of the plaza is really a set of walls and stairs. Garden ponds are levelled into their slopes.
- **Jerusalem: landmarks.** About 45 are modelled by hand on their mapped outlines, after photographs and published measures (the Dome of the Rock, Al-Aqsa, the Holy Sepulchre, the Hurva, the Tower of David, the gates and 4 km of walls, churches on the Mount of Olives, the Chords Bridge, Knesset, Supreme Court, National Library, Shrine of the Book, Belz, YMCA and others). They are simplified: the tile patterns of the Dome are drawn in its style, not copied, and roofs and courtyards that no photograph shows are guesses. So are the height of the city walls in each place, the number of pillars on the Knesset's sides, the exact place of the pyramid on the Supreme Court and the bend of the bridge's mast. The Mall and Navon Station, the bus station, the museums of tolerance and archaeology and the Holyland towers are ordinary blocks.
- **Jerusalem: Old City.** Every house is drawn in stone with small domes and arched windows, which is the style of the quarter and not each house's own. Its 1,200 lanterns are placed by rule. About 470 m of covered lanes have vaults; which lanes are covered is mapped, the shape of the vaults and the goods below them are not. Lanes that run under houses or deep underground (the Western Wall tunnel, the ancient drain) are left out.
- **Jerusalem: markets, gardens, graves.** Mahane Yehuda's streets are mapped, its 152 stalls and awnings laid out by rule. The Rose Park's paths are mapped, its 374 beds are not, nor are the flowers round the Knesset's lawns. The 62,500 gravestones on the Mount of Olives fill the mapped cemeteries in rows and carry no names.
- **Jerusalem: streets.** The free height model is rough on steep hills, so streets are limited to a slope of 11 to 17 % and the ground beside them is cut or filled; real lanes in Silwan and elsewhere are steeper. `TLV_CITY=jlm uv run python tests/streets.py` still reports five failures: 820 m of steps over 12 cm, 890 m of sudden bends, 6.7 km steeper than 18 % and 1.4 km with a kerb under a wheel, in 2,900 km of streets, and nine buildings that reach into a lane. On 46 km of test drives one car got stuck, 9 times a car touched something and 28 times it was jolted.
- **Between the cities** the ground is real terrain with satellite colours at about 32 m per point, without houses, roads or trees; flying low there looks blurred. Only the two cities can be walked or driven in.
- **Safari.** Enclosures, fences, ponds and roads are mapped. Which species live where follows the map's names where it has them; in the open part, and for how many animals there are everywhere, it is a guess. Animal houses are plain boxes.
- **Luna Park and Superland.** Outlines, tents, halls, ponds, the narrow-gauge lines and the plans of the four big coasters are mapped. The heights along the tracks are not: they are laid out after the makers' figures for these models (height, turns upside down, speed), so a hill may stand a few metres from the real one. The map leaves out part of the family coaster in Luna Park (236 m drawn of 335 m) and of Kumba (608 of 689 m). Skyfall's place, the log flume's course and which small ride stands where in Superland were read from satellite pictures. Colours follow photographs; kiosks, gates, signs and riders are made up, and so are the lanterns along the paths. Superland is full of trees, but the free height map finds few of them: 404 are planted by rule between the paths. Both parks are shown open every day from 9:30 to 23:45, which they are not. Superland's cable car stands still, as it has since 2021.
- **Bialik Mall**: outline mapped, height (17 m) judged from photographs. The names of its shops are left out.
- **Promenade.** The edge above the beaches is mapped; its height (3.2 to 4.6 m) follows the surveyed ground of the hotels behind it. The stretches with stepped seating and the eleven pergolas were read from the aerial photo; their exact shape is judged from photographs. So were the three oval timber decks, their parasols and the shade sails of the beach cafés; the furniture below them is invented.
- **Ordea Square, Kofer HaYishuv, Herzliya Pituach.** Outlines are mapped; positions on the squares were read from satellite pictures to about 1.5 m, heights and fronts from photographs. The letters on the synagogue's panels are the alphabet, not the real text. In Herzliya only Microsoft, 14 Maskit Street (AppsFlyer) and O2 are modelled by hand; the ground under them is levelled by hand, and the houses around them are generic.
- **Bridges over the Yarkon, Ahuzat Givatayim.** Lines, decks and outlines are mapped; the arches (52 m long, 7.8 m high) were measured on satellite and street pictures, the tower's front read from the builder's photographs. The Green Line crossing is still being built: only its mapped walking and cycling deck is shown.
- **Herzliya marina.** Outlines of the mall, the hotel and the twin tower are mapped, and so are piers and basin; storeys, fronts, the roof's waves and the shops' openings are judged from street and satellite pictures. Awnings are plain, without the shops' names. The boats are laid out along the mapped piers. The houses round the inner basin share one design in the model, with the floors counted on photographs. The tall hotels on the cliff (Daniel, Oceanos, Sharon) got their heights from angles in street photographs, and the Daniel's stone relief is a free pattern. The Dan Accadia next to the marina is made the same way; the cliff below its terrace is a plain slope.
- **Vertical City (planned).** Off by default: menu at the top right, Future projects. The plot is mapped. Storeys (72, 60, 111) and the height of 470 m are the published ones; where each tower stands on the plot and its shape are read off the architects' pictures. The tallest tower had no final approval in April 2026, and sources disagree on its storeys (100 or 111).
- **Trains, trams and buses.** Modelled after photographs of the real ones, in the companies' colours. Which company runs a bus line is not looked up: a line always has the same colours, but they may be another company's.
- **Bus stops.** About 1,800 at their mapped places, moved to the kerb. Whether a stop has a shelter is only partly mapped; one is drawn wherever it fits.
- **Bus lines.** The map lists which lines call at each stop. Between two stops of a line the bus takes the shortest way, which is not always the real one: on the four city lines drawn in full on the map, 70 to 90 % of the real route is covered. How often a bus comes, and where it goes at the end of its line, is invented.
- **Machine-found houses.** Where no map has a building, outlines found by Microsoft in aerial photos fill in. Those lying on squares, pitches, beaches or water are dropped, and so are those lying across a street or a railway; a few false ones may remain elsewhere.
- **Lamps on Rabin Square.** Their spacing is assumed.
- **Overhead line.** Which tracks are wired comes from OpenStreetMap. The masts are not mapped: portals, masts and poles are set at the usual spacing, in the form street photographs show.
- **The Ayalon over the Yarkon.** Decks and tracks are mapped; girders, columns, stone walls and the noise wall were read from street and aerial pictures, their exact places are estimates.
- **Offices in Herzliya Pituach.** Except the three modelled ones, how a house looks (glass or stone) and its year are guesses.
- **Ways down from footbridges.** Stairs and ramps are where the map has them; their slopes follow from the height of the deck, which is itself estimated. At 28 places in the detailed cities a footbridge has no usable way down and stops 1.5 to 7 m up in the air (counted anew in milestone 18; an earlier count said fifteen). Where the map has a lift, a lift shaft stands; its look is a guess.
- **Painted kerbs** follow the general rules (12 m beside junctions and crossings, bus stops, main streets without parking, paid parking in the centre of Tel Aviv), not a survey of the real paint. Don't park by them.
- **Trees along the Yarkon.** Which unnamed tree is a eucalyptus is a guess, after street photographs.
- **Bridges over the Yarkon.** The ground model is flat there, so their height above the sea (about 2.7 m for footbridges, 3.9 m for streets) is an assumption; one street photograph of the HaTa'arucha bridge agrees with it. The river is drawn level with the sea up to the Seven Mills weir, with a slope of earth as its bank. The Wauchope, HaTa'arucha and Ussishkin bridges have their real structure, and so has the Yehudit bridge over the Ayalon; the sizes of their parts are judged from photographs. The others are plain decks.
- **Seafront.** Beaches, piers, lifeguard huts and the port's wooden deck are mapped. The single parasols, loungers and boats are not: their rows are laid out along the mapped beaches, piers and quays. The Amir wing's folds follow its character, not its exact geometry. Carmel Market's streets are mapped, its 310 stalls, 131 café tables and the strings of lights are laid out by rule. The port deck has no mapped lamps; one every 24 m along its edges is assumed.
- **Fronts** (windows, balconies, shutters, doors) are generated in the local style, not photographed. Shop signs are invented on purpose. Wall colours are real only where the map records them.
- **Roofs.** In the local build, tiled roofs and the tone of flat ones are read from the municipality's aerial photo of 2023. On 289 roofs whose shape is mapped, 2 % of the flat ones passed for tiled, and 55 % of the pitched ones were found (the rest are shaded, covered in panels, or not tiled). The slopes follow the house's bounding rectangle, not its real ridges. On the public page every second small house of Neve Tzedek has tiles, about the share the photo shows, but which ones is a guess; elsewhere only mapped pitched roofs have them.
- **Old quarters.** All low houses on Old Jaffa's hill are drawn in stone, and old low houses of Neve Tzedek and Kerem HaTeimanim in the eclectic style. The municipality's preservation list gives the style of some 900 more houses (local build only). Arches, mouldings and shutter colours are typical, not each house's own. Flights of steps stand where they are mapped and the ground model is steep enough for them (867 of 1,815); the rest are slopes.
- **Street widths** come from the number of lanes and the usual parking, corrected where surveyed lamps and trees stand on both kerbs. A lamp or tree that still lands on the asphalt is moved to the kerb.
- **Traffic.** Streets, directions, lanes, speed limits, traffic lights and tracks are mapped where OpenStreetMap has them. How many cars and people are out, the phases of the lights, and the timetable of trains and trams are invented. Parked cars (about 540,000, 590,000 on the public page) are laid out by rule along the kerbs and in mapped car parks. The bays of bus stops are kept free. In rare cases a car rolls over a stop line or two cars touch in a junction (under 1 car in 1000, and under 1 %, in the test).
- **Street lamps** are surveyed in Tel Aviv-Yafo; where a street has none on the map, one stands every 30 m.
- **Medians** between two carriageways are found from the mapped lines and the estimated street widths; their planting is only what the map shows.
- **Addresses.** Tel Aviv has 51,000, Ramat Gan 12,800 (3,000 on the public page), Givatayim 1,100. There, search often finds only the street or the nearest known number.
- **Ground** comes from a 30 m model: half of the buildings are within 0.6 m of the survey, nine in ten within 2.2 m. Steps, retaining walls and underpasses are missing.
- **Trees.** In Tel Aviv-Yafo they follow the municipality's canopy outlines and tree survey. In Ramat Gan the local build follows that city's canopy outlines. Elsewhere they come from a satellite height map that finds only about 3 in 10 of the real trees (checked against Tel Aviv), so where no city list exists (Givatayim; on the public page all three cities) further trees are planted by rule along streets and in yards. Those single trees are not real ones. The neighbouring cities look barer than they are. The kind of tree is known only for surveyed street trees.
