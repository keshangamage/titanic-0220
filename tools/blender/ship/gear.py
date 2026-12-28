"""Deck gear: masts, crow's nest, davits, cranes, ventilators, winches, docking bridge and the rest."""
import math

import numpy as np

from . import geo as g
from . import upper
from .dims import *                                                       # noqa: F403

F = "fittings"


def B(x, d=0.0, level="boat"):
    return y(level, x, d)


# ------------------------------------------------------------------ masts
def mast_x(m, yy):
    return m[0] + (m[2] - m[0]) * (yy - m[1]) / (m[3] - m[1])


def masts():
    for m in (FORE, MAIN):
        y0 = m[1] - 1.8
        h = np.array([y0, m[1] + 6, m[1] + 14, 49.2, 49.6, 58, 58.3, 66, m[3]])
        r = np.array([.46, .45, .42, .37, .27, .24, .19, .15, .07])
        p = np.stack([mast_x(m, h), h, 0 * h], 1)
        g.tube(F, "funnel_buff", p[:8], r[:8], 16)
        g.tube(F, "wood", p[7:], r[7:], 10)
        ax = p[-1] - p[0]; ax /= np.linalg.norm(ax)
        for hh, rr in ((49.4, .43), (58.1, .3), (67.9, .2)):          # hounds
            c = np.array([mast_x(m, hh), hh, 0])
            g.lathe(F, "metal_dark", c - ax * .15, [(rr, 0), (rr, .3)], ax, 14, cap0=True)
        g.lathe(F, "metal_dark", (mast_x(m, m[1]), m[1] - .25, 0), [(.62, 0), (.62, .3), (.5, .42)], (0, 1, 0), 16)
        g.lathe(F, "wood", p[-1] - ax * .02, [(.13, 0), (.13, .1), (.02, .14)], ax, 8)
    # crow's nest: a bucket on the fore side of the mast
    x, f = NEST
    r = .78
    a = np.linspace(0, 2 * np.pi, 22, endpoint=False)
    ring = lambda rr, yy: np.stack([x + rr * np.cos(a), np.full(22, yy), rr * np.sin(a)], 1)
    g.grid(F, "white", np.stack([ring(r, f), ring(r, f + 1.35)], 1), lambda c: c - [x, f + .6, 0], close=True)
    g.grid(F, "white", np.stack([ring(r - .05, f), ring(r - .05, f + 1.35)], 1), lambda c: np.array([x, f + .6, 0]) - c, close=True)
    g._fan(F, "wood", ring(r, f + .02), np.array([0, 1, 0])); g._fan(F, "white", ring(r + .06, f - .02), np.array([0, -1, 0]))
    g.tube(F, "wood", np.vstack([ring(r - .02, f + 1.38), ring(r - .02, f + 1.38)[:1]]), .05, 5, caps=False)
    g.box(F, "metal_dark", (x + .1, f - .16, 0), (1.3, .2, .5))
    for s in (1, -1):
        g.beam(F, "metal_dark", (x + .5, f - .1, .3 * s), (x - .55, f - 1.1, .18 * s), .07, .07)
    g.lathe(F, "brass", (mast_x(FORE, f + 2.25) + .62, f + 2.3, 0), [(.03, 0), (.08, -.02), (.12, -.12), (.17, -.3), (.2, -.36)], (0, 1, 0), 12, cap1=False)
    g.beam(F, "metal_dark", (mast_x(FORE, f + 2.32), f + 2.34, 0), (mast_x(FORE, f + 2.3) + .7, f + 2.34, 0), .05, .05)
    # masthead light on its bracket
    lx, ly = 89.55, 55.0
    g.beam(F, "metal_dark", (mast_x(FORE, ly - .2), ly - .22, 0), (lx + .2, ly - .22, 0), .3, .05)
    g.lathe(F, "brass", (lx, ly - .2, 0), [(.13, 0), (.13, .32), (.05, .42)], (0, 1, 0), 10)
    # iron ladder from the hounds to the lamp
    for s in (.14, -.14):
        g.tube(F, "metal_dark", [(mast_x(FORE, q) - .32, q, s) for q in (49.6, 56)], .02, 3, caps=False)
    for q in np.arange(49.8, 56, .4):
        g.tube(F, "metal_dark", [(mast_x(FORE, q) - .32, q, -.14), (mast_x(FORE, q) - .32, q, .14)], .014, 3, caps=False)
    # cargo derrick, lashed upright abaft the foremast as in both April 1912 photographs (the 1911 plan shows it lowered)
    heel, head = np.array([mast_x(FORE, 26.0) - .72, 26.0, 0]), np.array([mast_x(FORE, 45.4) - .62, 45.4, 0])
    mid = lambda t: heel + (head - heel) * t
    g.tube(F, "funnel_buff", [heel, mid(.25), mid(.55), head], [.15, .2, .19, .12], 10)
    g.box(F, "metal_dark", heel + [.25, -.05, 0], (.7, .5, .45))
    g.box(F, "metal_dark", (mast_x(FORE, 44.9) - .3, 44.9, 0), (.75, .16, .4))


# ------------------------------------------------------------------ davits
def davit(x, toward, s, z0, tilt, deck_y):
    """Welin quadrant davit. toward: +-1, the way along the ship its head curls. tilt: radians outboard."""
    foot = np.array([x, deck_y + .42, z0 * s])
    ca, sa = math.cos(tilt), math.sin(tilt)
    pt = lambda u, v, w=0: foot + np.array([u * toward, v * ca - w * sa, (v * sa + w * ca) * s])
    arm = [(0, -.05), (0, .8), (-.03, 1.7), (.02, 2.4), (.2, 2.95), (.52, 3.36), (.9, 3.5), (1.15, 3.42)]
    g.tube(F, "white", [pt(*q) for q in arm], [.17, .17, .15, .135, .12, .11, .1, .09], 6)
    g.lathe(F, "metal_dark", pt(1.15, 3.36) - np.array([.05, 0, 0]), [(.11, 0), (.11, .1)], (1, 0, 0), 8, cap0=True)
    # quadrant: a toothed sector that rolls along the frame
    a = np.linspace(-1.05, 1.05, 9)
    R = .5
    for d in (-.1, .1):
        V = np.array([pt(d, .1)] + [pt(d, .1 - R * math.cos(q), R * math.sin(q)) for q in a])
        T = np.array([[0, k, k + 1] for k in range(1, 9)])
        n = np.array([d, 0, 0])
        g.raw(F, "metal_dark", V, T if g.normals(V, T).sum(0) @ n > 0 else T[:, ::-1])
    P = np.array([[pt(d, .1 - R * math.cos(q), R * math.sin(q)) for d in (-.1, .1)] for q in a])
    g.grid(F, "metal_dark", P, lambda c: c - pt(0, .1))
    # cast frame with its horizontal screw
    for e in (.72, -.72):
        g.box(F, "white", (x, deck_y + .3, (z0 + e) * s), (.42, .5, .14))
    g.box(F, "white", (x, deck_y + .1, z0 * s), (.42, .1, 1.7))
    g.tube(F, "metal_dark", [(x + .16, deck_y + .62, (z0 - .75) * s), (x + .16, deck_y + .62, (z0 + .75) * s)], .05, 6)
    g.box(F, "metal_dark", (x - .02, deck_y + .55, (z0 - .85) * s), (.3, .3, .16))
    return pt(1.15, 3.3)


OUT = .62                                    # radians when swung out
DAVITS = {}


def davits():
    for num, bx in BOATS.items():
        cutter = num == 1
        foot = 4.05 if cutter else DAVIT_FOOT
        for s in (1, -1):
            idn = str(num if s > 0 else num + 1)
            heads = []
            for e in (1, -1):
                x = bx + e * foot
                dy = B(x, .1)
                z0 = float(plate(x)) - .32
                davit(x, -e, s, z0, .47 if cutter else -.1, dy)
                t = .47 if cutter else OUT
                heads.append([round(x - e * 1.15, 3), round(dy + .42 + 3.3 * math.cos(t), 3), round((z0 + 3.3 * math.sin(t)) * s, 3)])
            DAVITS[idn] = heads
            for e in (1, -1):                                            # chocks
                if not cutter:
                    x = bx + e * 2.35
                    d = B(x, .1)
                    g.box(F, "wood", (x, d + .16, BOAT_Z * s), (.2, .3, 1.5))
                    for q in (1, -1):
                        g.beam(F, "wood", (x, d + .3, (BOAT_Z + q * .3) * s), (x, d + .72, (BOAT_Z + q * .92) * s), .16, .12, (1, 0, 0))
    for bx in (53.9,):                                                   # skids for A and B on the officers' roof
        for s in (1, -1):
            for e in (-2.2, 2.2):
                g.box(F, "wood", (bx + e, B(bx, 3.22), 5.3 * s), (.18, .2, 2.3))
    for e in (-2.2, 2.2):
        for s in (1, -1):
            g.box(F, "wood", (59.4 + e, B(59.4, .18), 11.3 * s), (.18, .16, 2.2))


# ------------------------------------------------------------------ cranes
def crane(x, z, level, R, d, reach_y=2.6):
    b = y(level, x)
    g.lathe(F, "funnel_buff", (x, b, z), [(.95, 0), (.95, .35), (.7, .45)], (0, 1, 0), 18)
    g.lathe(F, "white", (x, b + .4, z), [(.42, 0), (.4, 2.6), (.3, 3.7), (.2, 3.85)], (0, 1, 0), 14)
    g.box(F, "white", (x - d * .55, b + 1.1, z), (.9, 1.2, 1.1))
    g.lathe(F, "metal_dark", (x - d * .5, b + 1.95, z - .4), [(.28, 0), (.28, .8)], (0, 0, 1), 12, cap0=True)
    tip = np.array([x + d * R, b + reach_y, z])
    foot = np.array([x + d * .4, b + 1.0, z])
    for s in (1, -1):
        g.beam(F, "white", foot + [0, 0, .42 * s], tip + [0, 0, .08 * s], .1, .2)
    for t in np.linspace(.12, .9, 8):
        c = foot + (tip - foot) * t
        w = .42 + (.08 - .42) * t
        g.beam(F, "white", c + [0, 0, w], c + (tip - foot) * .07 - [0, 0, w], .05, .05)
    g.lathe(F, "metal_dark", tip - [0, 0, .12], [(.24, 0), (.24, .24)], (0, 0, 1), 12, cap0=True)
    for s in (1, -1):
        g.tube(F, "metal_dark", [(x, b + 3.95, z + .12 * s), tip + [0, .1, .05 * s]], .022, 4, caps=False)
    g.tube(F, "metal_dark", [tip, tip - [0, .9, 0]], .03, 4)
    g.lathe(F, "metal_dark", tip - [0, 1.25, 0], [(.02, 0), (.12, .08), (.1, .3), (.03, .36)], (0, 1, 0), 8)


# ------------------------------------------------------------------ ventilation
def cowl(x, yy, z, r=.36, h=1.7, yaw=0.0):
    """Cowl ventilator; yaw 0 looks forward."""
    c, s = math.cos(yaw), math.sin(yaw)
    pt = lambda u, v: np.array([x + u * c, yy + v, z + u * s])
    g.lathe(F, "white", (x, yy, z), [(r * 1.25, 0), (r * 1.25, .08), (r, .12)], (0, 1, 0), 14, cap1=False)
    path = [pt(0, .05), pt(0, h * .62), pt(.05 * r, h * .78), pt(.35 * r, h * .95), pt(.95 * r, h * 1.02), pt(1.35 * r, h * 1.02)]
    g.tube(F, "white", path, [r, r, r * 1.02, r * 1.2, r * 1.5, r * 1.72], 14, caps=False, soft=True)
    g.lathe(F, "metal_dark", pt(1.15 * r, h * 1.02), [(r * 1.5, 0), (.02, -.1)], (c, 0, s), 14, cap1=False, soft=True)
    g.lathe(F, "white", pt(1.33 * r, h * 1.02), [(r * 1.7, 0), (r * 1.78, .02), (r * 1.76, .06), (r * 1.62, .05)], (c, 0, s), 14, cap1=False, soft=True)


def fan_house(x, yy, z, L=1.7, W=1.5, h=1.5, d=1):
    """Sirocco fan casing: box with a rounded crown and a louvred mouth."""
    a = np.linspace(0, np.pi, 9)
    prof = [(-L / 2, 0), (-L / 2, h - .45)] + [(-L / 2 * math.cos(q), h - .45 + .55 * math.sin(q)) for q in a[1:-1]] + [(L / 2, h - .45), (L / 2, 0)]
    P = np.array([[[x + u * d, yy + v, z + w] for w in (-W / 2, W / 2)] for u, v in prof])
    g.grid(F, "white", P, lambda c: c - [x, yy + .4, z])
    for w in (-W / 2, W / 2):
        ring = np.array([[x + u * d, yy + v, z + w] for u, v in prof])
        g._fan(F, "white", ring, np.array([0, 0, np.sign(w)]))
    g.box(F, "metal_dark", (x + (L / 2 + .01) * d, yy + h * .64, z), (.03, h * .27, W * .66))


def mushroom(x, yy, z, r=.3, h=.8):
    g.lathe(F, "white", (x, yy, z), [(r * .55, 0), (r * .55, h * .7), (r, h * .72), (r * .95, h * .86), (r * .5, h), (.01, h * 1.03)], (0, 1, 0), 12, cap1=False)


def vent_box(x, yy, z, a=1.2, b=1.0, h=1.0):
    """Louvred box, the commonest vent on her."""
    g.box(F, "white", (x, yy + h / 2, z), (a, h, b), drop=(2,))
    g.box(F, "white", (x, yy + h + .04, z), (a + .16, .08, b + .16))
    for k in (1, 2, 3):
        for s in (1, -1):
            g.box(F, "metal_dark", (x, yy + h * (.18 + .2 * k), z + s * (b / 2 + .005)), (a * .8, .06, .02))


def vents():
    roof = lambda x: B(x, 3.12)
    # round the first funnel, on the officers' house
    for s in (1, -1):                                            # the big pair that shows in the Southampton photograph
        fan_house(59.9, roof(60), 3.75 * s, 2.3, 2.7, 2.45, 1)
    g.box(F, "metal_grey", (60.2, roof(60.2) + .6, 0), (2.6, 1.2, 4.2)); g.box(F, "metal_grey", (60.2, roof(60.2) + 1.23, 0), (2.8, .08, 4.4))
    for x, z, h, yaw in ((48.3, 2.6, 2.0, math.pi), (48.3, -2.6, 2.0, math.pi)):
        cowl(x, roof(x), z, .38, h, yaw)
    for x, z in ((46.0, 4.5), (46.0, -4.5), (43.8, 1.5), (43.8, -1.5), (57.0, 5.9), (57.0, -5.9), (41.9, 4.6), (37.0, -4.9)):
        mushroom(x, roof(x), z)
    vent_box(45.2, roof(45), 0, 1.6, 1.6, .9); vent_box(36.6, roof(36.6), 0, 1.0, 2.4, .8)
    # second funnel
    fan_house(24.1, roof(24), 1.6, 1.9, 1.7, 1.75, 1); fan_house(24.1, roof(24), -1.6, 1.9, 1.7, 1.75, 1)
    for x, z, h, yaw in ((12.0, 2.3, 2.1, math.pi), (12.0, -2.3, 2.1, math.pi), (26.4, 4.6, 1.9, 0), (26.4, -4.6, 1.9, 0)):
        cowl(x, roof(x), z, .36, h, yaw)
    for x, z in ((14.5, 6.0), (17.5, 6.2), (20.5, 6.0), (34.0, 6.5), (34.0, -6.5)):
        mushroom(x, roof(x), z)
    # third funnel
    fan_house(-12.4, roof(-12), 1.6, 1.8, 1.6, 1.7, 1); fan_house(-12.4, roof(-12), -1.6, 1.8, 1.6, 1.7, 1)
    for x, z, h, yaw in ((-23.1, 2.2, 2.1, math.pi), (-23.1, -2.2, 2.1, math.pi)):
        cowl(x, roof(x), z, .36, h, yaw)
    for x, z in ((-12.8, 6.6), (-12.8, -6.6), (-10.2, 5.2), (-9.8, -5.2)):
        cowl(x, B(x, 1.2 if abs(z) < 8 and x > -14.6 else .1), z, .34, 2.1, 0)
    # engine and turbine casings, fourth funnel
    for x, z in ((-27.0, 8.6), (-27.0, -8.6), (-38.4, 8.0), (-38.4, -8.0)):
        cowl(x, B(x, .1), z, .36, 2.3, 0)
    for x, z, yaw in ((-45.0, 2.2, 0), (-45.0, -2.2, 0), (-58.4, 2.2, math.pi), (-58.4, -2.2, math.pi)):
        cowl(x, roof(x), z, .38, 2.1, yaw)
    vent_box(-46.9, roof(-46.9), 0, 1.8, 2.2, 1.3); vent_box(-58.0, roof(-58), 0, 1.2, 1.6, .9)
    for x, z in ((-48.5, 6.4), (-48.5, -6.4), (-62.3, 6.4), (-62.3, -6.4), (-62.0, 0)):
        vent_box(x, B(x, 1.0), z, 1.0, 1.0, .8)
    for x, z in ((-3.6, 4.0), (-3.6, -4.0), (-12.5, 0), (2.8, 6.5), (6.4, -5.5), (-9.5, 6.0), (-9.5, -6.0)):
        mushroom(x, B(x, 1.2), z)
    for x, z in ((-65.4, 6.0), (-65.4, -6.0)):
        cowl(x, B(x, 1.0), z, .34, 1.9, math.pi)
    # wells, forecastle and poop
    for x, z in ((91.6, 5.0), (91.6, -5.0), (99.0, 6.4), (99.0, -6.4), (109.5, 4.2), (109.5, -4.2)):
        vent_box(x, B(x, .05, "B"), z, .8, .8, 1.05)
    for x, z in ((-108.6, 4.4), (-108.6, -4.4), (-116.8, 5.6), (-116.8, -5.6), (-122.4, 3.6), (-122.4, -3.6)):
        cowl(x, B(x, .05, "B"), z, .3, 1.6, 0 if x > -115 else math.pi)
    for x, z in ((-85.2, 6.2), (-85.2, -6.2), (-91.2, 3.4), (-91.2, -3.4)):
        mushroom(x, B(x, 0, "A"), z, .34, .95)


# ------------------------------------------------------------------ smaller gear
def bollards(x, z, level, yaw=0.0):
    b = y(level, x)
    c, s = math.cos(yaw), math.sin(yaw)
    g.box(F, "metal_dark", (x, b + .07, z), (1.7, .12, .55), [[c, 0, s], [0, 1, 0], [-s, 0, c]])
    for e in (-.5, .5):
        g.lathe(F, "metal_dark", (x + e * c, b + .1, z + e * s), [(.2, 0), (.19, .5), (.25, .56), (.25, .66), (.1, .7)], (0, 1, 0), 10)


def winch(x, z, level, d=1):
    b = y(level, x)
    g.box(F, "metal_grey", (x, b + .1, z), (1.9, .2, 2.1))
    for s in (-.62, .62):
        g.box(F, "metal_grey", (x, b + .55, z + s), (1.0, .8, .12))
    g.lathe(F, "metal_dark", (x, b + .72, z - .95), [(.3, 0), (.3, .08), (.22, .12), (.22, .32), (.17, .36), (.17, 1.55), (.22, 1.6), (.22, 1.8), (.3, 1.84), (.3, 1.9)], (0, 0, 1), 12, cap0=True)
    g.lathe(F, "metal_dark", (x + .55 * d, b + .5, z + .45), [(.42, 0), (.42, .14)], (0, 0, 1), 16, cap0=True)
    g.box(F, "metal_grey", (x - .62 * d, b + .48, z), (.6, .5, .8))


def capstan(x, z, level, r=.42):
    g.lathe(F, "metal_dark", (x, y(level, x), z), [(r * 1.5, 0), (r * 1.5, .12), (r, .2), (r * .72, .55), (r * .8, .9), (r * 1.15, 1.02), (r * 1.1, 1.14), (r * .4, 1.2)], (0, 1, 0), 16)


def bench(x, z, yb, along=True, back=1, L=2.4):
    """Slatted teak deck seat."""
    ax = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]], float) if along else np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)
    c = np.array([x, yb, z])
    for k in range(4):
        g.box(F, "wood", c + np.array([0, .44, (-.18 + .12 * k)]) @ ax, (L, .03, .09), ax)
    for k in range(3):
        g.box(F, "wood", c + np.array([0, .58 + .13 * k, -.26 * back - .03 * k * back]) @ ax, (L, .09, .03), ax)
    for e in (-L / 2 + .15, 0, L / 2 - .15):
        g.box(F, "metal_dark", c + np.array([e, .22, 0]) @ ax, (.05, .44, .42), ax)
        g.box(F, "metal_dark", c + np.array([e, .66, -.26 * back]) @ ax, (.05, .5, .04), ax)


def hatch(name):
    x0, x1, hz, lv = HATCHES[name]
    xm = (x0 + x1) / 2
    b, h = y(lv, xm, -.05), .85
    N = upper.N
    r = g.rect(x0, x1, -hz, hz)
    g.wall(N, "white", r, Y(lv, -.02), Y(lv, h), .8)
    g.wall(N, "deck_wood", g.offset(r, .06), Y(lv, h - .06), Y(lv, h + .06), None)
    g.poly(N, "deck_wood", g.offset(r, .06), Y(lv, h + .06), True, .8)
    for k in range(1, 5):
        x = x0 + (x1 - x0) * k / 5
        g.box(F, "wood", (x, y(lv, x, h + .1), 0), (.1, .06, 2 * hz))


def stairs(p, q, width, mat="wood", n=None, across=False):
    """Ladder-stair from p (foot) to q (head)."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p
    run = np.array([d[0], 0, d[2]]); run /= np.linalg.norm(run)
    side = np.array([-run[2], 0, run[0]])
    for s in (1, -1):
        g.beam(F, "white", p + side * width / 2 * s, q + side * width / 2 * s, .05, .24)
        g.tube(F, "metal_grey", [p + side * width / 2 * s + [0, .95, 0], q + side * width / 2 * s + [0, .95, 0]], .022, 4, caps=False)
        for t in (.04, .5, .96):
            c = p + d * t + side * width / 2 * s
            g.tube(F, "metal_grey", [c, c + [0, .95, 0]], .018, 3, caps=False)
    n = n or max(3, int(d[1] / .23))
    for k in range(1, n):
        c = p + d * k / n
        g.beam(F, mat, c - side * width / 2, c + side * width / 2, .24, .035)


def forecastle():
    lv = "B"
    # breakwater, windlass gear, cable, bollards and capstans
    x = 109.6
    for s in (1, -1):
        a, b = np.array([111.4, 0, 0]), np.array([108.4, 0, 6.2 * s])
        n = np.cross([0, 1, 0], b - a); n = n / np.linalg.norm(n) * (1 if n[0] == 0 else 1)
        for o in (.05, -.05):
            g.grid(F, "white", [[[p[0] + o, y(lv, p[0], h), p[2]] for h in (0, .85)] for p in (a, b)], (1 if o > 0 else -1, 0, 0))
        g.beam(F, "white", (a[0], y(lv, a[0], .87), a[2]), (b[0], y(lv, b[0], .87), b[2]), .14, .05)
    for s in (1, -1):
        capstan(118.0, 1.55 * s, lv, .62)
        capstan(113.2, 3.1 * s, lv, .4)
        # anchor cable from the hawse to the capstan
        p0 = np.array([123.3, 0, 1.55 * s]); p1 = np.array([118.5, 0, 1.55 * s])
        for t in np.linspace(0, 1, 15):
            c = p0 + (p1 - p0) * t
            k = int(round(t * 14)) % 2
            c[1] = y(lv, c[0], .09)
            g.box(F, "metal_dark", c, (.36, .09 if k else .2, .2 if k else .09))
        g.lathe(F, "metal_dark", (123.4, y(lv, 123.4), 1.55 * s), [(.5, 0), (.5, .14), (.3, .2), (.24, .05)], (0, 1, 0), 14, cap1=False)
        for x in (95.5, 103.8, 112.0, 119.6):
            bollards(x, (float(hb(x, y(lv, x))) - 1.0) * s, lv, math.atan2(float(hb(x + 1, 24) - hb(x - 1, 24)) * s, 2))
    winch(100.0, 2.4, lv); winch(100.0, -2.4, lv, 1)
    winch(96.2, 3.2, lv, -1); winch(96.2, -3.2, lv, -1)
    # companions beside the mast
    for s in (1, -1):
        g.box(F, "white", (93.6, y(lv, 93.6, .95), 3.6 * s), (1.9, 1.9, 1.3)); g.box(F, "metal_grey", (93.6, y(lv, 93.6, 1.93), 3.6 * s), (2.1, .06, 1.5))
    # anchor crane, stowed over the centre anchor well
    b = y(lv, 122.8)
    g.lathe(F, "funnel_buff", (122.8, b, 0), [(.62, 0), (.62, .3), (.42, .4)], (0, 1, 0), 14)
    g.lathe(F, "white", (122.8, b + .3, 0), [(.32, 0), (.3, 2.6), (.24, 4.0), (.12, 4.1)], (0, 1, 0), 12)
    tip = np.array([117.2, b + 5.0, 0])
    for s in (1, -1):
        g.beam(F, "white", (122.5, b + .8, .28 * s), tip + [0, 0, .08 * s], .1, .2)
    for t in np.linspace(.15, .85, 5):
        c = np.array([122.5, b + .8, 0]) + (tip - [122.5, b + .8, 0]) * t
        g.box(F, "white", c, (.06, .06, .5 * (1 - t) + .16))
    g.tube(F, "metal_dark", [(122.8, b + 4.3, 0), tip], .035, 4, caps=False)
    g.lathe(F, "metal_dark", tip - [0, 0, .12], [(.24, 0), (.24, .24)], (0, 0, 1), 12, cap0=True)
    g.tube(F, "metal_dark", [tip, tip - [0, 1.6, 0]], .03, 4)
    g.box(F, "metal_dark", tip - [0, 1.8, 0], (.2, .4, .16))


def telegraph(x, yb, z):
    """Brass pedestal telegraph: a drum with a dial on each face and a lever at each side."""
    g.lathe(F, "brass", (x, yb, z), [(.19, 0), (.17, .05), (.08, .14), (.065, .7), (.1, .8)], (0, 1, 0), 14)
    g.lathe(F, "brass", (x, yb + .97, z - .1), [(.17, -.02), (.19, 0), (.19, .2), (.17, .22)], (0, 0, 1), 20, cap0=True)
    for s in (1, -1):
        g.lathe(F, "white", (x, yb + .97, z + .125 * s), [(.15, 0)] * 1 + [(.001, .004)], (0, 0, s), 20, cap1=False)
        g.tube(F, "brass", [(x, yb + .97, z + .15 * s), (x + .16, yb + 1.2, z + .15 * s)], .012, 5)
        g.tube(F, "wood", [(x + .16, yb + 1.2, z + .1 * s), (x + .16, yb + 1.2, z + .2 * s)], .02, 6)


def door(x, z, yb, n, w=.8, h=1.95):
    """Varnished teak door with its white frame. n: outward direction in plan."""
    n = np.array([n[0], 0, n[1]], float)
    ax = np.stack([np.cross([0, 1, 0], n), [0, 1, 0], n])
    c = np.array([x, yb + h / 2 + .12, z]) + n * .02
    g.box(F, "white", c, (w + .16, h + .16, .05), ax)
    g.box(F, "wood", c + n * .02, (w, h, .05), ax)
    for v in (-.28, .22):
        g.box(F, "wood", c + n * .045 + np.array([0, v * h, 0]), (w * .66, h * .34, .02), ax)
    g.box(F, "wood", np.array([x, yb + .06, z]) + n * .12, (w + .2, .12, .24), ax)


def doors():
    H1 = upper
    for s in (1, -1):
        for x in (42.45, 47.0, 51.55, 58.9):
            door(x, H1.OFFICERS[3] * s, B(x, .08), (0, s))
        door(30.25, H1.ENTRANCE[3] * s, B(30.25, .08), (0, s), 1.5)
        door(-69.7, H1.SECOND[3] * s, B(-69.7, .08), (0, s), 1.2)
        door(-54.4, 3.1 * s, B(-54.4, 1.0), (0, s)); door(-18.0, (H1.MESS[3] if s > 0 else 6.0), B(-18, .08), (0, 1)) if s > 0 else None
        for x in (-12.8, -45.2, -56.0, -67.0, 22.05, 42.9):
            door(x, H1.A_HOUSE_Z * s, y("A", x), (0, s), 1.1 if x in (-12.8, -67.0) else .8)
        for x in (-72.4, -87.0):
            door(x, H1.B_HOUSE_Z * s, y("B", x), (0, s))
        door(-79.0, .9 * s, y("A", -79), (-1, 0)); door(-90.6, .9 * s, y("B", -90.6), (-1, 0)); door(-90.0, 5.6 * s, y("C", -90), (-1, 0))
        door(POOP, 7.6 * s, y("C", POOP), (1, 0)); door(FCSTLE, 7.4 * s, y("C", FCSTLE), (-1, 0)); door(SIDE[1], 7.6 * s, y("C", SIDE[1]), (1, 0))
        # sliding covers over the expansion joints
        for x in JOINTS:
            w = float(plate(x)) + .07
            g.box(F, "metal_grey", (x, y("B", x, 1.35), w * s), (.09, 2.5, .05))
            g.box(F, "metal_grey", (x, y("A", x, 1.42), (w + .03) * s), (.09, 2.55, .06))


def poop():
    lv = "B"
    x0, x1 = DOCKING
    xm = (x0 + x1) / 2
    top = y(lv, xm, 2.75)
    w = float(hb(xm, y(lv, xm))) - .1
    g.box(F, "deck_wood", (xm, top, 0), (x1 - x0, .12, 2 * w + 1.2))
    g.box(F, "white", (xm, top - .16, 0), (x1 - x0 - .3, .2, 2 * w + .9))
    for z in np.linspace(-w + .5, w - .5, 6):
        for x in (x0 + .25, x1 - .25):
            g.box(F, "white", (x, (top + y(lv, xm)) / 2, z), (.12, top - y(lv, xm), .12), drop=(2, 3))
    for z in (-1.2, 1.2):
        telegraph(xm, top + .06, z)
    g.lathe(F, "wood", (x0 + .7, top + .06, 0), [(.1, 0), (.62, .28), (.62, .34), (.1, .6)], (0, 1, 0), 14)
    stairs((x1 + 1.9, y(lv, x1 + 1.9), 4.4), (x1 + .05, top + .05, 4.4), .8)
    stairs((x1 + 1.9, y(lv, x1 + 1.9), -4.4), (x1 + .05, top + .05, -4.4), .8)
    # third-class entrance and steering-gear house
    g.box(F, "white", (-119.4, y(lv, -119.4, 1.1), 0), (3.6, 2.3, 3.4)); g.box(F, "metal_grey", (-119.4, y(lv, -119.4, 2.3), 0), (3.9, .08, 3.7))
    for s in (1, -1):
        capstan(-124.2, 6.0 * s, lv, .45); capstan(-132.4, 3.2 * s, lv, .45)
        for x in (-110.5, -117.5, -123.5, -131.0):
            bollards(x, (float(hb(x, y(lv, x))) - 1.0) * s, lv, math.atan2(float(hb(x + 1, 23) - hb(x - 1, 23)) * s, 2))
        for x in (-112.6, -115.4):
            bench(x, 3.4 * s, y(lv, x), True, -s)
        bench(-130.2, 1.6 * s, y(lv, -130.2), True, s)
        winch(-108.4, 1.8 * s, lv)
    g.tube(F, "wood", [(-137.6, y(lv, -137.6), 0), (-140.4, y(lv, -137.6, 5.2), 0)], [.09, .05], 8)       # ensign staff
    g.lathe(F, "brass", (-138.0, y(lv, -138, 1.05), 0), [(.1, 0), (.1, .26), (.04, .33)], (0, 1, 0), 8)       # stern light


def wells():
    for s in (1, -1):
        winch(78.4, 4.4 * s, "C", 1); winch(92.0 - 7.2, 6.4 * s, "C", -1)
        stairs((88.6, y("C", 88.6), 5.4 * s), (90.6, y("B", 90.6, .02), 5.4 * s), .9)                       # forecastle ladders
        stairs((76.9, y("C", 76.9), 5.0 * s), (74.8, y("B", 74.8, .02), 5.0 * s), .8)
        winch(-101.4, 3.2 * s, "C")
        stairs((-104.4, y("C", -104.4), 7.0 * s), (-106.8, y("B", -106.8, .02), 7.0 * s), .9)
        stairs((-97.0, y("C", -97.0), 8.2 * s), (-94.3, y("B", -94.3, .02), 8.2 * s), .9)
        stairs((-92.4, y("B", -92.4), 6.6 * s), (-90.0, y("A", -90, .02), 6.6 * s), .8)
        stairs((-82.6, y("A", -82.6), 7.6 * s), (-79.2, y("boat", -79.2, .1), 7.6 * s), .9)
        for x in (-86.4, -89.0):
            bench(x, 5.2 * s, y("A", x), True, -s)
    for x, z, lv, R, _, d in CRANES:
        for s in (1, -1):
            crane(x, z * s, lv, R, d)


def boat_deck():
    # compass platform amidships: braced trestle, floor 3.7 m above the deck
    b = B(0, 1.2)
    top = B(0, 3.75)
    c = np.array([.3, 0, 0])
    for sx in (1, -1):
        for s in (1, -1):
            g.beam(F, "white", (c[0] + 1.9 * sx, b, 1.9 * s), (c[0] + .85 * sx, top, .85 * s), .13, .13)
        g.beam(F, "white", (c[0] + 1.5 * sx, b + .9, -1.5), (c[0] + 1.05 * sx, top - .5, 1.05), .06, .06)
        g.beam(F, "white", (c[0] + 1.5 * sx, b + .9, 1.5), (c[0] + 1.05 * sx, top - .5, -1.05), .06, .06)
    for s in (1, -1):
        g.beam(F, "white", (c[0] - 1.5, b + .9, 1.5 * s), (c[0] + 1.05, top - .5, 1.05 * s), .06, .06)
        g.beam(F, "white", (c[0] + 1.5, b + .9, 1.5 * s), (c[0] - 1.05, top - .5, 1.05 * s), .06, .06)
    g.box(F, "wood", (c[0], top, 0), (2.1, .1, 2.1))
    for sx, sz, ax in ((1, 0, 0), (-1, 0, 0), (0, 1, 1), (0, -1, 1)):
        g.box(F, "white", (c[0] + 1.03 * sx, top + .55, 1.03 * sz), (.04, 1.0, 2.1) if ax == 0 else (2.1, 1.0, .04))
    g.lathe(F, "brass", (c[0], top + .05, 0), [(.26, 0), (.2, .1), (.17, .8), (.27, .95), (.25, 1.15), (.12, 1.34), (.02, 1.38)], (0, 1, 0), 14)
    stairs((-3.4, b, 0), (c[0] - 1.05, top + .05, 0), .7)
    for s in (1, -1):
        # teak seats, boat winches, and steps to the raised roofs
        for x in (-30.4, -25.6, 6.2, 8.9, 22.2, 33.2, -45.2, -52.0, -63.6):
            bench(x, (9.9 if x > -44 and x < 24 else 9.7) * s if not (s < 0 and 5 < x < 15) else -10.9, B(x, .12), True, s)
        winch(33.4 if s > 0 else 33.4, 10.7 * s, "boat"); winch(-39.8, 8.9 * s, "boat")
        for x in (-64.0, -47.5):
            bench(x, 3.9 * s, B(x, 1.0), True, s)
        for x in (-1.2, -8.4):
            bench(x, 4.4 * s, B(x, 1.2), True, s)
        stairs((-16.6, B(-16.6, .1), 8.0 * s), (-14.7, B(-14.7, 1.2), 8.0 * s), .8)
        stairs((-43.9, B(-43.9, .1), 6.0 * s), (-45.6, B(-45.6, 1.0), 6.0 * s), .8)
        stairs((66.6, B(66.6, -2.8), 11.5 * s), (64.0, B(64, .1), 11.5 * s), .8)
        # bridge telegraphs and wheel in the shelter
        telegraph(70.4, B(70.4, .08), 1.5 * s); telegraph(70.4, B(70.4, .08), 2.6 * s)
        for x in (36.6, 44.0, 52.0, 61.0):                         # lockers and skids beside the officers' house
            g.box(F, "white", (x, B(x, .45), 7.4 * s), (1.5, .75, .6))
    g.lathe(F, "brass", (70.2, B(70.2, .1), 0), [(.2, 0), (.15, .1), (.14, .85), (.2, .95), (.17, 1.15), (.02, 1.25)], (0, 1, 0), 12)
    # mast-like stub vents on the lounge roof and the gymnasium skylight
    vent_box(19.0, B(19, 3.15), 5.9, 5.0, 1.6, .35)
    # masts of the four lamp standards along the promenade are not recorded, so lamps are bulkhead fittings only


def lamp_fittings(lamps):
    for l in lamps:
        x, yy, z = l["x"], l["y"], l["z"]
        g.lathe(F, "brass", (x, yy + .05, z), [(.12, 0), (.12, .05)], (0, 1, 0), 8, cap0=True)


def build(lamps):
    masts(); davits(); vents(); forecastle(); poop(); wells(); boat_deck(); doors()
    for h in HATCHES:
        hatch(h)
    lamp_fittings(lamps)
