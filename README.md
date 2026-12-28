# 02:20 — Titanic’s Final Hours

An interactive 3D reconstruction of RMS Titanic’s last hours, from 11:35 PM on 14 April 1912 to 2:20 AM on 15 April. Watch from outside, walk about the bridge, the wireless rooms and the grand staircase, move freely through time in both directions, and open the hull to follow the water.

It runs entirely in the browser. There is no server, account, tracking or outside request: every model, font and sound is local or generated on the spot.

## Run it

You need [Node.js](https://nodejs.org) 20.19 or newer.

```bash
npm install
npm run dev
```

Then open <http://localhost:5220>.

To run the production build:

```bash
npm run build
npm run preview
```

Then open <http://localhost:4220>. The finished site is the `dist` folder. It uses relative paths, so it can be copied to any static host, including a subfolder. It must be served over http; opening `index.html` directly from disk won’t work.

In VS Code, open this folder and run **Terminal → Run Task → Start the app**.

## Controls

| Key | Does |
| --- | --- |
| Space | Play or pause |
| ← → | Back or forward 10 seconds (1 with Shift) |
| 1 – 8 | Cinematic, Orbit, Bridge, Crow’s nest, Lifeboat, Underwater, Wireless room, Grand staircase |
| W A S D, ↑ ↓ | Walk, in a room. Q and E turn, Shift hurries |
| X | Open or close the hull |
| R | Reset the view |
| L | Copy a link to this moment |
| M | Sound on or off |
| F | Full screen |
| Esc | Close a panel, then the hull |

Drag to look around or orbit, scroll or pinch to zoom, and drag with two fingers or Shift to slide along the ship. With the hull open, choose a compartment to read what it was for and how water reached it.

**Walking.** In the bridge, the wireless rooms and the staircase, drag to look around and click or tap the floor to walk there. The small rings mark things to walk up to and read about, and **What’s here** lists them all. Doors lead from one room to the next. The rooms share the ship’s clock: the floor tilts with her, the lamps fail when hers did, and the sea comes in.

**Final minutes** stretches the last twenty minutes across the timeline. **Visibility assist** (the eye) brightens the picture for dim screens. **Settings** has captions, reduced motion and detail.

## Links to a moment

The link button (or L) copies an address that opens the same moment, in the same view, looking the same way. On a phone it opens the share sheet. The clock is paused when the link opens.

You can also type one:

| Part | Holds | Example |
| --- | --- | --- |
| `at` | Ship time, from 11:35 to 2:20 | `?at=2:16` or `?at=2:16:20` |
| `view` | `cinematic`, `orbit`, `bridge`, `crowsnest`, `lifeboat`, `underwater`, `wireless`, `staircase` or `hull` | `?at=2:16&view=staircase` |
| `look` | Where you stood and which way you faced. Written by the button, and optional | |

If a view isn’t open at that time, such as a room already under water, the page says why and shows Cinematic. The moment leaves the address bar once time or the view moves on.

## Put it online

Copy `dist` to any static host. The picture shown where a link is posted (`public/preview.jpg`) needs the site’s full address, so build with it:

```bash
SITE_URL=https://your.address npm run build
```

Vercel, Netlify and Cloudflare Pages give the address themselves. To take the picture again, start the app and run `node tools/share-image.mjs`. Every link shows the same picture, whichever moment it holds.

## How it works

One clock holds a single number: seconds since 11:35 PM. `getSceneState(seconds)` is a pure function that turns it into everything you see and hear, so playing, seeking and rewinding to a moment always give the same moment.

| Folder | Contents |
| --- | --- |
| `src/simulation/` | Clock, keyframes, the ship’s attitude and path, and `getSceneState` |
| `src/data/` | Events, compartments, boats, rockets and wireless, each with evidence and sources |
| `src/scene/` | Ship, sea, sky, iceberg, boats, smoke, cutaway and post-processing |
| `src/cameras/` | The views, the cutaway view and when each is available |
| `src/rooms/` | Walking: where one can stand, routes, room light and materials, clocks, telegraphs and helm |
| `src/ui/` | Timeline, clock, panels, settings, captions and the text version |
| `src/audio/` | Synthesised sound, cues and captions |
| `tools/blender/` | Python that builds the ship and her interior in Blender |
| `docs/research/` | Research notes behind the shape, timing, flooding and lighting |
| `tests/` | Unit tests and browser tests |

To change **when** something happens, edit `src/data/`. Trim, list, speed and lights are keyframes in `src/data/motion.ts`.

## Test it

```bash
npm test                          # clock, scene, history and sound
npx playwright install chromium   # once
npm run build && npm run test:e2e # the production build in a real browser
```

Results of the last full run are in [docs/TEST-REPORT.md](docs/TEST-REPORT.md).

## Rebuild the models

You only need this if you change the Python in `tools/blender`. It needs [Blender](https://www.blender.org) 5 (set `BLENDER` to its path if it isn’t in `/Applications`).

```bash
npm run assets                             # everything
tools/build-assets.sh room staircase       # one room: bridge, wireless or staircase
```

How a model plugs into the app is described in [docs/ASSET-CONTRACT.md](docs/ASSET-CONTRACT.md) and, for the rooms, [docs/ROOMS-CONTRACT.md](docs/ROOMS-CONTRACT.md).

## What is certain and what isn’t

The **Sources** panel in the app explains this in full. In short:

- **Documented:** the ship’s main dimensions and layout, the order of events, and what witnesses reported.
- **Estimated:** boat and rocket times, trim and list between reported moments, the iceberg’s shape, the breakup, and paint colours.
- **Illustrative:** water levels inside the hull, damage outlines, underwater visibility, camera paths and sound.

## Credits

See [docs/CREDITS.md](docs/CREDITS.md). The models, sounds, text and code are original to this project. Published plans were used for measurements only; no drawing or photograph is included.
