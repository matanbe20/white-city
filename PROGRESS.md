# Progress

## Milestone 1: the city stands (24 December 2026)
Data pipeline, 143,000 buildings, terrain, streets, sea, 539,000 trees, 102,000 lamps, search in Hebrew and English, flying, walking, building cards, day and night, tour.

## Milestone 2: landmarks and building fronts (24 December 2026)
- By hand: Azrieli Center, Shalom Meir Tower, Habima with the sculpture "Rising", Jaffa clock tower (it shows the right time), St. Peter's Church, Reading's chimney, the old lighthouse, Dizengoff fountain, the art museum's Amir wing, 213 stalls of Carmel Market. Suzanne Dellal and Reading have their real colours and roofs.
- Fronts: shop signs in three languages (invented names), window displays, shop and house doors, wall colours and tiled roofs where the map records them.
- Boulevards: paved middle with benches.
- Mistakes found and corrected: ground up to 24 m too high under groups of towers in the global model (checked on 362 surveyed spots: median error there 4.1 m before, 2.2 m after), Azrieli Sarona missing from the open build, ground raised up to 100 m wherever the map shows sand away from the sea, false hills under towers, underground car parks drawn as buildings, buildings raised by impossible survey averages. `tests/accuracy.py` now checks for each of these.

## Known problems
- Old Jaffa and Neve Tzedek still look like ordinary blocks; Rothschild's middle has strips of asphalt and too few big ficus trees.
- Tel Aviv port's deck and the Yarkon bridges are not modelled. Side alleys of Carmel Market have no stalls.
- Ramat Gan and Givatayim: most heights estimated, few house numbers, too few trees.
- Single hitches of up to 0.27 s when flying very fast. No mid-range graphics card tested.
- Some glass towers may stay dark at night (seen once at Azrieli Sarona, not checked again since its tower was rebuilt).

## Next
Old quarters (the municipality's preservation list has styles), boulevards and beaches, port and bridges, then traffic, people and driving, night, quality presets.

Published at https://matanbe20.github.io/white-city/ from open data only. The richer local build uses municipal data and stays off the internet unless the owner decides otherwise.
