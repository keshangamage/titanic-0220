# The forward first-class staircase

Research notes for the walkable room `staircase`. Compiled 25 December 2026.

| Label | Meaning |
| --- | --- |
| **Documented** | A named source states it, or a dated photograph or plan shows it. |
| **Estimated** | Measured by eye from a plan or photograph, or argued from incomplete evidence. |
| **Illustrative** | Our choice, made so the room is complete. Not evidence. |

Source ids such as [ship] refer to section 11. Text in double quotation marks is copied from the cited page.

## 0. Read this first

**No photograph of Titanic's staircase is known.** The familiar pictures show **Olympic** [tc-stairs], [et-photos]. The Shipbuilder and
the White Star brochure described both ships in one text [ship], [brochure], so the design is well documented and Titanic's own
execution of it is not. Everything below that rests on a photograph is therefore *Documented for Olympic, Estimated for Titanic*.

"Grand staircase" was the brochure's term. The Shipbuilder's heading is "Grand Entrances and Staircases" and its text says "forward main staircase".

## 1. Plan and dimensions

### 1.1 What the sources state

| Item | Value | Tag | Source |
| --- | --- | --- | --- |
| Place | Between the first and second funnels, middle deck to boat deck | Documented | [ship] |
| Size | "over 60ft. in height and 16ft. wide" | Documented | [ship]; the brochure agrees |
| Other published size | 20 ft wide, projecting 17 ft from the bulkhead | Uncited; probably the splayed foot | [wiki] |
| Boat-deck hall | 56 ft wide by 33 ft long, entry vestibules 5 by 6 ft | Documented (secondary, citing Beveridge 2009) | [wiki] |
| Dome | 19 ft by 26 ft | Documented (lettered on a modern plan) | [plan] |
| Lifts | Three, side by side, just forward of the stairs, **entered from their forward side**; A to E deck; cages about 5 ft 4 in by 6 ft by 7 ft high, dark mahogany | Documented | [ship] |
| Boat-deck and A-deck windows | Teak framed, 5 ft 4 in by 30 in | Documented (lettered on the plan) | [plan] |

### 1.2 Which way the flights run

On every level a **central flight** climbs forward to a landing against the wall in front of the lifts. From the landing two
**side flights run athwartships, along that wall,** outward to port and starboard, up to the next deck. The plans show it and the
photographs confirm it: the wall panels beside the clock are cut to the rake of the side flights [plan], [photo-rau].
*Documented.*

The project's cutaway (`tools/blender/interior/stairs.py`) brings the side flights back **aft**. That is wrong and should be corrected
when convenient. At cutaway scale it hardly shows.

### 1.3 Steps

Counted on the Olympic photographs [photo-front], [photo-aft]: **12 risers** in the central flight, counting the landing, and
**7 risers** in each side flight. Wikipedia also gives twelve, counting the landing. 19 risers in a deck height of 2.90 m makes
**0.153 m (6 in)** each. On the plan the side flight is 1.83 m long, which is 6 treads of 0.305 m (1 ft). The two agree.
*Documented for Olympic; the deck heights are Titanic's. Assumed the same on every level.*

The central flight is about 2.4 m wide at the landing and splays to about 5.4 m at the foot, with curved outer balustrades and a
straight balustrade down the middle. The bottom step is one long curve with rounded ends. *Documented (shape), Estimated (metres).*

### 1.4 Positions used in the model

Measured on the plans published by the British Titanic Society [plan], which carry frame numbers (3 ft apart). Error about ±0.1 m on the
boat and A decks and ±0.15 m on B and C.

`x = 0.9144 × frame − 1.476`. The constant puts frame 40, the clock wall, at x = 35.10, where the project's exterior model ends the
entrance house. Frame 40 taken strictly would be 36.6 m, so the exterior house stands about 1.5 m too far aft. The room follows the
exterior, not the frame. *Estimated.*

| Feature | Frames | x (m) | z (m) |
| --- | --- | --- | --- |
| Halls, aft wall to clock wall | 29.35–40 | 25.36–35.10 | ±8.45 boat, ±8.5 A, ±8.3 B |
| Landing | 38.1–40 | 33.35–35.10 | ±1.2 |
| Side flights | 38.1–40 | 33.35–35.10 | 1.2 to 3.05 |
| Central flight, on the centreline | 34.7–38.1 | 30.25–33.35 | |
| Outer newels of the splayed foot | 35.6 | 31.07 | ±2.6 |
| Opening in the boat deck: straight sides | 33.1–38.1 | 28.75–33.35 | ±3.05 |
| Opening: curved after end | 31.2–33.1 | 27.05–28.75 | up to ±2.4 |
| Free columns, boat and A decks | 33.05 and 36.05 | 28.75 and 31.5 | ±6.3 |
| Columns at the curve | 31.5 | 27.34 | ±1.1 |
| Vestibules, after corners, boat and A | 29.35–31.4 | 25.36–27.22 | beyond ±6.3 |
| Lift shafts | 40–42.4 | 35.10–37.30 | ±3.05 |
| Lift lobby, A and B | 42.4–46 | 37.30–40.59 | to ±4.4 |

Floors with sheer, from after to forward wall: boat 28.32–28.42, A 25.42–25.52, B 22.70–22.80, C 19.84–19.94 m above the keel.

## 2. Deck by deck

| Deck | What was there | Tag |
| --- | --- | --- |
| **Boat** | A gallery round the opening, under the dome. Doors to the deck in both after corners. Two passages lead forward beside the lift machinery to the officers' quarters and the Marconi rooms. The plan draws a piano in the forward port corner, sofas, chairs and louvred heaters | Documented [plan], [wiki] |
| **A** | The clock landing. Doors to the promenade; a passage on the starboard side aft to the reading room and lounge | Documented [plan] |
| **B** | Two pairs of doors on each side to the outer entrances, where the gangways came aboard; passages fore and aft to the suites. On Olympic an enclosed promenade ran outside instead | Documented [plan], [ship] |
| **C** | Enquiry office and purser to starboard; corridors fore and aft | Documented [plan], [wiki] |
| **D** | The stairs open straight into the reception room; a candelabrum on the centre post | Documented [ship], [wiki] |
| **E** | A narrower, plainer stair | Documented (secondary) [wiki] |

The day's run was posted "in the companionway" (Woolner) [woolner]. Beveridge, as cited by Wikipedia, puts a framed chart of the North
Atlantic in the A-deck hall; which side is unknown.

## 3. Woodwork

- **Style.** "early English of the time of William and Mary", with oak panelling "simple and dignified in character, but enriched in a
  few places" by carving in the manner of Grinling Gibbons [ship]. *Documented.*
- **The oak was left pale.** In the 1911 photographs the wood is mid to light in tone with the figure of quartered oak plainly visible,
  and the brochure's colour plate shows a honey colour [photo-rau], [plate]. The deep orange-brown of the 1997 film and most replicas is
  not supported. *Documented (tone), Estimated (hue).* Sources disagree on the species: Irish, English and red oak are all claimed, none
  with evidence.
- Olympic's woodwork was painted green in 1932–33 [tc-mean]. That has nothing to do with Titanic.
- **Newels.** Square posts with a sunk panel on each face, each carved with a different drop of fruit and flowers. A newel ends in an urn
  of leaves holding a pineapple [photo-rau]. *Documented for Olympic.*
- **Handrail.** A broad moulded cap over a band of laurel leaves tied with ribbon. *Documented for Olympic.*
- **Columns.** Plain round shafts. Scrolled capitals with a swag on A deck; fuller, leafy ones on the boat deck, where the columns stand on
  the posts of the balustrade [photo-rau], [photo-boat]. *Documented for Olympic.*

## 4. Ironwork

"wrought iron scroll work has been adopted, somewhat after the French style of Louis XIV.", relieved "by occasional touches of bronze in
the form of flowers and foliage" [ship]. Each long panel has an oval medallion with a swirl of leaves under a bow, two garlands falling
from it, paired C-scrolls, smaller ovals at the ends, small rosettes in square frames and a Greek key along the bottom [photo-boat].
*Documented for Olympic.* The bronze reads as bright gilt in the photographs. How bright it was is *Estimated*.

## 5. The clock panel, "Honour and Glory crowning Time"

- The Shipbuilder: a carved panel with "a clock, on either side of which is a female figure, the whole symbolising Honour and Glory
  crowning Time" [ship]. *Documented.*
- Olympic's panel survives at the SeaCity Museum, Southampton, under later cream paint [photo-panel], [wiki]. It shows two winged, draped
  women. The left one writes on a tablet with a foot on a globe; the right one holds a palm. The clock stands on a tapering pedestal
  with a laurel wreath against it. Round it are fruit drops, an egg-and-dart cornice, a shell and scrolls under the arch, and a pair of
  griffins below. Its pilaster capitals have a cherub's head and upside-down volutes. *Documented for Olympic.*
- Its source was a clock by Taunay for a chimneypiece in the Tuileries, designed by Percier and Fontaine [tc-mean], [wiki]. *Documented (secondary).*
- **Was the clock there?** The carver Charles Wilson, as reported in the book *Titanic Voices* and quoted by [tc-mean], remembered that
  there had not been time to set a clock into the panel before the ship left Belfast, and that a mirror was put in until it came.
  One man's memory, published long after. No source shows that the clock was fitted at Southampton and none shows that it was not. A
  notice in the old Southampton museum said it never was, according to a visitor [et-photos]. We show the clock. *Estimated.*
- The clocks were electric slave dials of the Magneta system, moving once a minute, driven from master clocks near the bridge [wiki]. *Documented (secondary).*
- Size: about 1.5 m by 2.65 m, its foot 0.8 m above the landing. *Estimated from the photographs and the deck height.*

The lower landings had **oil paintings** in place of the clock. Olympic's were mostly Italian landscapes, with a flower piece at D deck
[et-paint]. Titanic's subjects are unknown. *Documented (that there were pictures), Illustrative (ours).*

## 6. The cherub

A winged bronze boy with a cornucopia torch and a flame-shaped glass shade stood on the centre newel at the foot of the A-deck flight.
On the forward stair he raised his **left** arm; on the after stair, his right [tc-cherub], [photo-front]. The model was a child by Pierre
Granier at the Water Parterre, Versailles [tc-cherub]. The bronze **base** of Titanic's forward cherub has been recovered; the figure has
not. The smaller cherub raised in 1987 came from the after stairs [tc-cherub]. *Documented (secondary).* Similar lamps on B and C are
only conjecture [wiki], [et-b]; we leave those posts bare.

## 7. The dome and the lights

- An oval of iron and glass, white rather than coloured, over a plaster cornice with dentils and a carved oak band. The ribs carry
  alternating ovals and notched rectangles with small circles, leafy arches above and a stepped border below [photo-aft], [photo-boat].
  *Documented for Olympic.* A housing with skylights stood over it.
- **The chandelier is disputed.** I found no photograph of it in either forward dome. Bill Sauder describes an "enormous" chandelier in the crown,
  covering an opening that was part of the ventilation [et-dome]. A Britannic drawing shows a large bowl there [photo-brit].
  *Estimated.*
- **Lamps behind the glass are disputed too.** Sauder's guess was "no": the chandelier lit the glass from the front. Others in the same
  discussion, reporting Ken Marschall, believed that small lamps round the base kept the dome from looking black [et-dome].
  *Estimated.* We light the glass mainly from the chandelier, with a weak ring of lamps at the base.
- **Ceiling lamps.** Bowls of glass beads in gilt rims on A and boat decks, cut-glass bowls elsewhere [photo-boat], [wiki]. Fittings were made by
  Perry and Company of London [et-perry]. *Documented for Olympic; beaded fittings of this kind were identified on the wreck, per [wiki].*
- **Strength.** Lamps on board were of 16 to 100 candle power, mostly tantalum, warm in colour. An emergency circuit fed 500 lamps, among them
  lamps "near stairways" [elec]. *Documented.*

## 8. Floor, treads and furniture

- **Floor.** Linoleum "parquet" tiles, thick and coloured right through [et-lino], pale with star-shaped dark medallions and a dark line that follows
  the foot of the stairs [photo-front], [plate]. The plates show near-white and black; the exact colours are *Estimated*. The popular claim that
  linoleum was a costly novelty is wrong: Sauder quotes an 1895 catalogue in which it is among the cheaper floor coverings [et-lino].
- **Treads.** Pale linoleum with a brass strip, screwed on, at each edge; oak risers [photo-front]. No stair carpet appears. *Documented for Olympic.*
- **Furniture.** Sofas and armchairs in blue in the brochure plate, wicker chairs, rugs in some later views, an upright piano on the boat deck
  [plate], [photo-piano]. Palms are mentioned but I saw none in the forward halls. *Documented for Olympic; positions from the plan.*

## 9. How Titanic's differed from Olympic's

| Difference | Tag |
| --- | --- |
| The outer entrances on B deck, where Olympic had a promenade | Documented [plan] |
| No row of small ports in the sides of the housing over the dome; Olympic had them | Documented (specialist) [et-dome] |
| Carving done afresh by hand, so no figure or fruit drop was quite the same | Estimated [tc-mean] |
| Forward half of the A-deck promenade glazed, so the hall doors opened into shelter | Documented, `ship-geometry.md` section 8 |

## 10. That night

| Ship time | What happened here | Tag, source |
| --- | --- | --- |
| Just after 11:40 | Peuchen, on his way up, met a friend at the "grand stairway" who said "Why, we have struck an iceberg." | Documented [peuchen] |
| Soon after | Gracie saw Ismay hurrying up the stairs; at the foot Clinch Smith showed him a piece of ice, "flat like my watch" | Documented [gracie] |
| About midnight | The Thayers came in to the A-deck "hallway or lounge". Andrews told them "he did not give the ship much over an hour to live" | Documented, written in 1940 [thayer] |
| After midnight | Mrs Warren, at the foot of the stairs on D deck, saw Andrews rush up past her without answering | Documented [gracie] |
| About 12:15 on | People put on lifebelts, stewards helping. "Now only pale faces, each form strapped about with those white bars" (Elizabeth Shutes) | Documented [gracie] |
| Loading of the boats | Stewards passed men from the forward quarters through an emergency door on E deck and "right up the saloon companion leading to the top deck" (Pearcey) | Documented [pearcey] |
| About 12:45 | Jack Thayer parted from his mother "at the head of the stairs on 'A' deck" | Documented [thayer] |
| Loading of the boats | "By that time the water was coming to the foot of the companion" on E deck (Johnson). No clock time | Documented [johnson] |
| After 2:00 | Gracie, on the boat deck to starboard: "there arose before us from the decks below, a mass of humanity several lines deep". That they came up these stairs is likely, but he does not say so | Documented; route Estimated [gracie] |

**The band.** Steward Edward Brown said they played "Right on the forward companion on the very top - on the boat deck forward companion", and that
he did not remember hearing them stop [brown]. That is this gallery, or just outside its doors. Thayer heard them earlier in the A-deck lounge and saw them
later in life preservers [thayer]. Nobody who was near them at the end described it, so when they stopped, and where, is unknown. Gracie knew
no tune but said they "were cheerful and were not hymns" [gracie].

**Light.** The lamps burned almost to the end. Thayer remembered "quite a ruddy glare, but it was a murky light" at about 2:15 [thayer].

**Water.** No survivor described it coming up these stairs above E deck. On the project's trim curve (`flooding.md` section 5.2) the sea, ignoring list,
stands level with the floors here at these times. *Estimated*, ±5 minutes or more:

| E | D | C | B | A | Boat |
| --- | --- | --- | --- | --- | --- |
| 12:30–12:44 | 1:36–1:47 | 2:04–2:08 | 2:12–2:14 | 2:15–2:16 | about 2:17 |

E deck agrees with Johnson. Water inside could lag the sea outside, or arrive earlier along a passage.

**The wreck.** The stairs are gone; an open shaft remains, with columns, beams and some ceiling fittings in the halls round it [wiki]. Whether the staircase
floated out, broke up or was eaten away is argued. A specialist who has handled an Olympic balustrade points out that no iron panels have
been found at the bottom of the shaft [et-destr]. James Cameron's flooded film set broke free and floated, which is suggestive, not proof. *Disputed.*

## 11. Sources

| Id | Title | Institution or author | URL |
| --- | --- | --- | --- |
| ship | The Shipbuilder, 1911 special number: passenger accommodation | Encyclopedia Titanica (transcription) | https://www.encyclopedia-titanica.org/passenger-accommodation.html |
| brochure | White Star Line brochure, Olympic and Titanic, 1911 | GG Archives | https://www.ggarchives.com/OT/Titanic/25-ImageLibrary/Topic-ShipsInterior.html |
| plan | Titanic deck plans: boat, A, B and C decks | British Titanic Society | https://britishtitanicsociety.com/titanic-deck-plans/ |
| ship-plan | The Shipbuilder, plates 3 and 4 | GG Archives | https://www.ggarchives.com/OT/Titanic/25-ImageLibrary/TheShipbuilder-10-Design-SpecialPlates.html |
| photo-rau | Grand Staircase aboard the RMS Olympic (William H. Rau, 1911) | Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Grand_Staircase_aboard_the_RMS_Olympic_(William_H._Rau_1911).jpg |
| photo-front | Olympic First Class Staircase | Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Olympic_First_Class_Staircase.jpg |
| photo-boat | Olympic's 1st Class Grand Staircase, Boat Deck Level | Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Olympic%27s_1st_Class_Grand_Staircase_Boat_Deck_Level.jpg |
| photo-aft | Olympic 1st Class Aft Staircase, A Deck Level | Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Olympic_1st_Class_Aft_Staircase_ADeck_Level.jpg |
| photo-panel | RMS Olympic, Honour and Glory Crowning Time | Wikimedia Commons | https://commons.wikimedia.org/wiki/File:RMS_Olympic_Honour_and_Glory_Crowning_Time.JPG |
| photo-piano | Olympic staircase piano | Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Olympic_StaircasePiano.jpg |
| photo-brit | Britannic's Grand Staircase, drawing | Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Britannic%27s_Grand_Staircase_Drawing_Conception.jpg |
| plate | Olympic & Titanic Grand Staircase, colour plate | Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Olympic_%26_Titanic_Grand_Staircase.jpg |
| wiki | Grand Staircase of the Titanic (cites Beveridge 2009, Lynch and Marschall 2003, Halpern) | Wikipedia | https://en.wikipedia.org/wiki/Grand_Staircase_of_the_Titanic |
| et-dome | Inside the protective covering above the grand staircase domes (Bill Sauder and others) | Encyclopedia Titanica forum | https://www.encyclopedia-titanica.org/community/threads/inside-the-protective-covering-above-the-grand-staircase-domes.17782/ |
| et-perry | Crystal chandelier over grand staircase (Bill Sauder) | Encyclopedia Titanica forum | https://www.encyclopedia-titanica.org/community/threads/crytal-chandelier-over-grand-staircase.16936/ |
| et-lino | Linoleum (Bill Sauder) | Encyclopedia Titanica forum | https://www.encyclopedia-titanica.org/community/threads/linoleum.4990/ |
| et-paint | Paintings | Encyclopedia Titanica forum | https://www.encyclopedia-titanica.org/community/threads/paintings.4987/ |
| et-b | Grand Staircase (posts on B and C decks) | Encyclopedia Titanica forum | https://www.encyclopedia-titanica.org/community/threads/grand-staircase.16937/ |
| et-photos | Grand staircase of Titanic? or Olympic? | Encyclopedia Titanica forum | https://www.encyclopedia-titanica.org/community/threads/grand-staircase-of-titanic-or-olympic.10132/page-2 |
| et-destr | Destruction of the Grand Staircase | Encyclopedia Titanica forum | https://www.encyclopedia-titanica.org/community/threads/destruction-of-the-grand-staircase.9404/ |
| tc-mean | What Does It Mean? (Alan St. George) | titanicclock.com | https://www.titanicclock.com/single-post/2018/01/03/what-does-it-mean |
| tc-stairs | The Grand Staircase | titanicclock.com | https://www.titanicclock.com/the-grand-staircase |
| tc-cherub | The Titanic Cherub | titanicclock.com | https://www.titanicclock.com/the-titanic-cherub |
| elec | British report: electrical installation | Titanic Inquiry Project | https://www.titanicinquiry.org/BOTInq/BOTReport/botRepElec.php |
| brown | Edward Brown, steward, day 9, Q. 10589–10593 | Titanic Inquiry Project | https://www.titanicinquiry.org/BOTInq/BOTInq09Brown01.php |
| pearcey | Albert Pearcey, pantry steward, day 9, Q. 10356–10377 | Titanic Inquiry Project | https://www.titanicinquiry.org/BOTInq/BOTInq09Pearcey01.php |
| johnson | James Johnson, steward, day 4, Q. 3400–3432 | Titanic Inquiry Project | https://www.titanicinquiry.org/BOTInq/BOTInq04Johnson01.php |
| peuchen | Arthur Peuchen, passenger, US day 4 | Titanic Inquiry Project | https://www.titanicinquiry.org/USInq/AmInq04Peuchen01.php |
| woolner | Hugh Woolner, passenger, US day 10 | Titanic Inquiry Project | https://www.titanicinquiry.org/USInq/AmInq10Woolner03.php |
| gracie | The Truth About the Titanic (Archibald Gracie, 1913), with the accounts of Mrs Warren and Miss Shutes | Project Gutenberg | https://www.gutenberg.org/cache/epub/67584/pg67584-images.html |
| thayer | The Sinking of the S.S. Titanic (John B. Thayer, 1940) | titanicarchive.org | https://titanicarchive.org/collections/documents/john-jack-borland-thayer/the-sinking-of-the-ss-titanic |

## 12. Unknown, or not checked

- Any view of Titanic's own staircase, and so any small difference from Olympic's.
- Whether the clock was in its panel, and which paintings hung on the lower landings.
- The chandelier's form, and whether lamps burned behind the dome.
- True colours of the oak, floor and gilding. The evidence is black-and-white photographs and one printed colour plate.
- Beveridge's *The Ship Magnificent*, the standard work, was not available. It is cited only through others.
- Ken Marschall's 2001 wreck report could not be opened. Statements about surviving fittings rest on [wiki].
- Forum posts by specialists are informed opinion, not primary evidence.
