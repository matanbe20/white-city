# Progress

## Milestone 1: the city stands (24 December 2026)
Data pipeline, 143,000 buildings, terrain, streets, sea, 539,000 trees, 102,000 lamps, search in Hebrew and English, flying, walking, building cards, day and night, tour.

## Milestone 2: landmarks and building fronts (24 December 2026)
- By hand: Azrieli Center, Shalom Meir Tower, Habima with the sculpture "Rising", Jaffa clock tower (it shows the right time), St. Peter's Church, Reading's chimney, the old lighthouse, Dizengoff fountain, the art museum's Amir wing, 213 stalls of Carmel Market. Suzanne Dellal and Reading have their real colours and roofs.
- Fronts: shop signs in three languages (invented names), window displays, shop and house doors, wall colours and tiled roofs where the map records them.
- Boulevards: paved middle with benches.
- Mistakes found and corrected: ground up to 24 m too high under groups of towers in the global model (checked on 362 surveyed spots: median error there 4.1 m before, 2.2 m after), Azrieli Sarona missing from the open build, ground raised up to 100 m wherever the map shows sand away from the sea, false hills under towers, underground car parks drawn as buildings, buildings raised by impossible survey averages. `tests/accuracy.py` now checks for each of these.

## Milestone 3: old quarters and boulevards (24 December 2026)
- Old Jaffa in stone with arched windows, painted shutters and sandstone paving; Neve Tzedek with tiled roofs, mouldings and pastel plaster; tiled roofs and the tone of flat roofs all over Tel Aviv read from the 2023 aerial photo (local build only); styles from the municipality's preservation list.
- Boulevards are found by themselves (a walk between two carriageways with no house in between) and paved from kerb to kerb; rows of trees where the canopy map shows leaves.
- Streets were too wide: a third of the surveyed street trees and lamps near a street stood on our asphalt and were thrown out. Widths now follow them.
- Also fixed: number keys could put the camera under the street in places not loaded yet; a build with missing tiles went through unnoticed (it stops now, and a test checks); starting from the overhead view never finished loading; garden paths looked like cracked asphalt; trees stood on paths.

## Milestone 4: towers, Ramat Gan and the seafront (24 December 2026)
- Towers by hand: Azrieli Spiral, ToHa 1 and 2, Moshe Aviv, Sapir, Menora, Harel, Icon, Atrium, Azrieli Sarona, Electra; also the Gruner building, Ramat Gan stadium and Ayalon Mall. Cleaner glass on all other glass towers, tower crowns that glow at night.
- Ramat Gan from the city's own list (local build): outlines, floors, years, 12,800 house numbers, tree canopies, roof tones. The block around Jabotinsky 112 checked against street photographs.
- Seafront: hotels Dan (with Agam's rainbow front), Hilton, Renaissance, Sheraton, Herods, Crowne Plaza, Carlton, InterContinental, Dan Panorama, Kempinski, Isrotel Tower, Opera Tower; lifeguard huts, parasols, about 1,000 boats in three harbours, the wooden deck and the old crane of Tel Aviv port, Jaffa's port with its piers.
- Streets of different widths now taper into each other instead of bulging; 867 flights of real steps.
- Mistakes found and corrected: marinas filled with water up to 45 m high, piers that followed the sea floor, towers listed with the floors of their podium (storeys of up to 26 m). `tests/accuracy.py` now checks for each; floor counts agree with 97 % of 31 published towers.

## Milestone 5: traffic, people and driving (24 December 2026)
- Cars, taxis, buses and vans on the mapped street network (42,800 pieces, 1,180 junctions with lights): lanes, one-way streets, red lights, giving way in one-lane streets, merging on the Ayalon. 600,000 parked cars, also in car parks.
- People on the pavements and in the parks, more of them on shopping streets and in the evening.
- Driving with real car physics: button "Drive a car", walls and landmarks stop it, bridges carry it, km/h.
- Raised medians between the carriageways of the big streets (Ibn Gabirol, Shaul HaMelech and others), parking on the right side of one-way streets, the yellow line on the right edge of highways.
- Rails with sleepers, trains along the Ayalon, trams of the light rail.
- Night: headlights, a soft glow on every street, lamps filled in on main streets that had gaps.
- Mistakes found and corrected: cars braked too late for red lights above 32 km/h, 2,600 parked cars stood in or against walls and 1,200 in each other at tile borders, 11 towers had pieces hanging in the air because their main body was dropped (Toyota Tower), 12 more stood at a guessed place although the map knows it (Suzuki Tower), 217 trees and some walkers stood on railway tracks, 17,700 street lamps on medians were thrown out; in the open build all ordinary buildings disappeared because a shader condition was nested too deep (found before publishing; the tests now fail on graphics errors).
- Tests: `tests/traffic.mjs` and `tests/drive.mjs`; `tests/accuracy.py` also checks the street network and the parked cars.

## Milestone 6: Rabin Square, Ibn Gabirol and Ramat Gan (25 December 2026)
- Rabin Square: city hall over its deck with the stairs and the pool, Tumarkin's steel pyramid, Rabin's memorial stones, Gan Ha'ir tower, Einav hall, the paving with its white bands.
- Ibn Gabirol: grass medians, shops behind pillars along the whole street.
- Safari: ten kinds of animals that walk, graze and stay inside their mapped enclosures, fences, the red soil. National Park: the lake house with its footbridge, Century Fountain, the playground's tents, earth banks round the ponds.
- Bialik Mall. Century Tower on Ibn Gabirol.
- Bus stops at their mapped places. Trees no longer stand in the river and ponds.
- Promenade: paved from the beach to the street, raised to its real height, with stepped seating, a sea wall with railing and eleven pergolas. Two footbridges over the Yarkon have their structure, and all its bridges now stand clear of the water.
- Fountains now have moving water.
- Mistakes found and corrected: on the public page all ordinary buildings were invisible (the shader was too deeply nested; the tests now fail on such errors), the ground of Rabin Square and the streets beside it was up to 6 m wrong (the heights were measured while it was a pit).

## Milestone 7: buses, market alleys, promenade decks and night (25 December 2026)
- Buses run on their real lines (about 470) with the number in lights, pull into the bay, wait and drive on. Click a stop for its name and lines.
- Carmel Market's side alleys: stalls, café tables under parasols, strings of lights, paving from wall to wall.
- Promenade: three oval timber decks with parasols, shade sails of the beach cafés; the port's deck in weathered boards, with lamps.
- Trees along the streets and in the yards of Givatayim, planted by rule.
- Night: warmer white street light that no longer washes out streets with many lamps.
- Mistakes found and corrected: parked cars stood in the bays of bus stops, cafés on the beach without a recorded height were drawn up to 17 m tall, roof equipment of replaced buildings hung in the air, lumps in the path below the promenade's wall. `tests/accuracy.py` checks the bus lines, the bays and the beach.

## Milestone 8: the Diamond Exchange district, ToHa, filling stations and railway stations (25 December 2026)
- Diamond Exchange district: 29 towers in and around it rebuilt one by one after photographs (with Beyond, Hi Tower and Shachar Tower in Givatayim), with their published heights where there are any. Lighter and darker panes on the Atrium tower.
- ToHa 1 and 2 rebuilt from the architects' drawings: one bent block on three widening legs, stone panels, the roof garden; bronze legs and dark bands on the second.
- 40 filling stations with canopies measured on aerial photos, pumps, cars at the pumps, price signs of invented brands.
- Railway stations Savidor, HaShalom, HaHagana and University: roofs, halls, footbridges, platforms with name boards in three languages.
- Ussishkin bridge with its steel trusses, Yehudit bridge with its white arches and pebble seats.
- Trains, trams and buses after photographs: red double-deck coaches with a grey electric locomotive and a driver's cab at the other end, white and blue Siemens double-deckers with orange doors, white Red Line trams in four joined parts, city buses in the companies' colours with three doors on the kerb side.
- Sar HaMashkaot at 20 Tuval Street and Zamir Tricks at 19 Yehudit Street, with their real signs (asked for by name).
- Vertical City, a planned project: three towers on their mapped plot, off until switched on in the menu.
- Lit windows at night are rooms: walls, floor, lamp, curtains and furniture that shift as you move, rows of ceiling lights in offices, fewer of them on. Shop windows and the lights of distant towns are dimmer.
- Mistakes found and corrected: machine-found outlines of building sites and trains stood as houses in the middle of streets (Jabotinsky Street and over a hundred other places); the ground was up to several metres too high where houses stand; platforms reached into the tracks. `tests/accuracy.py` checks all of these.

## Milestone 9: Ordea Square, Kofer HaYishuv and Herzliya Pituach (25 December 2026)
- Rambam Square ("Ordea") in Ramat Gan as rebuilt in 2022-23: lily pond with its deck chairs, the green mound with stairs, the lawn under old ficus trees, the white stage, Bialik in bronze, stone paving. Around it the old cinema, the Great Synagogue with its panels of letters, Beit HaEzrach, Ordea Tower and the ochre row of cafés.
- Independence Square ("Kofer HaYishuv"): the round-cornered white house with its name on the wall, the hotel, the tower over the shops, the long block with its arcade, palms, flower beds, benches under giant sun hats, flags.
- Herzliya Pituach: the Microsoft campus with its falling wall and eight planted terraces, the building at 14 Maskit Street where AppsFlyer sits with the white lattice bridge and the garden, and the O2 house beside it.
- Mistakes found and corrected: the free height data still had the shape of old buildings in it, with dips and bumps of up to 8 m under the three sites in Herzliya; they are level now. Every sign had its own material, which made loading slower with each new building; they share a few now.

## Milestone 10: bridges over the Yarkon, Ahuzat Givatayim, Herzliya marina (25 December 2026)
- The Yarkon Bridge on Namir Road with its two blue steel arches; blue railings and tapered piers on Ibn Gabirol, grey railings on HaTa'arucha, the new walking and cycling deck beside the Green Line.
- Ahuzat Givatayim: the two slabs with white bands, the screens of staggered balconies, the curved glass bay, the stone base with its entrance.
- Colour of 125 Jabotinsky Street beside the Gruner building.
- Herzliya marina: the stone mall with its painted roof, the Ritz-Carlton, the twin apartment tower with its gate, a level paved quay with a straight wall.

## Milestone 11: Dan Accadia, southern side of Herzliya marina, calm harbours
- Round the inner basin: seven stone apartment houses, the hotel tower, the boatyard's shed (it stood there as a block of seven floors), straight quays with railings.
- Dan Accadia in Herzliya: main house under its tiled roof, low red-roofed halls, garden wings, level pool terrace.
- No surf and no turquoise shallows inside the marinas and the old port of Jaffa.
- Checks, repeated on a quiet machine: accuracy 0 failures (public build: the 4 known ones). Driving smooth (16.7 ms). Views 4.5 to 10.4 ms at 1440p on an RTX 5080, worst hitch 41 to 49 ms, memory growth 1.00; milestone 10's code measured in turns with this one gave the same times. Traffic: one run in Givatayim had two pairs of turning cars stuck in each other (1.8 % overlap, limit 1 %), four further runs there 0.0 to 0.4 %: a rare jam, not fixed.

## Milestone 12: the tall hotels of Herzliya
- Daniel with its stone relief, the slim tower over the shops, Oceanos (a wedge of 48 to 67 m; it stood there as a box of six floors), Sharon. Heights worked out from the angles in street photographs, about 3 m uncertain. The relief is a free pattern, not the real figures.
- Level ground under the hotels at the edge of the cliff.
- Fixed: buses jumped sideways by up to 1.75 m, at 29 places along 415 stops, where a stop is close to a junction or two stops share a street. The traffic test now drives past every loaded stop.
- Checks: accuracy 0 failures (public build: the 4 known ones), page tests 0 failures, views 5.4 to 10.9 ms at 1440p on an RTX 5080, first picture 7.5 s, worst hitch 40 to 56 ms, memory growth 1.00. The two turning cars stuck in each other (Givatayim, once in milestone 11) were not seen again; cause unknown.

## Milestone 13: smooth, clear streets
- Traffic lights: one pole per stop line on the pavement to the right. Before, 2,937 of 6,476 poles stood in a carriageway, because the map marks the light on the middle of the street.
- Every lane and every turn at a junction (about 99,000) is kept free of lamps, trees, benches, parked cars and houses. The turning paths are part of the asphalt, so kerbs round properly. Parked cars keep 12 m away from junctions.
- Bends are arcs instead of corners (at most 0.7 m off the mapped line, 2.3 m at right angles). Where a street gains a lane, the kerb widens over 15 m.
- Lanes have at least 2.3 m, streets room for a car beside the parked ones: 446 streets lost parking on one side or both. Houses stand at least 1.4 m from the middle of a lane.
- Landmarks too: the Dan hotel's corner stood in Frishman. Ben Gurion runs through under the deck of the city hall, which used to stop a car like a wall; 25 of its 60 columns stood in a lane and were moved.
- Traffic: cars look past short pieces of street, and two lanes of one street that merge take turns. That was the cause of the pairs of cars stuck in each other (seen since milestone 11).
- Trees planted by rule get their own dice per street: before, any change to the roads moved them all over the city.
- Heights: no bridge steeper than a real ramp, none dips below the ground; streets that touch share a height; the ground follows the street a point lies in; streets beside the water no longer slope sideways into it; stairs, footbridges and planks end at the kerb; tram rails lie flush where a street crosses them.
- New tests: `tests/streets.py` (drawn surface, wheel tracks and obstacles along 6,508 km of lanes), `tests/roads.mjs` (autopilot with the real car physics).
- Street test, both builds: 0 failures. No pole, lamp, tree, bench or parked car in a lane; 2 houses (1,438 before). Steps over 12 cm: 266 m (2,575 m before). Slopes over 18 %: 206 m (1,260 m). A wheel on a kerb in mid-lane: 399 m (4,915 m).
- Autopilot, 136 places in four runs: 203 drives, 84.5 km, 2 stuck, 7 touches, 6 jolts. Before: 34 drives, 11 km, 15 stuck, 18 touches, 7 jolts. The test asks for less (one touch and one jolt in 20 km, nobody stuck), so three of the four runs still report a failure. Public build, first run: 48 drives, 0 failures.
- Other checks: accuracy 0 failures (public build: the 4 known ones), page tests 0 failures. Views 3.8 to 8.8 ms at 1440p on an RTX 5080, first picture 6.8 s, worst hitch 36 to 55 ms, memory growth 1.00.

## Milestone 14: the Ayalon over the Yarkon, overhead wires, coastal scrub
- The Ayalon crosses the river and Rokach on precast girders, crossheads and square columns, and lies on earth between walls of dark stone in between, instead of 530 m of plain slab on posts. The railway lies level with the motorway on one bed of ballast (it had a hump of up to 2.9 m of its own). Glass noise wall on the western edge.
- The timber footbridge of Rosh Tzipor is back at the river: it climbed to 20 m and ended in the air.
- All 22 km of footbridges have open railings, in timber where the map says wood, instead of solid concrete sides.
- Overhead line over every track the map marks as wired: lattice portals over three tracks or more, masts beside two, round poles for the tram. The pantographs of trains and trams reach the wire. Cars can hit the masts.
- The tram runs between pavers, not on ballast and sleepers.
- The Red Line tram redrawn after photographs: five sections instead of four, doors only in the second and fourth, ribbed bellows, slatted roof, one red pantograph in the middle.
- The underside of every bridge in the city is concrete in shade; it was pure black.
- Coastal scrub (6.4 km2 mapped, ignored until now) is dark green bushes with sandy lanes; it was nearly bare sand.
- Herzliya's high-tech district: most houses are glass offices, as on the photographs; they had the look of the 1960s.
- Water in the harbours of Jaffa, Gordon and Herzliya is dark green and still, as on satellite pictures; it was as blue as the open sea.
- Fixed: the upright posts of every bridge railing were missing (a helper drew vertical bars without width).
- Fixed: trains jumped 7 m up and down near (982, 3073), where one line crosses over another; tracks are now joined at their ends only.
- The street test now covers the masts, the accuracy test the height and position of the wires.
- Checks: street test 0 failures, accuracy 0 failures, page tests 0 failures. Public build: street test 0 failures, accuracy the 4 known ones. Views 3.6 to 7.9 ms at 1440p on an RTX 5080 (far above a mid-range card), first picture 6.9 s and 108 MB, worst hitch 42 to 50 ms, memory growth 1.00.
- Autopilot, half of the usual places: 104 drives, 42.7 km, 1 stuck, 3 touches, 2 jolts; both runs still report a failure.

## Milestone 15: the lower Yarkon, footbridges that reach the ground
- The river lies level with the sea from its mouth to the Seven Mills weir, as in reality. Its surface went up and down between 1.0 and 2.9 m before, so the bridges almost lay on it. The banks are slopes of earth and grass now.
- HaTa'arucha bridge after a street photograph: girders, two rows of round columns 24 m apart under each deck, blue railings, footways level with the road (they lay up to 1.3 m lower).
- 249 street lamps mapped on bridges stood on the ground below and came up through the deck, or stood in the river; they stand on the deck's edge.
- Main streets: 86 pieces (8.7 km) the map gives no number of lanes take the number of the same street before and after them. Namir Road northbound at the Yarkon has three lanes again.
- The unnamed trees on the banks of the Yarkon are mostly tall eucalyptus. A timber fence stands along the riverside boardwalks.
- Footbridges ended in the air at about 80 places in the detailed cities. The stairs and ramps the map draws there now carry the deck down: treads for stairs (at most 37 degrees), ramps of at most 11 %, none with less than 4.3 m over a street. Where the map shows no way down, none is made up; bridges that lead into a building keep their height.
- Kerbs are painted as in Israel: red and white beside junctions, crossings and main streets without parking, red and yellow at bus stops, blue and white along paid parking in the centre of Tel Aviv.
- Walkers keep 40 cm from walls, and none walks on the ground under the new ramps.
- Checks: street test 0 failures, accuracy 0 failures, page tests 0 failures. Public build: street test 0 failures, accuracy the 4 known ones. The street test no longer counts lamps on a bridge as in the way of the street below. Views 4.6 to 11.1 ms at 1440p on an RTX 5080 (far above a mid-range card), first picture 8.2 to 8.4 s and 107 to 109 MB, worst hitch 48 to 64 ms, memory growth 1.00. The machine was slower than for milestone 14: that public build and this one, measured in turns, gave the same times. Autopilot over 103 drives and 42.5 km: 1 stuck (Rabbi Meir), 3 touches, 4 jolts, so both runs still report a FAIL.
- 18 ends of footbridges in the detailed cities still stop in the air.

## Milestone 16: Luna Park and Superland
- Both amusement parks, asked for by the owner. Every ride of Luna Park is mapped; 41 rides are modelled in all, and they run by day and in the evening, with people in the seats and coloured lights at night.
- Coasters follow their mapped plans. The seat leans against the force the rider feels, worked out from the bend and the speed, so loops and banked turns come out by themselves. The Boomerang (Anaconda) turns over 3 times and reaches 35.4 m, Kumba 5 times and 33 m, as published.
- The two big wheels (60 and 35 m), Star Flyer (72 m), Black Mamba (65 m), Skyfall (90 m), the four flower-shaped tents, log flume, cable car, narrow-gauge trains, gates and halls.
- Superland lay across the southern edge of the map; streets, houses, trees and the lake there are complete now.
- The rides are built one at a time once a visitor comes within 7 km, and drawn and moved only when near.
- Turns at junctions: the cars' paths had a radius of about 2.3 m at more than half of them. Now 5 m wherever the houses leave room.
- Lift shafts stand where the map has a lift at the end of a footbridge (8 places).
- 160 lanterns along the paths of both parks and 404 trees by rule in Superland, where the free height map misses most of them.
- New test: `tests/parks.mjs`.
- Checks: street test 0 failures, page tests 0 failures, parks test 0 failures (36 checks). Accuracy: one failure in the local build, two houses beyond the southern edge of the map tiles; corrected in `buildings.py` and gone in the public build, the local build still has to be made again. Views 5.7 to 15.9 ms at 1440p on an RTX 5080 (far above a mid-range card), first picture 9.1 to 9.8 s and 109 MB, worst hitch 56 to 98 ms, memory growth 1.00. The computer was busy: the unchanged milestone 15 build, measured the same hour, varied by a third between runs. Switched on and off in turns, the parks cost under half a millisecond elsewhere in the city and about 2 ms inside Luna Park. One FAIL of the driving test ("smooth at the wheel", 18 ms, limit 17), gone on a quiet machine (6 ms). Public build against the published milestone 15, measured in turns: 5.5 to 9.0 ms against 4.8 to 8.9 ms, up to 1.5 ms slower. Public build: street test 0 failures, accuracy 3 known ones.
- Autopilot over 103 drives and 41.5 km: never stuck (Rabbi Meir is cured by the wider turns), 2 touches of parked cars, 2 jolts. The limit is one touch in 20 km, so one of the two runs still reports a FAIL.

## Milestone 17: a new tour
- Nine stops chosen by the owner: the coast and the skyline from the sea, Clock Square in Jaffa, Azrieli, the Diamond Exchange, Icon Tower, Superland, the National Park and the Safari, Yarkon Park as far as Luna Park, Microsoft in Herzliya.
- At the Icon stop the planned Vertical City rises from its plot and goes away again after the tour, unless it was switched on in the menu.
- The page test follows every flight and fails if one passes through a building.

## Milestone 18: level pools and courts, fewer stutters
- Swimming pools, fountains and playing fields followed the slope of the ground: 229 of 337 open-air pools and 1,128 of 1,206 fields differed by more than 30 cm from edge to edge, the worst by 7.5 m. Each now has one height, with a bank round it that keeps away from streets (`sites.platforms`). A court is never more than 6 m above or below a street right beside it (14 courts moved for that, by up to 2 m); without this limit the tennis centre at Hadar Yosef got an 8 m wall. After the rebuild 5 of 394 pools and fountains and 44 of 1,206 fields still differ by more than 30 cm. Two new checks in the accuracy test.
- Stutters: three.js throws a shader away when the last object using it leaves the view and builds it again when one comes back (about 20 ms each for house fronts and glass, several in a row). They are kept now (`src/start.js`). Overhead-line masts are built over several frames instead of one block at a time (`src/wires.js`). Single slow frames remain in a very fast flight.
- Parked cars keep clear of the metres before and after a tight bend, where a turning car swings wide (about 6,000 of 538,000 taken out). Both touches of the autopilot were there.
- Two buildings beyond the southern edge of the map tiles are left out.
- Checks, local build: accuracy and street tests 0 failures; autopilot 43 km: 0 stuck, 0 touches, 3 jolts at (5097,-1173), (-491,4532), (3247,839), one more than the test allows in its first half (the ground there did not change); the bus test failed once (3.3 % of the time off the line, limit 3 %) and passed three repeats. Fast flight at 1440p on an RTX 5080: worst frame 35 to 39 ms (56 to 98 before), 99 % under 28 ms (41 to 46 before; that run had other work beside it); views 3.7 to 8.3 ms; first picture 7.4 s, 109 MB; memory growth 1.00. Public build: street test 0 failures, accuracy the 3 known ones.
- Still plain then: courts had no lines, nets or fences (lines and nets: milestone 21), and hotel pools no terrace or edge.

## Milestone 23: footbridges that arrive, real pools, a smoother flight to Jerusalem
- Footbridges: 18 ends hung in the air in the detailed cities, now 5, where the map shows nothing to lead to. Sidewalks, level paths and steep mapped stairs count as ways down too, and decks run on to the walls of the building they lead into (18 places). Yehudit bridge: the arch lands in the middle of its ramp, which now falls both ways; it rose to 7 m above the street at one end.
- Pools (350): pale rim, water a hand below it with moving light, paving round it, lane lines in the long rectangular ones (looked up on the aerial photo).
- First flight to Jerusalem: its landmarks were built in pieces of up to 100 ms, several of them between two pictures. Now one small piece per picture (`paced`, `breathe`, `each` in `src/start.js`).
- Slowest frames of that flight, 1600x900, RTX 5080 (far above a mid-range card): 216, 194, 174, 169, 161 ms before; 67, 65, 53 after, none over 100. What is left is three.js writing shaders.
- Kerem HaTeimanim: the two alleys where a car got stuck could not be found again in 12 drives through the quarter and 75 across the city (31.6 km, no touch, one jolt at (-491, 4532)).

## Milestone 22: light and camera
Asked for twelve effects "if not hurting performance". Already there: procedural noise, normal and roughness maps, ambient occlusion, light through leaves, rain, tone mapping. Added in `src/effects.js`:
- Soft shadows: an edge blurs with the distance to what casts it (about 1 m per 100 m), in the two near shadow layers; the far ones are too coarse to show it.
- Water mirrors boats, quays and buildings (screen space, sea level, up to 420 m). Not a true planar reflection, which would draw the city twice: what is off screen is not mirrored.
- Light shafts when the sun is in view behind something; motion blur only when driving, on the tour and on flights; dust in the sun; leaves and petals under real trees; a light colour grade; sunlight through grass.
- The sun's disc no longer whites out half the picture (its brightness is capped before bloom).
- No photographed HDRI sky: the computed one is already HDR and follows date, hour and weather, which a photo cannot.
- Soft shadows are left out at Medium, everything at Low. Switch "Camera effects" in the panel. WebGL2 keeps the plain shadows.
Cost against the version before, in alternation at 2560x1440: 9.73 ms before, 9.83 after (mean of 6 views, RTX 5080; not measured on a mid-range card). Checks: `tests/effects.mjs`, ui, world and airport pass.

## Milestone 21: airport fence and signs, sports courts, addresses
- Airport: a fence round the field (29 km in pieces, part mapped, the rest along the mapped edge of the airfield), six windsocks, 70 red runway signs at the mapped holding points. 20 of 35 jet bridges now meet an aircraft's door. Runway lights no longer swell into white balls close by.
- Sports: 829 courts and pitches in the Tel Aviv area have lines, nets, hoops and goals (312 tennis, 336 basketball, 181 football). How many courts lie in one mapped outline is worked out from its size. Pitches without a sport on the map stay bare. Jerusalem got 201 as well. No fences round them: only 7 are mapped.
- Search: where the map holds several points for one address, the one at a building now wins (50 Dizengoff had no building on the public page). Addresses without a building: 2,012 -> 1,568 here, 2,358 -> 1,754 in the public build.
- Checks: page tests 68, `tests/world.mjs` 19, airport test 11, accuracy, `tests/jerusalem.py`: no failures; the public build keeps its three known ones. Twelve viewpoints 4.5 to 8.4 ms at 1440p on an RTX 5080 (far above mid-range); memory does not grow.
- The whole page test takes about 150 s. A shorter time limit kills Chrome and looks like "Target crashed": run it in parts (`node tests/ui.mjs tour`).

## Milestone 20: Ben Gurion Airport, Mamilla, the stations and the plaza's walls
- Ben Gurion Airport between the two cities: three runways with their markings and lights, taxiways, Terminal 3 with its concourses, Terminal 1, the control tower, hangars, 66 standing aircraft and 14 that land, taxi, park and take off again. In the search with a viewpoint. `pipeline/airport.py` must run after every rebuild of Tel Aviv's buildings; `tools/build_open.sh` does it for the public version.
- The height model held Terminal 3 and its car parks as hills of up to 17 m, which buried the lower half of its front; they are taken off (`terminal` in `pipeline/roads.py`).
- Western Wall plaza: a retaining wall with two flights of steps in place of the steep bank. Mamilla: an open street between its shops under a curved canopy. Central bus station and Navon railway station.
- Ground heights every metre beside walls and steps: people no longer walk halfway up a wall.
- Checks: `tests/airport.mjs` 11, `tests/world.mjs` 19, page tests 67, traffic 37, driving 14, `tests/jerusalem.py`: no failures. Jerusalem's street test: the same five known failures. The airport adds 11 of 856 draw calls in Tel Aviv, and 58 with 1.4 M triangles over its aprons (RTX 5080, far above a mid-range card).
- Publishing: GitHub Pages stops after ten minutes and could not take 500 MB of changed files at once. Batches of about 130 files take a minute or two each. A commit that has timed out seems to stay stuck: the same content as a new commit went through in three minutes.

## Milestone 19: Jerusalem
- A second city in the same world, at its real place and height, 55 km from Tel Aviv, with the real country between them (terrain and satellite colours). No switch: fly there by hand, or search for a place in either city and the camera flies over (26 s, can be skipped).
- Old City: walls and gates, Temple Mount, Western Wall and plaza, Holy Sepulchre, Hurva, Tower of David, the churches on the Mount of Olives with its graves, 1,200 lanterns, vaulted souks with goods and lamps. New city: light rail on Jaffa Street, Chords Bridge, Knesset and its forecourt, Supreme Court, National Library, Shrine of the Book, Mahane Yehuda, YMCA, Belz, the parks and squares, Yad Vashem, the zoo, Ein Kerem. 23 famous places have a viewpoint of their own, and most a card with what is known of them.
- The tour goes on from Tel Aviv with seven stops in Jerusalem.
- Found by the autopilot: the driving code ignored the base height of Jerusalem's ground tiles, so every tile border was an invisible wall and grass grew underground. Side streets now leave a street at its level.
- The credits fold away behind "All sources".
- Checks: `tests/world.mjs` 19, `tests/jerusalem.py`, page tests 67, traffic 37, driving 14, parks 36: no failures. Tel Aviv was rebuilt: of 1,333 files only the lamp map and the list of files differed, then the edge of the sea was corrected. Views in Jerusalem 6.2 to 7.7 ms at 1440p on an RTX 5080 (far above a mid-range card), first picture 7.6 s and 98 MB, worst hitch after the first round 43 ms, no memory growth. The public build passes the same flight test; it is 495 MB.
- Not good yet: Jerusalem's steepest lanes (see README).

## Known problems
- Positions of the masts along railway and tram are not mapped: they follow the usual spacing (48 m, less in bends). Which house in Herzliya's high-tech district is glass and which is stone is a guess, except the three modelled ones.
- Driving: a step of up to 13 cm under one wheel on Abba Hillel at (2822, -759), where the two carriageways lie 1.2 m apart in height, and at a few motorway ramps.
- Givatayim: most heights estimated, few house numbers, trees by rule (no public city data found).
- Public build only: the free height data puts the banks of the Yarkon about 2 m too high, so six of the seven piers of the Ibn Gabirol bridge have no room and are left out (a fourth known failure of the accuracy test there).
- Single hitches of up to about 40 ms when flying very fast with the frame rate uncapped (99 % of the frames there stay under 28 ms). No mid-range graphics card tested; with traffic the busiest places are probably too heavy for one.
- Between stops a bus takes the shortest way, not always the real one. Timetables are invented.

## Next
Night water in the marinas is very dark; shader building during flights (up to 67 ms); steep and bumpy lanes and 9 buildings in the road in Jerusalem; addresses without a building in the public version (about 1,750).

Published at https://matanbe20.github.io/white-city/ from open data only. The richer local build uses municipal data and stays off the internet unless the owner decides otherwise.
