# Credits

Research sources for historical claims are listed in the app under **Sources** and in `src/data/sources.ts`. This file covers assets and software.

## Assets

| Asset | Author | Licence | Origin | Changes |
| --- | --- | --- | --- | --- |
| `public/assets/ship.glb`, `ship-light.webp` | Made for this project | Original | `tools/blender/build_ship.py`, `bake_light.py` | None |
| `public/assets/interior.glb` | Made for this project | Original | `tools/blender/build_interior.py` | None |
| `public/assets/rooms/bridge*`, `wireless*`, `staircase*` | Made for this project | Original | `tools/blender/rooms/`. Dials, message forms, paintings and carving are drawn or sculpted by those scripts. | None |
| `public/assets/rooms/*-wreck.glb`, `*-wreck.bin` | Made for this project | Original | `tools/blender/rooms/wreck*.py`, from written reports of dives and one published photograph used for the shape of the steering column. No photograph is included. | None |
| `public/assets/hull.bin` | Made for this project | Original | `tools/blender/hull_lines.py`, from measurements of a published 1911 body plan. The drawing is not included. | Measured, faired and resampled |
| `public/assets/stars.bin` | D. Hoffleit and W. H. Warren Jr., *The Bright Star Catalogue*, 5th revised edition | No explicit licence found on the distributed copy; factual data, credited here | <http://tdc-www.harvard.edu/catalogs/bsc5.html> | Positions turned to April 1912; reduced to direction, brightness and colour |
| `src/data/sky.json` | Computed for this project | Original | NASA/JPL ephemeris DE421, read with Skyfield (MIT) | Planet positions for the night |
| `src/map/coast.json` | [Natural Earth](https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-land/) | Public domain | 1:50m land | Cut to the North Atlantic and simplified by `tools/coast.mjs` |
| Iceberg, sea, smoke, rockets, sky | Made for this project | Original | Generated in the browser by `src/scene/` | None |
| All sound | Made for this project | Original | Synthesised in the browser by `src/audio/` | None |
| Quotations in `src/data/accounts.ts` | The witnesses named, to the inquiries of 1912 | Public record; transcripts by the [Titanic Inquiry Project](https://www.titanicinquiry.org/), credited here and beside each quotation | The page linked from each account | Shortened where dots show it |
| Icons and favicon | Made for this project | Original | `src/ui/icons.tsx`, `public/favicon.svg` | None |

## Plans and diagrams measured for the model

Only dimensions and positions were taken from these. None of the drawings is included. The full list, with what each was used for, is in `docs/research/ship-geometry.md`.

| Reference | Author | Used for |
| --- | --- | --- |
| [Titanic Sidelights Diagram](https://trmaarchive.com/articles/sidelights/lights.shtml) | Giacobbe, with research by Bruce Beveridge; Titanic Research & Modeling Association (TRMA) | Position of every porthole and window |
| [Titanic Rigging Reference](https://trmaarchive.com/articles/Rigging/Titanic_Rigging_Reference_MainPage.htm) | TRMA | Masts, stays and wireless aerial |
| [Olympic and Titanic Side Plan, 1911](https://commons.wikimedia.org/wiki/File:Olympic_and_Titanic_Side_Plan_1911.png) | Unknown draughtsman, published in *Engineering*, 26 May 1911; public domain | Profile, decks and deckhouses |
| [Titanic Deck Plans](https://commons.wikimedia.org/wiki/File:Titanic_Deck_Plans.jpg) | MisterKubic; CC BY-SA 4.0 | Position of the rooms |
| [Titanic A-Deck, English](https://commons.wikimedia.org/wiki/File:Titanic_A-Deck_english.png) | Ningyou, uploaded by Kekator; CC BY-SA 2.5 | Position of the rooms on A deck |
| [A Matter of Stability and Trim](http://www.titanicology.com/Titanica/Stability&Trim.pdf) | Samuel Halpern | Body plan and draughts |
| [Titanic’s Masthead Light](https://glts.org/articles/halpern/masthead_light.html) | Samuel Halpern; Great Lakes Titanic Society | Navigation lights and the arcs they show over |
| [Paint and Color Reference](https://trmaarchive.com/paint) | Art Braunschweiger; TRMA | Paint colours |

For the rooms one can walk in, the full lists are in `docs/research/room-bridge.md`, `room-wireless.md` and `room-staircase.md`. The main ones:

| Reference | Author | Used for |
| --- | --- | --- |
| [The Instruments and Equipment of Titanic’s Navigating Bridge](https://rms-titanic.fr/otb/glossaire/titanic_instruments_&_equipment_navigating_bridge.pdf) | B. Read | Fittings of the bridge and their purpose |
| [Plan of the wheelhouse and bridge](https://rms-titanic.fr/otb/armement/pontemb/_t_pont_emb_timonerie_plan_2.jpg) | Published by rms-titanic.fr | Layout of the bridge |
| [Titanic’s Engine-Order Telegraphs](https://web.archive.org/web/20100617011533/http://marconigraph.com:80/titanic/telegraphs/mgy_eotelegraphs1.html) | E. Sauder and P. Stephenson | Lettering and order of the dials |
| [The Wireless Installation of R.M.S. Titanic](http://dougkerr.net/Pumpkin/articles/Titanic_wireless.pdf) | Douglas A. Kerr | Plan and equipment of the wireless rooms |
| [The Marconi Wireless Installation in R.M.S. Titanic](https://web.archive.org/web/20110820154119/http://marconigraph.com/titanic/wireless/mgy_wireless.html) | Parks Stephenson | The silent room, from surveys of the wreck |
| [Marconi collection](https://www.mhs.ox.ac.uk/marconi/collection/) | History of Science Museum, Oxford | Sizes and shapes of the apparatus |
| [Titanic Deck Plans](https://britishtitanicsociety.com/titanic-deck-plans/) | British Titanic Society | Layout of the staircase halls |
| [Grand Staircase aboard the RMS Olympic, 1911](https://commons.wikimedia.org/wiki/File:Grand_Staircase_aboard_the_RMS_Olympic_(William_H._Rau_1911).jpg) | William H. Rau; public domain | Woodwork, ironwork and the clock panel |

For the rooms in the wreck, the full list is in `docs/research/wreck.md`. The main ones:

| Reference | Author | Used for |
| --- | --- | --- |
| [A Titanic Tale](https://www.whoi.edu/oceanus/feature/a-titanic-tale/) | Will Sellers; Woods Hole Oceanographic Institution | The staircase and the bridge in 1986 |
| [Ghostwalking in Titanic](https://www.nationalgeographic.com/magazine/article/titanic-shipwreck-underwater-exploration-james-cameron) | James Cameron; National Geographic | The halls round the staircase |
| [Titanic: The First Dive of the New…](https://davidconcannon1.substack.com/p/titanic-the-first-dive-of-the-new) | David Concannon | The bridge in 2000 |
| [Steering motor on the bridge](https://archive.oceanexplorer.noaa.gov/explorations/04titanic/media/steering_motor_bridge.html) | Emory Kristof, National Geographic; shown by NOAA | Shape of the steering column. The photograph is not included |
| [Quicklook analysis of the Silent Room](http://marconigraph.com/titanic/cameron/ps01.html) and [letters of 2020](https://telegraphy.eu/pagina/artikels/UPDATE%20TITANIC%20Addendum%20WEB.pdf) | Parks Stephenson | The wireless set |

## Fonts

| Font | Author | Licence | Origin |
| --- | --- | --- | --- |
| Libre Caslon Display | The Libre Caslon Display Authors | SIL OFL 1.1 | <https://github.com/impallari/Libre-Caslon-Display> |
| Libre Caslon Text | The Libre Caslon Text Project Authors | SIL OFL 1.1 | <https://github.com/impallari/Libre-Caslon-Text> |
| Libre Franklin | The Libre Franklin Project Authors | SIL OFL 1.1 | <https://github.com/googlefonts/Libre-Franklin> |

Unmodified, delivered by Fontsource. The licence texts are in `public/licenses/`.

## Software in the finished site

| Package | Licence |
| --- | --- |
| react 19.3.1 | MIT |
| react-dom 19.3.1 | MIT |
| three 0.187.0 | MIT |
| @react-three/fiber 9.8.2 | MIT |
| @react-three/drei 10.7.9 | MIT |
| three-mesh-bvh 0.8.3 | MIT |
| @react-three/postprocessing 3.2.2 | MIT |
| postprocessing 6.39.6 | Zlib |
| zustand 5.1.1 | MIT |
| @vercel/analytics 2.0.1, in the public site only | MIT |

Built with Vite, TypeScript, Vitest, Playwright, glTF Transform and Blender.
