# How Titanic flooded, compartment by compartment

Research notes for the "Inside the hull" cutaway. Compiled 25 December 2026.

**How to read the labels**

| Label | Meaning |
| --- | --- |
| **S** | Sourced: the linked source states the number or fact. |
| **D** | Derived: arithmetic on sourced numbers. The working is given. |
| **E** | Estimated: a judgement for the reconstruction. Not a historical fact. |

Source ids such as [R3] refer to the table in section 9. "Q." numbers are question numbers in the British inquiry.

## 0. Frame, datum and time

- **x** is metres forward of midships, where midships is the midpoint **between perpendiculars** (850 ft). This matches
  `tools/blender/hull_lines.py`: stem +130.6, stern −138.46, overall 269.06 m. The Report's compartment lengths add up to
  exactly 850 ft, so they are measured between perpendiculars (D).
- If a model is centred on the overall length instead, **add 3.9 m** to every x (D, from the project's own hull ends).
- **y** is metres above the keel. **Starboard list is positive.** Bow-down pitch is positive.
- Load draught is 34 ft 7 in = 10.54 m (S, [R1]). On the night she was lighter: mean draught about **32 ft 3 in = 9.83 m**
  (S, Halpern's estimate, [H1]). She therefore floated about **0.71 m higher** than the load line (D).
- **"53 ft 3 in to C deck" is not right.** The Report gives **64 ft 9 in (19.74 m)** from top of keel to top of beam at
  the lowest part of the sheer of C deck (S, [R1]). I found no source for 53 ft 3 in.
- Times are ship's time with the collision at 11:40 PM. Witness times are recollections. Treat most as ±5 to ±15 minutes.

Deck heights at the lowest part of the sheer (amidships). D: height above the 34 ft 7 in waterline from [R1], plus 34 ft 7 in.

| Deck | ft above keel | y (m) |
| --- | --- | --- |
| Boat | 92.6 | 28.2 |
| A | 83.1 | 25.3 |
| B | 74.1 | 22.6 |
| C (weather deck in the wells) | 65.1 (Report's direct figure: 64.75) | 19.8 (19.74) |
| D | 54.6 | 16.6 |
| E | 45.6 | 13.9 |
| F | 37.1 | 11.3 |

E and D rise about 13 ft (4 m) at the bow and about 5 ft (1.5 m) at the stern (D, [R1]). G deck is about 7 ft 6 in above
the load waterline at the bow and about level with it at bulkhead D (S, [R1]).

Forward cargo levels in hold 3, measured from the keel (S, Halpern's chart, [H4]): tank top 5 ft, Orlop 24 ft, G 32 ft,
F 40 ft, E 48.5 ft, D 57.5 ft. The Report also gives 24 ft for the mail room floor [R7].

## 1. Bulkheads and compartments

Fifteen transverse watertight bulkheads, lettered A to P with no I, made sixteen compartments (S, [R2]).

### 1.1 Bulkheads

Position (D): distance aft of the forward perpendicular is the running total of the Report's compartment lengths [R2];
x = (425 − distance) × 0.3048. Checked against Halpern's scaled profile [H2]: the seven forward bulkheads agree within
about 1 to 2%. Allow ±0.6 m. Several bulkheads are stepped, so the upper part can stand a few feet from the lower part.

Top heights (E): the deck height above, plus sheer read from Halpern's profile. Allow ±0.4 m.

| BH | ft aft of FP | **x (m)** | x if LOA-centred | Frame | Reaches | Top ft | **Top y (m)** | Watertight doors (S, [R2]) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 46 | **+115.5** | +119.4 | unknown | D watertight; steel to C | ~63 | **~19.2** | none |
| B | 91 | **+101.8** | +105.7 | unknown | D | ~60.5 | **~18.4** | none |
| C | 142 | **+86.3** | +90.2 | unknown | E | ~49 | **~14.9** | 1, between F and E decks |
| D | 193 | **+70.7** | +74.6 | ~78 forward (E) | E | ~47.5 | **~14.5** | 1 at boiler-room level*; 1 between F and E |
| E | 247 | **+54.3** | +58.2 | ~60 forward (E) | E | ~46.5 | **~14.2** | 1 at boiler-room level†; 1 between F and E |
| F | 304 | **+36.9** | +40.8 | ~41 forward (E) | E | ~45.8 | **~14.0** | 1 at boiler-room level†; 2 between F and E |
| G | 361 | **+19.5** | +23.4 | ~22 forward (E) | E | ~45.6 | **~13.9** | 1 at boiler-room level†; 1 between F and E |
| H | 418 | **+2.1** | +6.0 | ~3 forward (E) | E | ~45.6 | **~13.9** | 1 at boiler-room level†; 2 between F and E |
| J | 478 | **−16.2** | −12.3 | 18 aft (S, [B1]; ±1) | E | ~45.6 | **~13.9** | 1 at boiler-room level†; 2 between F and E |
| K | 514 | **−27.1** | −23.2 | 30 aft (S, [B1]) | D | ~54.6 | **~16.6** | 1 at engine-room level; 2 between E and D |
| L | 583 | **−48.2** | −44.3 | ~53 aft (E) | D | ~55 | **~16.8** | 1 at engine-room level; 2 between E and D |
| M | 640 | **−65.5** | −61.6 | ~72 aft (E) | D | ~55.5 | **~16.9** | 1 at engine-room level; 1 between F and E; 2 between E and D |
| N | 703 | **−84.7** | −80.8 | unknown | D | ~56 | **~17.1** | 1 at tunnel level; 1 Orlop–G; 1 between F and E; 2 between E and D |
| O | 757 | **−101.2** | −97.3 | unknown | D | ~57 | **~17.4** | 1 at tunnel level; 1 between E and D |
| P | 814 | **−118.6** | −114.7 | unknown | D | ~58.5 | **~17.8** | none |

\* The Report describes the door at D as doubly protected. † These doors stood at the aft end of a watertight passage about
9 ft long through the coal bunker.

Frames were 3 ft apart amidships [B1] and closer towards the ends, so estimated frame numbers are only offered for D to M.
The frame number for D comes from a search-result extract, not a page I could open.

- The twelve lowest doors, on D to O, could be released together from the bridge. They took 25 to 30 seconds to close
  and also had an automatic float release (S, [R3]).
- The table lists only the engine and boiler space doors as controlled from the bridge (S, [R2]). Doors higher up had to be closed
  by hand: Wheat describes shutting two on F deck (S, [T9]).
- **The decks were not watertight lids.** Only the weather deck and the Orlop deck aft were watertight, apart from small patches
  (S, [R1]; Wilding, Q. 20392, [W2]). The rest were pierced by stairs, hatches, trunks and casings.

### 1.2 Compartments

"Struck" means opened directly by the iceberg. Descriptions are written for use in the app.

| # | Name | Bounds x (m) | Length ft (S) | Struck |
| --- | --- | --- | --- | --- |
| 1 | Forepeak | +129.5 → +115.5 | 46 | **yes** |
| 2 | Hold No. 1 | +115.5 → +101.8 | 45 | **yes** |
| 3 | Hold No. 2 | +101.8 → +86.3 | 51 | **yes** |
| 4 | Hold No. 3 and mail room | +86.3 → +70.7 | 51 | **yes** |
| 5 | Boiler Room 6 | +70.7 → +54.3 | 54 | **yes** |
| 6 | Boiler Room 5 | +54.3 → +36.9 | 57 | **yes, slightly** |
| 7 | Boiler Room 4 | +36.9 → +19.5 | 57 | uncertain |
| 8 | Boiler Room 3 | +19.5 → +2.1 | 57 | no |
| 9 | Boiler Room 2 | +2.1 → −16.2 | 60 | no |
| 10 | Boiler Room 1 | −16.2 → −27.1 | 36 | no |
| 11 | Reciprocating engine room | −27.1 → −48.2 | 69 | no |
| 12 | Turbine engine room | −48.2 → −65.5 | 57 | no |
| 13 | Electric engine (dynamo) room | −65.5 → −84.7 | 63 | no |
| 14 | Shaft tunnels, forward part, and refrigerated cargo | −84.7 → −101.2 | 54 | no |
| 15 | Shaft tunnels, after part, and cargo | −101.2 → −118.6 | 57 | no |
| 16 | After peak | −118.6 → −129.5 and the counter | 36 | no |

Contents: S, [R2] and [R1], unless marked. Floors: tank top about 5 ft 3 in (1.6 m) above the keel for most of the length,
6 ft 6 in (2.0 m) under the reciprocating engines (S, [R3]). Boiler-room plates were about 2½ ft above the tank top (S, [H4]),
so about y = 2.4 m (D).

1. **Forepeak.** A trimming tank at the bottom with small storerooms stacked above it. *"The narrowest space in the ship, right
   behind the stem. Its tank could be filled with sea water to adjust her balance. After the collision, air was heard hissing out
   of the tank as the sea came in, while the storerooms just above were still dry."*
2. **Hold No. 1.** Cargo, with firemen's quarters above. *"General cargo lay at the bottom and firemen slept on the decks above.
   Within minutes the carpenter reported about seven feet of water. By midnight it was coming up around the hatch and driving the
   firemen from their bunks."*
3. **Hold No. 2.** Cargo, the firemen's stair and passage, crew and third-class rooms above. *"Spiral stairs and a narrow passage
   led the firemen from their quarters to the boiler rooms. Soon after the collision a fireman looked down the stairs and saw water rushing
   in from the starboard side."*
4. **Hold No. 3 and mail room.** Coal or cargo, baggage and mail on the Orlop and G decks, the squash racquet court above. *"Postal
   clerks sorted mail here on the way across. Within about half an hour a mail clerk had reported the hold filling, and an officer
   looked down to see mail bags floating and the water rising fast."* (S, Q. 15371–15379, [T8].)
5. **Boiler Room 6.** Four double-ended boilers. *"The forward boiler room. Water burst through the starboard side about two feet
   above the floor plates as the alarm rang. Those who could, escaped through the closing door or up the ladder. Ten minutes later the
   water was about eight feet deep."*
6. **Boiler Room 5.** Five double-ended boilers; swimming bath above. *"The damage ended here, just inside an empty coal bunker.
   Engineers kept the room workable with pumps for about an hour. Then a rush of water came through between the boilers and drove
   the last stokers up the ladder."*
7. **Boiler Room 4.** Five double-ended boilers; Turkish baths above. *"This room looked safe at first. More than an hour after the
   collision water began to rise slowly through the floor. Nobody saw where it came in, and the reason is still debated."*
8. **Boiler Room 3.** Five double-ended boilers; third-class dining saloon above. *"Not touched by the iceberg. It was still dry at
   about 1:20 AM. No surviving witness describes how it flooded."*
9. **Boiler Room 2.** Five double-ended boilers; third-class dining saloon above. *"Not touched by the iceberg, and still dry at
   about 1:20 AM. Boiler Rooms 2, 3 and 5 could supply steam to the
   emergency generators."* (Steam supply: S, [R2].)
10. **Boiler Room 1.** Five single-ended boilers; third-class galley above. *"The shortest boiler room, next to the engines. It was
    dry when the men passed through at about 1:20 AM. The hull later broke in this area."*
11. **Reciprocating engine room.** Two four-cylinder engines driving the outer propellers. *"Two engines, each as tall as a house,
    drove the outer propellers. After the ship stopped, engineers opened the doors here so that they could reach the pumps and
    valves farther forward."*
12. **Turbine engine room.** One low-pressure turbine driving the centre propeller. *"Steam that had passed through the main
    engines did one last job here, turning the centre propeller. There was no water here at about 1:20 AM."*
13. **Electric engine room.** The main electrical machinery, with provisions above. *"The ship's power station. Its generators kept
    the lights burning until about two minutes before the end. Two emergency sets stood higher up, on D deck."*
14. **Forward shaft tunnels.** Propeller shafts below, refrigerated cargo above. *"The propeller shafts ran through long tunnels here,
    beneath cold stores. The iceberg did not touch this part of the ship."*
15. **After shaft tunnels.** Shafts below, cargo above. *"Cargo space over the last stretch of the propeller shafts, with third-class
    rooms above. It rose out of the sea as the bow went down."*
16. **After peak.** A tank and stores under the stern. *"A small tank and storerooms at the very stern. This was the last part of the
    ship above water."*

Label note: the Report's table does not call any compartment "Hold No. 4". Do not print that name on the cutaway.

## 2. The damage

| Item | Value | Status |
| --- | --- | --- |
| Compartments opened | Forepeak, holds 1, 2 and 3, Boiler Room 6, Boiler Room 5 | S, [R5] |
| Side | Starboard | S, [R5] |
| Height | About 10 ft (3 m) above the keel; the Report found none higher | S, [R5] |
| Extent | "About 300 ft" in the Report; "about 200 ft" in Wilding's reasoning | S, [R5], [W2] |
| Extent by geometry | At most about 249 ft: from the forward perpendicular to 2 ft abaft bulkhead E | D |
| Duration | Under 10 seconds | S, [R6] |
| Aft end | Boiler Room 5 bunker, about 2 ft abaft bulkhead E, so x ≈ +53.7 | S for the 2 ft, [T1]; D for x |
| Total area | About 12 sq ft (1.1 m²) | Calculated by Wilding, [W2] |

**Basis of the 12 sq ft.** Wilding did not measure anything. The naval architect took about 16,000 tons of water in about 40 minutes
and a head of about 25 ft and worked back to the opening needed: about 12 sq ft. Spread over 200 ft that is a slit averaging about
three quarters of an inch (S, Q. 20422–20425, [W2]). In a 1915 deposition Wilding gave the range as more than 9 and less than 15 sq ft
(S, [W4]). Halpern re-ran the method and got about 11.7 sq ft, and reports about 9.5 sq ft for Hackett and Bedford's first figure (S, [H5]).

**Why "a continuous 300-foot gash" is wrong**

- Wilding told the inquiry that the opening must have been "in places, that is, not a continuous rip" (S, Q. 20422, [W2]). The myth
  contradicts evidence given in 1912.
- A gash 300 ft long with an area of only 12 sq ft would average about half an inch high (D). A tall gash of that length would have
  let water in far faster than witnesses described.
- Surveys in 1996 and 1998 used low-frequency sound to study the buried bow. Reports describe **six separate thin
  openings** totalling about 12 to 13 sq ft (S, [U1], [U2], [U3]). I could not open the original survey report, so this rests on press
  and institutional accounts.
- The 2025 scan-based study modelled punctures about the size of a sheet of A4 paper along a narrow band. The damage itself lies under
  sediment and is **not visible on the scan** (S, [U4], [U5]).

**Suggested drawing (E):** six short, thin, broken slits at y ≈ 2.7 to 3.5 m, starboard only, none aft of x ≈ +53.5. Label it
"Position and shape are illustrative".

## 3. What witnesses saw

| Compartment | Time given or implied | What was said | Source |
| --- | --- | --- | --- |
| Forepeak | Within ~10 min | Hemming heard hissing, found air driven from the tank's exhaust pipe, and found the storeroom directly above the tank **dry**. | [T2] Q. 17712–17741 |
| Holds 1, 2, 3 | ~10 min | The joiner told Hemming she was making water in 1, 2 and 3 and the racquet court. Second-hand. | [T2] Q. 17736 |
| Hold 1 | ~10 min | The carpenter told Poingdestre there were about 7 ft of water. Second-hand. | [T3] Q. 2817–2825 |
| Hold 1 | ~11:45–11:55 | Symons saw water around the coamings of No. 1 hatch, on G deck. | [T4] Q. 11356–11415 |
| Hold 1 | ~12:00 | Lee saw water in No. 1; firemen were being driven out. | [T5] Q. 2452–2485 |
| Hold 1 | ~20 min or more | Pitman saw water rushing round No. 1 hatch, mostly from starboard. | [T6] Q. 14948–14967 |
| Hold 2, firemen's passage | Soon after; no exact minute | Hendrickson looked down the spiral stair and saw water rushing in from starboard. The Report says 5 min; Halpern prefers 10–15. | [T7] Q. 4847–4876; [R7]; [H2] |
| Hold 2, E deck | ~45 min | A wooden bulkhead burst and Poingdestre was waist-deep on E deck. | [T3] Q. 2842–2865 |
| Hold 3, mail room | ~20–30 min | Boxhall saw water within about 2 ft of G deck, rising rapidly. | [T8] Q. 15370–15380 |
| Hold 3, mail room | ~10–15 min | Wheat saw water just reaching G deck, rising rapidly. | [T9] Q. 10900 onward |
| Hold 3, baggage | ~25 min | Johnson saw water in the baggage room. | [T10] Q. 3380–3400 |
| Hold 3 | ~30 min | Robinson saw water within six steps of E deck. | [T11] Q. 13277–13284 |
| Boiler Room 6 | At once | Barrett: water came through the side about 2 ft above the plates. | [T1] Q. 1868 onward |
| Boiler Room 6 | "Just on ten minutes" | Barrett: about 8 ft above the plates. The Report says 8 ft above the double bottom. The ~5° list may have exaggerated the depth on one side. | [T1] Q. 1935–1937; [R7]; [H2] |
| Boiler Room 6 | ~15 min | Beauchamp: water came over the plates through the bunker door while fires were drawn. **This disagrees with Barrett.** | [T12] Q. 662–683 |
| Boiler Room 5 | From the start | Water entered the forward starboard bunker like a hose. None above the plates. | [T1]; [T13] Q. 1964–1969; [T15] Q. 2255 |
| Boiler Room 5 | ~1:10 AM (range 12:45–1:15) | A rush of water came through the pass between the boilers from the forward end. | [T13] Q. 2036–2062; [T15] Q. 2343–2355 |
| Boiler Room 4 | On return, after ~12:45 | Cavell first saw none. Water then rose **gradually from below** to about a foot above the plates. | [T16] Q. 4245–4267 |
| Boiler Room 4 | ~1:15–1:20 | Dillon: small quantities coming through the floor, forward part; floor only damp. | [T17] Q. 3810–3828 |
| Boiler Rooms 3, 2, 1, engine rooms | ~1:20 | Dillon: no water in any other section. | [T17] Q. 3827; [R8] |
| E deck stair | ~12:45–12:55 | Wheat saw water running down the stair from E to F deck: more than a trickle, less than a stream. | [T9] Q. 10956 onward |

**The Boiler Room 5 rush.** Barrett thought that something holding the water back had given way, but did not stop to look, did not
think it came over the top of the bulkhead, and had "no idea" whether it was the bunker bulkhead (S, Q. 2056–2062, [T13]). Of the
moment the leak was first seen, Barrett said "the watertight bulkhead was not damaged" (S, Q. 2106, [T14]). The Report concluded that the **bunker door** burst because it was weaker
than the bunker's own bulkhead (S, [R8]). Halpern reaches a similar view (S, [H6]). A failure of bulkhead E is possible but unproven.
There had been a coal fire in this bunker, and Barrett said it had left the bulkhead "dinged" (S, Q. 2296–2307, [T15]). Wilding did not think the
fire had made a material difference (S, Q. 20392–20411, [W2]).

**Boiler Room 4.** Halpern's view is a small opening of about 11 sq in and not water coming over the top (S, [H4]). That is one
researcher's calculation. Fireman Threlfall's account puts the order to leave at about 1:20 AM (S, quoted in [F1]).

## 4. Recommended flooding model

> **Label for the app:** "Water levels between eyewitness reports are an interpretation. After about 1:20 AM we have found no
> eyewitness account from the boiler rooms."

### 4.1 Stages

**·** dry or no water reported · **E** water entering · **F** flooding · **S** substantially flooded, level near the sea outside

| Compartment | 11:40 | 11:50 | 12:00 | 12:15 | 12:30 | 12:45 | 1:00 | 1:15 | 1:30 | 1:45 | 2:00 | 2:10 | 2:15 | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 Forepeak | E | F | F | F | F | F | F | S | S | S | S | S | S | Medium |
| 2 Hold 1 | E | F | F | S | S | S | S | S | S | S | S | S | S | High to 12:15 |
| 3 Hold 2 | E | F | F | F | S | S | S | S | S | S | S | S | S | Medium |
| 4 Hold 3, mail | E | F | F | S | S | S | S | S | S | S | S | S | S | High to 12:15 |
| 5 Boiler Room 6 | E | F | F | F | S | S | S | S | S | S | S | S | S | High at 11:50, medium after |
| 6 Boiler Room 5 | E | E | E | E | E | E | E | F | F | S | S | S | S | High to ~1:10, low after |
| 7 Boiler Room 4 | · | · | · | · | · | · | E | E | F | F | S | S | S | Medium to 1:20, low after |
| 8 Boiler Room 3 | · | · | · | · | · | · | · | · | · | E | F | S | S | Dry at 1:20: high. After: low |
| 9 Boiler Room 2 | · | · | · | · | · | · | · | · | · | · | E | F | S | As above |
| 10 Boiler Room 1 | · | · | · | · | · | · | · | · | · | · | · | E | F | As above |
| 11 Reciprocating engines | · | · | · | · | · | · | · | · | · | · | · | · | E | Low |
| 12 Turbine | · | · | · | · | · | · | · | · | · | · | · | · | · | Low |
| 13 Dynamos | · | · | · | · | · | · | · | · | · | · | · | · | · | Medium: lights burned to ~2:17 |
| 14, 15 Tunnels | · | · | · | · | · | · | · | · | · | · | · | · | · | Medium |
| 16 After peak | · | · | · | · | · | · | · | · | · | · | · | · | · | Medium |

After the breakup (~2:17) treat 10 and 11 as open to the sea, and 12 to 16 as flooding quickly from the forward end (E).

Row reasoning:

- **Forepeak.** The tank flooded at once, but the storerooms above were dry. Show water in the tank only until the sea can enter from
  above. The Report puts that at about an hour. The trim curve in section 5 puts C deck at the stem under water nearer 1:25. So the switch
  to S belongs somewhere between 12:40 and 1:25.
- **Holds 1 to 3.** Several independent reports in the first 45 minutes.
- **Boiler Room 6.** Barrett and Beauchamp disagree about the first minutes. The Report has it full to E deck in "about an hour".
- **Boiler Room 5.** E means water **held in the forward starboard bunker**. Draw the main floor dry until about 1:10.
- **Boiler Room 4.** E means a slow rise through the floor plates. A start before 1:00 is possible.
- **Boiler Rooms 3 to 1 and aft.** No witness. Order and timing follow only from the trim and bulkhead heights. A wireless message heard
  at about 1:45 spoke of the engine room flooding, but which space it meant is unknown [H7].

### 4.2 Level anchors

The only points where a source gives a depth. Outside sea level is on the centreline, from the curve in section 5.

| When | Compartment | Inside level y (m) | Sea outside y (m) | Working |
| --- | --- | --- | --- | --- |
| ~11:50 | All struck compartments except BR 5 | ~4.3 (S, [R8]) | 10.8–11.5 | "About 14 ft above the keel" |
| ~11:50 | Hold 1 | ~3.7 (D) | ~11.4 | 7 ft above a tank top at ~5 ft |
| ~11:50 | BR 6 | 4.0–4.8 (D) | ~11.0 | 8 ft above the double bottom, or above the plates |
| ~12:00 | Hold 1 | above G deck, ~12 (E) | ~12.8 | [R8] |
| ~12:00 | Hold 3 | ~9.1 (D) | ~12.2 | 2 ft below G deck, at 32 ft |
| ~12:05–12:10 | Hold 3 | above 9.8 (D) | ~13–14 | Above G deck in 25–30 min |
| ~12:20–12:25 | Hold 2 | ~16.3 (D) | ~15.7 | 3 ft above E deck. Higher than the sea outside on this curve, so the time, the depth or the trim is a little out |
| ~12:40 | BR 6 | ~14.2 (D) | ~15.8 | Top of bulkhead E; the Report says "probably" |
| to ~1:10 | BR 5, main floor | dry | — | Barrett |
| ~1:20 | BR 4 | 2.4–2.7 (D) | ~14 | Damp floor (Dillon) to a foot above the plates (Cavell) |

For the `head` value in `src/data/compartments.ts` (share of the outside level reached inside), keys can be fixed at these anchors.
Between them, use display bands: **E** 0–0.15, **F** 0.15–0.75, **S** 0.75–1. **The bands are renderer settings (E), not evidence. Never show
them as percentages.**

### 4.3 How the water moved aft

1. The five forward compartments filled through the hull openings and pulled the bow down.
2. Bulkheads C to J stopped at E deck. As the bow sank, the sea outside rose past the level of those tops, and the water inside followed.
3. Water also rose through ordinary openings: hatches, the firemen's stair, companionways and trunks. On E deck a long working passage
   on the port side ("Scotland Road") ran past the bulkhead tops. Water could travel along it and run down stairs to F deck. Wheat saw
   this beginning at about 12:45–12:55, before Boiler Room 5 was lost. At about 1:10 Barrett found a little water in the alleyway, coming
   from forward (S, Q. 2348–2352, [T15]).
4. The Report describes the result as water flowing over one bulkhead after another in succession (S, [R9]).

So the bulkheads did not need to collapse. **Water went over and around them.** Picture an ice-cube tray being tilted, but with stairs and
passages joining the cells.

**Earliest possible overtopping (D from E).** The trim at which the *outside* sea reaches each bulkhead top on the centreline. The inside
level lags, so real overflow came later. A list lowers one side by up to 14 m × sin(list): about 1.2 m at 5° and 2.4 m at 10°.

| Bulkhead | C | D | E | F | G | H | J | K |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pitch needed | 2.1° | 2.2° | 2.3° | 2.7° | 3.3° | 4.4° | 6.8° | ~17° |
| Time on the curve | ~12:16 | ~12:17 | ~12:20 | ~12:27 | ~12:57 | ~1:30 | ~2:04 | not before breakup |

**Design margins (S, [R3], [R9]).** She could float with any two adjacent compartments open, and with any three of the first four. The Report found
she would also have stayed afloat with the first four flooded. The first five were fatal.

## 5. Trim, list and sinkage

### 5.1 Published estimates

**Hackett and Bedford (1996, RINA), as reproduced by Halpern [H1].** I did not see the RINA paper itself. Trim is bow-down.

| Condition | Time on Halpern's chart | Draught fwd ft | Draught aft ft | Trim | Water in, long tons | Mean sinkage m (D) |
| --- | --- | --- | --- | --- | --- | --- |
| C0 | 11:40 | 30.75 | 33.75 | −0.20° | 0 | 0 |
| C1 | 11:50 | 39.33 | 29.96 | 0.63° | 3,975 | 0.73 |
| C2 | 12:00 | 47.54 | 25.85 | 1.46° | 7,450 | 1.35 |
| C3 | 12:20 | 61.46 | 19.52 | 2.82° | 14,131 | 2.51 |
| C4 | 12:40 | 78.90 | 12.21 | 4.49° | 23,607 | 4.06 |
| C5 | 1:45 (1:40 in a later chart) | 85.15 | 9.25 | 5.10° | 26,438 | 4.56 |
| C6 | 2:10 | 129.67 | −11.38 | 9.42° | 32,741 | 8.20 |
| C7 | 2:15 | 203.94 | −43.85 | 16.25° | 35,312 | 14.57 |

Halpern found that all of these waterlines cross the original one about **585 ft aft of the forward perpendicular (x ≈ −48.8 m)**. That
makes a simple rule: the ship tips about that point (S, [H1]).

**Halpern, from eyewitness evidence [H2]:** 0° at 11:40, 1° at 12:00, 2° at 12:15, 3° at 12:35, 4° at 1:20, 5° at 1:45, 6° at 2:00, ~7° at 2:05,
8° at 2:10, 10° at 2:15. A 2023 paper gives similar values with 2.6° at 12:25, 3.2° at 12:55 and 5.5° at 1:50 [H3].
**Fitch, Layton and Wormstedt (2026) [F1]:** about 9° at 2:15.

The main disagreement is 12:40. The calculation has Boiler Room 5 already flooded, which contradicts Barrett. **I follow the eyewitness curve.**

**List.** About 5° to starboard within 10 minutes: Hichens read it on the wheelhouse instrument (S, [T18]). It eased to about level between 1:05
and 1:20, then went to port (S, [H3]). About 10° to port at 1:50, from the gap between boat 10 and the rail (S, [H2]). At 2:05 opinion splits:
**10–15°** (Halpern, [H8]) or **8–9°, no more than 10°** (Fitch and others, [F1]). Survivor Jack Thayer said she straightened up just before the
final plunge (S, quoted in [H8]). Halpern explains the starboard list by the firemen's tunnel holding water to starboard; Wilding pointed
to partitions on G deck, and to the E deck passage for the later port list (S, [H2], [W1]).

### 5.2 Recommended curve

All rows **E**. Pitch follows Halpern's eyewitness series. Sinkage at x = 0 is 48.77 × (tan pitch + 0.0035), from the 585 ft pivot and the
0.2° initial stern trim. Interpolate with a monotone cubic.

| Time | `elapsed` s | Pitch ° bow-down | Published range | Roll ° (+ stbd) | Roll range | Sinkage at x = 0, m |
| --- | --- | --- | --- | --- | --- | --- |
| 11:40 | 300 | 0 | −0.2 to 0 | 0 | −2 to 0 | 0 |
| 11:50 | 900 | 0.5 | 0.4–0.7 | +5 | +5 | 0.6 |
| 12:00 | 1500 | 1.0 | 0.9–1.5 | +5 | +4 to +7 | 1.0 |
| 12:15 | 2400 | 2.0 | 1.8–2.5 | +4.5 | +4 to +7 | 1.9 |
| 12:30 | 3300 | 2.8 | 2.6–3.7 | +4 | +3 to +5 | 2.6 |
| 12:45 | 4200 | 3.1 | 3.0–4.5 | +3 | +2 to +4 | 2.8 |
| 1:00 | 5100 | 3.3 | 3.2–4.6 | +2 | 0 to +3 | 3.0 |
| 1:15 | 6000 | 3.8 | 3.7–4.8 | +0.5 | −1 to +2 | 3.4 |
| 1:30 | 6900 | 4.4 | 4.2–4.9 | −2.5 | −4 to 0 | 3.9 |
| 1:45 | 7800 | 5.0 | 5.0–5.1 | −8 | −10 to −4 | 4.4 |
| 2:00 | 8700 | 6.0 | 6–8 | −10 | −13 to −8 | 5.3 |
| 2:10 | 9300 | 8.0 | 8–9.4 | −10 | −15 to −8 | 7.0 |
| 2:15 | 9600 | 10.0 | 9–17 | −8 | −15 to −5 | 8.8 |
| 2:17 | 9720 | 13 | 11–17 at the break | −5 | unknown | 11.4 |
| 2:18 | 9780 | bow section going under, steepening | unknown | easing to 0 | unknown | not defined |
| 2:20 | 9900 | stern gone | — | — | — | — |

At 2:18 the stern section is a separate body: see section 6.

**Datum warning.** Sinkage above starts from the real draught that night (9.83 m). If the model rests at the load draught (10.54 m) at
`elapsed` = 0, subtract **0.7 m** from every sinkage value to put the sea at the right decks. That means starting at −0.7, not 0.

**Sea level on the hull at any x:** y = 10.0 + (x + 48.8) × tan(pitch), centreline, in metres (D). It reproduces the C5 draughts to within 0.2 ft.

| y of the sea (m) at | 11:40 | 12:15 | 12:45 | 1:15 | 1:45 | 2:00 | 2:10 | 2:15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Stem, x = +129.5 | 9.4 | 16.2 | 19.7 | 21.8 | 25.6 | 28.7 | 35.1 | 41.4 |
| Forward well deck, x = +85 | 9.5 | 14.7 | 17.2 | 18.9 | 21.7 | 24.1 | 28.8 | 33.6 |
| Midships, x = 0 | 9.8 | 11.7 | 12.6 | 13.2 | 14.3 | 15.1 | 16.9 | 18.6 |
| After perpendicular, x = −129.5 | 10.3 | 7.2 | 5.6 | 4.6 | 2.9 | 1.5 | −1.3 | −4.2 |

A negative value means the sea is below the keel there: the stern is clear of the water.

### 5.3 Checks against deck features

| Observation | Time | Curve gives | Source |
| --- | --- | --- | --- |
| Second row of ports, well forward, just awash; not yet as far aft as the mast | Boat 1, ~1:05–1:20 | D deck near the bow (~18–21 m) reached ~1:00–1:10 ✓ | [T23] Q. 11490–11498; [H2] |
| Forecastle deck **not** under when boat 13 left | ~1:35–1:40 | Top of stem (~26 m) reached ~1:47 ✓ | [T24] Q. 2541–2547; [T14] Q. 2140–2142 |
| Forward well deck awash | ~1:50 | Well deck (~21 m) reached ~1:35–1:45, a little early | [T19] Q. 16543–16553 |
| Well deck submerged; forecastle head not under when boat C left | ~2:00 | Stem under, after end of the forecastle about awash. Slightly early | [T20] Q. 17683–17694; [T21] |
| Forecastle head just going under | Boat D, ~2:05 (the Report has it still clear at 1:50) | ✓ within about 15 minutes | Bright, via [H2]; [R10] |
| A deck under water, boat D dropped only ~10 ft | ~2:05 | Port side at x ≈ +60 with 10° list: ~25.8 m, against A deck at ~25.9 m ✓ | Lightoller, [T25] Q. 14018–14024 |
| Bridge going under | ~2:12–2:15 | Boat deck at the bridge reached at ~8.8°, ~2:12 ✓ | Lightoller, via [H2] |

The curve may run up to about 10 minutes fast at the well deck and forecastle. It should not be made any steeper before 2:00.

**Note on `src/data/motion.ts` as read on 25 December.** Its provisional `TRIM_KEYS` are ahead of the evidence: 6.4° at 1:45 and 8.2° at 2:00 would put
the whole forecastle under before boats 13 and C left. It reaches 22° at the break, above every published figure (11–17°). The table above
is the recommended replacement.

## 6. The breakup

Everything numerical here is **E** unless marked.

- **It did break at or near the surface.** The 1912 Report said she did not break in two (S, [R10]). Several witnesses said she did, and the
  wreck lies in two main pieces about 600 m apart (S, [U4]). Frank Evans said she parted between the third and fourth funnels (S, [T22]).
  Symons placed it about abeam of the after funnel or a little forward (S, Q. 11517–11521, [T23]).
- **Where.** The Marine Forensics Panel paper argues that failure most likely began in the double bottom at **Frame 25 aft, inside Boiler
  Room 1** (S, [B1]). That is 75 ft aft of midships: **x ≈ −22.9 m** (D). The torn zone is wider: use **x ≈ −14 to −32 m**, from the after end of Boiler
  Room 2 to the forward end of the engine room. A cut at −20 to −23 m is reasonable.
- **Angle.** Low, not 45°. Published values: 11–15° (Roger Long, via [B2]), about 15–17° ([B1], [B3]). Stress peaks at a shallow angle
  and falls as the ship tilts further (S, [B2]).
- **Bottom first or top first?** Unresolved. The Panel favours the bottom; others argue for the top (S, [B3]). Do not animate one as proven.
- **When.** About 2:17–2:18, close to the final failure of the lights (Halpern's chronology, [H7]).

| Time | Stern section | Basis |
| --- | --- | --- |
| ~2:17–2:18 | Hull parts. Lights fail. Bow section leaves, already flooded. | Witnesses, [B2], [H7] |
| ~2:18 | Stern settles back until nearly level. Symons: it "righted itself without the bow". | S, [T23] Q. 11512–11517 |
| ~2:18½–2:19½ | Its open forward end floods and dips; the after end rises steeply. | S for the sequence, [T23], [B2]; E for times |
| ~2:19½–2:20 | It stands close to vertical, then slides under. | Many witnesses, [B2]; maximum angle unknowable, [B1] |

Witnesses put the gap between break and disappearance at 2 to 3 minutes [B2]. The standard 2:20 ending needs it slightly compressed. Say "about".
Any rotation of the stern is reported by some survivors but I did not source an amount. Keep it subtle or leave it out.

## 7. What the app can say

**Safe**

- Sixteen compartments, fifteen bulkheads. The bulkheads reached D deck or E deck, not the top of the hull.
- The watertight doors were closed from the bridge right after the collision.
- Six compartments were opened. The sixth, Boiler Room 5, was only just touched and was held for about an hour.
- She could not float with the first five compartments flooded.
- The total opening was probably only about 12 square feet: a calculation from 1912, supported by later study.
- The openings were narrow and separate.
- As the bow sank, water passed over the tops of bulkheads and through stairs, hatches and passages.
- At about 1:10 AM a rush of water flooded Boiler Room 5. The cause is uncertain.
- At about 1:20 AM the boiler rooms aft of No. 4 were still dry.
- She broke in two at or near the surface shortly before 2:20 AM.

**Avoid**

- "A 300-foot gash."
- "The coal fire sank the ship", or "Bulkhead E collapsed", as facts.
- "The bulkheads were cut short to make room for luxury." I found no support for this in the inquiry evidence I read.
- "Sealed compartments". They were open at the top.
- "Higher bulkheads would have saved her" without qualification. Wilding said raising them to D deck would not have
  been enough, and that C deck might have been, if Boiler Room 4 was intact (S, Q. 20370–20374, [W2]; see also [R11]).
- Percentages, tonnages by compartment, or exact minutes for unseen spaces.
- Using Wilding's flooding diagrams as the actual sequence. They are "what if" cases (S, [H9]).
- "The 2025 scan shows the holes." It does not.
- A 45° break, or any exact break angle.
- "Opening the watertight doors aft doomed her." The Report found no water aft of No. 4 at 1:20.

## 8. Gaps and limits

- Not read directly: Hackett and Bedford's RINA paper; the 1996 sonar survey report; the 2025 university simulation paper. Used through the sources named.
- Encyclopedia Titanica refused automated access. Nothing here is cited to it.
- Bright, Lightoller's evidence about the bridge and crow's nest, and Jack Thayer are quoted through Halpern, not checked in the original.
- Frame numbers for A, B, N, O and P were not found.
- Bulkhead top heights with sheer are read off a small published drawing.
- Much of the modern trim and list work comes from one researcher, Samuel Halpern. The Fitch, Layton and Wormstedt study is the main independent check.

## 9. Sources

BWCI = British Wreck Commissioner's Inquiry, 1912, transcribed by the Titanic Inquiry Project.

| Id | Title | Author / institution | URL | Supports |
| --- | --- | --- | --- | --- |
| R1 | Report: description of the ship | BWCI | https://www.titanicinquiry.org/BOTInq/BOTReport/botRepTitanic.php | Dimensions, draught, deck heights |
| R2 | Report: watertight compartments | BWCI | https://www.titanicinquiry.org/BOTInq/BOTReport/botRepWC.php | Bulkheads, doors, lengths, contents |
| R3 | Report: structure | BWCI | https://www.titanicinquiry.org/BOTInq/BOTReport/botRepStructure.php | Double bottom, decks |
| R5 | Report: extent of the damage | BWCI | https://www.titanicinquiry.org/BOTInq/BOTReport/botRepExtent.php | Compartments opened, height, length |
| R6 | Report: time in which the damage was done | BWCI | https://www.titanicinquiry.org/BOTInq/BOTReport/botRepTime.php | Under 10 seconds |
| R7 | Report: flooding in the first ten minutes | BWCI | https://www.titanicinquiry.org/BOTInq/BOTReport/botRepFlooding.php | Early depths |
| R8 | Report: gradual effect of the damage | BWCI | https://www.titanicinquiry.org/BOTInq/BOTReport/botRepGradEff.php | Later depths, BR 5 door, BR 4, dry spaces |
| R9 | Report: observations | BWCI | https://www.titanicinquiry.org/BOTInq/BOTReport/botRepObserv.php | Survivable cases, overflow in succession |
| R11 | Report: watertight subdivision | BWCI | https://www.titanicinquiry.org/BOTInq/BOTReport/botRepSubdiv.php | What higher bulkheads might have done |
| R10 | Report: final effect of the damage | BWCI | https://www.titanicinquiry.org/BOTInq/BOTReport/botRepFinEff.php | 1912 view that she did not break |
| W1 | Edward Wilding, Day 19, part 2 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq19Wilding02.php | List theory, margins |
| W2 | Edward Wilding, Day 19, part 3 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq19Wilding03.php | 12 sq ft, "not a continuous rip", flooding cases, higher bulkheads, bunker fire |
| W4 | Edward Wilding, 1915 deposition | Limitation of Liability hearings | https://www.titanicinquiry.org/lol/depositions/wilding05.php | 9 to 15 sq ft |
| T1 | Frederick Barrett, Day 3, part 1 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq03Barrett01.php | BR 6, BR 5 bunker |
| T2 | Samuel Hemming, Day 15 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq15Hemming01.php | Forepeak |
| T3 | John Poingdestre, Day 4 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq04Poingdestre01.php | Hold 1, E deck |
| T4 | George Symons, Day 10 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq10Symons01.php | Hold 1 |
| T5 | Reginald Lee, Day 4 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq04Lee01.php | Hold 1 at midnight |
| T6 | Herbert Pitman, Day 13 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq13Pitman01.php | Mail room, hatch 1 |
| T7 | Charles Hendrickson, Day 5 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq05Hendrickson01.php | Firemen's passage |
| T8 | Joseph Boxhall, Day 13 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq13Boxhall01.php | Mail room |
| T9 | Joseph Wheat, Day 9 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq09Wheat01.php | Mail room, E deck stair |
| T10 | James Johnson, Day 4 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq04Johnson01.php | Baggage room |
| T11 | Annie Robinson, Day 11 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq11Robinson01.php | Mail room stair |
| T12 | George Beauchamp, Day 3 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq03Beauchamp01.php | BR 6 |
| T13 | Frederick Barrett, Day 3, part 2 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq03Barrett02.php | BR 5 rush |
| T14 | Frederick Barrett, Day 4, part 1 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq04Barrett01.php | Bulkhead E, forecastle |
| T15 | Frederick Barrett, Day 4, part 2 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq04Barrett02.php | Bunker fire, ~1:10 |
| T16 | George Cavell, Day 5 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq05Cavell01.php | BR 4 |
| T17 | Thomas Dillon, Day 5 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq05Dillon01.php | BR 4, dry spaces |
| T18 | Robert Hichens, Day 5 | US Senate inquiry | https://www.titanicinquiry.org/USInq/AmInq05Hichens01.php | 5° starboard list |
| T19 | Harold Bride, Day 14 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq14Bride03.php | Well deck awash |
| T20 | George Rowe, Day 15 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq15Rowe01.php | Forecastle at boat C |
| T21 | George Rowe, Day 7 | US Senate inquiry | https://www.titanicinquiry.org/USInq/AmInq07Rowe01.php | Well deck awash, then submerged |
| T22 | Frank Evans, Day 8 | US Senate inquiry | https://www.titanicinquiry.org/USInq/AmInq08EvansF01.php | Break between funnels 3 and 4 |
| T23 | George Symons, Day 10, part 2 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq10Symons02.php | Ports awash, breakup, stern |
| T24 | Reginald Lee, Day 4, part 2 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq04Lee02.php | Bow not under when boat 13 left |
| T25 | Charles Lightoller, Day 12 | BWCI | https://www.titanicinquiry.org/BOTInq/BOTInq12Lightoller02.php | A deck under at boat D |
| H1 | Finding the Apparent Flotation Pivot Point | Samuel Halpern | http://www.titanicology.com/Titanica/Finding_the_AFPP.pdf | Hackett and Bedford conditions, pivot, draught |
| H2 | Angles of Trim and Heel | Samuel Halpern | http://www.titanicology.com/Titanica/TrimAndHeel.pdf | Trim and list by time, profile |
| H3 | Lifeboats, Launch Times, List and Trim, part 2 | Samuel Halpern | http://www.titanicology.com/Titanica/LifeboatLaunchTimesList&TrimPart2.pdf | 2023 trim and list points |
| H4 | Flooding in Boiler Room 4 | Samuel Halpern | http://www.titanicology.com/Titanica/FloodingBR4.pdf | BR 4 opening, floor plates |
| H5 | Somewhere About 12 Square Feet | Samuel Halpern | http://www.titanicology.com/Titanica/SomewhereAbout12SquareFeet.pdf | Area recalculated |
| H6 | Fire Down Below | Samuel Halpern | http://www.titanicology.com/Titanica/FireDownBelow.pdf | Bunker door, coal fire |
| H7 | Chronology | Samuel Halpern | http://titanicology.com/Titanica/Chronology08-12-2026.pdf | Lights out, wireless |
| H8 | Titanic's List at 2:05 AM | Samuel Halpern | http://www.titanicology.com/Titanica/ListAt2-05am05.pdf | 10–15° port, Thayer |
| H9 | Flooding by Compartment | Samuel Halpern | http://www.titanicology.com/FloodingByCompartment.html | Wilding's diagrams are not the real sequence |
| F1 | The Lifeboat Launching Sequence: A New Study, v1.3 | Fitch, Layton, Wormstedt | https://wormstedt.com/titanic/TITANIC_THE%20LIFEBOAT%20LAUNCHING%20SEQUENCE_A%20NEW%20STUDY_v.%201.3.pdf | Independent trim, list, BR 4 |
| U1 | Did small holes in hull doom Titanic? (1997) | Deseret News / New York Times | https://www.deseret.com/1997/4/8/19305597/did-small-holes-in-hull-doom-titanic/ | Six openings, 12–13 sq ft |
| U2 | How tiny rivets doomed a titanic vessel | NIST | https://www.nist.gov/pao/nist-reveals-how-tiny-rivets-doomed-titanic-vessel | Six thin tears, ~12 sq ft |
| U3 | Marine forensics: deep revelations | Professional Mariner | https://professionalmariner.com/marine-forensics-deep-revelations/ | Six slits, survey method |
| U4 | Titanic scan reveals ground-breaking details (2025) | MyJoyOnline | https://www.myjoyonline.com/titanic-scan-reveals-ground-breaking-details-of-ships-final-hours/ | A4-sized punctures, damage buried, wreck separation |
| U5 | Titanic scan report (2025) | Jerusalem Post | https://www.jpost.com/archaeology/archaeology-around-the-world/article-849443 | As U4 |
| B1 | The Breakup of Titanic (2009) | Mengot and Woytowich, Marine Forensics Panel | https://trmaarchive.com/articles/breakup/MFPBreakupPaper.pdf | Frame 25, frame spacing, trim |
| B2 | Low Angle Break | Samuel Halpern | http://www.titanicology.com/Titanica/LowAngleBreak.pdf | Low angle, stern sequence |
| B3 | How Did the Titanic Really Break Up? (2012) | Richard Woytowich, Scientific American | https://www.scientificamerican.com/blog/guest-blog/how-did-titanic-really-break-up/ | ~17°, bottom first, alternative view |
