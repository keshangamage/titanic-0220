"""Every lit opening as a quad. COLOR_0 = (random, deck code, kind, 1)."""
import json
from pathlib import Path

import numpy as np

from . import geo as g
from . import upper
from .dims import *                                                       # noqa: F403

CODE = {"G": .1, "F": .2, "E": .3, "D": .4, "C": .5, "B": .6, "A": .7, "boat": .8, "bridge": .9, "sky": 1.0}
PORT, RECT, TALL = 0.0, .5, 1.0
IN = .0254
ALL = []                       # (centre, right, up, w, h, deck code, kind)
RNG = np.random.default_rng(1912)


def add(c, right, up, w, h, deck, kind):
    ALL.append((np.asarray(c, float), np.asarray(right, float), np.asarray(up, float), w, h, CODE[deck], kind))


def on_side(x, yy, w, h, deck, kind, s, width=hb, proud=.02):
    e = .25
    f = lambda a, b: float(width(a, b))
    z = f(x, yy)
    tx = np.array([2 * e, 0, (f(x + e, yy) - f(x - e, yy)) * s])
    ty = np.array([0, 2 * e, (f(x, yy + e) - f(x, yy - e)) * s])
    tx /= np.linalg.norm(tx); ty = ty - tx * (ty @ tx); ty /= np.linalg.norm(ty)
    n = np.cross(tx, ty) * s
    add(np.array([x, yy, z * s]) + n * proud, tx * s, ty, w, h, deck, kind)


def on_wall(x, z, yy, n, w, h, deck, kind, proud=.02):
    """n: outward normal in plan (nx, nz)."""
    n = np.array([n[0], 0, n[1]], float); n /= np.linalg.norm(n)
    add(np.array([x, yy, z]) + n * proud, np.cross([0, 1, 0], n), (0, 1, 0), w, h, deck, kind)


ROW = {"B": 2.0, "C": 2.1, "Du": 2.7, "D": 1.8, "E": 1.95, "F": 1.9, "G": 1.8}
PAIRED = {1: (-48, 33), -1: (-66, 33)}


def rise(level, x):
    """D, E, F and G decks climb a little more at the ends than the weather decks."""
    f, a = np.clip(x / hl.FP, 0, 1), np.clip(x / hl.AP, 0, 1)
    return {"D": (.75, .45), "E": (.75, .45), "F": (.75, .45), "G": (.75, .45)}.get(level, (0, 0))[0 if x > 0 else 1] * (f if x > 0 else a) ** 2


def sidelights():
    data = json.loads((Path(__file__).parent / "sidelights.json").read_text())
    for side_, s in (("starboard", 1), ("port", -1)):
        d = data[side_]
        for row, items in d.items():
            if row == "door":
                continue
            lv = "D" if row == "Du" else row
            xs = [i[0] for i in items]
            for k, (x, size) in enumerate(items):
                off = ROW[row]
                if row == "D" and not PAIRED[s][0] < x < PAIRED[s][1]:
                    off = 2.2
                yy = y(lv, x, off + rise(lv, x))
                if row == "B":
                    gap = min([abs(x - q) for q in (xs[k - 1:k] + xs[k + 1:k + 2])] or [9])
                    prom = (s == 1 and x < -44) or (12 < x < 29.2)
                    w, h = (.78, .98) if prom else (.52, .92)
                    on_side(x, y("B", x, 1.92), w, h, "B", RECT, s, plate)
                elif size == "win":
                    on_side(x, y("C", x, 2.12), .74, .8, "C", RECT, s, plate)
                else:
                    w, h = (19 * IN, 24 * IN) if size == "24x19" else (float(size) * IN,) * 2
                    if row == "C":
                        yy = max(yy, float(paint(x)) + h / 2 + .22)
                    x = min(max(x, float(hl.stern_x(yy)) + .6), float(hl.stem_x(yy)) - .6)
                    on_side(x, yy, w, h, lv, PORT, s, plate if lv == "C" else hb)


def upperworks():
    for s in (1, -1):
        for x in A_SCREEN:                                              # A-deck screen
            on_side(x, y("A", x, 1.98), .8, 1.08, "A", RECT, s, plate)
        z = upper.A_HOUSE_Z
        tall = [4.0, 6.7, 9.5, 12.3, 15.0, 17.9, 20.7, 23.5, 25.6, 28.1, 31.8, 33.8, -36.5, -39.3, -42.1, -19.7, -21.6, -69.2, -71.0]
        slim = [-14.1, -11.5, -10.1, -8.5, -5.8, -4.3, -1.4, 1.2]
        pair = [36.7, 38.3, 39.5, 41.3, 44.7, 46.5, 47.4, 48.5, 50.2, 52.1, 53.8, 54.7, 55.6, 57.4, 59.4, 61.2, 62.3, 64.0,
                -47.6, -49.6, -51.4, -53.0, -58.0, -59.7, -61.5, -63.2, -65.0, -73.4, -75.2, -77.0]
        for xs, w, h, yy, kind in ((tall, .8, 1.55, 1.35, TALL), (slim, .5, 1.5, 1.35, TALL), (pair, .62, .95, 1.5, RECT)):
            for x in xs:
                on_wall(x, z * s, y("A", x, yy), (0, s), w, h, "A", kind)
        for x in (-70.4, -74.0, -75.3, -77.3, -78.4, -79.9, -81.4, -82.9, -85.6, -88.3):
            on_wall(x, upper.B_HOUSE_Z * s, y("B", x, 1.45), (0, s), .6, .95, "B", RECT)
        # B-deck front and its corner recess
        for zz in (1.4, 3.8, 6.2, 8.4):
            on_wall(float(front(zz)) - .12, zz * s, y("B", 71, 1.85), (1, .18 * s if zz > 5 else 0), .5, .8, "B", RECT, .06)
        # after faces of the superstructure
        for zz in (2.2, 4.6, 7.0):
            on_wall(-79.0, zz * s, y("A", -79, 1.5), (-1, 0), .55, .9, "A", RECT)
            on_wall(-90.6, zz * s, y("B", -90, 1.5), (-1, 0), .55, .9, "B", RECT)
            on_wall(-90.0, zz * s, y("C", -90, 1.6), (-1, 0), .4, .4, "C", PORT)
            on_wall(POOP, zz * s, y("C", POOP, 1.6), (1, 0), .36, .36, "C", PORT)
        # deckhouses
        zo = upper.OFFICERS[3]
        for x in (37.0, 39.4, 41.2, 43.7, 45.4, 48.6, 50.2, 53.0, 55.9, 57.6, 60.4, 62.4) if s > 0 else (36.6, 38.9, 41.5, 44.6, 46.4, 49.3, 51.9, 54.4, 56.3, 59.0, 61.6):
            on_wall(x, zo * s, y("boat", x, 1.75), (0, s), .52, .72, "boat", RECT)
        for x in (26.6, 28.6, 31.8, 33.7):
            on_wall(x, upper.ENTRANCE[3] * s, y("boat", x, 1.55), (0, s), .71, 1.55, "boat", TALL)
        for x in (-35.0, -32.0, -29.4):
            on_wall(x, upper.TANKS[3] * s, y("boat", x, 1.7), (0, s), .36, .36, "boat", PORT)
        for x in (-73.6, -71.0, -68.4):
            on_wall(x, upper.SECOND[3] * s, y("boat", x, 1.6), (0, s), .6, 1.0, "boat", TALL)
        for x in (-56.5, -52.0, -47.0):
            on_wall(x, 3.1 * s, y("boat", x, 1.9), (0, s), .36, .36, "boat", PORT)
        for zz, a in ((.0, 0), (1.35, .19), (2.6, .37)):                # wheelhouse front: blinds down at night
            if zz or s > 0:
                on_wall(60.4 + 7.2 * np.cos(np.arcsin(zz / 7.2)), zz * s, y("boat", 67, 1.75), (1, np.tan(a) * s), .85, .85, "bridge", RECT, .05)
    for x in (13.8, 15.4, 17.1, 19.1, 21.0, 22.8):                      # gymnasium
        on_wall(x, upper.GYM[3], y("boat", x, 1.55), (0, 1), .71, 1.57, "boat", TALL)
    for x in (-21.5, -19.7, -16.6):
        on_wall(x, upper.MESS[3], y("boat", x, 1.7), (0, 1), .45, .65, "boat", RECT)
    # A-deck house front: a dozen narrow windows and doors, as in the Southampton photograph
    for zz in np.array([-6.4, -5.3, -4.2, -3.0, -1.7, -.6, .6, 1.7, 3.0, 4.2, 5.3, 6.4]):
        on_wall(68.4, zz, y("A", 68.4, 1.42), (1, 0), .54, 1.0, "A", RECT, .03)
    for c, u, w, pw, ph in upper.SKYLIGHTS:
        add(c, u, w, pw, ph, "sky", RECT)


def build():
    sidelights(); upperworks()
    n = len(ALL)
    C, U, W = (np.stack([a[k] for a in ALL]) for k in range(3))
    w, h, d, kind = (np.array([a[k] for a in ALL]) for k in (3, 4, 5, 6))
    w, h = w * 1.2, h * np.where(kind == PORT, 1.2, 1.16)              # the shader draws the frame in the outer part of each quad
    g.quads("windows", "glass", C, U, W, w, h, np.stack([RNG.random(n), d, kind, np.ones(n)], 1))
    print(f"[windows] {n}")
