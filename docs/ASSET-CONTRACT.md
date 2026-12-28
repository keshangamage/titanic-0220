# Asset contract

How the modelled assets plug into the runtime. If a script and this file disagree, fix one of them.

## Frame

Ship frame, metres: **+x bow, +y up from the keel, +z starboard**, origin at midships on the keel. That is the
glTF frame. In Blender (Z up) use `x = x, y = -z, z = y`; the glTF exporter's "+Y up" option converts it.
`tools/blender/hull_lines.py` is the only definition of the hull shape. Import it; never re-invent it.

## `public/assets/ship.glb` — exterior

The whole ship, unbroken. The browser draws it once, and twice with a jagged clip after the breakup, so nothing here
needs splitting. The cutaway clips it at the centreline, so shells should be reasonably closed.

| Node | Contents |
| --- | --- |
| `hull` | plating to the top of the black, forecastle, bulwarks, rudder, propellers, anchors |
| `superstructure` | white sides, decks, deckhouses, bridge, screens, skylights, dome |
| `funnel_1` … `funnel_4` | each its own node, origin at the centre of its base on the ship frame |
| `fittings` | cranes, ventilators, winches, bollards, benches, davits (posed inboard), masts, crow's nest |
| `railings` | railings and stanchions |
| `rigging` | mast stays, shrouds, aerial. Thin tubes with 3–4 sides |
| `stays_1` … `stays_4` | the stays of each funnel, hidden when that funnel falls |
| `windows` | every lit opening, as quads (below) |
| `boat_30`, `boat_cutter`, `boat_collapsible` | template boats at the origin: keel at y = 0, boat's bow to +x |

Merge meshes by material inside each node. Target at most 40 primitives, 450k triangles.

Material names (the runtime swaps in its own shaders by name): `hull_black`, `hull_red`, `hull_gold`, `white`,
`deck_wood`, `deck_steel`, `funnel_buff`, `funnel_black`, `wood`, `metal_dark`, `metal_grey`, `brass`, `bronze`,
`rope`, `canvas`, `glass`.

### Windows

One mesh. Each window is a quad 1–2 cm proud of its wall, UV0 spanning 0–1 with v up. Vertex colour `COLOR_0`, equal
over the quad's four corners: `r` random 0–1, `g` deck code (0 below G, .1 G, .2 F, .3 E, .4 D, .5 C, .6 B, .7 A,
.8 boat deck, .9 bridge, 1.0 skylights/dome), `b` kind (0 porthole, .5 rectangular, 1 tall/arched), `a` 1.

### Baked light

`TEXCOORD_1` on `hull`, `superstructure`, `fittings` and the funnels indexes `public/assets/ship-light.webp`:
R = sqrt(warm electric light, normalised), G = sky visibility (ambient occlusion). Any mesh without `TEXCOORD_1`
(boats, railings, rigging, stays) gets dim, even lamplight instead. The model and the map are a matched pair: replacing
one without the other scrambles the light, so `tools/build-assets.sh publish` refuses to.

`funnel_buff` inside `fittings` is the masts and derrick; the app paints it mast brown.

## `src/data/ship-layout.json`

Written by the exterior script so TypeScript never repeats a measurement: decks, funnels, masts, crow's nest, bridge
eye point, boats (id, side, x, y, z on the davits, kind), deck lamps (x, y, z), navigation lights, rocket position,
wireless aerial, well deck and hatch extents.

## `public/assets/interior.glb` — inside the hull

Port half only (z ≤ 0), open at the centreline, inside the plating. Nodes: `section` (every surface lying in the cut
plane: deck edges, bulkheads, shell and double bottom, material `cut`), `structure`, `machinery`, `cargo`, `rooms`,
`break_core` (full breadth, torn decks and plating either side of the break). Vertex colour: rgb is baked occlusion, alpha is sqrt(lamp light).
Material names: `cut`, `bulkhead`, `int_deck`, `int_wall`, `int_white`, `int_wood`, `boiler`, `engine`, `pipe`, `cargo`, `coal`,
`brass`, `torn`.

## Build

`npm run assets` rebuilds everything from the Python sources in headless Blender and compresses it with
`gltf-transform` (meshopt, 16-bit positions). Built files are committed, so visitors and contributors do not need Blender.
