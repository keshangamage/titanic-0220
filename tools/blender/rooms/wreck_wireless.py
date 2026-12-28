"""The wireless rooms in the wreck: the transmitter, out in the open since its walls were eaten.

What is there, and what is not, follows docs/research/wreck.md, section 4. The machines are those of the 1912 room, corroded.
Every outline is ours, and so is the place of each thing that has fallen.
"""
import math

import numpy as np

from rooms import common as c
from rooms import wireless as w
from rooms import wireless_kit as wk
from rooms import wireless_silent as hv
from rooms import wreck_kit as k
from rooms.wreck_kit import BRASS, CABLE, CHINA, GLASS, PAINT, RUST, STEEL, WOOD, hole, n2, rect, ring, wall

FY = c.deck('boat', 42.5)
TOP = FY + 2.52                                                                    # the roof
SX, SZ = w.SX, w.SZ
X0, X1, Z1 = 36.4, 50.2, 7.0
WELL = w.LIGHTWELL

# What became of each stuff. Wood and board have gone, porcelain and ebonite have not.
SLACK = .0012        # m; the instruments are small, and are looked at closely
WORN = {'metal_brass': BRASS, 'metal_copper': BRASS, 'metal_steel': STEEL, 'metal_mirror': STEEL, 'metal_lead': CABLE, 'metal_*': BRASS, 'paint_china': CHINA, 'paint_machine': STEEL, 'paint_green': STEEL,
        'paint_zinc': STEEL, 'paint_*': None, 'rubber_*': CABLE, 'cable_*': CABLE, 'dial_*': None, 'glass_*': GLASS, 'pane_*': None, 'glow_*': GLASS, 'glowb_*': None, 'wood_*': None, 'grating_*': None,
        'lino_slate': CABLE, 'lino_*': None, 'cloth_*': None, 'leather_*': None, 'paper_*': None, '*': None}


def bed(x, z):
    """Silt, a foot or two of it."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    return (FY + .20 + .16 * n2(x, z, 1.7, 3) + .24 * np.exp(-np.maximum(z - -1.3, 0) * .5) * (z > -1.3) + .22 * np.exp(-((x - 45.6) ** 2 + (z + 1.2) ** 2) / 2.4)
            + .30 * np.exp(-((x - 41.0) ** 2) / .5) * (z > -1.0) + .10 * np.exp(-((x - 42.1) ** 2 / .8 + (z + 2.5) ** 2 / .5)))


def at(x, z):
    return float(bed(np.array([x]), np.array([z]))[0])


def machines():
    """The set, where it stood."""
    x0, x1, z0, z1 = SX[0], SX[1], SZ[0], SZ[1]
    on = w.on
    w.FY = FY
    was, c.MATS = c.MATS, k._Any(c.MATS)
    try:
        wk.parts()
    finally:
        c.MATS = was

    def generator():
        with on(43.00, 0, z1 - .002, **w.TO_STBD), c.frame((0, 0, .135)):
            hv.motor_generator()

    def board():
        with on(43.00, 0, z1 - .002, **w.TO_STBD):
            with c.frame((.70, 1.30, 0)):
                hv.main_board()
            for x, arm in ((.48, 35), (.94, -20)):
                with c.frame((x, 1.10, 0)):
                    hv.regulator(arm)
            with c.frame((.20, 1.10, 0)):
                hv.fuse_board()
            for xa, xb, r in ((.45, .33, .2), (.51, .41, .2), (.695, .85, .185), (.735, .89, .185), (.91, .95, .185), (.97, .99, .185)):
                wk.wire([(xa, .98, .004), (xa, .60, .012), (xa, .55, .03), (xb, .50 + r - .2, .13), (xb, .325 + r * .72, .385 - r * .68)], .0065, 'cable_black', seg=6)

    def tanks():
        with on(x0 + .002, 0, z1, **w.AFTER):
            with c.frame((.66, 0, .02)):
                hv.condensers()

    def plugs():
        with on(x0 + .002, 0, z1, **w.AFTER), c.frame((.92, .62, .10), right=(1, .03, .04), up=(-.03, 1, .06)):
            hv.commutator()

    def coil():                                                                    # fallen from the wall on to the commutator
        with on(x0 + .002, 0, z1, **w.AFTER), c.frame((.98, 1.00, .36), right=(.90, -.20, .38), up=(.16, .97, .14)):
            hv.spiral()

    def oil():
        with on(x0, 0, z0 + .002, **w.TO_PORT), c.frame((1.98, 0, .02)):
            hv.transformer()

    def chokes():
        for p, r, u in (((43.15, .60, -3.62), (.98, .10, .12), (-.10, .98, .12)), ((43.72, .10, -3.02), (.30, -.22, .93), (.12, .96, .20))):
            with on(*p, right=r, up=u):
                hv.choke()

    def lamp():                                                                    # the wall has gone from behind these two: they hang by their wires
        with on(x0, 0, z0 + .002, **w.TO_PORT):
            with c.frame((1.22, 1.50, .06), right=(.96, .10, .25), up=(-.08, .99, .10)):
                hv.tuning_lamp()

    def earth():
        with on(x0, 0, z0 + .002, **w.TO_PORT):
            with c.frame((1.30, 1.10, .08), right=(.90, -.24, -.35), up=(.24, .96, -.06)):
                hv.earth_arrester()

    def fallen():                                                                  # and what came down with the after wall
        with on(41.62, .34, -3.30, right=(.2, .10, -.97), up=(.94, .22, .22)):
            hv.jigger()
        with on(43.55, .16, -1.95, right=(.75, .06, .62), up=(-.05, .30, .02)):
            hv.starter()
    for i, (part, much, size) in enumerate(((generator, .0045, .06), (board, .0035, .05), (tanks, .010, .16), (plugs, .0035, .05), (coil, .0045, .07), (oil, .010, .18), (chokes, .007, .12), (lamp, .003, .05), (earth, .003, .05), (fallen, .006, .09))):
        k.corrode(part, WORN, amount=much, size=size, seed=20 + i, angle=48)
    # wires that hold the two, up to what is left of the beam over them
    z = SZ[0]
    for i, (a, b) in enumerate((((42.38, 1.60, z + .09), (42.30, 2.46, z + .02)), ((42.44, 1.57, z + .09), (42.52, 2.47, z + .10)), ((42.42, 1.20, z + .10), (42.41, 1.47, z + .10)), ((42.55, 1.20, z + .09), (42.86, 2.45, z + .16)))):
        a, b = np.array(a) + [0, FY, 0], np.array(b) + [0, FY, 0]
        k.wire([a, a * .66 + b * .34 + [.03, 0, .02 * i], a * .3 + b * .7 + [-.02, 0, .02], b], .0055, seed=30 + i, clots=.25)
    k.bar([(41.1, TOP - .06, z + .05), (42.6, TOP - .09, z + .06), (44.4, TOP - .20, z + .02)], .07, .11, STEEL, seed=35, eat=.02)
    k.fringe([((41.1, TOP - .12, z + .05), (44.4, TOP - .25, z + .02))], 9, L=(.06, .45), seed=36)


def shell():
    """Of all the walls one length still stands; round the rooms lie the stumps of the deckhouse."""
    pl = k.plate(lambda s, h: np.minimum(rect(s, h, 0, 2.45, 0, 2.5), .55 - .9 * np.maximum(s - 1.9, 0) + .55 * n2(s, h, .8, 41) - .5 * np.maximum(h - 2.15, 0)), (0, 2.45), (0, 2.5), (43.42, FY, SZ[1] + .035), (-1, 0, 0), (0, 1, 0), PAINT, t=.03, h=.07, inner=.3, seed=42, wrinkle=.02)
    k.hang(pl, 5, L=(.04, .3), r=(.008, .022), seed=43)
    for i, x in enumerate((43.38, 42.62, 41.85, 41.15)):                               # its posts
        k.plank((x, FY, SZ[1] + .09), (x + .02 * i, FY + (2.46, 2.5, 2.3, 1.7)[i], SZ[1] + .09), .07, .07, WOOD, up=(0, 0, 1), seed=44 + i)
    for i, (x, z, h) in enumerate(((41.10, -2.1, 1.2), (41.08, -2.9, .75), (41.1, -.4, 1.5), (43.95, -.9, .8), (43.95, .9, 1.7), (43.95, -3.6, .55), (41.1, 1.05, 2.3), (42.6, 1.05, .9))):
        k.plank((x, FY, z), (x + .06 * math.sin(i * 3), FY + h, z + .08 * math.cos(i * 2)), .08, .07, WOOD, seed=50 + i)
    k.plate(lambda s, h: np.minimum(rect(s, h, 0, 2.3, 0, 1.0), .22 + .5 * n2(s, h, .7, 58) - .35 * h), (0, 2.3), (0, 1.0), (SX[0] - .05, FY + .05, SZ[1]), (0, 0, -1), (0, 1, 0), WOOD, t=.025, h=.06, inner=.3, seed=59)
    rag = lambda seed, lo, hi: (lambda s: lo + (hi - lo) * np.clip(.5 + .9 * n2(s, np.zeros_like(s), 1.5, seed), 0, 1))
    door = lambda a, b: (a, b, FY, FY + 2.0)
    wall((X1, -Z1), (X0, -Z1), FY, TOP, [door(3.0, 3.8), door(8.4, 9.2), *[(q, q + .42, FY + 1.1, FY + 1.75) for q in (1.2, 5.2, 6.6, 10.6, 12.0)]], .72, 61, lean=.06, crest=rag(62, 1.4, 3.2))
    wall((X0, Z1), (X1, Z1), FY, TOP, [door(4.0, 4.8), *[(q, q + .42, FY + 1.1, FY + 1.75) for q in (1.6, 6.4, 8.4, 11.2)]], .72, 63, lean=.10, crest=rag(64, 1.0, 3.0))
    wall((X0, -Z1), (X0, Z1), FY, TOP, [door(5.4, 6.3), door(9.2, 10.0)], .7, 65, lean=-.05, crest=rag(66, 1.6, 3.2))
    wall((X1, Z1), (X1, -Z1), FY, TOP, [door(6.5, 7.4)], .62, 67, lean=.16, crest=rag(68, .5, 2.5))
    wall((47.2, Z1), (47.2, -.4), FY, TOP, [door(3.2, 4.1)], .5, 69, lean=-.12, crest=rag(70, .4, 2.6))


def roof():
    """Torn open over the rooms. The skylight's own hole is part of the tear."""
    def left(x, z):
        big = ring(x, z, 43.6, -1.9, 2.0, 2.25) + .75 * n2(x, z, 1.3, 71) + .28 * n2(x, z, .45, 72)
        aft = ring(x, z, 47.2, 1.6, 1.7, 1.5) + .7 * n2(x, z, 1.2, 73)
        well = hole(x, z, *WELL[0], *WELL[1])
        return np.minimum(np.minimum(np.minimum(big, aft), well), .62 + 1.0 * n2(x, z, 1.6, 74))
    drop = lambda u, v: -.30 * np.exp(-np.maximum(left(u, -v), 0) * 1.1) - .20 * np.exp(-((u - 47) ** 2 + (v + 1.5) ** 2) / 5)
    pl = k.plate(lambda u, v: left(u, -v), (X0, X1), (-Z1, Z1), (0, TOP, 0), (1, 0, 0), (0, 0, -1), t=.022, h=.10, inner=.5, bend=drop, seed=75, wrinkle=.03)
    k.fringe(pl.edges, 11, L=(.06, .70), r=(.012, .031), seed=76)
    rng = k.dice(77)
    for i, x in enumerate(np.arange(X0 + .4, X1, .80)):
        z = np.arange(-Z1 + .1, Z1, .2)
        ok = left(np.full_like(z, x), z) > -rng.uniform(.1, .8)
        runs = np.flatnonzero(np.diff(np.r_[False, ok, False]))
        for a, b in zip(runs[::2], runs[1::2]):
            if b - a < 4:
                continue
            q = np.linspace(z[a], z[b - 1], max(2, (b - a) // 5))
            y = [TOP + float(drop(np.array([x]), np.array([-u]))[0]) - .04 for u in q]
            P = k.bar([(x + rng.normal(0, .015), h, u) for h, u in zip(y, q)], .06, .11, STEEL, seed=80 + i, eat=.014)
            k.fringe(np.array([P[:-1] - [0, .06, 0], P[1:] - [0, .06, 0]]).transpose(1, 0, 2), 4.5, L=(.05, .42), r=(.010, .026), seed=90 + i)
    # the coaming of the skylight, without its glass
    (a, b), (d, e) = WELL
    for i, (p, q) in enumerate((((a, d), (b, d)), ((b, d), (b, e)), ((b, e), (a, e)), ((a, e), (a, d)))):
        if i != 1:
            y = TOP + .20 + float(drop(np.array([(p[0] + q[0]) / 2]), np.array([-(p[1] + q[1]) / 2]))[0])
            k.bar([(p[0], y, p[1]), (q[0], y - .03 * i, q[1])], .03, .42, STEEL, seed=100 + i, eat=.012, step=.2)
    # wires from the old ceiling
    got = 0
    while got < 46:
        x, z = rng.uniform(38, 49), rng.uniform(-5.6, 5.4)
        if not .03 < float(left(np.array([x]), np.array([z]))[0]) < .75:
            continue
        k.dangle((x, TOP + float(drop(np.array([x]), np.array([-z]))[0]) - .05, z), rng.uniform(.35, 1.75), rng.uniform(.005, .011), seed=110 + got)
        got += 1
    # one sheet has come down and leans against what is under it
    pl = k.plate(lambda u, v: np.minimum(rect(u, v, -1.1, 1.1, 0, 2.3), .36 + .75 * n2(u, v, .9, 160)), (-1.1, 1.1), (0, 2.3), (45.0, FY + 2.05, -3.0), (.2, 0, -.98), np.array([.52, -.85, .08]), h=.10, inner=.4, bend=lambda u, v: .14 * u * u - .08 * v * v, seed=161, wrinkle=.05)
    k.fringe(pl.edges, 8, L=(.05, .5), seed=162)


def operating():
    """Nothing of the operating room is where it was. A switchboard lies on its face; wires hang."""
    p = np.array([42.75, 0, .05])
    p[1] = at(p[0], p[2]) + .05
    U, W = np.array([.93, .06, .36]), np.array([-.36, .04, .93])
    k.plate(lambda u, v: rect(u, v, -.36, .36, -.26, .26) + .02 * n2(u, v, .2, 171), (-.36, .36), (-.26, .26), p, U / np.linalg.norm(U), -W / np.linalg.norm(W), PAINT, t=.035, h=.05, inner=.2, seed=172, wrinkle=.004)
    for i in range(8):                                                               # its terminals, now on top
        q = p + U * (-.28 + .08 * i) + W * (.15 if i % 2 else -.12) + [0, .02, 0]
        k.tube([q, q + [0, .035, 0]], .010, BRASS, 6)
    for i, (dx, dz) in enumerate(((.1, .1), (-.2, -.15), (.28, 0))):
        q = p + [dx, .04, dz]
        k.wire([q, q + [.05, .16, .06], q + [.22, .10, .20], (q[0] + .5, at(q[0] + .5, q[2] + .5) + .01, q[2] + .5)], .006, seed=175 + i)
    y = FY + 1.35                                                                    # a panel that still hangs by its wires
    q = np.array([41.35, y, .62])
    k.plate(lambda u, v: rect(u, v, -.22, .22, -.16, .16), (-.22, .22), (-.16, .16), q, (.1, .12, -.98), (.12, .98, .13), PAINT, t=.03, h=.06, inner=.2, seed=180, wrinkle=.004)
    for i, d in enumerate((-.15, .12)):
        k.wire([q + [0, .15, d], q + [.04, .5, d * .8], (41.3 + .04 * i, TOP - .30, .62 + d * .6)], .006, seed=181 + i)


def rubble():
    k.ground((X0, X1), (-6.95, 6.95), bed, h=.24, seed=4, lumps=.035)
    rng = k.dice(200)
    got = 0
    while got < 62:
        x, z = rng.uniform(37.2, 49.4), rng.uniform(-6.2, 6.2)
        if 41.1 < x < 43.6 and -3.7 < z < -1.2:
            continue
        p = np.array([x, at(x, z) + .02, z])
        a = rng.uniform(0, math.tau)
        if got % 5 < 2:
            L = rng.uniform(.5, 1.7)
            k.plank(p, p + [math.cos(a) * L, rng.uniform(-.05, .40), math.sin(a) * L], rng.uniform(.06, .14), rng.uniform(.025, .06), seed=got)
        elif got % 5 == 2:
            k.bent(p, rng.uniform(.5, 1.7), rng.uniform(.010, .022), 210 + got, up=.8)
        else:
            k.scrap(p, rng.uniform(.18, .62), 260 + got, .3)
        got += 1
    k.flakes(420, (38, 49), (-6, 5), lambda x, z: at(x, z) + .012, 201)
    for i, P in enumerate(([(44.6, -.6), (43.9, .2), (43.2, .5), (42.3, .9)], [(45.3, -2.6), (44.5, -2.2), (43.9, -2.6), (43.3, -2.3)], [(41.9, 1.6), (42.9, 1.9), (43.8, 1.5), (44.9, 2.0)])):
        k.wire([(x, at(x, z) + .03, z) for x, z in P], .011, seed=205 + i)


def build():
    rubble()
    machines()
    shell()
    roof()
    operating()
    y = lambda h: round(FY + h, 3)
    stand = lambda x, h, z, yaw, pitch: {'x': x, 'y': y(h), 'z': z, 'yaw': yaw, 'pitch': pitch}
    thing = lambda id, x, h, z, r, s: {'id': id, 'at': [x, y(h), z], 'r': r, 'stand': stand(*s)}
    return {
        'start': stand(44.25, 1.62, -3.05, -146, -12),
        'roam': [[39.4, 47.6], [y(.4), y(4.4)], [-5.2, 4.4]],
        'above': {'at': [47.6, y(10.6), -6.6], 'to': [42.2, y(.7), -1.75], 'angle': 27},
        'things': [
            thing('walls', 43.3, 1.6, -1.32, .4, (44.3, 1.6, -2.5, -128, -4)),
            thing('switchboard', 42.30, 1.55, -1.42, .35, (42.40, 1.62, -2.45, -92, -5)),
            thing('transmitter', 42.25, .45, -1.72, .4, (42.75, 1.15, -2.65, -120, -30)),
            thing('condensers', 41.45, .80, -2.45, .4, (42.55, 1.45, -2.65, 172, -30)),
            thing('tuner', 42.42, 1.45, -3.74, .3, (42.65, 1.60, -2.85, 104, -8)),
            thing('skylight', 42.47, 2.60, .05, .7, (43.65, 1.05, .35, 170, 48)),
            thing('board', 42.75, .45, .05, .3, (43.45, 1.35, .35, 158, -52)),
            thing('raise', 43.4, 2.55, -2.5, 2.2, (43.55, 1.2, -1.7, 60, 46)),
            thing('key', 41.62, .85, -.10, .8, (42.6, 1.35, .35, 155, -30)),
            thing('berths', 42.0, .8, 2.7, .9, (43.1, 1.4, 1.85, -142, -24)),
        ],
    }
