# Test report

Sixth release, with the wreck as it lies today, 28 December 2026. The first two tables of frame times are from 27 December; the accounts and the wreck were measured on the 28th.

Tested on one computer: a Mac with an Apple M4 Pro and 24 GB of memory, macOS 27.2.1, Node 20.19.4. The browser was Chrome for Testing 161, run by Playwright 1.66.1 against the production build. Phone results come from Chromium imitating a phone's screen and touch, not from a real phone.

## Results

| Check | Result |
| --- | --- |
| Type check and production build | Pass. The build warns that one script is over 900 kB (345 kB compressed); that is the 3D engine |
| Unit tests (`npm test`) | 235 of 235 pass |
| Browser tests (`npm run test:e2e`) | 80 of 80 pass |
| Fresh copy, following the README | Installs, builds and passes the unit tests |

## Acceptance scenarios

| Scenario from the brief | How it was checked |
| --- | --- |
| The opening shows a four-funnel liner, a readable clock and an obvious first action | Browser test, and by eye |
| 30 seconds at 10× reaches the collision; midnight changes the date; the last frame is 2:20 AM | Browser tests, the first in real time |
| Paused at 12:45 AM, time holds through every view and the open hull | Browser test |
| 1:30 AM back to 11:35 PM leaves the ship intact, dry and quiet | Browser and unit tests |
| Seeking, playing and rewinding to a moment give the same ship, flooding, lights and boats | Unit test comparing the full state |
| Water stays level and inside its compartment while the ship is tilted | Unit test of levels, and by eye |
| Unavailable views explain why | Browser tests, before the first boat and after the breakup |
| At the end the ship is under, playback stops, and replay restores the opening | Browser and unit tests |
| Sound, speed, full screen, keyboard, reduced motion, touch and resizing | Browser tests at 1280×720, 390×844 and sizes between |
| No console errors or missing files | Every browser test fails on either. One steps through the whole night in every view from outside and the open hull |

## The rooms

The bridge, the Marconi rooms and the forward grand staircase, at eye level and on the same clock.

| What was checked | How |
| --- | --- |
| Walking with keys, by dragging and clicking, and with a finger | Browser tests, with a mouse and imitating a phone |
| Every marked object can be walked up to, faced and read about; every door leads on and back | Unit test of all routes; browser test of all objects in each room |
| The clock takes no notice of walking, and walking none of the clock | Browser test |
| Water enters each room at the time the flooding model gives, and the room closes with an explanation | Browser and unit tests, and by eye |
| A visitor on a flooding floor is moved to a dry one, and the rooms are there again on rewind | Browser tests |
| Clocks show ship's, New York and Greenwich time; telegraphs show the orders of the night | Unit tests, and by eye |
| Every note has sources, and quoted words are in them | Unit test; each quotation compared with the inquiry transcripts by hand or script |
| Names of things stay on a phone's screen and off one another | Browser test |
| A room that fails to load leaves the rest working and can be tried again | Browser test |
| Footsteps, wading, telegraph and spark sound in the right rooms only | Unit tests of the mix; nobody has listened |

## Links and the preview picture

| What was checked | How |
| --- | --- |
| Every second of the night, and every view, reads back from a link as it was written | Unit test |
| A copied link opens the same time, room, spot and direction | Browser test: walk, copy, open |
| A link opens paused, offers to play from there or start at 11:35 PM, and leaves the address bar once time moves | Browser test |
| A view under water by then says so; a link that makes no sense opens the front page | Browser tests |
| Copying refused by the browser; a phone’s share sheet, opened and closed | Browser tests with stand-ins for the clipboard and the sheet |
| The preview picture is 1200×630 and 127 KB, and its tags carry the full address when `SITE_URL` is given | Unit test, trial build, and by eye, also cut square and small |
| Nothing runs together at 320×640 | Browser test, and by eye |

Not checked: how the picture looks on any real message or social site. That needs the site to be online.

## Photo mode

| What was checked | How |
| --- | --- |
| Everything but the scene and the photo controls disappears; the clock, view and playing are as they were afterwards | Browser tests |
| The saved file is a JPEG of the size the message says: 3840×2160 at High from a 1280×720 window, about 5 megapixels at most on a phone | Unit test, browser tests, and by eye |
| The picture and its caption match what was framed, in all four shapes | By eye, for the ship, the hull, the staircase and the bridge |
| The caption can be left out | Browser test on the saved picture |
| A phone gets the picture through its share sheet | Browser test with a stand-in for the sheet |
| Five pictures in a row, then playing on | 60 frames a second before and after, on this computer |

A picture takes about half a second here. A weak graphics card may need longer; after 15 seconds the page gives up and says so.

## The rescue map

| What was checked | How |
| --- | --- |
| Reckoned distances agree with the ones the ships reported, within 12 miles for the far ships and 2 for the near ones | Unit test |
| No ship goes faster than she could, crosses land, or turns before she has heard | Unit test |
| Every quotation is in the saved inquiry records, word for word | Script over the downloaded pages |
| Time runs past 2:20 to 4:15 only while the map is open, and back again; dragging, stepping and jumping too | Unit and browser tests |
| Names never cover one another, the panel or the clock | Browser test at one moment, and by eye at a dozen |
| A link such as `?at=3:30&view=map` opens it | Unit and browser tests |
| It works without 3D graphics | Browser test |
| It fits 390 and 320 pixels, and a phone on its side | Browser test, and by eye |
| 60 frames a second while playing, with sound on | Measured |

## The accounts

Sixty-two pieces of evidence from forty-one people, shown at the time and place they speak of.

| What was checked | How |
| --- | --- |
| Every quotation, question and question number is in the transcript, word for word | `tools/check-quotes.mjs`: 158 quotations on 50 pages, all match. With one word and one number changed on purpose, it caught both |
| Each one stands at a time when its view is open, and at a place still above the water | Unit test |
| The time in words agrees with the clock | Unit test |
| At every speed, a card stays long enough to be read, and two never overlap | Unit test |
| Going back brings the same words back | Unit and browser tests |
| Reading one never moves the clock or the visitor; choosing one from the list goes to its time and place | Browser tests, also by touch |
| The mark is in the picture, clear of the open panel | All 62 opened one by one at 1280×720 and 390×844 |
| The card covers no control at five window sizes, and is gone in photo mode | Browser tests |
| One can be hidden, and Settings turns all of them off and remembers it | Browser test |
| `?read=` opens one, and every account reads back from its link | Unit and browser tests |
| Frame time with accounts on and off | The same within 0.1 ms, 6 to 10 ms at 1440×900 and 2×, High |

The mark is missing where the visitor already stands at the spot (the crow’s nest, twice), where the speaker’s boat is out of the picture (Symons), and on the map. At a normal pace a few of those who spoke of the same seconds never get a card; all are in the list.

The sentences around the quotations were written for this project and checked against the same transcripts by hand, not by script.

## The wreck today

The three rooms again, as they lie on the sea bed.

| What was checked | How |
| --- | --- |
| Going from 1912 to today and back, also turned round half way; the clock, speed and pause are as they were | Browser and unit tests, and by eye, frame by frame |
| Space and the arrow keys do nothing to the clock of 1912 while one is at the wreck | Browser test |
| Everything there was to see in 1912 has a note on what became of it, every note has sources, and none quotes anyone | Unit test |
| The line on the screen names the first and last year of the reports and says that this year isn’t known | Unit test |
| What is drawn in lines is only what is no longer in its place, and there are lines at that place | Unit test, and by eye |
| All 30 things can be reached: a clear way to each, and one faces it on arrival | Unit test of the routes; browser test; each glide measured at normal speed, ending within 11 cm in 2 to 6.5 seconds |
| Nobody gets into anything solid, whichever way they push | Unit test of 24 directions a room; browser test |
| Rooms under water by then can be seen today; going back explains why the room is closed | Browser test |
| Links, photo mode, keyboard, reduced motion, and a phone with targets of at least 44 px | Browser tests |
| A wreck that fails to load leaves the room of 1912 on the screen, says so, and can be tried again | Browser test |
| Only deep water is heard there, and nothing of the night | Unit test of the mix; nobody has listened |

Not checked: the drawing against the wreck itself. It follows written reports and one photograph, and no diver has seen it.

## The public site

Checked on 29 December 2026 at <https://titanic-0220.vercel.app>, before the visit counter was added, and on a local copy of the public build with Vercel’s own script.

| Check | Result |
| --- | --- |
| Every file on the site, compared with a build from a fresh copy | All 59 the same |
| The opening, a link to a moment, the staircase, the wreck and the map, at 1280×720 and 390×844 | All open, with no errors and nothing fetched from another host |
| Opening the site by a link | One page view is sent. The moment is left out of the address; anything else in it stays |
| Moving through time, playing, opening the map | No more page views are sent |
| Cookies and stored data from the counter | None |
| A build made anywhere but on Vercel | Holds no counter |

## Speed

Time to draw one frame while playing, with the display's frame limit switched off. A 60 Hz screen allows 16.7 ms. Each cell is the middle value, then the value 95% of frames beat.

| Window | Detail | Opening | Rockets, wide | Lifeboat | Open hull | Breakup |
| --- | --- | --- | --- | --- | --- | --- |
| 1440×900 at 2× | High | 8.4 / 8.9 ms | 7.6 / 8.7 | 8.4 / 8.8 | 6.2 / 7.2 | 8.5 / 8.9 |
| 390×844, drawn at 1.5× | Medium | 2.5 / 3.0 ms | 2.5 / 3.0 | 2.5 / 2.9 | 1.7 / 2.9 | 2.5 / 3.2 |
| 1280×720 at 1× | Low | 2.5 / 3.0 ms | 2.4 / 2.9 | 2.5 / 3.0 | 2.0 / 3.2 | 2.6 / 3.0 |

Inside the rooms, turning on the spot at every marked object:

| Window | Detail | Bridge | Marconi rooms | Staircase |
| --- | --- | --- | --- | --- |
| 1280×720 at 1× | High | 2.7 / 3.6 ms | 1.7 / 2.8 | 2.2 / 2.8 |
| 1280×720 at 2× | Medium | 3.8 / 4.6 ms | 2.5 / 3.1 | 2.5 / 3.0 |
| 390×844 at 2× | Low | 1.4 / 2.9 ms | 2.1 / 2.8 | 1.9 / 2.7 |

In the wreck, in the same way:

| Window | Detail | Bridge | Marconi rooms | Staircase |
| --- | --- | --- | --- | --- |
| 1280×720 at 1× | High | 2.5 / 3.5 ms | 2.5 / 3.7 | 2.6 / 3.7 |
| 1280×720 at 2× | Medium | 3.5 / 3.9 ms | 3.5 / 3.8 | 3.5 / 3.8 |
| 390×844 at 2× | Low | 0.7 / 2.6 ms | 0.6 / 2.6 | 0.7 / 2.6 |

A room opens in 0.6 to 1.1 seconds from this computer's own disk, and a wreck opened from outside, together with its room, in 0.9 to 1.6. The wreck adds 1.8 MB for the bridge, 1.4 for the Marconi rooms and 4.0 for the staircase, fetched when **Today** is chosen or pointed at. Over a network its download comes on top: 4.9 MB for the bridge, 6.0 for the Marconi rooms and 7.1 for the staircase, or 3.2, 3.6 and 5.1 MB on a phone. Each is fetched when the room is first entered.

The site is 7.5 MB without the rooms. The rooms add 20 MB, in two sizes, and the wreck 7 MB, of which a visitor downloads only what the rooms they enter need.

Only this machine was measured. Detail adjusts itself if frames are slow, and can be set by hand in Settings.

## Not verified

- **Sound by ear.** Automated checks confirm that the right sounds start, stop, mix and stay within level, in the rooms and the wreck too. No person has listened to it.
- **Safari and Firefox.**
- **Real phones and tablets**, and any computer other than the one above.
- **Screen readers.** The tests find controls by their accessible names and roles, but no screen reader was run.

## Known limits

- The browser console shows one deprecation warning, about `THREE.Clock`. It comes from React Three Fiber and has no effect.
- `npm audit` lists four moderate advisories, all in the tool that compresses the 3D models. It is used only when rebuilding them and is not part of the site.
