# 02:20 — Titanic’s Final Hours

An interactive 3D reconstruction of RMS Titanic’s last hours, from 11:35 PM on 14 April 1912 to 2:20 AM on 15 April. Watch from outside, walk about the bridge, the wireless rooms and the grand staircase, move freely through time in both directions, and open the hull to follow the water. In each room you can switch between 1912 and the wreck as divers have reported it. A map shows the ships that heard her calls, and Carpathia’s race to reach her. As the night goes on, survivors say what they saw, in the words they gave to the inquiries of 1912.

It runs entirely in the browser. There is no server of its own, no account and no outside request: every model, font and sound is local or generated on the spot.

The public site, <https://titanic-0220.vercel.app>, counts visits with [Vercel Web Analytics](https://vercel.com/docs/analytics/privacy-policy). It records the page, the site a visitor came from, their rough location, and their device and browser, with no third-party cookies. The moment held in a link is left out. A build made anywhere but on Vercel counts nothing.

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
| N | In a room: 1912, or the wreck today |
| O | At the wreck: lay the outline of 1912 over it |
| X | Open or close the hull |
| C | Open or close the rescue map |
| P | Photo mode |
| T | What people said |
| R | Reset the view, or the map |
| L | Copy a link to this moment |
| M | Sound on or off |
| F | Full screen |
| Esc | Close a panel, photo mode, the map or the hull, or leave the wreck |

Drag to look around or orbit, scroll or pinch to zoom, and drag with two fingers or Shift to slide along the ship. With the hull open, choose a compartment to read what it was for and how water reached it.

**Walking.** In the bridge, the wireless rooms and the staircase, drag to look around and click or tap the floor to walk there. The small rings mark things to walk up to and read about, and **What’s here** lists them all. Doors lead from one room to the next. The rooms share the ship’s clock: the floor tilts with her, the lamps fail when hers did, and the sea comes in.

**The wreck today.** In any of the three rooms, choose **Today** at the top and the same room is shown as it lies 3,800 metres down. The clock of 1912 waits. Drag to look around, and click, tap or use W A S D to drift. Each thing says what became of it: still there, fallen, brought up, gone or not known, with the year of the last report. What is gone is drawn in lines where it stood, and **1912 outline** draws the whole room that way. The strip of years shows who has looked, and since when nobody has. The picture is our own drawing from those reports, and the page says so.

**Rescue map.** Every ship whose place that night is known, on the same clock as everything else. Titanic calls, ships answer and turn, and Carpathia closes in. The main clock stops at 2:20 AM, but on the map time goes on to 4:15, when the first lifeboat reached Carpathia. Drag and zoom it like any map. Choose a ship to read what she did, or **List** to see them all in words. On a phone it is the map button beside **Inside the hull**.

**Accounts.** Sixty-two short pieces of testimony from forty-one people, taken from the two official inquiries of 1912. Each appears when the clock reaches its moment, with a mark on the place where the speaker was. Choose one to read more, with a link to the transcript. **Accounts** lists them all, and choosing one there goes to its time and place. On a phone the list is under **Events**. Settings turns the cards off.

**Photo mode.** The camera button (or P) clears everything away but the scene. Choose a shape, keep or drop the caption, and save a picture much sharper than the screen: 3840 × 2160 on a good computer, smaller on a phone or at lower detail. You can still look around, change view and play. The controls fade after four seconds and come back when you move.

**Final minutes** stretches the last twenty minutes across the timeline. **Visibility assist** (the eye) brightens the picture for dim screens. **Settings** has captions, reduced motion and detail.

## Links to a moment

The link button (or L) copies an address that opens the same moment, in the same view, looking the same way. On a phone it opens the share sheet. The clock is paused when the link opens.

You can also type one:

| Part | Holds | Example |
| --- | --- | --- |
| `at` | Ship time, from 11:35 to 2:20, or to 4:15 on the map. Or `today`, for a room in the wreck | `?at=2:16`, `?at=2:16:20` or `?at=today&view=bridge` |
| `view` | `cinematic`, `orbit`, `bridge`, `crowsnest`, `lifeboat`, `underwater`, `wireless`, `staircase`, `hull` or `map` | `?at=2:16&view=staircase` |
| `look` | Where you stood and which way you faced. Written by the button, and optional | |
| `read` | One person’s account. On its own it also sets the time and the place | `?read=boxhall-berg` |

If a view isn’t open at that time, such as a room already under water, the page says why and shows Cinematic. The moment leaves the address bar once time or the view moves on.

## Put it online

Copy `dist` to any static host. The picture shown where a link is posted (`public/preview.jpg`) needs the site’s full address, so build with it:

```bash
SITE_URL=https://your.address npm run build
```

Vercel, Netlify and Cloudflare Pages give the address themselves. The public site is built by Vercel from the `main` branch on GitHub, so every push to `main` updates it. To take the picture again, start the app and run `node tools/share-image.mjs`. Every link shows the same picture, whichever moment it holds.

## How it works

One clock holds a single number: seconds since 11:35 PM. `getSceneState(seconds)` is a pure function that turns it into everything you see and hear, so playing, seeking and rewinding to a moment always give the same moment.

| Folder | Contents |
| --- | --- |
| `src/simulation/` | Clock, keyframes, the ship’s attitude and path, and `getSceneState` |
| `src/data/` | Events, compartments, boats, rockets, wireless and accounts, each with evidence and sources |
| `src/scene/` | Ship, sea, sky, iceberg, boats, smoke, cutaway and post-processing |
| `src/cameras/` | The views, the cutaway view and when each is available |
| `src/rooms/` | Walking: where one can stand, routes, room light and materials, clocks, telegraphs and helm |
| `src/wreck/` | The rooms in the wreck: drifting, the light of the lamps, and the way between 1912 and today |
| `src/map/` | The other ships: tracks, messages, coast, the chart, and its clock after 2:20 |
| `src/accounts/` | Which account is on screen, and where to look from |
| `src/photo/` | Taking, captioning and saving a picture |
| `src/ui/` | Timeline, clock, panels, settings, captions and the text version |
| `src/audio/` | Synthesised sound, cues and captions |
| `tools/blender/` | Python that builds the ship and her interior in Blender |
| `docs/research/` | Research notes behind the shape, timing, flooding, lighting, rescue, accounts and the wreck |
| `tests/` | Unit tests and browser tests |

To add or change an **account**, edit `src/data/accounts.ts`, then run `node tools/check-quotes.mjs`. It compares every quotation with the transcript, word for word, and needs the internet.

To change **when** something happens, edit `src/data/`, or `src/map/ships.ts` for the other ships. Trim, list, speed and lights are keyframes in `src/data/motion.ts`.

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
tools/build-assets.sh wreck staircase      # the same room in the wreck
```

How a model plugs into the app is described in [docs/ASSET-CONTRACT.md](docs/ASSET-CONTRACT.md) and, for the rooms, [docs/ROOMS-CONTRACT.md](docs/ROOMS-CONTRACT.md).

## What is certain and what isn’t

The **Sources** panel in the app explains this in full. In short:

- **Documented:** the ship’s main dimensions and layout, the order of events, and what witnesses reported. Quotations are word for word.
- **Estimated:** boat and rocket times, the minute at which most people spoke or saw something, trim and list between reported moments, where the other ships were, the iceberg’s shape, the breakup, and paint colours.
- **Illustrative:** water levels inside the hull, damage outlines, underwater visibility, the look of the wreck, camera paths and sound.

## Credits

See [docs/CREDITS.md](docs/CREDITS.md). The models, sounds, text and code are original to this project. Published plans were used for measurements only; no drawing or photograph is included.
