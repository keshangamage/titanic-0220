# Walkable rooms contract

Three places the visitor can walk through at eye level: the **bridge**, the **wireless room** and the **grand
staircase**. Everything here sits in the ship frame of `docs/ASSET-CONTRACT.md` (metres, +x bow, +y up from the keel,
+z starboard), so the rooms tilt, flood and go dark on the same clock as the ship.

| id | Covers |
| --- | --- |
| `bridge` | Navigating bridge, wheelhouse, both wings and wing cabs. The real sea, sky and foredeck stay visible |
| `wireless` | Marconi operating room, with the silent room and the operators' cabin |
| `staircase` | Forward first-class staircase and its halls: boat deck, A deck, B deck, and the flight on down to C |

## Files

| File | Written by | Contents |
| --- | --- | --- |
| `docs/research/room-<id>.md` | research | Findings with evidence tags, measurements, sources, what is unknown |
| `tools/blender/rooms/<id>.py` (or a package `<id>/`) | modelling | The model, in Python. Rebuilds from nothing |
| `tools/blender/rooms/common.py` | shared | Materials, solids, light bake, export. Do not fork it |
| `public/assets/rooms/<id>.glb` | build | Geometry, meshopt compressed. At most 300k triangles and 60 primitives. With its two maps at most 8 MB, or 5 MB with the half-size maps a phone loads |
| `public/assets/rooms/<id>-light.webp` | build | Electric light, RGB, 2048² at most |
| `public/assets/rooms/<id>-mask.webp` | build | R openness, G second light, B sky |
| `public/assets/rooms/<id>-light-half.webp`, `-mask-half.webp` | build | The same at half size, for phones and low quality |
| `src/data/rooms/<id>.json` | build | Where one can walk and what there is to see |
| `src/data/rooms/<id>-notes.json` | research | What the visitor reads about each thing |

Rebuild: `tools/build-assets.sh room <id>`.

## The model

- Built to be looked at from **0.5 to 4 m**. Edges that catch light are bevelled (3–8 mm). Panels have real mouldings;
  handrails, turned balusters, wheels and instrument bodies are round enough that no facets show at 1 m.
- Full breadth, and closed: nobody should see out through a crack. Every surface faces the room; walls are not seen
  from behind, so leave their backs out.
- Static geometry is merged by material into one node `static`. Anything that moves is its own node.
- `TEXCOORD_0`: metres, **u along the grain** (or along the run of a carpet or strip), except on a material with an
  image, where it addresses the image.
- Baked light, in one of two ways. Parts with long edges carry `TEXCOORD_1`, a unique place in the light map. Small or
  dense parts (balusters, ironwork, instruments, everything that moves) carry it at their vertices instead:
  `COLOR_0` = light RGB + openness, `COLOR_1` = second light, sky. `common.py` chooses, and writes both.
- No people, and no invented lettering. Lettering that really was there (telegraph dials, name plates) is wanted.

### Material names

`<kind>_<name>`. Colour, roughness and metalness come from the glTF material; the kind adds fine texture in the shader.

| Kind | Meant for |
| --- | --- |
| `wood_` | Varnished or painted timber where the grain shows |
| `paint_` | Enamel and flat paint, plaster |
| `metal_` | Brass, bronze, copper, steel, gilding (metalness 1 for bare metal) |
| `lino_` | Linoleum, tile, marble. Model the pattern as separate pieces in separate materials |
| `cloth_` | Carpet, curtains, upholstery, bedding |
| `leather_`, `paper_`, `rubber_`, `cable_` | As named. `rubber_` also covers ebonite |
| `grating_` | Bare teak, such as deck planks and gratings |
| `glass_` | Clear glass; drawn see-through with a reflection |
| `pane_` | A window onto the night: dark glass that reflects the room |
| `glow_` | Lit by the **main** electric light: lamp glass, a lit dome. Emissive colour gives its hue and strength |
| `glowb_` | The same, on the **second** light |
| `dial_` | Uses `baseColorTexture` (sRGB, at most 1024²), for dials, charts, printed forms, paintings |

Images must be drawn by our own scripts. Never copy a photograph, a game or someone's model into the project.

### Moving nodes

The node origin is the pivot. In the node's own frame **+z points out of the face at the viewer, +y is up (12 o'clock)**
and +x is the viewer's right. Model it in its rest position.

| Node | Rest position | What the app does |
| --- | --- | --- |
| `clock_<n>_hour`, `clock_<n>_minute` | pointing to 12 | Shows the ship's time (`clock_gmt_…` shows Greenwich, `clock_ny_…` New York) |
| `telegraph_<n>_handle`, `telegraph_<n>_pointer` | at STOP | Turns to the order; give the angles in the JSON. A name with `emerg` in it follows the others by 2 s |
| `wheel_<n>` | amidships | Turns with the helm |
| `compass_<n>` | card with north towards the bow | Turns with the heading |
| `key_arm`, `spark` | open; as built | Follows the Morse |

### Light maps

Both maps use `TEXCOORD_1`, no flip, stored as `sqrt(value)` in 8 bits, **lossless** (lossy colour shows as squares on a
plain wall). Vertex light uses the same scales.

- **light**: RGB irradiance from the main electric light with coloured bounces, divided by `light.scale` in the JSON, so
  that about 0.5% of texels reach 1.
- **mask** R: openness (ambient occlusion). G: the second light, same way, with `light.second`. B: how much open sky is seen.

"Main" is the light believed to have been on that night. "Second" is whatever else the room needs: on the bridge, the lamps
that were kept switched off (the visibility assist turns them on); in the wireless room, the flash of the spark; in the
grand staircase, the lamps behind the dome if they were separate.

## `src/data/rooms/<id>.json`

```jsonc
{
  "id": "bridge",
  "eye": 1.65,                          // eye height above the floor
  "start": { "x": 71, "z": 0, "y": 29.4, "yaw": 0, "pitch": -4 },
  "light": { "scale": 1.0, "second": 1.0 },
  "bounds": [[[x0, x1], [y0, y1], [z0, z1]]],   // boxes that hold the room's air; water is drawn inside them
  "hide": [[[x0, x1], [y0, y1], [z0, z1]]],     // boxes of the exterior model to leave out while inside (bridge only)
  "floors": [                                    // every surface one can stand on; may overlap in plan at other heights
    { "id": "hall", "poly": [[x, z], ...], "y": [y, ...] }   // convex, 3–8 corners, a height for each, flat
  ],
  "blocks": [                                    // solid things: furniture, walls inside a floor, balustrades
    { "poly": [[x, z], ...], "y0": 29.4, "y1": 30.3 }        // convex, vertical sides
  ],
  "things": [                                    // what one can walk up to and read about; 6–10 a room
    { "id": "telegraphs", "at": [x, y, z], "r": 0.4, "stand": { "x": 0, "z": 0, "y": 0, "yaw": 0, "pitch": -20 } }
  ],
  "exits": [ { "id": "corridor", "to": "wireless", "at": [x, y, z], "r": 0.6 } ],
  "lamps": [ { "at": [x, y, z], "r": 0.06, "power": 1 } ],     // visible bulbs, for the glow round them
  "telegraphs": { "fwd_port": { "FULL AHEAD": 60, "STOP": 0 } } // degrees, clockwise as seen by the viewer
}
```

- `yaw`: degrees, 0 faces the bow, **positive turns to port**. `pitch`: positive looks up.
- A stair is one sloping floor per flight, meeting the landings at its ends (corners shared, heights equal).
- Floors that touch must share an edge or overlap by at least 0.1 m, or the visitor cannot cross.
- The walker is 0.28 m in radius. Keep every passage at least 0.7 m clear, and every `stand` at least 0.3 m from a block.
- Walls need no block where the floor simply ends.

## `src/data/rooms/<id>-notes.json`

```jsonc
[{ "id": "telegraphs", "title": "Engine order telegraphs", "body": "...", "evidence": "documented",
   "caveat": "...", "sources": [{ "title": "...", "institution": "...", "url": "https://...", "supports": "..." }] }]
```

One entry per thing, plus one called `room` for the place as a whole. `body`: 40–80 words, plain English, about what the
visitor is looking at and what happened here that night. `evidence`: `documented`, `estimated` or `illustrative`, as in the
rest of the project. `caveat`: what we had to guess (Olympic photographs, positions, colours). Quote only words that a named
source prints, and cite it.

## The wreck

Each room exists a second time, as it lies on the sea bed. `tools/blender/rooms/wreck.py` builds it in the same frame as the
room of 1912 (ship frame, metres), so that one can be laid over the other. `wreck_<id>.py` holds the room, `wreck_kit.py` the
plates, rust, silt and corroded copies of 1912 parts, and `wreck_outline.py` the lines.

`src/data/rooms/<id>-wreck.json`, written by the build:

```jsonc
{
  "id": "bridge",
  "start": { "x": 67.75, "z": 1, "y": 30.55, "yaw": 155, "pitch": -9 },   // here y is the height of the EYE
  "roam": [[x0, x1], [y0, y1], [z0, z1]],                                  // the water one can move about in
  "above": { "at": [x, y, z], "to": [x, y, z], "angle": 33 },              // the lamp that hovers overhead
  "things": [ { "id": "wheel", "at": [x, y, z], "r": 0.5, "stand": { ... } } ]
}
```

`public/assets/rooms/<id>-wreck.glb` is one mesh with one material. `COLOR_0` holds, in order: how much open water a point sees,
light thrown back from below, what it is made of (kind × 16 + 8, in the order of `KINDS`), and how near it is to a hanging tip.

`public/assets/rooms/<id>-wreck.bin` starts with the length of a JSON header (uint32), then the header, then
1. the distance from each point of a 0.2 m grid to the nearest solid, in centimetres (uint8, x slowest). It keeps the visitor out
   of the wreck, finds routes, and tells what a tap has hit;
2. the outline of the room in 1912: line segments, two ends of four uint16 each (place between `from` and `to`, and weight).

`src/data/rooms/<id>-wreck-notes.json` is written by hand. It has `room`, `honest` (the one line that is always on the screen),
`things` and `visits`. Beside what a note of 1912 has, each thing has a `fate` (`there`, `fallen`, `raised`, `gone`, `unknown`),
`seen` (year of the last report, left out where there is none), `of` (the things of 1912 it is about) and `stood` (where they stood,
middle and reach, if they are no longer there; at most five). Every thing of 1912 must be in some note's `of`. Write only what
`docs/research/wreck.md` supports, and say so where nothing was found.

Every `stand` needs 0.32 m of clear water around it; the build names those that are nearer. Keep a room under 400,000 triangles.
