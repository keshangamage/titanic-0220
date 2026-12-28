"""
Where everything is. The one place to change a position.

Sources
  bulkheads                 docs/research/flooding.md, section 1 (the water
                            volumes in src/data/compartments.ts use the same)
  deck heights, funnels     docs/research/ship-geometry.md, sections 3 and 15
  everything else           measured by eye from the builder's 1911 profile and
                            deck plans as published at the time. Allow ±1 m.

Ship frame, metres: x forward of midships, y above the keel, z to starboard.
Only things that touch the port half (z <= 0) are listed.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hull_lines as hull  # noqa: E402

BREAK_X = -22.9            # Frame 25 aft (flooding.md, section 6)
TORN = (-32.0, -14.0)      # where the structure is distorted

# Height of the deck at side amidships; sheer is added by dy().
# Decks that show outside sit a few centimetres under the exterior model's, so the
# two never fight for the same pixels.
Y = {'tank': 1.6, 'lorlop': 4.1, 'orlop': 6.43, 'G': 8.86, 'F': 11.3, 'E': 13.89, 'D': 16.62,
     'C': 19.69, 'B': 22.54, 'A': 25.25, 'boat': 28.15, 'roof': 30.9}
ORDER = list(Y)
THICK = {'tank': 0.16, 'roof': 0.14}
DECK_T = 0.2


def dy(deck, x):
    """Height of a deck's upper surface at x."""
    y = Y[deck]
    if deck == 'tank':
        # Level, 2.0 m under the engines, climbing forward of bulkhead B.
        x = np.asarray(x, float)
        return y + 0.4 * (hull.smooth(-49.4, -48.0, x) - hull.smooth(-27.4, -26.0, x)) \
            + 1.9 * np.clip((x - 101.8) / 13.7, 0, 1.3) ** 1.3
    return y + hull.sheer(x)


def thick(deck):
    return THICK.get(deck, DECK_T)


def under(deck, x):
    """Height of the underside of a deck (a room's ceiling)."""
    return dy(deck, x) - thick(deck)


def above(deck):
    return ORDER[ORDER.index(deck) + 1]


# ---------------------------------------------------------------- bulkheads
# id, x, deck it reaches, [(from deck, to deck, x)] where the upper part steps.
BULKHEADS = [
    ('A', 115.5, 'D', [('E', 'D', 118.6)]),
    ('B', 101.8, 'D', [('G', 'D', 99.6)]),
    ('C', 86.3, 'E', []),
    ('D', 70.7, 'E', [('F', 'E', 69.4)]),
    ('E', 54.3, 'E', []),
    ('F', 36.9, 'E', []),
    ('G', 19.5, 'E', [('F', 'E', 18.5)]),
    ('H', 2.1, 'E', []),
    ('J', -16.2, 'E', []),
    ('K', -27.1, 'D', []),
    ('L', -48.2, 'D', []),
    ('M', -65.5, 'D', [('orlop', 'G', -64.6)]),
    ('N', -84.7, 'D', []),
    ('O', -101.2, 'D', []),
    ('P', -118.6, 'D', []),
]
BX = {b[0]: b[1] for b in BULKHEADS}
BULKHEAD_T = 0.35
TUNNEL_TOP, TUNNEL_W = 4.87, 1.61      # the firemen's passage

COMPARTMENTS = [
    ('forepeak', 115.5, 129.5), ('hold1', 101.8, 115.5), ('hold2', 86.3, 101.8), ('hold3', 70.7, 86.3),
    ('br6', 54.3, 70.7), ('br5', 36.9, 54.3), ('br4', 19.5, 36.9), ('br3', 2.1, 19.5),
    ('br2', -16.2, 2.1), ('br1', -27.1, -16.2), ('engines', -48.2, -27.1), ('turbine', -65.5, -48.2),
    ('dynamo', -84.7, -65.5), ('tunnel-fwd', -101.2, -84.7), ('tunnel-aft', -118.6, -101.2),
    ('afterpeak', -129.5, -118.6),
]


def bulkhead_spans(b):
    """[(y0, y1, x)] from the tank top up to the underside of its top deck."""
    _, x, top, steps = b
    y0, end = float(dy('tank', x)), float(under(top, steps[-1][2] if steps and steps[-1][1] == top else x))
    if not steps:
        return [(y0, end, x)]
    lo, hi, xs = steps[0]
    a = float(dy(lo, xs))
    c = end if hi == top else float(dy(hi, xs))
    out = [(y0, a, x), (a, c, xs)]
    if hi != top:
        out.append((c, end, x))
    return out


def bulkhead_faces(deck):
    """[(x)] of bulkheads that pass through the level of this deck's plating."""
    out = []
    for b in BULKHEADS:
        for y0, y1, x in bulkhead_spans(b):
            y = float(dy(deck, x)) - 0.02
            if y0 + 0.3 < y < y1:
                out.append(x)
    return out


# ------------------------------------------------------------------ funnels
FUNNEL_X = [54.1, 18.2, -17.6, -52.8]
FUNNEL_BASE = 31.3

# ------------------------------------------------------------- deck extents
# On the centreline: (deck, aft end, forward end).
EXTENT = [
    ('tank', -118.6, 115.5), ('lorlop', 101.8, 115.5),
    ('orlop', -125.4, -64.6), ('orlop', 70.7, 123.5),
    ('G', -126.4, -64.6), ('G', 70.7, 127.6),
    ('F', -127.6, 128.5), ('E', -128.6, 129.0), ('D', -128.8, 129.4), ('C', -134.2, 129.7),
    ('B', -137.6, -106.4), ('B', -94.3, 74.7), ('B', 89.6, 130.0),
    ('A', -94.2, 71.7), ('boat', -79.1, 71.7),
    ('roof', -75.0, -66.8), ('roof', -59.3, -43.6), ('roof', -37.0, -28.0), ('roof', -24.0, -11.0), ('roof', 10.4, 71.6),
]


def _reach(deck, a, b):
    """Carry a deck right up to the stem, the stern frame or the counter."""
    if b > 120:
        b = float(hull.stem_x(dy(deck, b))) - 0.32
    if a < -120:
        a = float(hull.stern_x(dy(deck, a))) + 0.32 if deck in 'BC' else -128.72
    return deck, a, b


EXTENT = [_reach(*e) for e in EXTENT]

# ------------------------------------------------------------------ openings
# name: ([decks], x0, x1, z far, z near). Holes in decks.
HOLES = {
    'casing1': (['E', 'D', 'C', 'B', 'A', 'boat', 'roof'], 49.0, 59.6, -3.0, 0),
    'casing1f': (['F'], 44.2, 53.4, -5.2, 0), 'casing1g': (['F'], 55.2, 64.4, -4.4, 0),
    'casing2': (['E', 'D', 'C', 'B', 'A', 'boat', 'roof'], 12.9, 23.5, -3.0, 0),
    'casing2f': (['F'], 20.4, 29.4, -5.2, 0), 'casing2g': (['F'], 8.0, 17.6, -5.2, 0),
    'casing3': (['E', 'D', 'C', 'B', 'A', 'boat', 'roof'], -22.9, -12.3, -3.0, 0),
    'casing3f': (['F'], -15.2, -6.4, -5.2, 0), 'casing3g': (['F'], -26.2, -17.2, -5.2, 0),
    'engineF': (['F', 'E'], -48.02, -27.28, -7.7, 0),
    'engineUp': (['D', 'C', 'B', 'A', 'boat', 'roof'], -37.0, -29.0, -2.9, 0),
    'turbineF': (['F'], -65.3, -48.38, -6.7, 0),
    'turbineUp': (['E', 'D', 'C', 'B', 'A', 'boat'], -57.6, -48.9, -2.0, 0),
    'stairFwd': (['boat', 'A', 'B', 'C'], 30.2, 34.9, -3.2, 0), 'stairFwdD': (['D'], 30.9, 34.6, -1.7, 0),
    'lift': (['A', 'B', 'C', 'D'], 35.15, 37.3, -3.2, 0),
    'stairAft': (['A', 'B'], -44.4, -39.7, -3.0, 0),
    'domeFwd': (['roof'], 27.6, 34.2, -2.7, 0), 'domeAft': (['boat'], -42.1, -37.6, -2.5, 0),
    'raisedLounge': (['boat'], -12.1, 10.3, -8.5, 0), 'raisedSmoke': (['boat'], -65.9, -57.8, -8.5, 0),
    'stair2fwd': (['boat', 'A', 'B', 'C', 'D', 'E'], -73.6, -69.2, -2.6, 0),
    'stair2aft': (['B', 'C', 'D', 'E', 'F'], -93.6, -89.3, -2.6, 0),
    'stair3aft': (['C', 'D', 'E'], -117.2, -113.0, -2.4, 0),
    'stair3mid': (['E'], -2.4, 1.5, -2.4, 0),
    'hatch1': (['lorlop', 'orlop', 'G', 'F', 'E', 'D', 'C', 'B'], 102.6, 106.2, -2.1, 0),
    'hatch2': (['orlop', 'G', 'F', 'E', 'D', 'C'], 86.7, 89.3, -2.6, 0),
    'hatch3': (['orlop', 'G', 'F', 'E', 'D', 'C'], 80.3, 83.9, -2.9, 0),
    'aftHatchA': (['orlop', 'G', 'F', 'E', 'D', 'C'], -98.4, -95.0, -2.2, 0),
    'aftHatchB': (['orlop', 'G', 'F', 'E', 'D', 'C'], -106.4, -103.6, -2.2, 0),
    'squash': (['F'], 71.8, 79.4, -3.05, 0),
    'spiral': (['lorlop', 'orlop', 'G', 'F', 'E'], 97.9, 99.3, -2.9, -1.5),
}


def holes_in(deck):
    return [(n, h[1], h[2], h[3], h[4]) for n, h in HOLES.items() if deck in h[0]]


def cut_out(spans, x0, x1):
    return [s for p, q in spans for s in ((p, min(q, x0)), (max(p, x1), q)) if s[1] - s[0] > 0.04]


def solid_ranges(deck):
    """Stretches of deck edge visible in the cut: not open, not a bulkhead."""
    out = []
    for d, a, b in EXTENT:
        if d != deck:
            continue
        spans = [(a, b)]
        for _, x0, x1, _, z1 in holes_in(deck):
            if z1 == 0:
                spans = cut_out(spans, x0, x1)
        for x in bulkhead_faces(deck):
            spans = cut_out(spans, x - BULKHEAD_T / 2, x + BULKHEAD_T / 2)
        out += spans
    return sorted(out)


# Low raised roofs that gave the lounge, reading room and smoking room more height.
RAISED = [(-12.1, 10.3, 1.0), (-65.9, -57.8, .8)]

# ------------------------------------------------------------------ boilers
FLOOR_BR = 2.4             # boiler-room plates
BOILER_R, BOILER_L, BOILER_L1 = 2.4, 6.1, 3.58
BOILER_Y = 5.05
BOILER_ROOMS = [           # room, boiler centre x, z positions, single-ended
    (6, 62.1, (-2.6, -7.75), False), (5, 45.6, (0, -5.05, -10.05), False), (4, 28.2, (0, -5.05, -10.05), False),
    (3, 10.8, (0, -5.05, -10.05), False), (2, -7.2, (0, -5.05, -10.05), False), (1, -23.3, (0, -5.05, -10.05), True),
]
# Transverse coal bunkers: aft end, forward end, share filled. The forward bunker
# of room 5 was empty that night (Barrett, British inquiry). The other levels are
# ILLUSTRATIVE.
BUNKERS = [(66.9, 70.7, .72), (54.3, 56.9, .55), (51.3, 54.3, 0.0), (36.9, 39.7, .62), (33.6, 36.9, .8),
           (19.5, 22.3, .5), (16.3, 19.5, .68), (2.1, 4.7, .58), (-2.0, 2.1, .74), (-16.2, -13.4, .45),
           (-20.4, -16.2, .66)]

# ------------------------------------------------------------- engine spaces
ENGINE_Z = -4.9            # port reciprocating engine
SHAFT_Y = 3.75
CYLINDERS = [('lp', -30.6, 1.62), ('hp', -35.2, 1.12), ('ip', -39.8, 1.42), ('lp', -44.4, 1.62)]
TURBINE = (-61.0, -52.6)

# --------------------------------------------------------------------- rooms
# (deck, x0, x1, kind, depth, name). Depth is from the centreline to the back
# wall; 0 means out to the ship's side.
ROOMS = [
    # Boat deck houses
    ('boat', 64.0, 67.5, 'bridge', 3.2, 'wheelhouse'), ('boat', 59.8, 64.0, 'officer', 3.0, 'officers'),
    ('boat', 43.2, 48.8, 'officer', 3.0, 'officers'), ('boat', 39.6, 43.2, 'marconi', 3.2, 'marconi'),
    ('boat', 25.5, 37.4, 'stairhall', 7.2, 'grandStair'),
    ('boat', -75.2, -67.0, 'stair2', 3.0, 'secondStair'),
    # A deck
    ('A', 66.0, 68.2, 'bath', 3.0, 'staterooms'), ('A', 60.0, 66.0, 'stateroom', 3.0, 'staterooms'),
    ('A', 43.4, 48.8, 'stateroom', 3.0, 'staterooms'), ('A', 40.2, 43.4, 'bath', 3.0, 'staterooms'),
    ('A', 23.7, 40.2, 'stairhall', 8.0, 'grandStair'),
    ('A', 2.0, 12.7, 'reading', 7.8, 'readingRoom'), ('A', -12.1, 2.0, 'lounge', 8.4, 'lounge'),
    ('A', -28.8, -23.1, 'pantry', 3.4, 'loungePantry'),
    ('A', -48.7, -37.2, 'stairhall', 8.0, 'aftStair'),
    ('A', -66.6, -57.8, 'smoke1', 8.0, 'firstSmoke'),
    ('A', -76.6, -66.6, 'stair2', 3.0, 'secondStair'), ('A', -79.4, -76.6, 'fan', 3.0, 'fanRoom'),
    # B deck
    ('B', 67.0, 71.5, 'stateroom', 3.2, 'staterooms'), ('B', 61.4, 67.0, 'stateroom', 3.2, 'staterooms'),
    ('B', 43.4, 48.8, 'stateroom', 3.2, 'staterooms'), ('B', 41.0, 43.4, 'bath', 3.2, 'staterooms'),
    ('B', 23.7, 41.0, 'stairhall', 9.0, 'grandStair'),
    ('B', 7.0, 12.7, 'stateroom', 3.2, 'staterooms'), ('B', 1.8, 7.0, 'stateroom', 3.2, 'staterooms'),
    ('B', -3.4, 1.8, 'stateroom', 3.2, 'staterooms'), ('B', -8.6, -3.4, 'stateroom', 3.2, 'staterooms'),
    ('B', -12.1, -8.6, 'lav', 3.2, 'staterooms'), ('B', -28.8, -23.1, 'bath', 3.2, 'staterooms'),
    ('B', -48.7, -37.2, 'stairhall', 8.0, 'aftStair'),
    ('B', -68.0, -57.8, 'restaurant', 12.4, 'restaurant'),
    ('B', -74.6, -68.0, 'stair2', 3.0, 'secondStair'), ('B', -84.4, -74.6, 'smoke2', 7.0, 'secondSmoke'),
    ('B', -88.8, -84.4, 'lobby2', 3.0, 'secondEntrance'), ('B', -94.1, -88.8, 'stair2', 3.0, 'secondStairAft'),
    # C deck
    ('C', 119.4, 125.4, 'store', 0, 'boatswainStore'), ('C', 106.4, 119.4, 'windlass', 0, 'windlass'),
    ('C', 97.0, 102.4, 'mess', 5.0, 'firemensMess'), ('C', 89.7, 97.0, 'galley', 5.0, 'crewGalley'),
    ('C', 71.0, 74.6, 'stateroom', 3.4, 'staterooms'), ('C', 65.6, 71.0, 'stateroom', 3.4, 'staterooms'),
    ('C', 59.8, 65.6, 'lav', 3.4, 'staterooms'),
    ('C', 43.6, 48.8, 'stateroom', 3.4, 'staterooms'), ('C', 41.4, 43.6, 'bath', 3.4, 'staterooms'),
    ('C', 23.7, 41.4, 'stairhall', 9.4, 'grandStair'),
    ('C', 7.0, 12.7, 'stateroom', 3.4, 'staterooms'), ('C', 1.8, 7.0, 'stateroom', 3.4, 'staterooms'),
    ('C', -3.4, 1.8, 'stateroom', 3.4, 'staterooms'), ('C', -8.6, -3.4, 'stateroom', 3.4, 'staterooms'),
    ('C', -12.1, -8.6, 'lav', 3.4, 'staterooms'), ('C', -28.8, -23.1, 'store', 3.4, 'stores'),
    ('C', -46.0, -37.2, 'stairhall', 9.4, 'aftStair'), ('C', -48.7, -46.0, 'barber', 3.4, 'barber'),
    ('C', -65.8, -57.8, 'saloon3', 5.0, 'maidsSaloon'), ('C', -74.6, -65.8, 'stair2', 3.4, 'secondStair'),
    ('C', -88.0, -74.6, 'library', 8.0, 'secondLibrary'), ('C', -94.1, -88.0, 'stair2', 3.4, 'secondStairAft'),
    ('C', -117.6, -106.5, 'stair3', 4.4, 'thirdStair'), ('C', -124.6, -117.6, 'smoke3', 0, 'thirdSmoke'),
    ('C', -133.6, -124.6, 'steering', 0, 'steeringGear'),
    # D deck
    ('D', 120.6, 126.6, 'store', 0, 'stores'), ('D', 106.4, 120.6, 'dorm', 0, 'firemen'),
    ('D', 99.8, 102.4, 'lav', 3.2, 'firemen'), ('D', 89.6, 99.4, 'openspace', 0, 'thirdOpen'),
    ('D', 84.1, 86.6, 'openspace', 0, 'thirdOpen'), ('D', 75.6, 80.1, 'openspace', 0, 'thirdOpen'),
    ('D', 71.4, 75.6, 'stateroom', 3.6, 'staterooms'), ('D', 66.0, 71.4, 'stateroom', 3.6, 'staterooms'),
    ('D', 59.8, 66.0, 'lav', 3.6, 'staterooms'), ('D', 43.4, 48.8, 'stateroom', 3.6, 'staterooms'),
    ('D', 41.4, 43.4, 'bath', 3.6, 'staterooms'), ('D', 23.7, 41.4, 'reception', 0, 'reception'),
    ('D', -12.1, 12.7, 'dining1', 0, 'diningSaloon'), ('D', -28.8, -23.1, 'pantry', 6.0, 'saloonPantry'),
    ('D', -48.7, -37.2, 'galley', 0, 'galley'), ('D', -66.0, -57.8, 'hospital', 5.0, 'hospital'),
    ('D', -88.0, -66.0, 'dining2', 0, 'secondDining'), 
    ('D', -94.6, -88.0, 'stair2', 3.2, 'secondStairAft'), ('D', -100.9, -98.6, 'cabin2', 3.2, 'secondCabins'), ('D', -103.4, -101.5, 'store', 3.2, 'secondCabins'),
    ('D', -112.4, -106.6, 'cabin2', 3.2, 'secondCabins'), ('D', -118.0, -112.4, 'stair3', 4.4, 'thirdStair'),
    ('D', -122.6, -118.0, 'cabin3', 3.0, 'thirdCabins'), ('D', -127.6, -122.6, 'store', 0, 'stores'),
    # E deck
    ('E', 118.8, 126.4, 'store', 0, 'stores'), ('E', 106.4, 118.3, 'dorm', 0, 'trimmers'),
    ('E', 99.8, 102.4, 'lav', 3.0, 'trimmers'), ('E', 95.2, 99.4, 'dorm', 3.4, 'seamen'),
    ('E', 89.6, 95.2, 'mess', 3.4, 'seamen'), ('E', 84.1, 86.6, 'cabin3', 3.2, 'thirdCabins'),
    ('E', 75.8, 80.1, 'lobby3', 0, 'scotlandRoad'), ('E', 70.6, 75.8, 'cabin2', 3.2, 'cabinsE'),
    ('E', 65.4, 70.6, 'cabin2', 3.2, 'cabinsE'), ('E', 59.8, 65.4, 'lav', 3.2, 'cabinsE'),
    ('E', 43.8, 48.8, 'cabin2', 3.2, 'cabinsE'), ('E', 38.6, 43.8, 'cabin2', 3.2, 'cabinsE'),
    ('E', 29.4, 38.6, 'stairE', 4.6, 'grandStair'), ('E', 23.7, 29.4, 'lobby2', 4.6, 'cabinsE'),
    ('E', 6.4, 12.7, 'cabin2', 3.2, 'cabinsE'), ('E', 1.8, 6.4, 'cabin2', 3.2, 'cabinsE'),
    ('E', -3.4, 1.8, 'stair3', 4.4, 'thirdStairMid'), ('E', -8.6, -3.4, 'cabin2', 3.2, 'cabinsE'),
    ('E', -12.1, -8.6, 'lav', 3.2, 'cabinsE'), ('E', -26.8, -23.1, 'store', 3.2, 'stores'),
    ('E', -65.2, -57.8, 'cabin2', 3.0, 'cabinsE'),
    ('E', -68.8, -65.8, 'store', 3.0, 'stores'), ('E', -74.4, -68.8, 'stair2', 3.0, 'secondStair'),
    ('E', -79.4, -74.4, 'cabin2', 3.2, 'secondCabins'), ('E', -84.4, -79.4, 'cabin2', 3.2, 'secondCabins'),
    ('E', -88.9, -85.0, 'cabin2', 3.2, 'secondCabins'), ('E', -94.6, -88.9, 'stair2', 3.2, 'secondStairAft'),
    ('E', -100.9, -98.6, 'cabin2', 3.0, 'secondCabins'), ('E', -103.4, -101.5, 'store', 3.0, 'stores'), ('E', -112.4, -106.6, 'cabin3', 3.0, 'thirdCabins'),
    ('E', -118.3, -112.4, 'stair3', 3.6, 'thirdStair'), ('E', -123.2, -118.9, 'cabin3', 2.4, 'thirdCabins'),
    ('E', -127.8, -123.2, 'store', 0, 'stores'),
    # F deck
    ('F', 115.7, 125.6, 'store', 0, 'stores'), ('F', 106.4, 115.3, 'dorm', 0, 'firemen'),
    ('F', 99.9, 102.4, 'lav', 2.9, 'firemen'), ('F', 95.0, 99.3, 'cabin3', 3.0, 'thirdCabins'),
    ('F', 89.6, 95.0, 'cabin3', 3.0, 'thirdCabins'), ('F', 84.1, 86.0, 'store', 3.0, 'stores'),
    ('F', 64.6, 69.1, 'cabin3', 3.0, 'thirdCabins'), ('F', 37.2, 44.0, 'fan', 3.4, 'fanRoom'),
    ('F', 29.6, 36.6, 'linen', 3.4, 'linen'), ('F', 2.4, 7.8, 'fan', 3.4, 'fanRoom'),
    ('F', -6.2, 1.8, 'dining3', 0, 'thirdDining'),
    ('F', -69.0, -65.8, 'store', 3.0, 'stores'), ('F', -74.4, -69.0, 'stair2', 3.0, 'secondStair'),
    ('F', -79.6, -74.4, 'cabin2', 3.0, 'secondCabins'), ('F', -84.4, -79.6, 'cabin2', 3.0, 'secondCabins'),
    ('F', -88.9, -85.0, 'cabin2', 3.0, 'secondCabins'), ('F', -94.6, -88.9, 'stair2', 3.0, 'secondStairAft'),
    ('F', -100.9, -98.6, 'cabin2', 3.0, 'secondCabins'), ('F', -103.4, -101.5, 'store', 3.0, 'stores'), ('F', -112.4, -106.6, 'cabin3', 3.0, 'thirdCabins'),
    ('F', -118.3, -112.4, 'stair3', 2.6, 'thirdStair'), ('F', -127.0, -118.9, 'store', 0, 'stores'),
    # G deck
    ('G', 115.7, 125.2, 'store', 0, 'stores'), ('G', 106.4, 115.3, 'dorm', 0, 'leadingFiremen'),
    ('G', 99.9, 102.4, 'store', 3.0, 'stores'), ('G', 89.6, 99.3, 'openberth', 0, 'thirdOpenBerths'),
    ('G', 71.0, 79.6, 'squash', 3.05, 'squashCourt'), ('G', 84.1, 86.0, 'mailroom', 4.0, 'postOffice'),
    ('G', -74.6, -65.75, 'store', 4.0, 'provisions'), ('G', -103.4, -101.45, 'store', 2.6, 'stores'), ('G', -84.4, -74.6, 'store', 4.0, 'provisions'),
    ('G', -88.9, -85.0, 'cabin3', 2.8, 'thirdCabins'), ('G', -94.6, -88.9, 'stair2', 2.8, 'secondStairAft'), ('G', -100.9, -98.6, 'store', 2.8, 'stores'),
    ('G', -113.0, -106.6, 'cabin3', 2.6, 'thirdCabins'),
    ('G', -118.3, -113.0, 'cabin3', 2.0, 'thirdCabins'),
    # Orlop deck. Cargo spaces are filled by cargo.py.
    ('orlop', 71.0, 80.0, 'mailroom', 6.0, 'mailRoom'),
    ('orlop', -74.8, -64.85, 'provision', 6.0, 'coldStores'), ('orlop', -84.4, -74.8, 'provision', 6.0, 'coldStores'),
]
