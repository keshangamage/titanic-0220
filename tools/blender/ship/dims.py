"""
Where things are. Ship frame, metres (x forward of midships, y above keel, z starboard).

Values follow docs/research/ship-geometry.md (section 15). Where that has a gap, they are read off the 1911
Harland & Wolff side plan or, for whatever Titanic did not share with Olympic, the photographs taken at
Southampton and Queenstown in April 1912 (all public domain). Allow +-0.3 m along the ship and +-0.2 m in
height. Entries marked (E) are estimates.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hull_lines as hl                                                   # noqa: E402

SHEER = hl.sheer
hb = hl.half_breadth

# Deck heights at side amidships. All decks share the sheer.
BASE = {"G": 8.86, "F": 11.30, "E": 13.89, "D": 16.64, "C": hl.C_DECK, "B": hl.B_DECK, "A": 25.32, "boat": 28.22}
PAINT = 1.3               # the black stops this far above C deck, which is also the top of the well-deck bulwark
RED = 10.55               # top of the anti-fouling: no source, so the load line (E)


def Y(level, d=0.0):
    """Height function y(x, z) of a deck, with sheer."""
    b = BASE[level] + d
    return lambda x, z=0.0: b + SHEER(x) + 0.0 * np.asarray(z, float)


def y(level, x, d=0.0):
    return float(BASE[level] + d + SHEER(x))


def paint(x, z=0.0):
    return BASE["C"] + PAINT + SHEER(x) + 0.0 * np.asarray(z, float)


# ---- hull breaks
FCSTLE = 90.5             # after end of the forecastle
POOP = -106.7             # fore end of the poop
WELL_F = (74.7, FCSTLE)   # forward well deck
WELL_A = (POOP, -90.0)    # after well deck, partly under the overhang of B deck
AFT_END = -94.2           # A and B decks end here, over the after well
SIDE = (-90.0, 74.7)      # white C-deck plating
FRONT = 71.9              # front of the bridge, A and boat decks on the centreline
SWEEP = 3.0               # how far the front is swept back at the ship's side (photographs)
FRONT_SIDE = FRONT - SWEEP

# ---- openings in the white sides (Titanic, from the photographs)
B_OPEN_AFT = -68.6        # B-deck promenade is open abaft this
B_OPEN_FWD = 64.2         # and at the forward corner
A_OPEN_AFT = 3.2          # A-deck screen runs from here (Queenstown photograph; the quoted 192 ft would give +13)
A_OPEN_FWD = 62.2         # to here
A_BULWARK = -80.5         # solid A-deck bulwark starts; rails abaft it
BOAT_AFT = -75.9          # full-width boat deck
BOAT_END = -79.2          # narrow after extension
BOAT_END_Z = 9.7
JOINTS = (43.3, -26.2)    # expansion joints
A_SCREEN = [4.2 + 1.379 * k for k in range(29)] + [45.1 + 1.33 * k for k in range(13)]

# ---- funnels: x of the axis at y = 31.7, y of the mouth centre
RAKE = 1 / 6              # 2 in per foot
FUNNEL_X = (53.9, 18.3, -17.7, -53.0)
FUNNEL_BASE = 31.7
FUNNEL_TOP = 52.6
FUNNEL_LEN, FUNNEL_WID = 7.47, 5.79     # 24 ft 6 in by 19 ft
FUNNEL_BLACK = 6.1

# ---- masts: (x at deck, y at deck, x top, y top)
FORE = (94.2, 24.6, 86.3, 71.5)
MAIN = (-87.3, 27.4, -95.1, 71.5)
NEST = (92.8, 36.3)       # centre and floor of the crow's nest

# ---- lifeboats: number of the starboard boat -> x of its middle
BOATS = {1: 59.4, 3: 49.1, 5: 39.2, 7: 29.0, 9: -38.6, 11: -48.6, 13: -58.5, 15: -68.6}
BOAT_Z, CUTTER_Z = 12.8, 15.2           # 1 and 2 were carried swung out at sea
BOAT_KEEL = 0.5           # keel above the deck in the chocks
DAVIT_FOOT = 4.75         # from the boat's middle; the cutters' davits are a little closer

# ---- deck gear
HATCHES = {"1": (102.4, 106.3, 2.3, "B"), "2": (86.0, 90.2, 2.8, "C"), "3": (80.0, 83.8, 2.8, "C"),
           "5": (-98.5, -94.5, 2.6, "C"), "6": (-106.5, -103.6, 2.6, "C")}
# x, z, deck, radius, pulley height, direction the jib is stowed
CRANES = [(77.0, 8.6, "C", 8.2, 8.8, 1), (-91.3, 9.6, "B", 8.6, 8.0, -1), (-110.3, 8.2, "B", 8.6, 8.0, 1), (-80.0, 10.6, "A", 6.4, 6.1, -1)]
DOCKING = (-128.0, -125.3)


def plate(x, yy=99.0):
    """Half-breadth of the ship's side: the hull's own up to B deck, plumb above it."""
    x = np.asarray(x, float)
    return hb(x, np.minimum(yy, BASE["B"] + SHEER(x)))


def front(z, x=FRONT, sweep=SWEEP):
    """Plan curve of the bridge front: flat across the shelter, swept back to the wings."""
    a = np.clip((np.abs(np.asarray(z, float)) - 4.2) / (12.6 - 4.2), 0, 1)
    return x - sweep * a * a * (3 - 2 * a)
