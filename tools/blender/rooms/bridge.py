"""The navigating bridge of RMS Titanic: covered bridge, wheelhouse, wings and wing cabs.

  Blender --background --factory-startup --python-exit-code 1 --python tools/blender/rooms/bridge.py -- [options]
    --size 2048 --samples 256   quality of the bake
    --draft DIR                 write everything into DIR and publish nothing
    --look NAME,NAME            pictures of the views below into DIR (needs --draft); 'all' for every one
    --mode shape|baked|none     daylight before the bake, the stored light after it, or no pictures
    --no-bake                   pictures only

Measurements, sources and guesses: docs/research/room-bridge.md. The dials come from bridge_dials.py.
Drawn on a level floor at y = H, then given the slope of the deck by kit.settle().
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                                                       # noqa: E402

from rooms import common as c                                                            # noqa: E402
from rooms import bridge_kit as k                                                        # noqa: E402
from rooms import bridge_parts as p                                                      # noqa: E402

H, X0 = 29.40, 71.0                                    # deck on the centreline at X0: the existing eye point is 1.70 m above it
SLOPE = .0245                                          # sheer: metres up for each metre forward
EYE = 1.70

TOP = 2.58                                             # deckhead boards above the deck
SILL, HEAD = 1.24, 2.12                                # windows
FRONT = 71.80                                          # inner face of the front bulkhead
SIDE = 4.20                                            # inner face of the covered bridge's side walls
PITCH, WIDE = .925, .75                                # nine windows in front
WH = dict(front=67.24, inner=67.10, rear=62.78, half=3.05, half_in=2.91, house=63.90)      # wheelhouse
WPITCH, WWIDE = 1.01, .77                              # its five windows
AFT = 66.87                                            # after bulwark of the wings
RET = 6.78                                             # where it turns aft
GATE = 65.36                                           # end of the return, and of the way aft
HOUSE_Z = 7.0                                          # side of the officers' house
CAB = dict(x0=67.05, x1=69.15, z0=12.33, z1=14.55, top=2.40)


def camber(z):
    return .0135 * max(0.0, abs(z) - 4.4)


def rise(x, z):
    return SLOPE * (x - X0) - camber(z)


def front(z):
    """Outer face of the bulwark, as on the outside of the ship."""
    a = min(max((abs(z) - 4.2) / 8.4, 0), 1)
    return 71.9 - 3 * a * a * (3 - 2 * a)


# ------------------------------------------------------------------ materials

def materials():
    pic = HERE / 'bridge_dials'
    m = c.material
    m('paint_white', '#efece2', .42)
    m('paint_seam', '#b9b4a6', .7)
    m('paint_iron', '#1b1c1e', .38)
    m('paint_glass', '#0a0d10', .06)                   # small lights in the shutters, black behind
    m('wood_teak', '#573d28', .32)
    m('wood_dark', '#2f1d13', .26)
    m('grating_teak', '#a98456', .8)
    m('grating_deck', '#b79a6c', .78)
    m('grating_deckb', '#a88b5f', .8)
    m('rubber_pitch', '#1a1714', .7)
    m('rubber_black', '#141414', .35)
    m('metal_brass', '#d2a852', .24, .85)
    m('lino_light', '#a39679', .35)
    m('lino_dark', '#54463a', .35)
    m('cloth_blind', '#b8a98c', .95)
    m('cloth_canvas', '#e4dfd0', .9)
    m('cloth_band', '#8c2f22', .85)
    m('cable_rope', '#cdbf9c', .9)
    m('cable_dark', '#2a2420', .7)
    m('glass_clear', '#ffffff', .04)
    m('glowb_lamp', '#f3ead6', .25, emit='#ffd9a0', strength=5)
    m('glow_compass', '#fff0d0', .3, emit='#ffc27a', strength=4)
    for q, r in (('a', .10), ('b', .16), ('c', .5)):
        m(f'dial_{q}', '#ffffff', r, image=pic / f'{q}.png')


# ------------------------------------------------------------------ decks

def main_deck():
    e = 1e-6
    cuts = [-CAB['z1'], -CAB['z0'], -RET - .03, -4.4, -WH['half'], WH['half'], 4.4, RET + .03, CAB['z0'], CAB['z1']]
    lanes = []
    for z0, z1 in zip(cuts, cuts[1:]):
        m = abs(z0 + z1) / 2
        aft = WH['front'] - .02 if m < WH['half'] else WH['house'] - .02 if m < RET else AFT - .02 if m < CAB['z0'] else CAB['x0'] - .02

        def fore(z):
            z = min(max(z, z0 + e), z1 - e)
            return CAB['x1'] + .02 if m > CAB['z0'] else FRONT + .02 if abs(z) <= SIDE else front(z) - .06
        n = max(1, round((z1 - z0) / .131))
        for i in range(n):
            a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
            lanes.append((a, b, aft, aft, fore(a), fore(b)))
    k.deck(lanes, ('grating_deck', 'grating_deckb'), 'rubber_pitch', H)


def lino():
    """Squares, dark and light by turns, each with a small cross of the other colour."""
    x0, x1, z1 = WH['rear'] - .02, WH['inner'] + .02, WH['half_in'] + .02
    nx, nz = 14, 19
    a, b, y = (x1 - x0) / nx, 2 * z1 / nz, H + .010
    got = {m: ([], [], []) for m in ('lino_light', 'lino_dark')}

    def face(m, P):
        V, F, uv = got[m]
        F.append(list(range(len(V), len(V) + len(P))))
        V.extend((x, y, z) for x, z in P)
        uv.extend(P)
    cross = []                                            # a four-lobed cross
    for q in range(4):
        t = q * math.pi / 2
        for r, d in ((.034, -45), (.092, -14), (.092, 14)):
            s = t + math.radians(d)
            cross.append((r * math.cos(s), r * math.sin(s)))
    for i in range(nx):
        for j in range(nz):
            cx, cz = x0 + a * (i + .5), -z1 + b * (j + .5)
            m, o = ('lino_light', 'lino_dark') if (i + j) % 2 else ('lino_dark', 'lino_light')
            C = [(cx + u, cz + v) for u, v in cross]
            face(o, C[::-1])
            # what is left of the square, in four pieces from corner to corner
            K = [(cx + a / 2, cz - b / 2), (cx + a / 2, cz + b / 2), (cx - a / 2, cz + b / 2), (cx - a / 2, cz - b / 2)]
            for q in range(4):
                arc = [C[(q * 3 + s) % 12] for s in range(4)]
                face(m, ([K[q]] + [K[(q + 1) % 4]] + arc[::-1])[::-1])
    for m, (V, F, uv) in got.items():
        c.mesh(V, F, m, uv=uv, light='map', angle=k.FLAT)


# ------------------------------------------------------------------ covered bridge

def shelter():
    # front bulkhead
    ws = [(n * PITCH - WIDE / 2, n * PITCH + WIDE / 2) for n in range(-4, 5)]
    with c.frame((FRONT, H, 0), right=(0, 0, 1)):
        k.sheet(2 * SIDE + .04, TOP + .02, [(a + SIDE + .02, b + SIDE + .02, SILL, HEAD) for a, b in ws], at=(-SIDE - .02, 0, 0))
        base = [(0, .001), (.034, .001), (.034, .135), (.026, .152), (.010, .160), (0, .160)]
        c.sweep(base, [(-SIDE, 0, 0), (SIDE, 0, 0)], 'paint_white', step=.6, light='fine')
        c.sweep([(0, 1.095), (.016, 1.099), (.020, 1.108), (.020, 1.166), (.014, 1.176), (0, 1.180)], [(-SIDE, 0, 0), (SIDE, 0, 0)], 'paint_white', step=.6, light='fine')
        for a, b in ws:
            k.window(a, b, SILL, HEAD, .10, back=False)
        for n in range(-4, 4):
            z = (n + .5) * PITCH
            k.bar((z, .16, .005), (z, 1.10, .005), .150, .014, 'paint_white', up=(0, 0, 1), bevel=.005)
            k.bar((z, 1.18, .004), (z, TOP, .004), .062, .012, 'paint_white', up=(0, 0, 1), bevel=.004)
        hook = {s: c.record(lambda: p.hook(s)) for s in (1, -1)}
        panel = c.record(p.deadlight)
        for n in range(-4, 5):
            if n == 1:                                    # no shutter in the bay with the door switch
                continue
            c.stamp(panel, (n * PITCH, .632, .004))
            for s in (1, -1):
                c.stamp(hook[-s], (n * PITCH + s * .400, .64, .012))
        # instruments between the windows
        z = PITCH / 2
        with c.frame((z, 2.330, .012)):
            p.helm_indicator()
        with c.frame((z, 1.610, 0)):
            c.box((-.030, .030), (-.05, .05), (.010, .046), 'wood_dark', .003)
            p.course_holder(.044)
        with c.frame((PITCH, 1.000, .020)):
            p.door_switch()
        for h in (1.115, .865):
            with c.frame((-z, h, .012)):
                p.whistle_control()
        # conduits: from the indicator across and down, from the door switch up, from the whistle controls down
        clip = c.record(lambda: (k.slab(k.loop(-.022, .022, -.007, .007, .004, 2), 0, .005, 'paint_white', .001), c.tube(c.curve([(-.012, 0, .002), (-.009, 0, .018), (.009, 0, .018), (.012, 0, .002)], 3), .003, 'paint_white', seg=6)))
        for q, (dy, z1) in enumerate(((.045, 1.345), (.005, 1.430))):
            pts = [(z + .13, 2.34 + dy, .055), (z + .22, 2.34 + dy, .030), (z1 - .06, 2.34 + dy, .020), (z1, 2.34 + dy - .06, .020), (z1, 1.30, .032), (z1, .30, .032), (z1, .16, .045)]
            c.tube(pipe(pts), .0095, 'paint_white', seg=10)
            for h in (2.1, 1.75, 1.40, .95, .5):
                c.stamp(clip, (z1, h, .010 + (.012 if h < 1.3 else 0)))
        c.tube(pipe([(-z, .775, .034), (-z, .60, .030), (-z, .16, .045)]), .0095, 'paint_white', seg=10)
        for x in (-.10, .10):
            c.tube(pipe([(PITCH + x, 1.18, .075), (PITCH + x, 1.212, .060), (PITCH + x, 1.222, .035)]), .010, 'metal_brass', seg=10)
    # sides
    for s in (1, -1):
        with c.frame((0, H, 0), scale=(1, 1, s)):
            x1, x0 = FRONT + .02, 69.18
            with c.frame((x1, 0, SIDE), right=(-1, 0, 0)):
                hole = (x1 - 71.00, x1 - 70.20, SILL, HEAD)
                k.boards(x1 - x0, TOP + .02, [hole])
                k.window(*hole, .12, back=True)
                c.sweep(base, [(0, 0, 0), (x1 - x0, 0, 0)], 'paint_white', step=.6, light='fine')
            with c.frame((x0, 0, SIDE + .12), right=(1, 0, 0)):
                k.boards(x1 - x0 + .1, TOP + .12, [(70.20 - x0, 71.00 - x0, SILL, HEAD)])
                c.sweep(base, [(0, 0, 0), (x1 - x0 + .1, 0, 0)], 'paint_white', step=.6, light='fine')
            k.bar((x0 - .02, -.01, SIDE + .06), (x0 - .02, TOP + .05, SIDE + .06), .13, .145, 'paint_white', up=(1, 0, 0), bevel=.012)
            k.bar((x0 - .02, -.01, SIDE + .06), (x0 - .02, .13, SIDE + .06), .150, .165, 'paint_white', up=(1, 0, 0), bevel=.010)


def pipe(pts, r=.05, n=4):
    """A bent conduit: straight runs with rounded corners."""
    P = [np.asarray(q, float) for q in pts]
    out = [P[0]]
    for a, b, d in zip(P, P[1:], P[2:]):
        u, v = a - b, d - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        q = min(r, lu * .45, lv * .45)
        s, e = b + u / lu * q, b + v / lv * q
        out += [(1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e for t in np.linspace(0, 1, n)]
    out.append(P[-1])
    fine = [out[0]]
    for a, b in zip(out, out[1:]):
        m = max(1, math.ceil(np.linalg.norm(b - a) / .4))
        fine += [a + (b - a) * i / m for i in range(1, m + 1)]
    return fine


def overhead():
    """Deckhead of the covered bridge, with its beams, girders, pillars and the shaft between the two wheels."""
    e = SIDE + .16
    for x0, x1, z0, z1 in ((WH['front'] - .04, FRONT + .05, -e, e), (WH['house'] - .02, WH['front'] - .04, WH['half'] - .05, e), (WH['house'] - .02, WH['front'] - .04, -e, -WH['half'] + .05)):
        with c.frame((x0, H + TOP, z0), right=(1, 0, 0), up=(0, 0, 1)):
            k.boards(x1 - x0, z1 - z0, along='x', lane=.100, first=.03)
    sec = [(-.045, 0), (-.045, -.095), (-.034, -.112), (-.028, -.120), (.028, -.120), (.034, -.112), (.045, -.095), (.045, 0)][::-1]
    beams = [71.35 - .914 * n for n in range(9)]
    for x in beams:
        runs = [(-e + .02, e - .02)] if x > WH['front'] else [(-e + .02, -WH['half']), (WH['half'], e - .02)]
        for a, b in runs:
            c.sweep([(q[0], q[1]) for q in sec][::-1], [(x, H + TOP + .005, a), (x, H + TOP + .005, b)], 'paint_white', step=.6, caps=False, light='fine')
    deep = [(-.055, .01), (-.055, -.150), (-.043, -.168), (.043, -.168), (.055, -.150), (.055, .01)]
    for z in (0, -1.52, 1.52):
        c.sweep(deep, [(WH['front'] - .01, H + TOP, z), (FRONT + .01, H + TOP, z)], 'paint_white', step=.6, caps=False, light='fine')
    for s in (1, -1):                                     # the open sides: a deep edge girder, a fascia, the gutter
        z = s * (SIDE + .10)
        edge = [(-.07, .02), (-.07, -.178), (-.055, -.196), (.055, -.196), (.07, -.178), (.07, .02)]
        c.sweep(edge, [(WH['house'] - .02, H + TOP, z), (FRONT + .10, H + TOP, z)], 'paint_white', step=.6, light='fine')
        c.sweep([(-.02 * s - .015, .16), (-.02 * s - .015, -.03), (-.02 * s, -.045), (-.02 * s + .015, -.03), (-.02 * s + .015, .16)], [(WH['house'] - .02, H + TOP, z + s * .11), (FRONT + .12, H + TOP, z + s * .11)],
                'paint_white', step=.6, light='fine')
        k.bar((WH['house'] - .02, H + TOP - .035, z + s * .145), (FRONT + .12, H + TOP - .035, z + s * .145), .030, .030, 'paint_white', round_=True)
        for x in beams:                                   # chocks where the beams land
            if x < 69.1:
                c.box((x - .09, x + .09), (H + TOP - .165, H + TOP - .115), (z - s * .070, z - s * .100), 'paint_white', .006)
    # pillars
    for z in (1.52, -1.52):
        with k.plumb(69.08, z):
            with c.frame((69.08, H, z)):
                c.lathe([(0, 0), (.098, 0), (.100, .004), (.100, .018), (.094, .024), (.070, .030), (.054, .044), (.050, .064), (.0445, .074), (.0445, .90), (.0445, 1.70), (.0445, 2.34), (.052, 2.350),
                         (.056, 2.366), (.085, 2.388), (.090, 2.396), (.090, 2.425)], 'wood_dark', seg=36)
                for i in range(4):
                    a = math.pi / 4 + i * math.pi / 2
                    with c.frame((.080 * math.sin(a), .022, .080 * math.cos(a))):
                        c.lathe([(.009, 0), (.009, .005), (.006, .009), (0, .010)], 'metal_brass', seg=6)
    # gear box on the centreline, shaft down to the wheel stand and shaft aft to the wheelhouse
    y = H + 2.265
    c.box((70.86, 71.14), (y - .115, y + .115), (-.135, .135), 'paint_white', .012)
    c.box((70.93, 71.07), (y + .10, H + TOP - .15), (-.075, .075), 'paint_white', .010)
    with c.frame((70.86, y, 0), right=(0, 0, 1)):
        k.rivets([(a, b, 0) for a in (-.115, -.04, .04, .115) for b in (-.095, .095)] + [(a, b, 0) for a in (-.115, .115) for b in (-.03, .03)], .008)
    with k.lying((70.86, y, 0), (-1, 0, 0)):
        c.lathe([(.058, 0), (.058, .012), (.050, .018), (.036, .022), (.034, .055), (.022, .060)], 'metal_brass', seg=28)
    c.tube([(x, y, 0) for x in np.linspace(70.83, 66.72, 12)], .021, 'paint_white', seg=14)
    for x in (69.98, 69.06, 68.15):
        with k.lying((x - .03, y, 0), (1, 0, 0)):
            c.lathe([(.024, 0), (.040, .006), (.042, .014), (.042, .046), (.040, .054), (.024, .060)], 'paint_white', seg=24)
        k.bar((x, y + .03, 0), (x, H + TOP - .15, 0), .05, .016, 'paint_white', up=(1, 0, 0), bevel=.004)
    with k.lying((WH['front'], y, 0), (1, 0, 0)):
        c.lathe([(.070, 0), (.070, .010), (.050, .016), (.040, .040), (.024, .046)], 'metal_brass', seg=28)
    with c.frame((X0, H, 0)):
        c.lathe([(.042, 1.125), (.034, 1.140), (.017, 1.150), (.017, 1.6), (.017, 2.10), (.030, 2.112), (.046, 2.120), (.046, 2.152)], 'metal_brass', seg=20)
    # lamps under the beams, with their conduits
    for x, z in ((70.436, -2.55), (70.436, 2.55), (68.608, -2.9), (68.608, 2.9)):
        with c.frame((x, H + TOP - .115, z)):
            k.ceiling_lamp(power=26)
        s = 1 if z > 0 else -1
        c.tube(pipe([(x, H + TOP - .130, z + s * .05), (x, H + TOP - .130, s * (SIDE - .25)), (x, H + TOP - .130, s * (SIDE + .02))]), .0085, 'paint_white', seg=8)


# ------------------------------------------------------------------ wheelhouse

def wheelhouse():
    w = WH
    hi, ho = w['half_in'], w['half']
    r = .15
    wins = [(n * WPITCH - WWIDE / 2, n * WPITCH + WWIDE / 2) for n in range(-2, 3)]
    skirt = [(0, 0), (.022, 0), (.022, .100), (.016, .112), (.006, .120), (0, .120)]
    # front, outside then inside. The windows are drawn from outside
    with c.frame((w['front'], H, 0), right=(0, 0, -1)):
        flat = ho - r
        k.boards(2 * flat, TOP + .02, [(a + flat, b + flat, SILL, HEAD) for a, b in wins], at=(-flat, 0, 0))
        for a, b in wins:
            k.window(a, b, SILL, HEAD, .14, back=True, brass=False)
    with c.frame((w['inner'], H, 0), right=(0, 0, 1)):
        k.boards(2 * hi, TOP + .02, [(a + hi, b + hi, SILL, HEAD) for a, b in wins], at=(-hi, 0, 0))
        for n, (a, b) in enumerate(wins):
            blind((a + b) / 2, .86, seed=n)
        with c.frame((WPITCH / 2, 1.64, 0)):
            c.box((-.040, .040), (-.05, .05), (-.01, .066), 'wood_teak', .004)
            p.course_holder(.064, lit=True, light=.5)
        with c.frame((-WPITCH / 2, 1.66, 0)):
            c.box((-.045, .045), (-.045, .045), (-.01, .062), 'wood_teak', .004)
            with c.frame((0, 0, .060)):
                p.commutator()
    for s in (1, -1):
        with c.frame((0, H, 0), scale=(1, 1, s)):
            # rounded corner outside
            V, F, n = [], [], 8
            for i in range(n + 1):
                a = math.pi / 2 * i / n
                for y in (0, TOP + .02):
                    V.append((w['front'] - r + r * math.cos(a), y, ho - r + r * math.sin(a)))
            F = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(n)]
            c.mesh(V, F, 'paint_white', light='map')
            # side, outside
            L = w['front'] - r - w['house'] + .02
            x0 = w['house'] - .02
            d, q = (64.08, 64.88), (65.52, 66.22)
            with c.frame((x0, 0, ho), right=(1, 0, 0)):
                k.boards(L, TOP + .02, [(d[0] - x0, d[1] - x0, 0, 2.03), (q[0] - x0, q[1] - x0, SILL, HEAD)])
                k.window(q[0] - x0, q[1] - x0, SILL, HEAD, .14, back=True, brass=False)
                doorway(d[0] - x0, d[1] - x0, 2.03, .14)
                c.sweep(skirt, [(d[1] - x0 + .06, 0, 0), (L, 0, 0)], 'wood_teak', step=.4, light='fine')
            # side, inside: on past the outer door to the door of the officers' corridor
            with c.frame((w['inner'] + .02, 0, hi), right=(-1, 0, 0)):
                X = w['inner'] + .02
                inner = (X - 63.84, X - 63.12)
                k.boards(X - w['rear'] + .02, TOP + .02, [(X - d[1], X - d[0], 0, 2.03), (X - q[1], X - q[0], SILL, HEAD), (*inner, 0, 1.98)])
                with c.frame(((2 * X - q[0] - q[1]) / 2, 0, 0)):
                    blind(0, .80, seed=9)
                doorway(*inner, 1.98, .08, back=False)
                with c.frame((inner[0] + .01, .012, -.022)):
                    k.door(inner[1] - inner[0] - .02, 1.96, port=False, both=False)
                for a, b in ((0, X - d[1] - .055), (X - d[0] + .055, inner[0] - .055), (inner[1] + .055, X - w['rear'])):
                    c.sweep(skirt, [(a, .012, 0), (b, .012, 0)], 'wood_teak', step=.4, light='fine')
            # the outer door, hooked back
            a = math.radians(166)
            with c.frame((d[1] - .005, .030, ho + .030), right=(-math.cos(a), 0, math.sin(a))):
                k.door(d[1] - d[0] - .02, 1.985, port=True)
            c.box((d[0] - .03, d[1] + .03), (-.01, .026), (hi - .01, ho + .02), 'metal_brass', .008)
            # handrail and foot board outside, round the corner
            path = [(w['house'] + 1.10, 0, ho), (w['front'] - r, 0, ho)] + [(w['front'] - r + r * math.cos(t), 0, ho - r + r * math.sin(t)) for t in np.linspace(math.pi / 2, 0, 7)[1:]] + [(w['front'], 0, 0)]
            c.sweep(skirt, path[1:], 'wood_teak', step=.4, light='fine')
            off = [(x + .075 * math.cos(t), 1.105, z + .075 * math.sin(t)) for (x, _, z), t in zip(path, [math.pi / 2, *np.linspace(math.pi / 2, 0, 7), 0])]
            rail = [np.array(off[0]) + [0, 0, -.05]] + off
            c.tube(np.concatenate([[a_ + (b_ - a_) * t for t in np.linspace(0, 1, max(2, math.ceil(np.linalg.norm(np.subtract(b_, a_)) / .4) + 1))[:-1]] for a_, b_ in zip(map(np.array, rail), map(np.array, rail[1:]))] + [[rail[-1]]]),
                   .019, 'wood_teak', seg=14)
            for x, z, n in ((65.10, ho, (0, 0, 1)), (66.40, ho, (0, 0, 1)), (w['front'], 2.55, (1, 0, 0)), (w['front'], 1.52, (1, 0, 0)), (w['front'], .505, (1, 0, 0))):
                with k.lying((x, 1.105, z), n):
                    c.lathe([(.026, 0), (.026, .006), (.012, .012), (.009, .050), (.021, .058), (.021, .066)], 'metal_brass', seg=16)
    # back wall: two doors, the telephones between them
    with c.frame((w['rear'], H, 0), right=(0, 0, -1)):
        doors = [(-2.31, -1.60), (1.58, 2.28)]             # pilot's room to starboard, chart room to port
        k.boards(2 * hi, TOP + .02, [(a + hi, b + hi, 0, 1.98) for a, b in doors], at=(-hi, 0, 0))
        for a, b in doors:
            doorway(a, b, 1.98, .08, back=False)
            with c.frame((a + .01, .012, -.022)):
                k.door(b - a - .02, 1.96, port=False, both=False)
        for a, b in ((-hi, -2.31 - .055), (-1.60 + .055, 1.58 - .055), (2.28 + .055, hi)):
            c.sweep(skirt, [(a, .012, 0), (b, .012, 0)], 'wood_teak', step=.4, light='fine')
        back_wall()
    # deckhead
    with c.frame((w['rear'] - .02, H + TOP, -hi - .02), right=(1, 0, 0), up=(0, 0, 1)):
        k.boards(w['inner'] - w['rear'] + .04, 2 * hi + .04, along='x', lane=.100, first=.03)
    sec = [(-.045, 0), (-.045, -.095), (-.034, -.112), (-.028, -.120), (.028, -.120), (.034, -.112), (.045, -.095), (.045, 0)]
    for x in (66.40, 65.486, 64.572, 63.658):
        c.sweep(sec, [(x, H + TOP + .005, -hi - .01), (x, H + TOP + .005, hi + .01)], 'paint_white', step=.6, caps=False, light='fine')
    cove = [(0, 0), (0, -.045), (.012, -.040), (.030, -.022), (.040, -.010), (.042, 0)]
    c.sweep(cove[::-1], [(w['rear'], H + TOP, -hi), (w['rear'], H + TOP, hi), (w['inner'], H + TOP, hi), (w['inner'], H + TOP, -hi)][::-1], 'paint_white', closed=True, step=.4, light='fine')
    for z in (-1.75, 1.75):
        with c.frame((64.572, H + TOP - .115, z)):
            k.ceiling_lamp(power=24)
        c.tube(pipe([(64.572, H + TOP - .130, z + .05), (64.572, H + TOP - .130, hi * np.sign(z))]), .0085, 'paint_white', seg=8)


def doorway(a, b, h, depth, back=True):
    """Teak frame round a door opening that runs down to the floor."""
    case = [(-.016, -.002), (.055, -.002), (.055, .012), (.045, .020), (.024, .020), (.014, .027), (-.008, .027), (-.016, .018)]
    path = [(b, 0, 0), (b, h, 0), (a, h, 0), (a, 0, 0)]
    c.sweep(case, path, 'wood_teak', up=(0, 0, 1), step=.4, light='fine')
    c.sweep([(-.016, -depth), (.002, -depth), (.002, 0), (-.016, 0)], path, 'wood_teak', up=(0, 0, 1), step=.4, light='fine')
    if back:
        with c.frame((a + b, 0, -depth), right=(-1, 0, 0)):
            c.sweep(case, path, 'wood_teak', up=(0, 0, 1), step=.4, light='fine')


def blind(x, w, top=2.215, foot=1.145, seed=0):
    """A drawn roller blind, a little uneven, on a wall in the frame."""
    rng = np.random.default_rng(seed + 11)
    foot += rng.uniform(-.012, .012)
    with k.lying((x - w / 2 - .020, top, .062), (1, 0, 0)):
        c.lathe([(0, 0), (.007, 0), (.007, .018), (.021, .020), (.021, w * .5), (.021, w + .020), (.007, w + .022), (.007, w + .040), (0, w + .040)], 'cloth_blind', seg=18)
    for s in (-1, 1):
        k.slab([(x + s * (w / 2 + .012) + a, top + b) for a, b in ((-.012, -.030), (.012, -.030), (.012, .022), (-.012, .022))], 0, .082, 'metal_brass', .002)
    nx, ny = 8, 10
    V, F = [], []
    f = rng.uniform(0, 6)
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            V.append((x + (u - .5) * w, top - .004 + (foot - top) * v, .043 + .0035 * math.sin(u * 7 + f + v * 2) * v + .002 * math.sin(v * 9 + f)))
    F = [[(j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, j * (nx + 1) + i + 1, j * (nx + 1) + i] for j in range(ny) for i in range(nx)]
    c.mesh(V, F, 'cloth_blind', light='map')
    k.bar((x - w / 2 + .004, foot - .004, .044), (x + w / 2 - .004, foot - .004, .044), .010, .026, 'wood_teak', bevel=.004)
    c.tube([(x, foot - .015, .046), (x, foot - .060, .047), (x, foot - .100, .046)], .0022, 'cable_rope', seg=6)
    with c.frame((x, foot - .130, .046)):
        c.lathe(k.turned([(0, 0), (.008, .004), (.012, .014), (.010, .026), (.005, .032), (0, .034)], 2), 'wood_teak', seg=12)


def back_wall():
    """Telephones, their boxes and cables, two clocks. Frame: the after bulkhead, looking aft."""
    tel = c.record(p.telephone)
    box = c.record(p.switch_box)
    low = c.record(lambda: p.switch_box(.24, .30, .11, 'wood_dark'))
    for i in range(4):
        x = (i - 1.5) * .62
        c.stamp(tel, (x, 1.40, 0))
        c.stamp(box, (x, .955, 0))
        c.stamp(low, (x, .50, 0))
        c.tube(pipe([(x - .03, 1.65, .013), (x - .03, 1.90, .013), (x - .03, 1.985 + i * .022, .013), (x + .1, 1.985 + i * .022, .013), (1.36, 1.985 + i * .022, .013), (1.36 + i * .022, 2.10, .013), (1.36 + i * .022, TOP, .013)], .03), .0085, 'paint_white', seg=8)
        for a in (-.03, .03):
            c.tube(pipe([(x + a, 1.13, .013), (x + a, 1.06, .013)]), .0085, 'paint_white', seg=8)
            c.tube(pipe([(x + a, .86, .013), (x + a, .66, .013)]), .0085, 'paint_white', seg=8)
        c.tube(pipe([(x, .35, .020), (x, .22, .020), (x, .10, .030)]), .0110, 'paint_white', seg=8)
    p.clock('1', -.31, 2.265, 0, (1, 0, 0))
    p.clock('1', .31, 2.265, 0, (1, 0, 0), gmt=True)
    # tumbler switches by the chart room door
    for y in (1.34, 1.44):
        with c.frame((1.42, y, 0)):
            with k.lying((0, 0, 0), (0, 0, 1), right=(1, 0, 0)):
                c.lathe([(.034, 0), (.036, .006), (.030, .020), (.020, .026), (0, .028)], 'metal_brass', seg=24)
            c.tube([(0, 0, .024), (0, -.008, .036), (0, -.014, .046)], .004, 'metal_brass', seg=8)


def lockers():
    """Flags to port, signals to starboard, both under the front windows."""
    x0, x1, top = 66.50, WH['inner'] + .01, .96
    for s in (-1, 1):
        z0, z1 = .62, 2.87
        with c.frame((x0, H + .012, s * (z0 + z1) / 2), right=(0, 0, 1)):
            w, h = z1 - z0, top
            d = x1 - x0
            c.box((-w / 2, w / 2), (0, .09), (-d, -.030), 'wood_teak', .003, light='map')           # plinth
            c.box((-w / 2 - .012, w / 2 + .012), (h - .034, h), (-d, .022), 'wood_teak', .008, grain='x')
            for e in (-1, 1):
                c.box((e * w / 2 - .014, e * w / 2 + .014), (.0, h - .03), (-d, 0), 'wood_teak', .003)
            if s < 0:
                nx, ny = 8, 4
                gx, gy = w / nx, (h - .034 - .09) / ny
                for i in range(1, nx):
                    c.box((-w / 2 + i * gx - .008, -w / 2 + i * gx + .008), (.085, h - .03), (-.36, -.003), 'wood_teak', .002, light='map')
                for j in range(ny + 1):
                    c.box((-w / 2, w / 2), (.09 + j * gy - .008, .09 + j * gy + .008), (-.36, -.001), 'wood_teak', .002, light='map')
                k.sheet(w, h - .1, mat='wood_dark', at=(-w / 2, .08, -.355))
                m, t = p.tile('flags')
                rng = np.random.default_rng(5)
                for i in range(nx):
                    for j in range(ny):
                        n = int(rng.integers(1, 4))
                        for q in range(n):
                            r = rng.uniform(.036, .048)
                            f = int(rng.integers(0, 16))
                            u0, v0 = t[0] + (t[2] - t[0]) * (f % 4) / 4 + .004, t[1] + (t[3] - t[1]) * (f // 4) / 4 + .004
                            uu = (u0, v0, u0 + .110, v0 + .110)
                            roll(-w / 2 + (i + .5) * gx + (q - (n - 1) / 2) * .078, .098 + j * gy + r, rng.uniform(-.03, -.012), r, m, uu, rng.uniform(0, 6))
            else:
                nx, ny = 4, 3
                gx, gy = w / nx, (h - .034 - .09) / ny
                for i in range(nx):
                    for j in range(ny):
                        a, b = -w / 2 + i * gx + .012, .09 + j * gy + .012
                        c.box((a, a + gx - .024), (b, b + gy - .024), (-.05, .006), 'wood_teak', .004, grain='x')
                        k.frame_run([(-.010, 0), (.006, 0), (.002, .006), (-.006, .006)], k.loop(a + .035, a + gx - .059, b + .035, b + gy - .059), .006, 'wood_teak')
                        with c.frame((a + (gx - .024) / 2, b + (gy - .024) / 2, .006)):
                            c.tube(c.curve([(-.045, .008, 0), (-.043, .004, .022), (0, -.004, .030), (.043, .004, .022), (.045, .008, 0)], 5), .005, 'metal_brass', seg=8)
                            for q in (-.045, .045):
                                k.disc(.011, .0012, 'metal_brass', seg=14, at=(q, .008))
                k.sheet(w, h - .1, mat='wood_dark', at=(-w / 2, .08, -.045))


def roll(x, y, z, r, m, uv, turn, seg=9):
    """A rolled signal flag, seen from its end."""
    V, F, T = [], [], []
    x0, y0, x1, y1 = uv
    t = lambda a, b: (x0 + (x1 - x0) * a, 1 - (y0 + (y1 - y0) * b))
    for q, (rr, zz) in enumerate(((r, -.30), (r, -.008), (r * .86, 0))):
        V += [(x + rr * math.cos(2 * math.pi * i / seg), y + rr * math.sin(2 * math.pi * i / seg), z + zz) for i in range(seg)]
    for a in range(2):
        for i in range(seg):
            j = (i + 1) % seg
            F.append([a * seg + i, a * seg + j, (a + 1) * seg + j, (a + 1) * seg + i])
            T += [t(i / seg, a * .5), t((i + 1) / seg, a * .5), t((i + 1) / seg, a * .5 + .4), t(i / seg, a * .5 + .4)]
    b = 2 * seg                                           # the wound edge, as a spiral of two depths
    for q, (rr, zz) in enumerate(((.55, -.008), (.32, 0))):
        V += [(x + r * rr * math.cos(2 * math.pi * i / seg + turn), y + r * rr * math.sin(2 * math.pi * i / seg + turn), z + zz) for i in range(seg)]
    for a in range(2):
        for i in range(seg):
            j = (i + 1) % seg
            F.append([b + a * seg + i, b + a * seg + j, b + (a + 1) * seg + j, b + (a + 1) * seg + i])
            T += [t(i / seg, .1 + .2 * a), t((i + 1) / seg, .1 + .2 * a), t((i + 1) / seg, .3 + .2 * a), t(i / seg, .3 + .2 * a)]
    F.append([b + 2 * seg + i for i in range(seg)])
    T += [t(.5, .5)] * seg
    c.mesh(V, F, m, uv=T, light='fine')


def steering():
    """The wheel in use, its telemotor and compass; the wheel and compass of the open bridge."""
    hub = .98
    y = H + .012
    with k.plumb(65.9, 0):
        with c.frame((65.90, y, 0)):
            p.telemotor(hub)
        with c.moving('wheel_1', (65.695, y + hub, 0), right=(0, 0, 1)):
            p.wheel(.93)
    with k.plumb(65.2, 0):
        p.grating(64.86, 65.58, -.52, .52, y)
    p.binnacle('1', 66.36, 0, y, light=.05)
    with k.plumb(66.8, 0):                                # the shaft comes down from the deckhead behind the compass
        with c.frame((66.78, y, 0)):
            c.lathe([(0, 0), (.075, 0), (.078, .006), (.078, .018), (.060, .026), (.030, .034), (.019, .050), (.019, .9), (.019, 1.7), (.019, 2.13), (.034, 2.142), (.060, 2.150), (.060, 2.36), (.050, 2.372), (0, 2.38)], 'metal_brass', seg=28)
    hub = 1.02
    with k.plumb(71, 0):
        with c.frame((71.0, H, 0)):
            p.wheel_stand(hub)
        with c.frame((70.815, H + hub, 0), right=(0, 0, 1)):
            p.wheel(1.0)
        p.grating(69.98, 70.66, -.56, .56, H)
    p.binnacle('2', 71.485, 0, H, light=.012)


# ------------------------------------------------------------------ tables, house front

def tables():
    # port: up on its bracket, as in the photograph of Olympic
    with k.plumb(69.6, -4.0):
        with c.frame((69.62, H, -SIDE), right=(1, 0, 0)):  # frame: the port wall, looking to port
            c.box((-.40, .40), (.900, .932), (.020, .560), 'wood_dark', .006, grain='x')
            c.box((-.42, .42), (.800, .905), (0, .026), 'wood_dark', .005, grain='x')
            for x in (-.30, .30):
                k.bar((x, .42, .020), (x, .895, .440), .040, .030, 'wood_dark', up=(1, 0, 0), bevel=.004)
                c.box((x - .035, x + .035), (.34, .50), (0, .022), 'wood_dark', .004)
                with k.lying((x - .010, .905, .025), (1, 0, 0)):
                    c.lathe([(0, -.03), (.008, -.03), (.008, .05), (0, .05)], 'metal_brass', seg=10)
            # an open book on it, no writing
            m, t = p.tile('log')
            for s in (1, -1):
                V, F, uv = [], [], []
                for i in range(7):
                    u = i / 6
                    h = .934 + .026 * math.sin(math.pi * min(1, u * 1.15 + .02)) ** .7 * (1 - .55 * u) + .004
                    for q, z in enumerate((.17, .47)):
                        V.append((.05 + s * u * .225, h, z))
                        uu = .5 + s * u * .5
                        uv.append((t[0] + (t[2] - t[0]) * uu, 1 - (t[1] + (t[3] - t[1]) * q)))
                F = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] if s > 0 else [2 * i + 2, 2 * i + 3, 2 * i + 1, 2 * i] for i in range(6)]
                c.mesh(V, F, m, uv=[uv[i] for f in F for i in f], light='fine')
            c.box((-.185, .285), (.931, .938), (.160, .480), 'wood_dark', .002)
            with k.lying((-.24, .940, .32), (.25, 0, 1)):
                c.lathe([(0, 0), (.0015, .004), (.0035, .016), (.0035, .150), (0, .152)], 'wood_teak', seg=8)
    # starboard: folded down
    with k.plumb(69.6, 4.0):
        with c.frame((69.62, H, SIDE), right=(-1, 0, 0)):
            c.box((-.42, .42), (.800, .905), (0, .028), 'wood_dark', .005, grain='x')
            k.slab(k.loop(-.40, .40, .330, .895, .035, 4), .030, .060, 'wood_dark', .006, light='map', grain=(1, 0, 0))
            for x in (-.30, .30):
                with k.lying((x - .040, .898, .034), (1, 0, 0)):
                    c.lathe([(0, 0), (.009, 0), (.009, .08), (0, .08)], 'metal_brass', seg=10)
            c.tube(c.curve([(-.05, .36, .058), (-.05, .355, .078), (0, .352, .084), (.05, .355, .078), (.05, .36, .058)], 4), .005, 'metal_brass', seg=8)


def house_front():
    """The officers' house to each side of the wheelhouse, with one curtained window."""
    for s in (1, -1):
        with c.frame((0, H, 0), scale=(1, 1, s)):
            z0, z1 = WH['half'] - .02, HOUSE_Z
            with c.frame((WH['house'], 0, z1), right=(0, 0, -1)):
                W = z1 - z0
                win = (1.62, 2.22, 1.28, 2.00)
                k.boards(W, 2.70, [win])
                k.window(*win, .10, back=False)
                k.sheet(.7, .8, mat='cloth_blind', at=(1.57, 1.24, -.098))
                u = np.linspace(0, 1, 41)                 # a curtain in folds
                V = [(1.60 + .64 * a, h, -.080 + .014 * math.sin(a * 53) + .004 * math.sin(a * 21 + 1)) for h in (1.26, 2.02) for a in u]
                c.mesh(V, [[i, i + 1, 42 + i, 41 + i] for i in range(40)], 'cloth_blind', light='fine')
                c.sweep([(0, .001), (.026, .001), (.026, .120), (.018, .134), (0, .140)], [(0, 0, 0), (W, 0, 0)], 'wood_teak', step=.4, light='fine')
                c.sweep([(0, 2.560), (.020, 2.566), (.034, 2.590), (.060, 2.606), (.066, 2.625), (.066, 2.690), (0, 2.700)], [(0, 0, 0), (W - 1.3, 0, 0)], 'paint_white', step=.6, light='fine')
            k.bar((WH['house'] - .030, -.05, z1 - .030), (WH['house'] - .030, 2.72, z1 - .030), .12, .12, 'paint_white', up=(1, 0, 0), bevel=.012)


# ------------------------------------------------------------------ wings

def bulwark_path(z0, z1, off, step=.35):
    n = max(2, math.ceil((z1 - z0) / step))
    zs = np.linspace(z0, z1, n + 1)
    out = []
    for z in zs:
        g = (front(z + .01) - front(z - .01)) / .02
        nx, nz = 1 / math.hypot(1, g), -g / math.hypot(1, g)
        out.append((front(z) - off * nx, z - off * nz, nx, nz))
    return out


def wings():
    rail = [(.075 * math.cos(t), .040 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]]
    rail = [(a, max(b, -.026)) for a, b in rail]
    h = 1.205
    foot = [(0, .001), (.050, .001), (.050, .012), (.044, .018), (.012, .024), (.008, .060), (0, .064)]
    for s in (1, -1):
        with c.frame((0, H, 0), scale=(1, 1, s)):
            # fore bulwark
            P = bulwark_path(SIDE + .10, CAB['z0'] + .06, .09)
            V, F, uv, run = [], [], [], 0
            for i, (x, z, *_) in enumerate(P):
                run += math.dist((x, z), P[i - 1][:2]) if i else 0
                V += [(x, -.03, z), (x, h, z)]
                uv += [(run, 0), (run, h)]
            F = [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(len(P) - 1)]
            c.mesh(V, F, 'paint_white', uv=[uv[i] for f in F for i in f], light='map', angle=k.FLAT)
            path = [(x, 0, z) for x, z, *_ in P]
            c.sweep([(a, b) for a, b in foot], path, 'paint_white', light='fine')
            c.sweep([(-.012, h - .085), (.008, h - .085), (.008, h - .004), (-.012, h - .004)], path, 'paint_white', light='fine')
            c.sweep(rail, [(x + nx * .035, h + .030, z + nz * .035) for x, z, nx, nz in P], 'wood_teak', light='fine')
            Q = bulwark_path(SIDE + .75, CAB['z0'] - .60, .09, .93)
            for i, (x, z, nx, nz) in enumerate(Q):
                with c.frame((x, 0, z), right=(-nx, 0, -nz)):      # local x runs inboard from the plate
                    bracket(h)
            for i, (x, z, nx, nz) in enumerate(bulwark_path(SIDE + .3, CAB['z0'] - .1, .09, 2.3)[1:]):
                with c.frame((x, 0, z), right=(-nz, 0, nx)):
                    k.rivets([(a, y, .001) for a in (-.022, .022) for y in np.arange(.10, h - .1, .110)])
            for x, z, nx, nz in bulwark_path(SIDE + .2, CAB['z0'], .082, .14):
                with c.frame((x, 0, z), right=(-nz, 0, nx)):
                    k.rivets([(0, h - .045, 0)], .0075)
            step_board()
            # after bulwark, boarded, with its return towards the officers' house
            hb = 1.17
            a, z0, z1 = AFT, RET, CAB['z0'] + .06
            with c.frame((a, 0, z1), right=(0, 0, -1)):
                k.boards(z1 - z0 - .0, hb)
            with c.frame((a + .0, 0, z0), right=(-1, 0, 0)):
                k.boards(a - GATE, hb)
            c.sweep([(-x, y) for x, y in foot][::-1], [(GATE, 0, z0), (a, 0, z0), (a, 0, z1)][::1], 'paint_white', step=.6, light='fine')
            c.sweep(rail, [(GATE - .06, hb + .028, z0 + .045), (a - .045, hb + .028, z0 + .045), (a - .045, hb + .028, z1)], 'wood_teak', step=.4, light='fine')
            k.bar((GATE, -.03, z0 + .05), (GATE, hb + .01, z0 + .05), .11, .11, 'paint_white', up=(1, 0, 0), bevel=.012)
            c.box((WH['house'] - .02, GATE + .05), (-.42, .030), (RET + .015, RET + .17), 'wood_teak', .010, grain='x')     # coaming at the way aft
            gate()
            with c.frame((a + .004, .70, 8.05), right=(0, 0, -1)):
                p.lifebuoy()
                for q in (-1, 1):                         # its two chocks
                    k.slab([(q * .16 - .03, -.44), (q * .16 + .03, -.44), (q * .16 + .03, -.33), (q * .16 - .03, -.36)], 0, .10, 'paint_white', .005)
            with c.frame((a, .90, 9.75), right=(0, 0, -1)):
                cleat()
            cab()
        # what carries lettering is not mirrored
        p.pelorus(70.90, s * 4.77, H)
        with c.frame((CAB['x1'], H, s * (CAB['z0'] + .30)), right=(0, 0, 1)):
            for y in (1.42, 1.17):
                with c.frame((0, y, .010)):
                    k.slab(k.loop(-.11, .11, -.115, .115, .012, 3), 0, .014, 'wood_teak', .003)
                    with c.frame((0, 0, .013)):
                        p.whistle_control()
            c.tube(pipe([(0, 1.05, .030), (0, .60, .024), (0, .10, .024)]), .0095, 'paint_white', seg=8)


def bracket(h):
    """A web of steel plate that stays the bulwark, with a flange along its free edge."""
    e = [(.250, .010), (.236, .060), (.110, .900), (.090, 1.010), (.050, 1.070), (.004, 1.095)]
    P = [(-.002, .010)] + e
    k.slab(P, -.006, .006, 'paint_white', .001, back=True)
    for a, b in zip(e, e[1:]):
        k.bar((*a, 0), (*b, 0), .010, .055, 'paint_white', up=(0, 0, 1), bevel=.002)
    k.rivets([(.020, y, .006) for y in np.arange(.08, 1.05, .12)], .0075)
    k.bar((.01, .012, 0), (.29, .012, 0), .075, .012, 'paint_white', up=(0, 1, 0), bevel=.002)


def step_board():
    """The teak step inside the fore bulwark, on white pipe legs. It follows the curve."""
    P = bulwark_path(6.55, 11.35, .09 + .44, .40)
    c.sweep([(-.145, 0), (.145, 0), (.145, .022), (.138, .032), (-.138, .032), (-.145, .022)], [(x, .430, z) for x, z, *_ in P], 'grating_teak', light='fine')
    c.sweep([(-.020, -.030), (.020, -.030), (.020, 0), (-.020, 0)], [(x, .431, z) for x, z, *_ in P], 'paint_white', light='fine')
    for x, z, nx, nz in bulwark_path(6.80, 11.10, .09 + .44, 1.10):
        with c.frame((x, 0, z), right=(-nx, 0, -nz)):
            for q in (1, -1):
                c.tube(c.curve([(q * .055, .415, 0), (q * .100, .30, 0), (q * .150, .012, 0)], 3), .013, 'paint_white', seg=8)
                with c.frame((q * .150, 0, 0)):
                    c.lathe([(0, .012), (.034, .012), (.034, .004), (.034, 0)][::-1], 'paint_white', seg=14)
            c.tube([(.118, .20, 0), (0, .20, 0), (-.118, .20, 0)], .009, 'paint_white', seg=8)


def gate():
    """Two ropes across the way aft to the boat deck, between stanchions. How it was closed is not known."""
    a, b, z = WH['house'] + .09, GATE - .10, RET + .06
    for x in (a, b):
        with c.frame((x, 0, z)):
            c.lathe([(0, .02), (.045, .02), (.045, .032), (.026, .040), (.0165, .048), (.0165, .54), (.0165, .98), (.026, .992), (.030, 1.010), (.024, 1.030), (.010, 1.040), (0, 1.041)], 'paint_white', seg=20)
            for h in (.55, .95):
                c.tube([(.027 * math.cos(t), h + .027 * math.sin(t), 0) for t in np.linspace(0, 2 * math.pi, 17)[:-1]], .005, 'metal_brass', seg=8, closed=True)
    for h in (.55, .95):
        n = 14
        pts = [(a + .025 + (b - a - .05) * i / n, h - .075 * math.sin(math.pi * i / n) - .010, z) for i in range(n + 1)]
        c.tube(pts, .0105, 'cable_rope', seg=7)
        for i in (0, 1, n - 1, n):
            c.tube([pts[i], np.add(pts[i], (.018, 0, 0))], .0135, 'cable_dark', seg=7)


def cleat():
    """A brass-bound cleat with the tail of a flag halyard made fast."""
    k.slab(k.loop(-.055, .055, -.12, .12, .010, 3), 0, .018, 'wood_teak', .004)
    c.tube(c.curve([(0, -.105, .062), (0, -.070, .052), (0, -.030, .048), (0, .030, .048), (0, .070, .052), (0, .105, .062)], 3), [.006] * 3 + [.010] * 10 + [.006] * 3, 'metal_brass', seg=8)
    for y in (-.024, .024):
        with k.lying((0, y, .016), (0, 0, 1), right=(1, 0, 0)):
            c.lathe([(.018, 0), (.012, .010), (.010, .034)], 'metal_brass', seg=14)
    pts = []
    for i in range(5):                                    # figure of eight turns
        q = .030 + i * .0025
        pts += [(q * .6, .046, .058 + i * .003), (q * .9, .062, .050), (-q * .4, .0, .066 + i * .004), (-q * .9, -.062, .050), (q * .4, -.046, .060 + i * .003), (q * .7, 0, .060)]
    c.tube(c.curve(pts, 3), .0048, 'cable_rope', seg=5)
    c.tube(c.curve([(.02, .05, .055), (.02, .20, .030), (.015, .27, .010)], 5), .0048, 'cable_rope', seg=7)


def cab():
    """The steel box at the end of the wing, open on the inboard side, drawn for starboard. x and z in the ship, y from the deck."""
    b = CAB
    top, w, L = b['top'], b['z1'] - b['z0'], b['x1'] - b['x0']
    y0, y1, ww = 1.215, 2.00, .80
    walls = (((b['x1'], 0, b['z0']), (0, 0, 1), w, w * .54), ((b['x0'], 0, b['z1']), (0, 0, -1), w, w * .46), ((b['x1'], 0, b['z1']), (-1, 0, 0), L, L * .5))
    for n, (o, right, W, mid) in enumerate(walls):
        with c.frame(o, right=right):
            hole = (mid - ww / 2, mid + ww / 2, y0, y1)
            k.sheet(W + .02, top + .02, [hole], at=(-.01, -.03, 0))
            k.corners(*hole[:2], y0 - .03, y1 - .03, .085, .0005, 'paint_white')
            cab_window(*hole, glass=n > 0)
            # angle bars along the edges and a stiffener each side of the window. None reaches into another: its corners would be dark
            for x in (.046, W - .046, mid - ww / 2 - .16, mid + ww / 2 + .16):
                k.bar((x, .02, .004), (x, top, .004), .062, .010, 'paint_white', up=(0, 0, 1), bevel=.002)
                k.rivets([(x + .012, y, .009) for y in np.arange(.09, top - .05, .130)])
            for y in (.046, top - .046, .98):
                k.bar((.080, y, .003), (W - .080, y, .003), .062, .010, 'paint_white', up=(0, 0, 1), bevel=.002)
                k.rivets([(x, y, .008) for x in np.arange(.10, W - .05, .120)])
    with c.frame((b['x1'] + .055, 0, b['z1'] + .05), right=(0, 0, -1)):      # fore side as seen from the covered bridge
        m = w * .46 + .05
        k.sheet(w + .10, top + .06, [(m - ww / 2, m + ww / 2, y0, y1)], at=(0, 0, 0))
        k.frame_run([(-.01, 0), (.05, 0), (.05, .010), (-.01, .014)], k.loop(m - ww / 2, m + ww / 2, y0, y1), 0, 'paint_white')
    # deckhead and lamp
    with c.frame((b['x0'] - .02, top, b['z0'] - .02), right=(1, 0, 0), up=(0, 0, 1)):
        k.sheet(L + .04, w + .04)
    for x in np.linspace(b['x0'], b['x1'], 4)[1:-1]:
        k.bar((x, top - .030, b['z0'] + .02), (x, top - .030, b['z1']), .012, .060, 'paint_white', bevel=.002)
        k.bar((x + .025, top - .056, b['z0'] + .02), (x + .025, top - .056, b['z1']), .056, .010, 'paint_white', bevel=.002)
    with c.frame((68.10, top - .005, 13.44)):
        k.ceiling_lamp(power=16)
    # inboard side: a frame with rounded upper corners
    x0, x1, r = b['x0'] - .05, b['x1'] + .055, .26
    i0, i1, it = b['x0'] + .085, b['x1'] - .30, 2.19
    arch = [(i1, -.03)] + [(i1 - r + r * math.cos(t), it - r + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 9)] + [(i0 + r - r * math.sin(t), it - r + r * math.cos(t)) for t in np.linspace(0, math.pi / 2, 9)] + [(i0, -.03)]
    out = [(x0, -.03), (x0, top + .06), (x1, top + .06), (x1, -.03)]
    with c.frame((0, 0, b['z0'] - .012), right=(-1, 0, 0)):
        k.slab([(-x, y) for x, y in (arch + out)], -.022, 0, 'paint_white', .002, back=True, light='map')
        c.sweep([(-.016, -.040), (.020, -.040), (.020, .018), (.012, .024), (-.008, .024), (-.016, .016)], [(-x, y, 0) for x, y in arch], 'paint_white', up=(0, 0, 1), step=.4, light='fine')
        k.rivets([(-x, y, .001) for x, y in [(x0 + .03, q) for q in np.arange(.1, top, .1)] + [(q, top + .025) for q in np.arange(x0 + .1, x1, .1)] + [(x1 - .03, q) for q in np.arange(1.35, top, .1)]])
    # roof: a rounded edge all the way about
    e = .13
    P = [(x0 - e, top + .055, b['z0'] - .012 - e), (x1 + e, top + .055, b['z0'] - .012 - e), (x1 + e, top + .055, b['z1'] + .05 + e), (x0 - e, top + .055, b['z1'] + .05 + e)][::-1]
    c.sweep([(-.20, 0), (.0, 0), (.016, .010), (.022, .030), (.016, .052), (0, .064), (-.20, .080)], P, 'paint_white', closed=True, shut=False, step=.4, light='fine')
    c.sweep([(-.115, -.070), (-.090, -.062), (-.075, -.040), (-.070, .002), (-.115, .002)], P, 'paint_white', closed=True, step=.4, light='fine')      # cornice
    with c.frame((68.10, top + .13, 13.44)):
        p.morse_lamp()
    # whistle controls inboard of the fore window, Morse key box aft, box for glasses on the bulwark outside
    with c.frame((b['x0'], 1.32, b['z0'] + .34), right=(0, 0, -1)):
        k.slab(k.loop(-.10, .10, -.13, .13, .004, 2), .008, .115, 'wood_teak', .005)
        k.slab(k.loop(-.112, .112, .118, .142, .004, 2), .004, .128, 'wood_teak', .005)
        with k.lying((0, .02, .115), (0, 0, 1), right=(1, 0, 0)):
            c.lathe(k.turned([(.011, 0), (.006, .006), (.011, .016), (.009, .023), (0, .026)], 2), 'metal_brass', seg=12)
        c.tube(pipe([(0, .14, .05), (0, .55, .030), (0, top - 1.34, .030)]), .0095, 'paint_white', seg=8)
    x, z, nx, nz = bulwark_path(b['z0'] - .34, b['z0'] - .2, .09)[0]
    with c.frame((x, .84, z), right=(-nz, 0, nx), up=(0, 1, 0)):
        k.slab([(-.13, -.15), (.13, -.15), (.13, .10), (-.13, .10)], .002, .150, 'wood_dark', .005)
        with c.frame((0, .100, .004), right=(1, 0, 0), up=(0, 1, .22)):
            c.box((-.142, .142), (-.004, .016), (-.006, .172), 'wood_dark', .005)


def cab_window(x0, x1, y0, y1, glass=True):
    """A drop window in steel: a rolled frame with round corners, a brass-edged sash, a sill on two brackets."""
    P = k.loop(x0, x1, y0, y1, .085, 5)
    k.frame_run([(-.014, -.050), (.040, -.050), (.040, .008), (.030, .014), (-.006, .014), (-.014, .008)], P, 0, 'paint_white')
    k.frame_run([(-.044, -.036), (-.013, -.036), (-.013, -.012), (-.040, -.012), (-.044, -.018)], P, 0, 'wood_teak')
    if glass:
        V = [(x, y, -.024) for x, y in k.loop(x0 + .040, x1 - .040, y0 + .040, y1 - .040, .05, 4)]
        c.mesh(V, [list(range(len(V)))], 'glass_clear', light='fine')
    c.box((x0 - .06, x1 + .06), (y0 - .062, y0 - .040), (.002, .110), 'wood_teak', .006, grain='x')
    for x in (x0 + .03, x1 - .03):
        with c.frame((x, y0 - .062, 0), right=(0, 0, 1)):
            k.slab([(.002, 0), (.095, 0), (.080, -.020), (.012, -.105), (.002, -.105)], -.005, .005, 'paint_white', .001, back=True)
    with c.frame(((x0 + x1) / 2, y0 + .012, -.010)):
        c.tube(c.curve([(-.040, 0, 0), (-.036, 0, .020), (0, 0, .026), (.036, 0, .020), (.040, 0, 0)], 4), .005, 'metal_brass', seg=8)


# ------------------------------------------------------------------ data for the app

def y_at(x, z):
    return H + rise(x, z)


def data():
    r3 = lambda v: round(float(v), 3)

    def floor(name, poly, up=0.0):
        return {'id': name, 'poly': [[r3(x), r3(z)] for x, z in poly], 'y': [r3(y_at(x, z) + up) for x, z in poly]}

    def block(poly, y0, y1):
        mx, mz = np.mean([q[0] for q in poly]), np.mean([q[1] for q in poly])
        return {'poly': [[r3(x), r3(z)] for x, z in poly], 'y0': r3(y_at(mx, mz) + y0), 'y1': r3(y_at(mx, mz) + y1)}
    rect = lambda x0, x1, z0, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]

    def octo(x, z, r):
        return [(x + r * math.cos(math.pi / 8 + q * math.pi / 4) / math.cos(math.pi / 8), z + r * math.sin(math.pi / 8 + q * math.pi / 4) / math.cos(math.pi / 8)) for q in range(8)]
    floors, blocks = [], []
    w = WH
    floors.append(floor('bridge', rect(w['front'], FRONT - .03, -4.4, 4.4)))
    floors.append(floor('wheelhouse', rect(w['rear'], w['inner'], -w['half_in'], w['half_in']), .012))
    b = CAB
    for s, n in ((1, 'starboard'), (-1, 'port')):
        f = lambda *q: [(x, s * z) for x, z in rect(*q)]
        floors += [
            floor(f'beside-{n}', f(w['house'] + .03, w['front'] + .12, w['half'], 4.4)),
            floor(f'aft-{n}', f(w['house'] + .03, AFT + .12, 4.4, RET)),
            floor(f'wing-{n}-1', [(AFT, s * 4.4), (71.74, s * 4.4), (front(6) - .1, s * 6), (front(8) - .1, s * 8), (AFT, s * 8)]),
            floor(f'wing-{n}-2', [(AFT, s * 8), (front(8) - .1, s * 8), (front(10) - .1, s * 10), (AFT, s * 10)]),
            floor(f'wing-{n}-3', [(AFT, s * 10), (front(10) - .1, s * 10), (front(12.4) - .1, s * 12.4), (AFT, s * 12.4)]),
            floor(f'cab-{n}', f(b['x0'], b['x1'], b['z0'] - .03, b['z1'])),
            floor(f'door-{n}', f(64.10, 64.86, w['half_in'] - .2, w['half'] + .2), .012),
        ]
        blocks += [block(f(69.10, 71.90, SIDE, SIDE + .12), 0, 2.5), block([(q[0], s * q[1]) for q in octo(70.90, 4.77, .17)], 0, 1.05)]
        blocks.append(block(f(64.84, 65.66, w['half'], w['half'] + .24), 0, 2))            # the open door
        blocks.append(block(f(66.48, w['inner'], .60, w['half_in']), 0, .98))
        P = bulwark_path(6.5, 11.4, .09 + .60, 1.63)
        for q0, q1 in zip(P, P[1:]):
            blocks.append(block([(q0[0], s * q0[1]), (q1[0], s * q1[1]), (front(q1[1]), s * (q1[1] + .3)), (front(q0[1]), s * (q0[1] + .3))], 0, .5))
        blocks.append(block(f(b['x1'] - .32, b['x1'] + .1, b['z0'] - .08, b['z0'] + .02), 0, 2.3))
        blocks.append(block(f(b['x0'] - .05, b['x0'] + .08, b['z0'] - .08, b['z0'] + .02), 0, 2.3))
        blocks.append(block([(q[0], s * q[1]) for q in octo(69.08, 1.52, .07)], 0, 2.4))
    for x, z in TELEGRAPHS.values():
        blocks.append(block(octo(x, z, .27), 0, 1.4))
    blocks += [
        block([(70.74, -.55), (70.90, -.55), (71.76, -.38), (71.76, .38), (70.90, .55), (70.74, .55)], 0, 1.6),
        block([(65.62, -.50), (65.80, -.50), (66.62, -.38), (67.1, -.38), (67.1, .38), (66.62, .38), (65.80, .50), (65.62, .50)], 0, 1.6),
        block(rect(69.20, 70.04, -SIDE, -SIDE + .57), 0, .95), block(rect(69.20, 70.04, SIDE - .08, SIDE), 0, .95),
        block(rect(w['rear'], w['rear'] + .17, -1.15, 1.15), 0, 1.7),
    ]

    def thing(name, at, r, stand, yaw, pitch):
        x, h, z = at
        return {'id': name, 'at': [r3(x), r3(y_at(x, z) + h), r3(z)], 'r': r,
                'stand': {'x': stand[0], 'y': r3(y_at(*stand)), 'z': stand[1], 'yaw': yaw, 'pitch': pitch}}
    things = [
        thing('telegraphs', (70.54, 1.10, -3.46), .35, (70.34, -2.20), 82, -19),
        thing('forewheel', (70.85, 1.10, 0), .5, (69.70, .42), 14, -24),
        thing('doors', (71.70, 1.02, .925), .28, (71.02, 1.10), 8, -36),
        thing('steering', (65.70, 1.05, 0), .45, (64.62, .30), 12, -26),
        thing('course', (66.95, 1.64, .505), .2, (65.95, 1.00), 22, -4),
        thing('list', (66.95, 1.66, -.505), .15, (65.98, -1.00), -22, -4),
        thing('telephones', (62.92, 1.42, 0), .5, (64.05, .10), 176, -13),
        thing('blinds', (67.05, 1.70, 2.02), .4, (65.80, 1.60), -16, -2),
        thing('morse', (68.10, 1.75, -13.6), .45, (68.05, -12.72), 90, 0),
        thing('rockets', (66.95, 1.32, 12.67), .3, (67.95, 12.95), 164, -18),
    ]
    tel = {'FULL AHEAD': 138.2, 'HALF AHEAD': 110.5, 'SLOW AHEAD': 82.9, 'DEAD SLOW AHEAD': 55.3, 'STAND BY': 27.6, 'STOP': 0,
           'DEAD SLOW ASTERN': -55.3, 'SLOW ASTERN': -82.9, 'HALF ASTERN': -110.5, 'FULL ASTERN': -138.2}
    y0 = H - .75
    return {
        'eye': EYE,
        'start': {'x': 68.3, 'y': r3(y_at(68.3, -.2)), 'z': -.2, 'yaw': 0, 'pitch': -6},
        'bounds': [[[62.7, 72.0], [y0, 32.1], [-7, 7]], [[66.8, 71.9], [y0, 31.95], [6.9, 14.6]], [[66.8, 71.9], [y0, 31.95], [-14.6, -6.9]]],
        'hide': [[[63.3, 72.7], [28.85, 33], [-6.92, 6.92]], [[62.6, 63.4], [28.85, 31.86], [-3.1, 3.1]],
                 [[66.7, 72.7], [28.85, 32.4], [6.9, 14.70]], [[66.7, 72.7], [28.85, 32.4], [-14.70, -6.9]]],
        'floors': floors, 'blocks': blocks, 'things': things,
        'exits': [{'id': 'officers', 'to': 'wireless', 'at': [63.48, r3(y_at(63.48, -2.9) + 1.2), -2.88], 'r': .5}],
        'telegraphs': {'main_port': tel, 'main_stbd': tel, 'emerg': tel},
    }


# number: (x, z) on the plan
TELEGRAPHS = {'main_port': (70.54, -3.70), 'dock': (71.07, -2.70), 'emerg': (71.07, -1.65), 'man': (71.07, 2.60), 'main_stbd': (70.54, 3.70)}

VIEWS = {
    'start': ((71.0, H + EYE, .93), (75, H + EYE - .32, .93), 62),
    'covered': ((67.9, H + 1.68, 1.0), (71.4, H + 1.15, -1.5), 66),
    'covered2': ((68.0, H + 1.68, -3.2), (71.6, H + 1.2, 1.8), 66),
    'tele': ((70.36, H + 1.70, -2.52), (70.54, H + 1.05, -3.6), 60),
    'tele2': ((69.75, H + 1.55, -2.9), (71.0, H + 1.0, -2.2), 50),
    'front': ((70.45, H + 1.62, .95), (71.8, H + 1.35, .65), 66),
    'wheel': ((69.95, H + 1.62, .75), (71.1, H + 1.0, -.05), 58),
    'binnacle': ((70.95, H + 1.62, -.75), (71.48, H + 1.08, 0), 50),
    'wh': ((63.3, H + 1.68, 1.7), (66.6, H + 1.1, -.6), 68),
    'whwheel': ((64.75, H + 1.66, .35), (66.3, H + 1.1, -.03), 58),
    'whback': ((65.3, H + 1.68, 1.3), (62.8, H + 1.3, -.3), 66),
    'course': ((65.95, H + 1.68, 1.0), (67.1, H + 1.62, .4), 50),
    'phones': ((63.75, H + 1.68, -.55), (62.8, H + 1.4, .1), 60),
    'wing': ((68.6, H + 1.68, -4.9), (68.1, H + 1.3, -12.5), 60),
    'wingback': ((68.0, H + 1.60, -11.6), (68.6, H + 1.2, -4.0), 64),
    'cab': ((67.75, H + 1.60, -11.9), (68.3, H + 1.35, -14.5), 70),
    'aft': ((69.2, H + 1.68, 5.5), (64.5, H + 1.2, 4.2), 66),
    'gate': ((65.4, H + 1.62, 4.9), (64.6, H + .8, 7.2), 66),
    'outside': ((68.4, H + 1.68, -2.6), (66.8, H + 1.2, .6), 66),
}


COUNT = {}


def counted(module, names):
    """For --count: how many triangles each function makes, with what it calls."""
    for n in names:
        f = getattr(module, n)

        def g(*a, _f=f, _n=n, **kw):
            t = lambda: sum(sum(len(x) - 2 for x in q[2]) for q in c.PARTS)
            t0 = t()
            r = _f(*a, **kw)
            COUNT[_n] = COUNT.get(_n, 0) + t() - t0
            return r
        setattr(module, n, g)


def build():
    c.reset()
    k.weld()
    k.soften()
    k._plumb.clear()
    materials()
    main_deck()
    lino()
    shelter()
    overhead()
    wheelhouse()
    lockers()
    steering()
    faces = {'main_port': ('main_port', 'main_stbd', True, True), 'main_stbd': ('main_port', 'main_stbd', True, True), 'emerg': ('main_port', 'main_stbd', False, True),
             'dock': ('dock_port', 'dock_stbd', False, False), 'man': ('man_port', 'man_stbd', False, False)}
    for n, (x, z) in TELEGRAPHS.items():
        port, stbd, tell, moves = faces[n]
        p.telegraph(n, port, stbd, x, z, H, tell=tell, moves=moves)
    tables()
    house_front()
    wings()
    k.plain_uv()
    k.settle(rise)


def finish(q):
    """common.finish(), then the model packed once more with the stronger filters: the instruments would not fit in 2.5 MB otherwise."""
    work = Path(q.draft or c.ROOT / 'tools/blender/out/rooms')
    c.finish('bridge', data(), size=q.size, samples=q.samples, work=work, publish=not q.draft)
    pic, small = work / 'bridge.pic.glb', work / 'bridge.small.glb'
    cli = ['npx', '--no-install', 'gltf-transform']
    subprocess.run([*cli, 'webp', str(work / 'bridge.raw.glb'), str(pic), '--quality', '64'], cwd=c.ROOT, check=True, capture_output=True)
    subprocess.run([*cli, 'meshopt', str(pic), str(small), '--level', 'high', '--quantize-position', '16',
                    '--quantize-texcoord', '14', '--quantize-normal', '8', '--quantize-color', '8'], cwd=c.ROOT, check=True, capture_output=True)
    small.replace(work / 'bridge.glb')
    print(f'[bridge] {(work / "bridge.glb").stat().st_size / 1e6:.2f} MB', flush=True)
    if not q.draft:
        (c.ROOT / 'public/assets/rooms/bridge.glb').write_bytes((work / 'bridge.glb').read_bytes())


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--size', type=int, default=2048)
    a.add_argument('--samples', type=int, default=256)
    a.add_argument('--draft')
    a.add_argument('--look', default='')
    a.add_argument('--mode', default='none', choices=('shape', 'baked', 'none'))
    a.add_argument('--no-bake', action='store_true')
    a.add_argument('--count', action='store_true', help='triangles made by each function')
    a.add_argument('--width', type=int, default=960)
    a.add_argument('--exposure', type=float, default=0)
    q = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if q.count:
        counted(sys.modules[__name__], ['main_deck', 'lino', 'shelter', 'overhead', 'wheelhouse', 'back_wall', 'lockers', 'steering', 'tables', 'house_front', 'wings', 'cab', 'bracket', 'step_board', 'gate', 'cleat', 'blind', 'cab_window'])
        counted(k, ['window', 'door', 'ceiling_lamp', 'rivets', 'frame_run', 'bar'])
        counted(p, ['telegraph', 'pedestal', 'drum', 'both', 'wheel', 'wheel_stand', 'telemotor', 'binnacle', 'grating', 'whistle_control', 'telephone', 'morse_lamp', 'lifebuoy', 'pelorus', 'helm_indicator', 'course_holder', 'door_switch', 'deadlight', 'hook', 'clock'])
    build()
    if q.count:
        for n, t in sorted(COUNT.items(), key=lambda t: -t[1])[:40]:
            print(f'[bridge] {n:16s} {t}')
    tri = {}
    for m, _, F, *_ in c.PARTS:
        tri[m] = tri.get(m, 0) + sum(len(f) - 2 for f in F)
    print('[bridge]', sum(tri.values()), dict(sorted(tri.items(), key=lambda t: -t[1])), flush=True)
    views = {n: v for n, v in VIEWS.items() if q.look == 'all' or n in q.look.split(',')}
    views = {n: ((e[0], e[1] + rise(e[0], e[2]), e[2]), (t[0], t[1] + rise(t[0], t[2]), t[2]), f) for n, (e, t, f) in views.items()}
    if q.mode == 'shape' and views:
        c.preview('bridge', views, q.draft, width=q.width, exposure=q.exposure)
    if not q.no_bake:
        finish(q)
    if q.mode == 'baked' and views:
        c.preview('bridge', views, q.draft, mode='baked', work=q.draft, width=q.width, exposure=q.exposure)


if __name__ == '__main__':
    main()
