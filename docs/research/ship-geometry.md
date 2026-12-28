# RMS Titanic, as-built exterior (April 1912): geometry reference

For procedural modelling. All values are metres unless a source is quoted in feet. Researched December 2026.

## 0. How to read this file

**Frame:** x = metres forward of midships (bow +, stern −), y = metres above the keel, z = metres to starboard.

**Where x = 0 is.** Midships here is the shipbuilder's midships: halfway between the perpendiculars. The ship overhangs more aft than forward, so the hull runs from about **x = +129.9 (stem top) to x = −139.1 (counter)**. If you would rather centre the model on its overall length, **add 4.6 m to every x** in this file.

**Tags**

| Tag | Meaning |
|---|---|
| **[S]** | Sourced: stated in a cited document. Codes such as [S-BoT] refer to the table in section 16 |
| **[M]** | Measured by me from a published plan. Uncertainty given |
| **[E]** | Estimate or inference. Reasoning given |
| **[G]** | Gap: I found nothing I would rely on |

**The main measuring sources and their limits**

- *1911 profile* [M-1911]: the public-domain side plan of Olympic and Titanic on Wikimedia Commons. Calibrated on the perpendiculars and on known heights. Typical error ±0.3 m; up to ±0.6 m near x ≈ −21, where two scanned sheets join. It shows the **1911 design**, so its A and B decks are Olympic's, not Titanic's.
- *TRMA rigging diagram* [M-TRMA]: Titanic-specific, copyright TRMA. Measured, not copied. ±0.5 m.
- *TRMA sidelight diagram* [M-SL]: Titanic-specific porthole positions, copyright TRMA. Its shell doors match the 1911 plan to 0.5 m.
- *H&W body plan*, as reproduced in Halpern's stability paper [M-BP]. ±0.10–0.15 m.

Checks these measurements passed: bridge front at +71.9 m against the Board of Trade's "190 ft from the bow"; hydrostatics (section 2.2); bulkhead K at 90 ft aft of midships; bridge eye height against Halpern's horizon distance.

---

## 1. Principal dimensions

| Item | Value | Tag |
|---|---|---|
| Length overall | 269.06 m (882 ft 9 in) | [S-TRMA-basic] |
| Length between perpendiculars | 259.08 m (850 ft) | [S-TRMA-basic] |
| Forward / after perpendicular | x = +129.54 / −129.54. AP is the forward side of the rudder post | [S-Halpern-stab] |
| Stem extreme / counter extreme | x = +129.9 / −139.1, ±0.4 | [M-1911] |
| Extreme breadth | 28.19 m (92 ft 6 in) | [S-TRMA-basic] [S-BoT] |
| Moulded breadth | 28.04 m (92 ft 0 in) | [S-Halpern-stab] |
| Moulded depth to C deck / to B deck | 19.58 m (64 ft 3 in) / 22.33 m (73 ft 3 in) | [S-TRMA-basic] |
| Keel to C-deck beam at lowest sheer | 19.74 m (64 ft 9 in) | [S-BoT] |
| Keel to boat deck at lowest sheer | about 28.2 m (92 ft 6 in) | [S-BoT] |
| Keel to navigating bridge | 31.7 m (104 ft) | [S-TRMA-basic] |
| Keel to funnel tops | 53.3 m (175 ft) | [S-TIS]; see 4 |
| Load draught | 10.54 m (34 ft 7 in), displacing 52,310 long tons | [S-BoT] |
| **Draught at the collision, 14 April** | **mean 9.83 m (32 ft 3 in): 9.37 forward, 10.29 aft**, i.e. 0.91 m by the stern | [S-Halpern-stab], calculated |
| Displacement, 14 April | about 48,300 long tons | [S-Halpern-stab], calculated |
| Boat deck above water at the accident | about 18.4 m (60 ft 6 in) | [S-BoT] |

### 1.1 Frames

- Frames are numbered outward from midships, "F" forward and "A" aft. FP = 156F, sternpost = 148A. Spacing is 36 in amidships, closing to 24 in forward and 27 in aft. [S-TC, from a search extract; the page itself would not load]
- Where the spacing changes is **my reconstruction** [M-1911], from counting the floors drawn on the profile. Fit error 0.1 m; use ±0.3 m.

| Forward: up to frame | x (m) | spacing | Aft: up to frame | x (m) | spacing |
|---|---|---|---|---|---|
| 93F | +85.0 | 36 in (0.914) | 112A | −102.4 | 36 in (0.914) |
| 108F | +97.6 | 33 in (0.838) | 121A | −110.0 | 33 in (0.838) |
| 118F | +105.2 | 30 in (0.762) | 135A | −120.6 | 30 in (0.762) |
| 133F | +115.5 | 27 in (0.686) | 148A | −129.5 | 27 in (0.686) |
| 156F | +129.5 | 24 in (0.610) | | | |

Over most of the ship, then, **x ≈ 0.914 × frame number**.

---

## 2. Hull form

### 2.1 Half-breadths (m) [M-BP, ±0.10–0.15 m]

Columns are heights above the keel. Values are to the outside of the plating, near enough.

| Station | x (m) | 0.61 | 1.22 | 2.44 | 3.66 | 5.49 | 7.32 | 9.14 | 10.54 | 12.80 | 14.63 | 16.46 | 18.29 | 20.12 | 21.95 | 23.77 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | -129.54 | 0.00 | 0.01 | 0.01 | 0.02 | 0.03 | 0.04 | 0.05 | 0.06 | 0.07 | 0.08 | 0.09 | 2.41 | 8.17 | 9.27 | 9.52 |
| 1.5 | -124.14 | 0.07 | 0.15 | 0.29 | 0.44 | 0.47 | 0.75 | 1.17 | 1.46 | 1.91 | 2.43 | 3.64 | 6.84 | 10.04 | 10.46 | 10.59 |
| 2 | -118.75 | 0.78 | 0.92 | 1.16 | 1.36 | 1.68 | 2.06 | 2.48 | 2.85 | 3.80 | 4.92 | 6.52 | 9.00 | 10.95 | 11.22 | 11.31 |
| 2.5 | -113.35 | 0.84 | 1.15 | 1.71 | 2.25 | 3.00 | 3.68 | 4.26 | 4.78 | 5.92 | 7.13 | 8.67 | 10.34 | 11.59 | 11.88 | 12.00 |
| 3 | -107.95 | 1.19 | 1.75 | 2.66 | 3.43 | 4.42 | 5.29 | 6.03 | 6.58 | 7.81 | 8.89 | 10.03 | 11.31 | 12.10 | 12.32 | 12.41 |
| 4 | -97.16 | 2.26 | 3.51 | 5.09 | 6.14 | 7.23 | 8.06 | 8.98 | 9.79 | 10.87 | 11.54 | 12.08 | 12.53 | 12.82 | 12.95 | 12.96 |
| 5 | -86.36 | 3.57 | 5.18 | 7.12 | 8.34 | 9.56 | 10.56 | 11.37 | 11.80 | 12.36 | 12.73 | 13.01 | 13.22 | 13.31 | 13.36 | 13.37 |
| 6 | -75.57 | 4.94 | 6.97 | 9.04 | 10.18 | 11.38 | 12.20 | 12.70 | 12.95 | 13.17 | 13.29 | 13.44 | 13.56 | 13.60 | 13.61 | 13.61 |
| 7 | -64.77 | 5.90 | 8.29 | 10.56 | 11.66 | 12.61 | 13.18 | 13.57 | 13.69 | 13.76 | 13.78 | 13.79 | 13.79 | 13.79 | 13.79 | 13.79 |
| 8 | -53.98 | 7.54 | 9.91 | 11.89 | 12.72 | 13.44 | 13.77 | 13.89 | 13.89 | 13.89 | 13.89 | 13.89 | 13.89 | 13.89 | 13.89 | 13.89 |
| 9 | -43.18 | 9.54 | 11.61 | 12.99 | 13.53 | 13.91 | 13.96 | 13.97 | 13.97 | 13.97 | 13.97 | 13.97 | 13.97 | 13.96 | 13.96 | 13.96 |
| 10 | -32.39 | 11.64 | 12.57 | 13.55 | 13.98 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 |
| 13 | 0.00 | 11.64 | 12.57 | 13.55 | 13.98 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 |
| 16 | 32.39 | 11.64 | 12.57 | 13.55 | 13.98 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 | 14.05 |
| 17 | 43.18 | 10.02 | 11.63 | 12.95 | 13.47 | 13.86 | 13.96 | 13.99 | 13.99 | 13.99 | 13.99 | 13.99 | 13.99 | 13.99 | 13.99 | 13.99 |
| 18 | 53.97 | 8.56 | 10.45 | 12.14 | 12.84 | 13.34 | 13.56 | 13.71 | 13.80 | 13.88 | 13.88 | 13.88 | 13.89 | 13.89 | 13.89 | 13.89 |
| 19 | 64.77 | 7.69 | 9.04 | 10.62 | 11.52 | 12.17 | 12.54 | 12.79 | 12.98 | 13.25 | 13.38 | 13.48 | 13.53 | 13.56 | 13.57 | 13.58 |
| 20 | 75.56 | 5.67 | 7.03 | 8.56 | 9.58 | 10.44 | 10.87 | 11.21 | 11.48 | 11.87 | 12.25 | 12.51 | 12.72 | 12.92 | 13.09 | 13.27 |
| 21 | 86.36 | 3.96 | 5.22 | 6.59 | 7.40 | 8.16 | 8.71 | 9.16 | 9.42 | 9.89 | 10.29 | 10.68 | 11.19 | 11.75 | 12.25 | 12.58 |
| 22 | 97.16 | 2.51 | 3.43 | 4.61 | 5.42 | 5.97 | 6.47 | 6.75 | 7.10 | 7.49 | 8.00 | 8.52 | 9.16 | 9.88 | 10.59 | 11.15 |
| 23 | 107.95 | 0.42 | 1.27 | 2.40 | 3.15 | 3.78 | 4.10 | 4.46 | 4.60 | 5.02 | 5.37 | 5.78 | 6.37 | 7.19 | 8.08 | 8.78 |
| 23.5 | 113.35 | 0.00 | 0.00 | 1.51 | 2.24 | 2.76 | 3.06 | 3.31 | 3.39 | 3.74 | 3.98 | 4.42 | 4.97 | 5.53 | 6.39 | 7.18 |
| 24 | 118.74 | 0.00 | 0.00 | 0.08 | 1.04 | 1.64 | 1.92 | 2.12 | 2.24 | 2.43 | 2.63 | 2.93 | 3.27 | 3.68 | 4.42 | 5.18 |
| 24.5 | 124.14 | 0.00 | 0.00 | 0.00 | 0.00 | 0.60 | 0.83 | 0.91 | 0.95 | 1.12 | 1.27 | 1.43 | 1.62 | 1.90 | 2.15 | 2.57 |
| 25 | 129.54 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

- Stations 10 to 16 (x = −32.4 to +32.4) are one identical midship section. Its bilge radius is about 4.0–4.3 m, with about 0.15–0.18 m rise of floor. [E, fitted to the published midship coefficient of 0.970]
- The table is a smooth surface. **Clip it to where shell exists**: to the forecastle deck forward of x = +90.5, to C deck plus bulwark in the well decks, to B deck along the superstructure, to the poop deck aft of x = −106.7.
- **The counter aft of station 1** is not in the table. In plan at poop height, an ellipse centred at x = −118.75 with semi-axes 20.36 m (fore-aft) × 11.31 m matches the two last stations within 0.35 m and ends at the measured extreme. [E]

### 2.2 Does the shape displace what the ship displaced?

| Quantity | From the table | Halpern / BoT |
|---|---|---|
| Waterplane at 32 ft 3 in | 59,914 sq ft | 59,889 sq ft |
| Displacement at 32 ft 3 in | 48,163 long tons | 48,300 |
| Displacement at 34 ft 7 in | 52,168 long tons | 52,310 |
| Centre of flotation, 32 ft 3 in | 3.3 m aft of midships | 3.0 m aft |
| Centre of buoyancy | 1.7–1.9 m aft of midships | 1.7 m aft |

Published coefficients [S-Halpern-stab]: block 0.684, prismatic 0.705, midship 0.970. For the sinking animation, the same paper gives KB 5.32 m, KG 10.88 m, KM 11.68 m and GM 0.80 m at the 14 April condition.

### 2.3 Tumblehome, camber, bilge keels

- **Tumblehome is very slight.** Half-breadth falls from about 14.05 m to about 13.9 m at B deck. [M-BP] Do not model an obvious inward lean.
- The A and boat decks are a little *wider* than the hull below, with half-breadth about 14.3 m. [M-BP, ±0.15]
- **Camber** about 75 mm (3 in), centre to side. [S-Mengot]
- **Bilge keels** about 91 m (300 ft) long and 0.635 m (25 in) deep. [S-BoT] Centring them on midships (x ≈ ±45) is an estimate. [E]

### 2.4 Stem [M-1911, ±0.3 m]

Almost plumb, raking 1 in 12 [S-Halpern-stab], with a rounded forefoot.

| y | 27.1 | 22.9 | 17.7 | 10.5 | 9.1 | 7.6 | 6.1 | 4.6 | 3.7 | 3.0 | 2.4 | 1.5 | 0.9 | 0.3 | 0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| x | 130.0 | 129.7 | 129.4 | 129.0 | 128.8 | 128.6 | 128.0 | 126.5 | 124.4 | 122.2 | 119.5 | 115.5 | 111.3 | 106.7 | 104.5 |

Projecting the 1 in 12 rake from E deck puts the stem top at 130.3 rather than 130.0. Both are within error.

### 2.5 Counter stern, rudder and propellers [M-1911, ±0.3 m unless noted]

- **Counter:** extreme point x = −139.1 at y = 22.9–24.2; slopes in to a knuckle at x = −136.7, y = 20.5; then runs almost straight down to the rudder head at x = −130.0, y = 18.0.
- **Rudder:** 23.98 m high including the stock, 4.65 m fore-and-aft (78 ft 8 in × 15 ft 3 in). [S-Wiki] Leading edge on the sternpost at x ≈ −129.6. Trailing edge (x, y): (−130.6, 18.0) (−130.9, 16.5) (−131.7, 14.5) (−133.2, 12.3) (−134.3, 10.7) (−134.7, 9.1) (−134.7, 7.3) (−134.4, 5.6) (−133.8, 4.3) (−132.6, 2.6) (−131.1, 1.2) (−130.1, 0.5).
- **Skeg:** keel line lifts from y = 0 at x = −119.2 to 0.9 at −123.1, then back down to 0.1 at −128.3.
- **Wing propellers:** 3 blades, 7.16 m diameter (23 ft 6 in) [S-HW-note, via search extract]. Hubs at x ≈ −120.2, y ≈ 3.7, z = ±5.94. Tips clear the keel line by under 0.1 m, which fits the plan. Direction of rotation: [G].
- **Centre propeller:** hub x ≈ −126.9, y ≈ 3.7, in an aperture x −129.2 to −125.6, y 0.8 to 7.2. Titanic's is recorded as **3 blades, 5.18 m (17 ft 0 in)** in a Harland & Wolff notebook [S-Halpern-prop]. Older books and films show Olympic's 4 blades. See 14.
- All propellers bronze.

### 2.6 Sheer and the painted line [M-1911, ±0.15 m; more near x ≈ −21]

| x (m) | C deck at side y (m) | sheer rise s(x) (m) | gold line / black–white boundary y (m) |
|---|---|---|---|
| -135.6 | 20.91 | 1.07 | 22.65 |
| -128.0 | 20.76 | 0.91 | 22.49 |
| -120.4 | 20.63 | 0.79 | 22.25 |
| -112.8 | 20.51 | 0.67 | 22.04 |
| -105.2 | 20.45 | 0.61 | 21.92 |
| -97.5 | 20.36 | 0.52 | 21.73 |
| -89.9 | 20.30 | 0.46 | 21.52 |
| -82.3 | 20.24 | 0.40 | 21.43 |
| -74.7 | 20.15 | 0.30 | 21.37 |
| -67.1 | 20.15 | 0.30 | 21.37 |
| -59.4 | 20.06 | 0.21 | 21.28 |
| -51.8 | 19.99 | 0.15 | 21.21 |
| -44.2 | 19.99 | 0.15 | 21.21 |
| -36.6 | 19.90 | 0.06 | 21.12 |
| -29.0 | 19.90 | 0.06 | 21.12 |
| -21.3 | 19.87 | 0.03 | 21.06 |
| -13.7 | 19.81 | 0.00 | 20.97 |
| -6.1 | 19.96 | 0.12 | 21.12 |
| 1.5 | 19.99 | 0.15 | 21.12 |
| 9.1 | 20.09 | 0.24 | 21.21 |
| 16.8 | 20.21 | 0.37 | 21.21 |
| 24.4 | 20.27 | 0.43 | 21.21 |
| 32.0 | 20.39 | 0.55 | 21.21 |
| 39.6 | 20.39 | 0.55 | 21.18 |
| 47.2 | 20.54 | 0.70 | 21.28 |
| 54.9 | 20.63 | 0.79 | 21.37 |
| 62.5 | 20.73 | 0.88 | 21.58 |
| 70.1 | 20.91 | 1.07 | 21.73 |
| 77.7 | 21.06 | 1.22 | 21.98 |
| 85.3 | 21.24 | 1.40 | 22.25 |
| 93.0 | 21.40 | 1.55 | 22.49 |
| 100.6 | 21.61 | 1.77 | 22.80 |
| 108.2 | 21.92 | 2.07 | 23.20 |
| 115.8 | 22.22 | 2.38 | 23.59 |
| 123.4 | 22.62 | 2.77 | 24.17 |
| 129.5 | 22.95 | 3.11 | 24.75 |

Every deck follows roughly the same curve, so **y(deck, x) = y(deck amidships) + s(x)**. Two refinements:

- D, E and F decks rise more at the ends. The Board of Trade heights give them about +4.0 m at the bow and +1.5 m at the stern. [S-BoT, derived]
- The Board of Trade heights imply +3.5 m for C deck at the bow; the plan reads +3.1. Treat the last 10 m as ±0.4 m.

### 2.7 Where the colours change

| Boundary | Position | Tag |
|---|---|---|
| Red antifouling to black | **[G]** no source found for the exact height. Use a level line at y ≈ 10.5–10.8, at or just above the load line | [E] |
| Black to white | last column above: about 1.3 m above C deck amidships. It runs just **below** the C-deck portholes | [M-1911] |
| Gold line | sits on that boundary, 0.26–0.27 m wide (10¼–10½ in), tapering at the bow | width [S-TRMA-paint] |

- On 14 April she floated 0.7 m above her load draught on average and was trimmed by the stern. With a paint line at the load draught, **about 1.2 m of red shows at the bow and about 0.25 m at the stern** before the collision. [E, arithmetic on the values above]
- The forecastle and poop sides are therefore white above the line, with their portholes in the white. It is one continuous line from stem to stern. White Star moved Olympic's line lower only in 1921. [S-TRMA-buff]
- TRMA's paint reference does not describe a separate boot-topping stripe, and a hobbyist forum says White Star used none. Do not add one. [E]

### 2.8 Lengthwise layout [M-1911, ±0.4 m, except where noted]

| Zone | x from | x to | Notes |
|---|---|---|---|
| Forecastle | +90.5 | +129.9 | deck y ≈ 24.4 at the break, 25.9 at the stem; rail about 1.2 m. BoT: 125 ft long |
| Forward well (C deck) | +75.9 | +90.5 | deck y ≈ 21.1; bulwark top ≈ 22.3 |
| B-deck front bulkhead | +74.7 | | |
| Bridge, A-deck and boat-deck front | +71.9 | | [S-BoT: 190 ft from the bow] |
| Superstructure sides, B deck | +74.7 | −94.2 | BoT: 550 ft continuous |
| A deck | +71.9 | −94.2 | 166 m (546 ft) [S-Wiki], matches. BoT says about 500 ft |
| Boat deck | +71.9 | −79.2 | full width to about −76, then half-breadth ≈ 9.7. BoT: about 500 ft |
| Aft well (C deck) | −94.2 | −106.7 | |
| Poop | −106.7 | −139.1 | deck y ≈ 23.5–24.2; rail top 24.7–25.3. BoT: about 105 ft |
| Expansion joints | +43 and −26 | | in the superstructure above B deck. ±1 m |

---

## 3. Deck heights

Amidships, metres above the keel. From the Board of Trade's table of heights above the 34 ft 7 in waterline. [S-BoT]

| Deck | y | Height to the deck above | Above water, 14 April (mean) |
|---|---|---|---|
| Boat | 28.22 | | 18.4 |
| A (Promenade) | 25.32 | 2.90 (9 ft 6 in) | 15.5 |
| B (Bridge) | 22.58 | 2.74 (9 ft) | 12.8 |
| C (Shelter) | 19.84 | 2.74 (9 ft) | 10.0 |
| D (Saloon) | 16.64 | 3.20 (10 ft 6 in); 2.74 at the bow, 2.90 at the stern | 6.8 |
| E (Upper) | 13.89 | 2.74 (9 ft) | 4.1 |
| F (Middle) | 11.30 | 2.59 (8 ft 6 in) | 1.5 |
| G (Lower) | 8.86 | 2.44 (8 ft) | below |
| Orlop | 6.43 | 2.44 (8 ft) | below |
| Tank top | 1.60 | | 1.60 m (63 in); 1.98 m (78 in) under the reciprocating engines |

- Other sources differ by up to 0.1 m: the BoT text gives C deck 19.74 at the beam; Halpern uses 11.20 for F deck amidships.
- The BoT table prints F deck at the bow as 25 ft 6 in above water. The neighbouring decks show this must be a misprint for 15 ft 6 in.
- G and orlop are not continuous. They stop at the machinery spaces. [S-BoT]
- 15 transverse bulkheads, lettered A to P (no I). [S-BoT] Measured or checked positions: A ≈ +115.5 low, stepping to +119.0 above; B ≈ +101.5 low, +99 above; C ≈ +86.6; D ≈ +71.3; K ≈ −27.4. The flooding notes cover the rest.

---

## 4. Funnels

| Item | Value | Tag |
|---|---|---|
| Section | ellipse, **7.47 m fore-aft × 5.79 m** (24 ft 6 in × 19 ft) | [S-Shipbuilder-4] |
| Rake | 2 in per ft = **9.46° aft** | [S-MM], and measured |
| Base centres (y ≈ 31.7) | **F1 +53.9, F2 +18.3, F3 −17.7, F4 −53.0**, ±0.8 | [M] |
| Top centres | F1 +50.8, F2 +14.9, F3 −20.9, F4 −56.1, ±0.8 | [M] |
| Top height | forward lip 53.0–53.5, centre ≈ 52.6, aft lip 51.8–52.3 | [M-1911] |
| Top of deck casings | 31.4–32.6 | [M-1911] |
| Black top | the upper 6.0 m, starting at y ≈ 46.5 on the centreline: **28–29% of the visible funnel** | [M-1911] |

- The opening and the lower edge of the black are both **square to the raked axis**, not level. The forward lip is therefore higher, and it is the forward lip that matches the quoted 175 ft.
- Spacing is close to even: 35.6, 36.0 and 35.3 m.
- **Pipes:** one on the forward face (top y ≈ 50.3) and one on the aft face (top ≈ 48.8). [M-1911] Which funnels carried whistles that worked, and pipe diameters: [G].
- **Whistles:** three-dome sets, 1.28 m high and 1.07 m wide, on the forward pipe at y ≈ 46.6–48.0. Domes 9, 15 and 12 in. [S-Shipbuilder-4; height M]
- **Stays:** 6 a side on each funnel, from a ring at the lower edge of the black. Wire 4 in circumference (32 mm diameter); the lowest 2.4 m is black. [S/M-TRMA-rig]
- **The fourth funnel** served no boilers. It ventilated the galley and the first- and second-class smoke rooms. [S-Wiki] **No boiler smoke from F4.** A little galley smoke or vapour is defensible. [E]

---

## 5. Masts, crow's nest, aerial

| Item | Value | Tag |
|---|---|---|
| Height | 62.5 m (205 ft) above the average draught line, which gives y ≈ 73.0 | [S-Shipbuilder-8] |
| Truck heights measured | fore 70.7–71.6, main 70.7–72.2 | [M, two plans] |
| Foremast | passes the forecastle deck at x = +94.2; truck x = +86.3; rake ≈ 9.7° | [M] |
| Mainmast | at y = 27.4, x = −87.3; truck x = −95.1; rake ≈ 10° | [M] |
| Construction | steel poles with teak tops | [S-BoT] |
| Mast diameters | [G]. About 0.9 m at deck tapering to 0.3 m looks right in photographs | [E] |
| **Crow's nest** | on the forward side of the foremast, x = +92.0 to +93.6; floor y ≈ 36.3, rim ≈ 37.8 | [M-1911] |
| Lookout's eye | y ≈ 38.0, about 28.3 m above the water | [M]; BoT says "about 95 ft" (29.0) |

- The way into the nest is a ladder **inside** the mast from C deck. A visible iron ladder runs only from the hounds up to the masthead light. [S-TRMA-rig]
- Hounds at y ≈ 48.8 and 57.9. [M]
- **Cargo derrick** on the foremast: heel (+93.3, 26.2), head (+78.3, 38.1). [M]
- **Aerial:** four parallel wires between spreaders. [S-BoT] (The Shipbuilder says two, for Olympic.) Spreaders at x ≈ +77.1 and −40.8. Mast ends at y ≈ 67.7–68.3, sagging to ≈ 62.8 near x = −18. The down-lead leaves near x = +22 to +26, y ≈ 63.7, and lands on the officers' house roof at (+40.5, 32.0). [M-TRMA, ±1 m]
- **Forestay-type signal stay** from the fore funnel top to the foremast at y ≈ 57.9. [M-TRMA]

---

## 6. Bridge

| Item | Value | Tag |
|---|---|---|
| Front face | x = +71.9 | [S-BoT], [M] |
| Deck there | y ≈ 29.4 | [M] |
| Bridge shelter and wheelhouse roof | x +71.9 to +64.0, half-breadth 4.2, y ≈ 32.3 | [M, ±0.4] |
| **Bridge eye point** | **x ≈ +71, y ≈ 31.1**: 21.5 m above the water forward on 14 April | [M] |
| Wing cabs | x +69.2 to +67.1; z = ±12.1 to **±14.6** | [M, ±0.3] |
| Officers' house | x +63.9 to +35.1, half-breadth 7.0 | [M, ±0.4] |

- The eye height agrees with Halpern's horizon distance of 9.8 nautical miles, which implies about 21.3 m. [S-Halpern-WLA]
- **Titanic's wing cabs stand about 0.5 m outside the hull side.** [M]
- The shelter has nine front windows, is open at the sides, and has the wheelhouse behind it with five windows. [S-Wiki-bridge] The wing cabs have windows on three sides. [S-TC-bridge, search extract]
- The bridge front between shelter and cabs is a steel bulwark, swept back towards the cabs. [S-TC-bridge, search extract]

---

## 7. Lifeboats

Twenty boats: 14 standard, 2 cutters, 4 Engelhardts. **Odd numbers to starboard, even to port**, counted from forward. [S-BoT]

| Type | Length × breadth × depth (m) | Certified |
|---|---|---|
| 14 standard, Nos. 3–16 | 9.14 × 2.77 × 1.22 (30 ft × 9 ft 1 in × 4 ft) | 65 |
| 2 emergency cutters, Nos. 1 and 2 | 7.67 × 2.18 × 0.91 (25 ft 2 in × 7 ft 2 in × 3 ft) | 40 |
| 4 Engelhardt collapsibles, A–D | 8.36 × 2.44 × 0.91 (27 ft 5 in × 8 ft × 3 ft) | 47 |

| Starboard / port | Centre x | Boat deck y there | Centre z |
|---|---|---|---|
| 1 / 2 | +59.4 | 29.1 | ±15.2, **swung out at sea** |
| 3 / 4 | +49.1 | 29.0 | ±12.8 |
| 5 / 6 | +39.2 | 28.8 | ±12.8 |
| 7 / 8 | +29.0 | 28.7 | ±12.8 |
| *gap: first-class promenade* | | | |
| 9 / 10 | −38.6 | 28.3 | ±12.8 |
| 11 / 12 | −48.6 | 28.4 | ±12.8 |
| 13 / 14 | −58.5 | 28.4 | ±12.8 |
| 15 / 16 | −68.6 | 28.5 | ±12.8 |
| C / D | +59.4 | 29.1 | ±12.0, on deck inboard of 1 and 2 |
| A / B | +53.9 | **roof, y ≈ 32.3** | ±5.3, on the officers' house |

- Uncertainty: ±0.5 m forward, ±1 m aft (plans disagree by up to 1.8 m aft); z ±0.3 m. [M]
- Boat D checks out: Halpern puts its forward part 220 ft from the bow (+63.4 m), which this gives.
- Keel height when stowed: about 0.4–0.5 m above the deck, on chocks. [E]
- Some photographs show boats chocked inboard over the deck, others half outboard: the chocks had two positions. [S-TRMA-boats]
- **Davits:** 16 sets of Welin double-acting quadrant davits, with a shared twin frame between neighbouring boats. [S-BoT] [S-TRMA-Welin] Four electric boat winches. [S-Shipbuilder-7]
- **Shape:** double-ended, clinker-built. White, dark-brown gunwales, light interiors, off-white canvas covers. [S-TRMA-paint]

---

## 8. Titanic against Olympic

| Feature | Titanic, April 1912 | Olympic, 1911–12 | Tag |
|---|---|---|---|
| **A deck, forward half** | enclosed by a white steel screen with large windows, 58.5 m (192 ft) long: x ≈ +71.9 to +13.4 | open promenade, full length | [S-BoT] [S-Wiki]; x derived |
| A deck, aft half | open, posts and rail | open | [S-Wiki] |
| **B-deck windows** | **irregular** spacing: suites, private promenades, Café Parisien aft to starboard | regular, with a promenade behind | [M-SL] [S-Wiki] |
| **Forecastle portholes** | **16 port**, 15 starboard | 14 a side is the commonly quoted figure, *not verified here* | [M-SL] |
| Bridge wing cabs | project past the hull side | commonly described as flush with it, *not verified here* | [M] |
| Centre propeller | 3 blades (H&W notebook) | 4 blades | [S-Halpern-prop] |
| Wheelhouse front | commonly described as flat | commonly described as curved | [G]: general knowledge, not verified here |
| Ventilators | some differ in type and place | | [S-TRMA-vent]; full list is a gap |

---

## 9. Windows and portholes

### 9.1 Row heights and sizes

Row centre above its own deck, so **y = y(deck amidships) + s(x) + offset**. [M-SL, ±0.15 m]

| Row | Offset (m) | y amidships | Typical size | Lit openings, starboard / port |
|---|---|---|---|---|
| B deck, rectangular | +2.0 | 24.6 | see below | 74 / 72 |
| C deck, incl. forecastle and poop | +2.1 | 22.0 | 24 × 19 in; 12 and 14 in at the ends; 12 rectangular windows aft | 126 / 127 |
| D upper | +2.7 | 19.3 | 17 in | 43 / 51 |
| D lower | +1.8 | 18.4 | 19¾ in amidships, 24 × 19 in forward | 131 / 134 |
| D single row, outside the paired stretch | +2.2 | 18.9 | 12–24 in | included above |
| E | +1.95 | 15.8 | 15 in | 138 / 129 |
| F | +1.9 | 13.2 | 14 in | 130 / 124 |
| G, ends only | +1.8 | 10.7 plus sheer | 9 in | 43 / 45 |

- In metres: 24 × 19 in = 0.61 × 0.48; 19¾ in = 0.50; 17 in = 0.43; 15 in = 0.38; 14 in = 0.36; 12 in = 0.30; 10 in = 0.25; 9 in = 0.23.
- **The signature of the class is the paired rows on D deck amidships**: a 17 in port directly above a 19¾ in one, at the dining saloon and reception room.
- **B-deck window size for Titanic: [G].** On Olympic the forward B-deck staterooms had Utley sliding windows 0.81 × 0.48 m (32 × 19 in). [S-Chirnside-VHL] Use that.
- **Boat-deck entrance and gymnasium windows** (Olympic): 0.71 m wide; 1.19 m rectangular part, plus an arched top 0.38 m high. [S-Chirnside-VHL]
- **A-deck openings:** y ≈ 26.8–28.3 amidships, over a solid bulwark. [M-1911] Size and number of the panes in the forward screen: [G].
- Spacing of 1.37 m runs from x = +15 to +29 on both sides of B deck. I read these as the parlour suites' private promenades. The matching run from −67 to −45 to starboard only fits the Café Parisien. [E]
- Portholes are brass-rimmed. [S-TRMA-paint]

### 9.2 B-deck window grouping [M-SL, ±0.3 m; the room names are my inference, E]

| x from | x to | Starboard | Port |
|---|---|---|---|
| −67 | −45 | 17 windows in an even run, about 1.37 m apart. Fits the Café Parisien | groups: 3 (−66.6 to −64.8), 3 (−62.1 to −60.3), 3 (−57.5 to −55.7), 2 (−53.1, −52.2), then singles at −49.3, −46.5, −44.7. Fits the restaurant |
| −41 | −27 | 7, spaced 1.8–2.8 m | the same |
| −24 | +10 | 20, about 1.8 m apart (one per stateroom) | the same |
| +12 | +29 | one at +12.4, then 11 from +15.2 to +28.8, about 1.37 m apart. Private promenade | 13 from +12.4 to +28.9, about 1.37 m apart. Private promenade |
| +32 | +63 | 18, mostly 1.8 m apart, with wider gaps at +31.7 to +37.0 and close pairs at 51.6/52.5 and 59.9/60.8 | the same |

- Olympic's B deck, by contrast, had an evenly spaced promenade row. The two sides of Titanic differ only aft of x = −44 and between +12 and +29.
- Forward of about +63 to the B-deck front at +74.7, the diagram shows no side windows.

### 9.3 Every opening, by x (metres) [M-SL, ±0.3 m]

Numbers before a bracket are the diameter in inches. "Doors" are shell doors, on D and E decks.

```
// Starboard
B: win[-66.8, -65.5, -64.1, -62.8, -61.4, -60.0, -58.6, -57.3, -55.9, -54.5, -53.1, -51.8, -50.4, -49.0, -47.6, -46.3, -44.9, -41.1, -38.3, -35.5, -32.8, -31.0, -29.1, -27.3, -24.4, -22.6, -20.8, -19.1, -17.2, -15.3, -13.6, -11.7, -9.9, -8.1, -6.2, -4.4, -2.6, -0.7, 1.2, 3.0, 4.6, 6.5, 8.5, 10.2, 12.4, 15.2, 16.6, 17.9, 19.3, 20.7, 22.0, 23.4, 24.8, 26.2, 27.6, 28.8, 31.7, 34.6, 37.0, 38.9, 40.7, 42.5, 44.3, 46.0, 47.8, 49.7, 51.6, 52.5, 54.3, 56.1, 58.0, 59.9, 60.8, 62.5]
C: 14[-138.9, -137.1, -133.8, -129.3, -126.6, -124.5, -121.7, -120.3, -118.9, -116.6, -115.1, -113.5, -112.0, -110.4, -108.0] win[-89.3, -87.9, -86.6, -85.2, -83.9, -82.5, -81.0, -79.7, -74.2, -72.9, -71.7, -70.3] 17[-67.5, -65.8] 24x19[-63.0, -61.1, -60.2, -58.3, -56.5, -54.7] 10[-53.7] 12[-51.9] 24x19[-51.1, -49.3, -47.3, -45.5, -43.6, -41.8] 12[-40.8] 10[-39.0] 24x19[-38.1, -36.2, -34.4, -32.6] 10[-31.6] 12[-29.8] 24x19[-28.9, -27.0, -25.2, -23.3, -21.5, -19.8] 12[-18.0] 10[-17.1] 24x19[-16.0, -14.2, -12.4, -10.6, -8.8, -6.9] 10[-6.0] 12[-5.0] 24x19[-3.2, -1.4, 0.4, 2.3, 4.1, 6.0] 12[7.6] 10[8.4] 24x19[9.6, 11.4, 13.4, 15.1] 12[16.8] 10[17.7] 24x19[19.7, 21.6, 22.5, 25.3, 28.0, 29.7, 31.6, 33.3, 34.4, 36.2, 38.0, 39.9, 41.7, 43.5, 45.4, 47.2, 49.0, 50.9, 52.7, 54.7, 56.4, 58.3, 60.1, 61.9, 63.8, 65.7, 67.5] 17[69.3, 71.2, 73.0] 12[92.5, 95.0, 97.4, 98.8, 101.3, 103.5, 105.7, 106.9, 109.0, 111.1, 113.2, 115.9, 118.3, 120.1, 122.5]
D_upper: 17[-47.3, -45.5, -44.6, -42.7, -41.8, -33.5, -31.6, -29.8, -28.0, -26.2, -24.3, -20.6, -18.8, -16.1, -15.1, -12.6, -11.8, -10.8, -7.9, -7.0, -4.2, -3.3, -2.3, -0.5, 0.4, 2.3, 3.1, 4.1, 6.8, 7.7, 10.5, 11.4, 12.3, 15.0, 15.8, 18.7, 20.6, 22.4, 24.3, 27.0, 28.9, 30.7, 32.5]
D_lower: 12[-128.1, -126.0, -124.6, -122.6, -121.2, -119.7, -117.4, -115.9, -115.2] 15[-112.8, -111.1, -109.7, -108.1, -106.4, -104.7, -103.2, -101.3, -100.6, -98.7, -96.9, -95.0, -93.2, -92.3, -90.5, -88.6, -86.7] 24x19[-83.9, -82.1, -81.2, -79.2, -78.4, -76.5, -73.8, -72.1, -71.2, -69.3, -68.3, -66.6] 17[-62.9, -61.1, -59.2, -57.3, -55.5, -54.5, -52.7, -51.0, -49.1] 19.75[-47.2, -45.4, -44.5, -42.7, -41.8, -33.5, -31.6, -29.8, -28.0, -26.1, -24.3, -20.6, -18.8, -16.1, -15.1, -12.7, -11.8, -10.8, -7.9, -7.0, -4.2, -3.3, -2.4, -0.5, 0.4, 2.3, 3.1, 4.1, 6.8, 7.7, 10.5, 11.4, 12.3, 15.0, 15.9, 18.7, 20.6, 22.5, 24.3, 27.1, 28.9, 30.7, 32.5] 24x19[43.5, 45.4, 47.1, 49.0, 50.8, 51.7, 53.6, 55.4, 57.3, 59.2, 60.1, 61.9, 63.7, 65.5, 67.4, 68.3, 70.1, 71.9, 73.8] 14[76.5, 78.3, 80.2, 82.0, 83.8, 85.6, 89.1, 90.7, 92.4, 94.9, 96.6] 12[99.1, 101.2, 102.7, 104.2, 106.4, 108.5, 110.5, 112.5, 114.5, 116.5, 118.3]
E: 12[-122.1, -120.2, -118.9, -117.4, -115.7, -114.2, -112.7, -111.1, -109.5, -107.9, -106.4, -104.7, -103.1] 15[-100.5, -98.6, -97.7, -95.8, -94.1, -93.1, -91.3, -89.4, -87.6, -85.8, -82.1, -80.3, -78.5, -77.5, -74.8, -73.9, -71.1, -70.2, -68.3, -66.5, -65.6, -63.8, -61.8, -60.0, -58.2, -57.3, -55.5, -53.6, -52.7, -51.0, -49.1, -47.2, -45.4, -43.6, -41.7, -40.8, -39.0, -37.3, -35.4, -33.5, -31.7, -30.8, -29.8, -28.0, -26.2, -24.3, -22.5, -20.6, -19.9, -17.9, -16.0] 12[-14.2] 15[-11.4, -9.6, -7.8, -6.0, -5.1, -3.1, 0.5, 5.1, 7.0, 8.7, 10.5, 11.5, 13.3, 15.1, 17.0, 18.8, 19.8, 21.6, 23.4, 25.3, 27.0, 28.0, 29.7, 31.7] 12[33.4] 15[35.3, 37.1, 39.0, 40.8, 42.7, 43.6, 45.4, 47.2, 49.0, 50.9, 51.8, 53.7, 55.5, 57.4, 59.2, 60.1, 62.0, 63.7, 65.5, 67.2, 68.2, 70.0, 71.8, 73.7] 12[75.7, 79.2, 81.0, 82.8, 84.6, 87.5, 88.3, 90.0, 91.7, 93.2, 96.3, 97.3] 10[99.7, 101.2, 102.6, 104.2, 106.4, 108.4, 110.5, 111.8, 113.8, 115.1, 116.5, 118.3]
F: 10[-122.4, -120.3, -118.9, -117.3, -115.7, -114.3, -112.7, -111.2, -109.6, -108.0, -106.3, -104.7, -103.1] 14[-101.5, -100.6, -98.6, -96.8, -94.9, -93.0, -90.3, -88.5, -86.7, -83.9, -82.1, -80.3, -78.4, -76.5, -74.7, -73.8, -72.0, -70.3, -68.3, -66.5, -64.7, -62.9, -61.1, -60.1, -58.3, -56.4, -54.6, -52.8, -51.8, -50.0, -48.1, -46.4, -44.5, -43.6, -41.7, -40.0, -39.0, -38.0, -36.2, -34.4, -33.4, -31.5, -30.6, -28.8, -24.2, -22.4, -20.7, -18.9] 12[-16.0] 14[-13.3, -11.4, -10.5, -7.7, -5.9, -3.1, -0.4, 1.4, 2.3] 12[4.2] 14[6.0, 7.8, 9.6, 11.5, 13.3, 15.1, 16.9] 15[27.1, 28.9, 30.8, 32.6] 12[33.4] 15[35.4, 37.1, 38.1] 12[39.9] 15[41.7, 43.6, 45.4, 47.2, 49.0, 50.9, 52.9] 12[54.6, 56.4, 57.4, 59.0, 61.0, 62.8, 63.8, 66.4, 68.3, 70.1] 14[72.0, 72.8] 10[76.6, 77.6, 78.5, 80.3, 81.2, 83.8, 85.7] 9[87.4, 90.0, 91.7, 95.1, 96.7, 98.2, 100.6, 102.0, 102.7, 104.2, 105.7, 106.5, 108.4, 110.4, 112.4, 114.5]
G: 9[-122.5, -121.1, -117.4, -115.1, -113.5, -111.2, -109.6, -108.1, -106.3, -104.8, -103.1, -100.5, -98.6, -97.8, -95.9, -94.0, -92.2, -90.3, -88.5, -86.7, 71.0, 72.8, 76.5, 78.4, 80.3, 81.1, 85.8, 88.3, 90.0, 91.7, 93.3, 95.0, 96.7, 98.1, 100.5, 102.0, 102.8, 104.3, 106.5, 108.6, 110.6, 112.6, 114.7]
doors: door[-84.4, -78.3, -75.7, -72.4, -48.2, -43.5, 13.8, 30.3, 33.1, 36.8, 40.4, 77.0, 87.1]
// Port
B: win[-66.6, -65.7, -64.8, -62.1, -61.2, -60.3, -57.5, -56.6, -55.7, -53.1, -52.2, -49.3, -46.5, -44.7, -41.1, -38.3, -35.5, -32.8, -30.9, -29.0, -27.3, -24.4, -22.6, -20.8, -19.0, -17.2, -15.3, -13.5, -11.7, -9.8, -8.0, -6.2, -4.3, -2.6, -0.6, 1.3, 3.1, 4.7, 6.6, 8.6, 10.3, 12.4, 13.8, 15.3, 16.6, 18.0, 19.3, 20.7, 22.1, 23.4, 24.9, 26.3, 27.6, 28.9, 31.7, 34.6, 37.1, 39.0, 40.7, 42.6, 44.3, 46.1, 47.9, 49.7, 51.7, 52.6, 54.3, 56.2, 58.1, 59.9, 60.8, 62.6]
C: 14[-138.9, -137.2, -133.9, -129.5, -126.7, -124.5, -121.8, -120.4, -119.0, -116.7, -115.1, -113.6, -112.1, -110.6, -108.1] win[-89.5, -88.1, -86.7, -85.4, -84.0, -82.7, -81.2, -79.8, -74.4, -73.0, -71.6, -70.2] 17[-67.6, -65.8] 24x19[-63.1, -61.2, -60.3, -58.5, -56.6, -54.9] 10[-53.9] 12[-52.1] 24x19[-51.1, -49.3, -47.5, -45.5, -43.6, -41.8] 12[-40.9] 10[-39.1] 24x19[-38.2, -36.4, -34.6, -32.7] 10[-31.7] 12[-29.9] 24x19[-28.9, -27.1, -25.3, -23.4, -21.5, -19.7] 12[-17.9] 10[-17.1] 24x19[-16.1, -14.3, -12.4, -10.6, -8.8, -7.0] 10[-6.1] 12[-5.2] 24x19[-3.4, -1.5, 0.3, 2.1, 4.0, 5.9] 12[7.7] 10[8.5] 24x19[9.6, 11.4, 13.2, 15.0] 12[16.9] 10[17.8] 24x19[19.7, 21.5, 22.4, 25.1, 26.0, 28.0, 29.8, 32.5, 34.3, 36.1, 37.9, 39.8, 41.6, 43.4, 45.2, 47.1, 48.9, 50.9, 52.7, 54.5, 56.4, 58.2, 60.1, 61.9, 63.8, 65.6, 67.5] 17[69.2, 71.1, 72.9] 12[92.6, 95.1, 95.7, 97.5, 99.0, 99.7, 101.8, 104.1, 107.0, 109.1, 111.2, 113.3, 115.9, 118.4, 120.2, 122.6]
D_upper: 17[-59.4, -58.5, -55.7, -53.0, -51.2, -49.3, -44.7, -42.9, -42.0, -39.2, -37.3, -35.5, -33.6, -31.8, -30.0, -28.1, -26.3, -24.4, -22.6, -20.8, -19.0, -16.2, -15.3, -12.6, -11.8, -10.7, -8.0, -7.1, -4.3, -3.4, -2.4, -0.7, 0.2, 2.1, 3.0, 3.9, 6.7, 7.6, 10.4, 11.2, 12.2, 14.9, 15.7, 18.6, 20.5, 22.3, 24.2, 26.9, 28.8, 30.5, 32.4]
D_lower: 12[-128.1, -126.0, -124.6, -122.6, -121.2, -119.8, -117.5, -115.9, -115.2] 15[-112.9, -111.3, -109.7, -108.1, -106.5, -104.9, -103.2, -101.6, -100.6, -98.8, -96.9, -95.2, -93.3, -92.4, -90.6, -88.7, -86.8] 24x19[-84.2, -82.3, -81.4, -79.5, -78.6, -76.8, -74.0, -72.1, -71.2, -69.4, -68.5, -66.7] 19.75[-65.0, -63.1, -61.3, -59.4, -58.5, -55.7, -52.9, -51.2, -49.3, -44.7, -42.9, -41.9, -39.2, -37.4, -35.5, -33.6, -31.8, -30.0, -28.1, -26.2, -24.4, -22.6, -20.8, -19.0, -16.2, -15.3, -12.6, -11.8, -10.8, -8.0, -7.1, -4.4, -3.4, -2.5, -0.7, 0.3, 2.1, 3.0, 3.9, 6.7, 7.6, 10.3, 11.2, 12.2, 14.9, 15.8, 18.6, 20.5, 22.3, 24.2, 26.9, 28.8, 30.5, 32.4] 24x19[43.4, 45.2, 47.1, 48.9, 50.8, 51.7, 53.6, 55.4, 57.2, 59.1, 60.0, 61.9, 63.7, 65.5, 67.4, 68.3, 70.2, 72.0, 73.8] 14[76.5, 78.4, 80.2, 82.1, 83.9, 85.7, 87.4, 89.2, 90.8, 92.5, 95.0, 96.7] 12[99.2, 101.3, 102.7, 104.3, 106.5, 108.6, 110.6, 112.6, 114.6, 116.6, 118.4]
E: 12[-122.3, -120.5, -119.1, -117.5, -115.9, -114.4, -112.9, -111.3, -109.7, -108.1, -106.5, -104.9, -103.3] 15[-101.6, -99.7, -97.8, -96.1, -95.1, -93.3, -92.4, -90.5, -89.6, -87.8, -86.9, -82.3, -80.5, -78.6, -76.8, -75.0, -74.0, -71.3, -70.4, -67.6, -64.9, -63.0, -62.1, -60.3, -58.5, -55.7, -53.0, -49.3, -46.5, -43.7, -41.0, -39.2, -36.4, -34.5, -31.8, -30.8, -29.9, -28.1, -27.2, -26.1, -23.6, -21.6, -19.8, -18.0, -17.0, -15.2, -13.4, -12.4, -10.7, -8.0, -6.1, -4.3, -2.4, 0.2, 2.1] 12[4.0] 15[6.7, 8.6, 11.3, 13.2, 15.0, 16.9, 19.6, 21.5, 23.3, 25.1, 27.0, 28.8, 29.7, 32.4, 33.4, 36.0, 37.0, 39.8, 41.6, 44.3, 47.1, 48.0, 50.7, 52.6, 54.5] 12[56.3] 15[59.1, 62.8, 63.7, 65.5, 67.3, 68.2, 70.1, 71.9, 73.8] 12[75.6, 79.3, 81.1, 82.9, 84.7, 87.4, 89.2, 91.7, 93.3, 95.0, 95.9, 97.4] 10[98.9, 99.7, 101.3, 102.7, 104.2, 106.5, 108.5, 110.6, 111.9, 113.9, 115.2, 116.6, 118.4]
F: 10[-122.6, -120.5, -119.1, -117.5, -115.9, -114.5, -112.8, -111.3, -109.8, -108.2, -106.4, -104.9, -103.3] 14[-101.7, -100.7, -98.9, -97.9, -96.1, -94.3, -92.4, -90.6, -88.8, -86.9, -84.2, -82.3, -80.6, -77.8, -75.9, -74.1, -72.3, -70.4, -68.5, -64.9, -63.1, -61.3, -58.6, -56.7, -54.9, -53.0, -52.1, -50.2, -48.4, -46.6, -44.7, -43.7, -42.9, -41.0, -39.2, -37.3, -36.4, -34.6, -33.6, -31.8, -30.9, -29.0, -28.0, -27.0, -25.5, -22.6, -20.8, -18.9, -16.2] 12[-14.4] 14[-12.5, -10.7, -8.0, -6.1, -3.4, -0.6, 1.2] 12[2.1] 14[5.9, 7.7, 9.5, 11.3, 13.2, 15.0, 16.9, 18.7, 20.6, 23.3, 25.1, 27.0, 28.8, 32.5] 12[33.4] 14[36.1, 37.0] 12[39.8, 41.6, 43.5, 50.7, 56.3, 57.2, 59.1, 60.9, 62.7, 63.7, 66.4, 68.2, 70.1] 10[71.9, 76.5, 77.4, 78.4, 80.2, 81.1, 83.8, 85.7] 9[87.4, 89.9, 91.4, 93.3, 95.0, 96.7, 98.1, 99.7, 102.8, 104.2, 106.5, 108.5, 110.5, 112.5, 114.6]
G: 9[-122.6, -121.1, -117.5, -115.2, -113.7, -111.3, -109.8, -108.2, -106.5, -104.9, -103.3, -100.8, -98.9, -98.0, -96.1, -94.3, -92.5, -89.7, -87.8, -87.0, 71.0, 72.9, 73.9, 76.5, 78.4, 80.2, 82.1, 83.9, 85.7, 88.3, 89.9, 91.7, 93.3, 95.0, 96.7, 98.2, 99.6, 101.2, 102.7, 104.2, 106.4, 108.5, 110.5, 112.5, 114.6]
doors: door[-84.6, -78.5, -75.8, -72.5, -48.2, 5.0, 30.4, 33.2, 36.5, 40.2, 57.5, 77.1]
```

---

## 10. Deck fittings

### 10.1 Boat-deck houses, bow to stern [M, ±1 m]

| Feature | x | Half-breadth / z |
|---|---|---|
| Wheelhouse and officers' house | +71.9 to +35.1 | 4.2, then 7.0 |
| First-class entrance | +35.1 to +25.3 | 8.7 |
| **Forward dome** (grand staircase) | +34.7 to +27.1, centre +31 | ±3.0 |
| Gymnasium, starboard | +25.3 to +10.4 | 8.7 |
| Compass platform | 0 to +0.6, floor 3.7 m above the deck [S-TRMA-tech] | centreline |
| Raised roof over the lounge | about +15 or +2 to −16 (forward end uncertain) | 8.7–9.9 |
| F3 casing and officers' mess | −11 to −24 | |
| Tank room | −28 to −37 | 6.9 |
| Aft dome | just aft of the tank room, x ≈ −38 to −42 [E] | |
| Raised roof over the smoke room | −45.7 to −66.1 | 8.7 |
| Second-class entrance | −66.8 to −75.0; lift housing roof y ≈ 33.5 | 3.4 |

**Lower deckhouses** [S-BoT]: the A-deck house varies from 7.3 to 21.9 m wide (24 to 72 ft), so half-breadth 3.7 to 11.0, leaving a promenade at least 3.3 m wide each side. The C-deck house is 137 m (450 ft) long. Station-by-station outlines for the A-, B- and C-deck houses: [G]. The A-deck screen (section 8) stands at the ship's side, outside the promenade, not on the house.

### 10.2 Cranes, hatches, anchors, docking bridge

| Item | x | Detail |
|---|---|---|
| **8 electric cranes** [S-Shipbuilder-7; x M ±0.5] | | |
| – 2 at No. 3 hatch | +77.0 | 2½ ton, radius 8.2 m, pulley 8.8 m above deck |
| – 2 at the forward end of the aft well | −91.3 | 2½ ton, radius 8.5–8.8, pulley 7.9–8.2 |
| – 2 on the poop | −110.3 | 2½ ton, as above |
| – 2 at the aft end of the promenade deck | −80.0 | 1½ ton, radius 6.4, pulley 6.1 |
| Hatches [S-TRMA-tech, M] | No. 1 +102.4 to +106.3; No. 2 +86.0 to +90.5; No. 3 +80.0 to +83.8; No. 5 −98.5 to −94.5; No. 6 −106.7 to −103.6 | No. 4: two small, off-centre |
| Cargo winches | beside the hatches | four 3-ton electric; steam winches on the forecastle |
| Anchor crane | post +122.8, y 26.2–30.2; jib tip (+117.0, 31.1) | |
| Side anchors | x ≈ +124.4, y ≈ 22.3 | 7¾ tons each [S-Shipbuilder-8] |
| Centre anchor | in a well just behind the stem | 15½ tons [S-Shipbuilder-8] |
| **Docking bridge** | −128.0 to −125.3; deck y ≈ 26.5, rail 27.6 | on the poop, athwartships |
| Ensign staff | at the stern | |
| Jackstaff | at the stem | in port only |

- **Railings:** about 1.1–1.2 m high. [M] Teak top rail on passenger decks. [S-TRMA-paint] Stanchion spacing: [G]; 1.5 m is a sensible stand-in. [E]
- **Ventilators:** few traditional cowls, because she was ventilated by 64 electric fans (Olympic's figure). [S-Chirnside-VHL] Use low mushroom and box vents round the casings, with only a handful of cowls. Exact inventory: [G].
- **Flags:** the house flag flew at the mainmast from 8 a.m. to sunset, and the 15 ft Blue Ensign at the stern staff by day. **At night, none.** [S-TRMA-flags]

---

## 11. Colours

There is no surviving paint sample or formula for Titanic's funnels or most of her surfaces. The descriptions are sourced [S-TRMA-paint] [S-TRMA-buff]; **every hex is my estimate** for daylight albedo in sRGB.

| Surface | Hex | Description in the source, and reasoning |
|---|---|---|
| Hull black | `#14161A` | black, softened; never pure black outdoors |
| Superstructure white | `#E9E6DC` | very slightly off-white |
| **Funnel, White Star Buff** | `#C9935A` | "buff", "tawny brown", "flesh". Marschall favours a browner tan. Not yellow |
| – paler alternative | `#D8A868` | the minority reading |
| Funnel tops | `#17171A` | black with a slight sheen |
| Antifouling | `#6E2A20` | red lead, a muted reddish brown |
| Gold line and ship's name | `#E3A72F` | "Yellow Chromate": deep yellow leaning to orange. Paint, not metallic gold |
| Passenger decks | `#CDB68C` | yellow pine, pale |
| Forecastle, poop, well decks | `#B89A6B` | pitch pine, a little darker |
| Window frames, varnished teak | `#4A2418` | dark red-brown |
| Teak rails | `#C2A06A` | light golden brown |
| Masts, crane bases, lower well-deck bulwarks | `#9A5A32` | rust-brown, not terracotta |
| House roofs and casings | `#4B5054` | dark grey |
| Bridge and officers' mess roofs | `#A9B4B8` | light grey |
| Boat covers | `#CFC8B4` | off-white canvas |
| Boat interiors | `#C9B48C` | stone |
| Propellers | `#8A6A35` | bronze |
| Stays | `#9A9D9E` | galvanised, silver-grey |
| Cranes, ventilators | as white | |
| Winches | green chromate, black drums | exact shade [G] |

She was new. Keep rust and streaking to a minimum.

**Name:** TITANIC on each bow, and TITANIC over LIVERPOOL (her port of registry) on the counter. Lettering in the same colour as the line. [S-TRMA-paint] Letter height: [G].

---

## 12. Night lighting

### 12.1 Navigation lights

| Light | Colour | Arc | Position | Tag |
|---|---|---|---|---|
| **One** masthead light, on the foremast | white | 225°, centred ahead | x ≈ +89.5, y ≈ 54–56 (about 145 ft above the water) | [S-Halpern-mast], [M] |
| Port sidelight | **red** | 112.5°, from ahead to 22.5° abaft the beam | in the port wing cab: x ≈ +68, z ≈ −14.6, y ≈ 30–31 [E] | [S-TC-bridge, search extract] |
| Starboard sidelight | **green** | the same | in the starboard cab, z ≈ +14.6 | [S-TC-bridge, search extract] |
| Stern light | white | 135°, centred astern | on the poop rail, x ≈ −138, y ≈ 25 [E] | [S-BoT] says fitted |

- **No second masthead light.** The rules made it optional, and Halpern says she carried one. Californian's Groves reported *two* on the ship he watched, which is part of that argument.
- The masthead lamp was electric, with two 16-candlepower filaments and a lens about 0.2 m high. [S-Halpern-mast] It is a small bright point, not a floodlight.
- Morse lamps were on the bridge's emergency circuit. [S-BoT] Tops of the wing cabs is the usual placing, not verified. [G]
- She had no searchlight. [S-Wiki]

### 12.2 The bridge and forecastle were kept dark

- At about 7.15 p.m. First Officer Murdoch told lamp trimmer Samuel Hemming to close the fore scuttle hatch because of the glow from it: **"I want everything dark before the bridge."** [S-Hemming, Q17707 and Q17772]
- At night the wheelhouse blinds were down, and the bridge telegraphs were not lit in the open sea. [S-Wiki-bridge]
- So: **no lamps on the forecastle or forward well deck, a dark bridge front, and a faint compass glow at most.**

### 12.3 Passenger decks

- They were well lit. Lawrence Beesley, from boat 13: "hundreds of portholes, all her saloons and other rooms brilliant with light". [S-Beesley] Groves, of the ship he saw, said she had "a lot of light". [S-Groves]
- The funnels and hull had no floodlighting. Beesley describes a "black outline" with the stars blotted out behind it. **At night the funnels should read as silhouettes**, with faint spill at the base.
- Woolner mentions "the electric lights along the ceiling of A deck". [S-Woolner] The boat deck had lamps on the emergency circuit. [S-BoT]
- Lamp count and spacing: [G]. Suggested: ceiling lamps every 5–6 m on A and B deck promenades, and bulkhead lamps every 8–10 m on the boat-deck houses. [E]
- By 11.40 p.m. some cabins would be dark. Lighting 60–75% of portholes, at random, is an estimate. [E] Many stairways and passages stayed lit all night.

### 12.4 Lamp colour

- About 10,000 lamps of 16 to 100 candlepower at 100 volts. Most had tantalum filaments; carbon filaments were used in cargo spaces and portables. [S-BoT] [S-Shipbuilder-7]
- I found no published colour temperature for tantalum. A 1909 tungsten lamp is listed at 2,475 K, and tantalum was less efficient, so it was cooler. [S-Lamptech] My estimates: tantalum about 2,300 K, carbon about 2,100 K. [E]
- First-class rooms had special dimming lamps for a low light. [S-BoT] That is a good reason to give some portholes a much weaker glow.

| Source | K | sRGB at full brightness | linear RGB |
|---|---|---|---|
| Tantalum, normal | 2,300 | `#FF9D38` | 1, 0.337, 0.040 |
| Carbon | 2,100 | `#FF9323` | 1, 0.291, 0.017 |
| Failing supply | 1,500 | `#FF6B00` | 1, 0.146, 0 |
| Last glow | 1,000 | `#FF3000` | 1, 0.029, 0 |

These are raw blackbody values (my calculation). An adapted eye or an exposed photograph sees them as much paler: about `#FFD9A0` for the lamp itself, saturated only in the falloff. [E]

### 12.5 As she sank

- **Late on, the lamps reddened.** Woolner, on A deck near the end: the ceiling lights "were beginning to turn red, just a glow, a red sort of glow". [S-Woolner]
- Quartermaster Bright, who left in the last port collapsible (D), said the lights had gone out in the forward part while the after part still had hers. [S-Bright]
- Beesley says the lights shone "without a flicker all night", then went out suddenly, came on for a moment, and went out for good. [S-Beesley] Witnesses disagree about the last minutes; use the timeline notes for the exact moment.

---

## 13. How to tell it is Titanic at a glance

1. The forward half of A deck is glazed in; the after half is open.
2. B-deck windows are irregularly spaced.
3. 16 portholes on the port side of the forecastle.
4. The bridge wing cabs stand proud of the hull side.
5. Four evenly spaced, equally raked tan funnels with black tops about 28% of their height. The fourth makes no smoke.
6. A gold line from stem to stern, with white forecastle and poop sides above it.
7. Boats in two groups of four a side, with a long gap between. **Only 20**, not Olympic's later double rows.
8. A nearly plumb stem, a long low sheer and a rounded counter.

---

## 14. Disputed or uncertain

| Item | Positions | Suggested |
|---|---|---|
| Centre propeller | 3 blades, 17 ft (H&W notebook), against the traditional 4 as on Olympic. Halpern argues that a photograph of a propeller on a barge shows it; one reader sees 17 ft 6 in in the notebook | 3 blades, noted as "recorded in the builder's notebook" |
| Funnel height | 1911 profile centre 52.6; TRMA rigging drawing about 1.5 m lower; 175 ft quoted | 52.6 at the centre |
| Funnel colour | browner tan against paler, yellower buff | `#C9935A` |
| Red paint line height | no source found | y ≈ 10.6 |
| Crow's nest height | BoT "about 95 ft" above the water; plans give 90–93 ft to the eye | plan value |
| Masthead truck | 205 ft above water (y 73.0) against 70.7–72.2 measured | 71.5 |
| Aft boat positions | plans differ by up to 1.8 m | table in 7 |
| Aerial wires | four (BoT), two (Shipbuilder, 1911) | four |
| B-deck window sizes; A-deck screen panes | not found | estimate, flagged |
| Lights at the end | red glow, flicker or none; when they failed | see timeline notes |
| Sheer at the bow | +3.1 m (plan) or +3.5 m (BoT, derived) | 3.1–3.3 |

**Not found (gaps):** height of the red line; mast diameters; full ventilator list; lamp positions; stern and Morse lamp positions; letter heights; A-deck screen pane sizes; stanchion spacing; propeller rotation; funnel pipe diameters.

---

## 15. Values in one block

Centres, metres, same frame. Tags and errors are in the sections above. `*` marks an estimate.

```json
{
  "bridgeEye": { "x": 71.0, "y": 31.1, "z": 0 },
  "crowsNest": { "x": 92.8, "floorY": 36.3, "rimY": 37.8, "eyeY": 38.0 },
  "funnels": [
    { "x": 53.9, "baseY": 31.7, "topX": 50.8, "topY": 52.6 },
    { "x": 18.3, "baseY": 31.7, "topX": 14.9, "topY": 52.6 },
    { "x": -17.7, "baseY": 31.7, "topX": -20.9, "topY": 52.6 },
    { "x": -53.0, "baseY": 31.7, "topX": -56.1, "topY": 52.6 }
  ],
  "funnelSection": { "length": 7.47, "width": 5.79, "rakeDeg": 9.46, "blackFromY": 46.5 },
  "masts": [
    { "name": "fore", "x": 94.2, "baseY": 24.6, "topX": 86.3, "topY": 71.5, "rakeDeg": 9.7 },
    { "name": "main", "x": -87.3, "baseY": 27.4, "topX": -95.1, "topY": 71.5, "rakeDeg": 10.0 }
  ],
  "forwardWell": { "x0": 75.9, "x1": 90.5, "deckY": 21.1 },
  "aftWell": { "x0": -106.7, "x1": -94.2 },
  "navLights": [
    { "id": "masthead", "color": "white", "arcDeg": 225, "x": 89.5, "y": 55.0, "z": 0 },
    { "id": "port*", "color": "red", "arcDeg": 112.5, "x": 68.0, "y": 30.5, "z": -14.6 },
    { "id": "starboard*", "color": "green", "arcDeg": 112.5, "x": 68.0, "y": 30.5, "z": 14.6 },
    { "id": "stern*", "color": "white", "arcDeg": 135, "x": -138.0, "y": 25.0, "z": 0 }
  ],
  "deckY": { "boat": 28.22, "A": 25.32, "B": 22.58, "C": 19.84, "D": 16.64, "E": 13.89, "F": 11.30, "G": 8.86, "orlop": 6.43, "tankTop": 1.60 },
  "draught": { "load": 10.54, "collisionMean": 9.83, "collisionFwd": 9.37, "collisionAft": 10.29 }
}
```

---

## 16. Sources

| Code | Title | Author / institution | URL | Used for |
|---|---|---|---|---|
| S-BoT | Report on the Loss of the "Titanic" (1912): description of the ship | British Wreck Commissioner; Titanic Inquiry Project | https://www.titanicinquiry.org/BOTInq/BOTReport/botRepTitanic.php (also `botRepAccomo`, `botRepStructure`, `botRepWC`, `botRepLSApp`, `botRepElec`, `botRepGeneral`) | dimensions, deck heights, zones, boats, lamps |
| S-Halpern-stab, M-BP | A Matter of Stability and Trim | Samuel Halpern | http://www.titanicology.com/Titanica/Stability&Trim.pdf | draughts, hydrostatics, body plan |
| S-Halpern-WLA | What Lurks Ahead | Samuel Halpern | http://www.titanicology.com/Titanica/WhatLurksAhead.pdf | bridge horizon distance |
| – | Brace for Collision | Samuel Halpern | http://www.titanicology.com/Titanica/BraceForCollision.pdf | bulkhead frames C and D |
| S-Halpern-prop | Evidence Mounts (centre propeller) | Samuel Halpern | http://www.titanicology.com/Titanica/EvidenceMounts.pdf | centre propeller |
| S-Halpern-mast | Titanic's Masthead Light (2007) | Samuel Halpern; Great Lakes Titanic Society | https://glts.org/articles/halpern/masthead_light.html | navigation lights and arcs |
| M-1911 | Olympic and Titanic Side Plan, 1911 (public domain) | Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Olympic_and_Titanic_Side_Plan_1911.png | most measured x and y |
| – | Boat-deck plans with lifeboats | Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Titanic_lifeboats_on_boat_deck_plan.jpg | boats, deckhouses |
| M-SL | Titanic Sidelights Diagram | Giacobbe, research by Beveridge; TRMA | https://trmaarchive.com/articles/sidelights/lights.shtml | every porthole |
| S/M-TRMA-rig, S-TRMA-rig, M-TRMA | Titanic Rigging Reference | TRMA | https://trmaarchive.com/articles/Rigging/Titanic_Rigging_Reference_MainPage.htm | masts, stays, aerial |
| S-TRMA-basic | Basic measurements | TRMA | https://trmaarchive.com/basic.shtml | dimensions |
| S-TRMA-paint | Paint and Color Reference (2010) | Art Braunschweiger, TRMA | https://trmaarchive.com/paint | colours, line width |
| S-TRMA-buff | White Star Buff: Weighing the Evidence | Art Braunschweiger, TRMA | https://trmaarchive.com/articles/paints/WEBPAGE_Photographic%20Records%20of%20White%20Star%20Buff/White_Star_Buff_Weighing_the_Evidence.htm | funnel colour |
| S-TRMA-flags | Flag Reference (2005) | Art Braunschweiger, TRMA | https://trmaarchive.com/articles/flags/FLAG_REFERENCE_MultiPage_ver2.pdf | flags |
| S-TRMA-boats | The Titanic 30 ft. Main Lifeboats | Bob Read, TRMA | https://trmaarchive.com/db/db-02/br-db-2-lb.html | chocks, boat form |
| S-TRMA-Welin | The Welin Quadrant Davit (Engineering, 1 July 1910) | Mark Darrah, TRMA | https://trmaarchive.com/db/db-01/db_06.html | davits |
| S-TRMA-tech | Tech feature, November 2005 | TRMA | https://trmaarchive.com/articles/tech/TechFeatureNov2005.htm | compass platform |
| S-TRMA-vent | A Proposed Change in Ventilator #37 | Bob Read, TRMA | https://trmaarchive.com/articles/br_bob_read/br_bob_read.html | ventilators |
| S-Chirnside-VHL | Olympic's Ventilation, Heating & Lighting Systems | Mark Chirnside, TRMA | https://trmaarchive.com/oly_vhl.shtml | window sizes, fans (Olympic) |
| S-Mengot | Titanic's Blueprints | Roy Mengot | https://trmaarchive.com/db/db-01/db_09.html | camber |
| S-Shipbuilder-4, -7, -8 | The Shipbuilder, Midsummer 1911 (transcription, wording modernised by the site) | GG Archives | https://www.ggarchives.com/OT/Titanic/25-ImageLibrary/TheShipbuilder-04-PropellingMachinery.html (also `-07-ElectricalEquipment`, `-08-WorkingArrangements`) | funnels, whistles, cranes, masts, anchors |
| S-MM | 1:200 Titanic funnels | Model Monkey | https://www.model-monkey.com/product-page/1-200-titanic-funnels | funnel rake |
| S-TIS | Titanic fact sheet | Titanic International Society | https://titanicinternationalsociety.org/wp-content/uploads/2020/02/titanic-fact-sheet.pdf | 175 ft |
| S-TC | Frame numbering | Titanic Connections (search extract only) | https://www.titanicconnections.com/?p=2739 | frames |
| S-HW-note | Engine specifications as per the "engineering notebook" (search extract only) | Encyclopedia Titanica | https://encyclopedia-titanica.org/community/threads/38577 | wing propellers |
| S-Wiki | Titanic; Olympic-class ocean liner | Wikipedia | https://en.wikipedia.org/wiki/Titanic, https://en.wikipedia.org/wiki/Olympic-class_ocean_liner | rudder, A deck, fourth funnel |
| S-Wiki-bridge | Titanic navigation bridge | Wikipedia | https://en.wikipedia.org/wiki/Titanic_navigation_bridge | bridge and wheelhouse windows, blinds |
| S-TC-bridge | Titanic Tours – The Bridge (search extract only; I could not open the page) | Titanic Connections | https://titanicconnections.com/tag/titanic-history/ | wing cabs, sidelights |
| S-Hemming | British Inquiry, day 15 | Titanic Inquiry Project | https://www.titanicinquiry.org/BOTInq/BOTInq15Hemming01.php | dark forecastle |
| S-Groves | British Inquiry, day 8, Q8178 | Titanic Inquiry Project | https://www.titanicinquiry.org/BOTInq/BOTInq08Groves01.php | deck lights |
| S-Woolner | US Inquiry, day 10 | Titanic Inquiry Project | https://www.titanicinquiry.org/USInq/AmInq10Woolner02.php | red glow |
| S-Bright | US Inquiry, day 9 | Titanic Inquiry Project | https://www.titanicinquiry.org/USInq/AmInq09Bright02.php | lights aft |
| S-Beesley | The Loss of the S.S. Titanic (1912) | Lawrence Beesley; Project Gutenberg | https://www.gutenberg.org/ebooks/6675 | look at night |
| S-Lamptech | Museum of Electric Lamp Technology (search extract only) | lamptech.co.uk | https://www.lamptech.co.uk/IN%20Tantalum.htm | lamp colour |
