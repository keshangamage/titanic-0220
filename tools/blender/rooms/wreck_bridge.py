"""The bridge in the wreck: an open deck with one bronze column on it.

What is there, and what is not, follows docs/research/wreck.md, section 3. Every outline is ours. The column follows the
photograph taken for NOAA in 2004, which served as a reference only.
"""
import math

import numpy as np

from rooms import common as c
from rooms import wreck_kit as k
from rooms.wreck_kit import BRASS, BRONZE, CABLE, CHINA, PAINT, RUST, STEEL, WOOD, hole, n2, noise, rect, ring, wall

X0, X1, Z1 = 52.0, 72.25, 14.3
LOWER = 26.55                                                                      # the deck below
WH = dict(front=67.24, rear=62.78, half=3.05)                                      # where the wheelhouse stood
TELE = (65.70, 0.0)


def y0(x):
    """The deck, with its sheer."""
    return 29.211 + (np.asarray(x, float) - 62.78) * .0245


def sag(x, z):
    """The ends of the bridge hang down, and so does the front edge."""
    return -.012 * np.maximum(np.abs(z) - 6.6, 0) ** 2 - .10 * np.exp((np.asarray(x) - X1) * 1.4) * (1 + n2(x, z, 1.8, 7))


def left(x, z):
    """Where there is still deck: eaten along its front, and here and there in between."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    edge = X1 - .15 - .50 * (1 + n2(x * 0, z, 2.1, 11)) - .25 * n2(x * 0, z, .6, 12) - x
    holes = .62 + 1.15 * n2(x, z, 1.5, 13)
    big = ring(x, z, 69.4, 3.5, 1.05, .75) + .5 * n2(x, z, .8, 14)
    far = ring(x, z, 61.2, -1.0, 1.0, 1.3) + .5 * n2(x, z, .8, 15)
    near = np.hypot(x - 65.7, z)
    return np.minimum(np.minimum(edge, np.maximum(holes, 1.9 - near)), np.minimum(np.minimum(big, far), Z1 - .4 * (1 + n2(x, z * 0, 1.4, 16)) - np.abs(z)))


def deck():
    pl = k.plate(lambda u, v: left(u, -v), (X0, X1), (-Z1, Z1), (0, 0, 0), (1, 0, 0), (0, 0, -1), t=.026, h=.13, inner=.62,
                 bend=lambda u, v: y0(u) + sag(u, -v) - .10 * np.exp(-np.maximum(left(u, -v), 0) * 2), seed=3, wrinkle=.03)
    k.fringe(pl.edges, 10, L=(.08, .8), r=(.016, .044), seed=4)
    rng = k.dice(5)
    for i, x in enumerate(np.arange(58.2, X1 - .2, .84)):
        z = np.arange(-9.5, 9.51, .2)
        ok = left(np.full_like(z, x), z) > -rng.uniform(.1, .7)
        runs = np.flatnonzero(np.diff(np.r_[False, ok, False]))
        for a, b in zip(runs[::2], runs[1::2]):
            if b - a < 5:
                continue
            q = np.linspace(z[a], z[b - 1], max(2, (b - a) // 6))
            P = k.bar([(x + rng.normal(0, .02), float(y0(x) + sag(x, w)) - .035, w) for w in q], 0, 0, STEEL, seed=i, section=k.ANGLE, step=.5)
            low = np.array([P[:-1] - [0, .175, 0], P[1:] - [0, .175, 0]]).transpose(1, 0, 2)
            k.fringe(low, 2.6, L=(.06, .45), r=(.013, .032), seed=i * 3, where=lambda p: float(np.clip(1.1 - .5 * left(np.array([p[0]]), np.array([p[2]]))[0], .02, 1)))
    k.ground((X0, X1), (-13.8, 13.8), silt, h=.30, keep=lambda x, z: left(x, z) + .01, seed=9, lumps=.03)
    # the deck below, seen through the holes
    k.ground((56, 72.3), (-9, 9), lambda x, z: LOWER + .12 + .4 * np.clip(n2(x, z, 1.7, 21), 0, 1), h=.6, seed=22, lumps=.06)
    # ragged iron that once held the planking: low lines across the deck, eaten to teeth
    for j, x in enumerate((61.9, 63.35, 68.35, 70.1)):
        z = np.arange(-8.4, 8.41, .24)
        ok = (left(np.full_like(z, x), z) > .1) & (n2(np.full_like(z, x), z, 1.9, 30 + j) > -.42)
        runs = np.flatnonzero(np.diff(np.r_[False, ok, False]))
        for a, b in zip(runs[::2], runs[1::2]):
            if b - a > 3:
                P = [(x + .02 * math.sin(q * 3), top(x, z[q]) + .012, z[q]) for q in range(a, b)]
                k.bar(P, .055, .05, RUST, eat=.024, seed=j * 9 + a, step=.12)


def silt(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    return (y0(x) + sag(x, z) + .012 + .085 * np.clip(n2(x, z, 1.7, 40) + .25, 0, 1) - .55 * np.exp(-np.maximum(left(x, z), 0) * 6)
            + .22 * np.exp(-np.abs(x - 63.4) * 1.5) * (np.abs(z) > 2.6))


def top(x, z):
    return float(max(silt(np.array([x]), np.array([z]))[0], y0(x) + sag(np.array([x]), np.array([z]))[0]))


# ------------------------------------------------------------------ the steering column

def column():
    """Brown Brothers' telemotor without its casing or wheel. Local x points forward, y up, 0 at the deck."""
    bolt = lambda r=.012, h=.016: c.lathe([(r, 0), (r, h * .75), (r * .7, h), (0, h)], 'metal_brass', seg=6)

    def turned(p, seg=22):
        c.lathe(p, 'metal_brass', seg=seg)
    # foot, with its bolts
    turned([(.215, 0), (.215, .026), (.200, .036), (.150, .040), (.135, .060)], 28)
    for i in range(8):
        a = math.tau * (i + .5) / 8
        with c.frame((.180 * math.cos(a), .036, .180 * math.sin(a))):
            bolt(.017, .024)
    # shaft: four corner ribs round a sunken body
    for lo, hi in ((.05, .60), (.66, 1.02)):
        c.box((-.062, .062), (lo, hi), (-.062, .062), 'metal_brass', bevel=.006)
        for x in (-1, 1):
            for z in (-1, 1):
                c.box((x * .052, x * .082), (lo, hi), (z * .052, z * .082), 'metal_brass', bevel=.005)
    with c.frame((0, .575, 0)):                                                      # the collar at half height
        turned([(.085, 0), (.112, .012), (.120, .030), (.120, .075), (.108, .092), (.085, .104)], 26)
        for i in range(6):
            a = math.tau * i / 6 + .3
            with k_out((.118 * math.cos(a), .05, .118 * math.sin(a)), (math.cos(a), 0, math.sin(a))):
                turned([(.024, -.01), (.024, .012), (.017, .018)], 12)
                bolt(.013, .034)
    with c.frame((0, 1.015, 0)):                                                     # the bolted head
        turned([(.090, -.016), (.142, 0), (.146, .006), (.146, .046), (.140, .052), (.060, .056), (.050, .070), (0, .072)], 30)
        for i in range(6):
            a = math.tau * i / 6 + .52
            with c.frame((.116 * math.cos(a), .052, .116 * math.sin(a))):
                bolt(.021, .038)
    # a small cylinder beside it, to port
    with c.frame((-.02, .60, -.165)):
        turned([(0, -.03), (.030, -.026), (.044, 0), (.044, .185), (.066, .190), (.068, .195), (.068, .228), (.062, .234), (0, .236)], 18)
        for i in range(4):
            a = math.tau * i / 4 + .4
            with c.frame((.050 * math.cos(a), .234, .050 * math.sin(a))):
                bolt(.012, .024)
        c.box((-.03, .03), (.0, .05), (.03, .13), 'metal_brass', bevel=.006)
    # the toothed wheel on its starboard side, in the fore and aft plane
    with c.frame((-.02, .43, .150), right=(1, 0, 0), up=(0, 0, 1)):
        turned([(.262, -.024), (.292, -.022), (.296, -.016), (.296, .016), (.292, .022), (.262, .024), (.255, .0), (.262, -.024)], 56)
        for i in range(72):
            a = math.tau * i / 72
            with c.frame((.252 * math.cos(a), 0, .252 * math.sin(a)), right=(math.cos(a), 0, math.sin(a)), up=(0, 1, 0)):
                c.box((-.007, .008), (-.018, .018), (-.006, .006), 'metal_brass', bevel=.0015)
        turned([(.050, -.032), (.056, -.026), (.056, .034), (.040, .042), (.024, .060), (0, .062)], 18)
        turned([(.258, -.014), (.045, -.014), (.045, -.008), (.258, -.008)], 40)                    # its web, behind the spokes
        for i in range(5):
            a = math.tau * i / 5 + .25
            u = np.array([math.cos(a), 0, math.sin(a)])
            c.tube([u * .04, u * .15, u * .258], [.024, .017, .021], 'metal_brass', seg=8)
        # the stay that carries its axle
        for a, b in (((-.02, .055, 0), (.255, .045, .12)), ((-.02, .055, 0), (.16, .045, -.26)), ((.255, .045, .12), (.16, .045, -.26))):
            c.tube([a, b], .015, 'metal_brass', seg=8)
    # gear box and quadrant above the wheel, and the arm that reached to the next shaft
    c.box((-.085, .085), (.72, .90), (.105, .235), 'metal_brass', bevel=.020)
    with c.frame((0, .90, .17), right=(0, 0, 1), up=(1, 0, 0)):
        c.lathe([(.105, -.014), (.118, -.012), (.120, .012), (.105, .014), (.030, .010), (.030, -.010), (.105, -.014)], 'metal_brass', seg=26, arc=210)
    for y, z in ((.80, .245), (.70, .235)):
        c.tube([(-.05, y, z), (-.26, y - .045, z + .015), (-.45, y - .085, z + .02)], .017, 'metal_brass', seg=8)
    c.tube([(-.45, .72, .265), (-.45, .61, .255)], .016, 'metal_brass', seg=8)
    c.tube([(-.24, .76, .26), (-.24, .655, .25)], .013, 'metal_brass', seg=8)
    with k_out((-.445, .665, .235), (0, 0, 1)):
        turned([(0, 0), (.040, 0), (.046, .006), (.046, .022), (.040, .028), (.020, .032), (.018, .062), (0, .064)], 16)
    # a valve low on the after side, with its hand wheel
    with k_out((-.075, .36, -.03), (-1, 0, 0)):
        turned([(.052, 0), (.074, .004), (.076, .032), (.048, .040), (.030, .055), (.020, .062), (.014, .115)], 20)
        with c.frame((0, .112, 0)):
            turned([(.042, -.006), (.052, -.004), (.054, .003), (.050, .009), (.042, .007), (.042, -.006)], 22)
            for i in range(4):
                a = math.tau * i / 4
                c.tube([(0, 0, 0), (.046 * math.cos(a), 0, .046 * math.sin(a))], .006, 'metal_brass', seg=6)
            turned([(0, -.010), (.012, -.010), (.012, .010), (0, .012)], 8)
    for z, h in ((-.125, .30), (-.165, .28)):
        with c.frame((-.075, h, z)):
            turned([(.0, -.02), (.024, -.016), (.028, .0), (.028, .050), (.022, .058), (.018, .090), (0, .092)], 12)
    # copper pipes, bent
    pipe = lambda *P, r=.013: c.tube(c.curve(P, 6), r, 'metal_copper', seg=8)
    pipe((.02, 1.03, .135), (-.03, 1.00, .175), (-.055, .93, .180), (-.06, .80, .165), (-.10, .68, .12), (-.135, .60, .02), (-.14, .50, -.07), (-.11, .43, -.12), (-.076, .385, -.125))
    pipe((-.06, .80, .165), (-.10, .815, .20), (-.24, .765, .245), (-.40, .72, .262), r=.010)
    pipe((-.075, .29, -.125), (-.085, .15, -.13), (-.11, .05, -.14), (-.22, .015, -.10), (-.34, .012, .06), (-.40, .010, .26), (-.33, .01, .42))
    pipe((-.075, .27, -.165), (-.095, .14, -.17), (-.13, .03, -.18), (-.26, .012, -.15), (-.40, .012, .02), (-.47, .010, .24), (-.42, .008, .45))
    for i, z in enumerate((.26, .32, .38)):                                          # stubs where the pipes went down through the deck
        pipe((-.10 - .05 * i, .0, z), (-.12 - .05 * i, .12 + .02 * i, z + .02), (-.18 - .05 * i, .16 + .02 * i, z + .06), (-.24 - .05 * i, .06, z + .09), (-.26 - .05 * i, .0, z + .10), r=.011)


def k_out(at, way):
    """Local +y points along way."""
    way = np.asarray(way, float)
    r = np.cross(way, (0, 1, 0)) if abs(way[1]) < .9 else np.array([1.0, 0, 0])
    return c.frame(at, right=tuple(r / np.linalg.norm(r)), up=tuple(way))


def steering():
    x, z = TELE
    y = float(y0(x)) + .02

    def made():
        with c.frame((x, y, z), right=(math.cos(.10), .035, -math.sin(.10)), up=(-.035, 1, .02)):
            column()
    k.corrode(made, {'metal_brass': BRONZE, 'metal_copper': BRASS}, amount=.0032, size=.045, seed=2, angle=42)
    q = k.dice(6)
    for i in range(9):                                                                # crumbs of rust round its foot
        a, r = q.uniform(0, math.tau), q.uniform(.22, .55)
        k.lay(*lump((x + r * math.cos(a), top(x, z) + .01, z + r * math.sin(a)), q.uniform(.02, .06), i), RUST, angle=60)


def lump(p, r, seed):
    """A clod."""
    V, F = [], []
    for i, (h, w) in enumerate(((0, .9), (.45, 1), (.85, .62), (1.05, .0))):
        V += [(w * math.cos(a), h, w * math.sin(a)) for a in np.arange(7) * math.tau / 7]
    F = [[i * 7 + j, (i + 1) * 7 + j, (i + 1) * 7 + (j + 1) % 7, i * 7 + (j + 1) % 7] for i in range(3) for j in range(7)]
    return k.rough(np.array(V) * r + p, r * .35, r * .8, seed), F


def sills():
    """The foot of the wheelhouse walls: what is left of the teak."""
    f, r, h = WH['front'], WH['rear'], WH['half']
    runs = [((f, -h), (f, -.9)), ((f, -.75), (f, h)), ((f - .05, h), (65.9, h)), ((64.7, h + .05), (63.6, h)), ((f, -h), (65.95, -h)), ((64.7, -h), (63.1, -h + .06)), ((r, -2.6), (r + .03, .5)), ((r + .05, .75), (r, 2.7))]
    rng = k.dice(12)
    for i, (a, b) in enumerate(runs):
        a, b = np.array(a), np.array(b)
        L = np.linalg.norm(b - a)
        at = 0
        while at < L - .3:                                                            # in lengths, some a little out of line
            m = min(L, at + rng.uniform(1.1, 2.3))
            if L - m < .4:
                m = L
            p, q = a + (b - a) * at / L, a + (b - a) * (m - .02) / L
            j = rng.normal(0, .018, 2)
            k.plank((p[0] + j[0], top(*p) + .055, p[1] + j[1]), (q[0] - j[0], top(*q) + .055, q[1] - j[1]), .125, .115, WOOD, seed=i * 11 + int(at * 10), eat=.010)
            at = m


def mast():
    """The foremast, fallen back over the bridge to port and bent like a Z."""
    P = c.curve([(88.5, 25.6, .1), (82.0, 28.6, -.5), (76.2, 31.0, -1.6), (72.9, 31.35, -2.7), (71.0, 30.35, -3.6), (69.3, 29.98, -4.35), (66.6, 30.0, -4.75), (64.6, 30.25, -5.25), (62.7, 31.1, -6.2), (60.9, 32.4, -7.0)], 6)
    s = np.linspace(0, 1, len(P))
    R = .43 - .15 * s
    R = R * (1 + .06 * np.sin(s * 40)) * np.where((s > .55) & (s < .64), .82, 1)       # crushed where it folds
    k.tube(P, R, STEEL, 22, eat=.035, seed=5, size=.45)
    E = np.array([P[:-1] - [0, .9, 0] * R[:-1, None], P[1:] - [0, .9, 0] * R[1:, None]]).transpose(1, 0, 2)
    k.fringe(E, 9, L=(.10, .75), r=(.018, .044), seed=6, where=lambda p: 1 if p[0] < 78 else .4)
    side = np.array([P[:-1] + [0, 0, .8] * R[:-1, None], P[1:] + [0, 0, .8] * R[1:, None]]).transpose(1, 0, 2)
    k.fringe(side, 5, L=(.08, .5), r=(.014, .036), seed=7)
    for i, q in enumerate((30, 36, 42, 47)):                                           # its rigging
        a = P[q]
        k.wire([a + [0, .2, .2], a + [-.4, -.1, .9 + .3 * i], (a[0] - .9, top(min(a[0] - .9, 71), a[2] + 1.6) + .03, a[2] + 1.6), (a[0] - 2.2 + .2 * i, top(min(a[0] - 2.2, 71), a[2] + 2.0 + .3 * i) + .02, a[2] + 2.0 + .3 * i)], .012, seed=20 + i)


def house():
    """The officers' house: its front has gone down, its roof slopes to the deck."""
    rag = lambda seed, lo, hi: (lambda s: lo + (hi - lo) * np.clip(.5 + .9 * n2(s, np.zeros_like(s), 1.4, seed), 0, 1))
    y = float(y0(63.6))
    wall((63.75, 3.1), (63.75, 7.0), y, y + 2.6, eat=.8, seed=41, lean=.62, crest=rag(42, .5, 2.2))
    wall((63.75, -7.0), (63.75, -3.1), y, y + 2.6, eat=.8, seed=43, lean=.5, crest=rag(44, .3, 1.5))
    wall((X0, 7.0), (63.6, 7.0), y - .15, y + 2.4, eat=.8, seed=45, lean=.38, crest=rag(46, .7, 2.5))
    wall((63.6, -7.0), (X0, -7.0), y - .15, y + 2.4, eat=.8, seed=47, lean=.46, crest=rag(48, .5, 2.2))
    wall((59.7, 6.8), (59.7, .6), y - .05, y + 2.5, eat=.62, seed=49, lean=-.2, crest=rag(50, 1.0, 2.5))
    wall((58.4, .4), (58.4, -6.8), y - .05, y + 2.4, eat=.6, seed=51, lean=.25, crest=rag(52, .6, 2.3))
    # the roof, down on what is under it
    for i, (o, U, W, u, v, h) in enumerate((
        ((62.9, 29.9, 4.9), (0, 0, -1), (-.95, .31, 0), (-2.3, 2.3), (0, 6.5), .16),
        ((61.0, 30.55, -3.2), (0, .10, -.995), (-.985, .17, .02), (-3.0, 3.0), (0, 7.5), .16))):
        U, W = np.array(U) / np.linalg.norm(U), np.array(W) / np.linalg.norm(W)
        pl = k.plate(lambda a, b, i=i: np.minimum(np.minimum(rect(a, b, *u, *v) + .3 * n2(a, b, .8, 61 + i), .58 + 1.0 * n2(a, b, 1.5, 63 + i)), 9 if i else ring(a, b, -.65, 1.95, 1.15, .85) + .35 * n2(a, b, .6, 60)), u, v, o, U, W, h=h, inner=.6,
                     bend=lambda a, b, i=i: .30 * n2(a, b, 2.6, 65 + i) - .035 * a * a, seed=67 + i, wrinkle=.06)
        k.fringe(pl.edges, 10, L=(.10, .85), r=(.016, .044), seed=69 + i)
    rng = k.dice(71)
    for i in range(14):                                                               # its beams, ends out of the ruin and down on the deck
        z = rng.uniform(-6.5, 6.6)
        x, to = rng.uniform(60.8, 62.4), rng.uniform(63.2, 64.3)
        w = z + rng.normal(0, .7)
        k.bar([(x, 30.1 + .5 * rng.uniform(), z), ((x + to) / 2, 29.95 + .25 * rng.uniform(), (z + w) / 2), (to, top(to, w) + .03, w)], .07, .09, STEEL, seed=72 + i, eat=.02)


def bath():
    """The captain's bath, on the starboard side aft: its rim still shows among the rust that came down on it."""
    x, z = 61.0, 5.55
    y = top(x, z) - .16
    a = np.linspace(0, math.tau, 33)[:-1]
    rim = np.column_stack([.80 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .62, .36 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .72])
    rows = [(.78, .02), (.90, .10), (.97, .34), (1.0, .53), (1.05, .555), (1.065, .545), (1.055, .52)]
    V = np.concatenate([np.column_stack([rim[:, 0] * s, np.full(32, h), rim[:, 1] * s]) for s, h in rows])
    t = .10
    V = np.column_stack([V[:, 0] * math.cos(t) - V[:, 1] * math.sin(t), V[:, 0] * math.sin(t) + V[:, 1], V[:, 2]]) + [x, y, z]
    F = [[i * 32 + j, (i + 1) * 32 + j, (i + 1) * 32 + (j + 1) % 32, i * 32 + (j + 1) % 32] for i in range(len(rows) - 1) for j in range(32)]
    k.lay(k.rough(V, .008, .2, 3), F, CHINA, angle=50)
    k.ground((x - .74, x + .74), (z - .30, z + .30), lambda u, w: y + .34 + .10 * n2(u, w, .5, 81) + .08 * (u - x), h=.09, keep=lambda u, w: 1 - ((u - x) / .74) ** 4 - ((w - z) / .32) ** 4, seed=82, lumps=.02)
    for i, (dx, dz, s) in enumerate(((-.5, .1, .55), (.35, -.45, .45), (.75, .35, .5), (-.95, -.3, .6))):
        k.hang(k.scrap((x + dx, y + .62, z + dz), s, 83 + i, .5), 7, L=(.05, .3), seed=84 + i)
    k.wire([(x + .95, y + .05, z - .55), (x + .80, y + .50, z - .42), (x + .62, y + .74, z - .22), (x + .45, y + .62, z - .05)], .016, BRASS, seed=88)


def front():
    """Below the broken edge the face of the superstructure goes down to the well deck."""
    f = X1 - .25
    wall((f, -9.5), (f, 9.5), 23.6, 29.15, [(9.5 + z - .28, 9.5 + z + .28, h, h + .75) for z in np.arange(-8.4, 8.41, 1.2) for h in (24.7, 27.5)], .85, 101, lean=-.05, drips=6)
    rag = lambda s: .16 + .34 * np.clip(n2(s, np.zeros_like(s), 1.2, 103), 0, 1)
    wall((71.55, -4.2), (71.55, 4.4), float(y0(71.5)) - .10, float(y0(71.5)) + .7, eat=.6, seed=104, lean=-.5, crest=rag)


def strewn():
    rng = k.dice(111)
    ok = lambda x, z, m=.25: float(left(np.array([x]), np.array([z]))[0]) > m
    got = 0
    while got < 40:
        x, z = rng.uniform(60.6, 71.4), rng.uniform(-8.6, 8.6)
        if not ok(x, z) or (abs(z) < 1.5 and 64.3 < x < 69.6):
            continue
        p = (x, top(x, z) + .03, z)
        if got % 4 == 0:
            a = rng.uniform(0, math.tau)
            k.plank(p, np.array(p) + [math.cos(a) * 1.1, rng.uniform(-.02, .06), math.sin(a) * 1.1], .09, .045, seed=got)
        elif got % 4 == 1:
            k.bent(p, rng.uniform(.4, 1.3), rng.uniform(.010, .024), 130 + got, up=.35)
        else:
            k.scrap(p, rng.uniform(.14, .42), 160 + got, .14)
        got += 1
    k.flakes(560, (60.5, 71.6), (-7.5, 7.5), lambda x, z: top(x, z) + .015 if ok(x, z, .12) else None, 113)
    for i, P in enumerate(([(70.9, 5.6), (69.6, 5.0), (68.4, 5.5), (67.0, 4.6), (65.9, 4.3)], [(66.9, -2.3), (66.0, -1.9), (65.2, -2.2), (64.3, -1.6), (63.6, -1.9)], [(68.6, 1.9), (69.4, 1.3), (70.2, 1.5), (71.0, .8)])):
        k.wire([(x, top(x, z) + .035, z) for x, z in P], .014 - .002 * i, seed=140 + i)
    for i in range(16):                                                               # wires hang through the holes
        x, z = rng.uniform(61, 71.5), rng.uniform(-6, 6)
        if 0 < float(left(np.array([x]), np.array([z]))[0]) < .4:
            k.dangle((x, top(x, z) - .1, z), rng.uniform(.4, 1.5), .008, seed=i)


def build():
    deck()
    steering()
    sills()
    mast()
    house()
    bath()
    front()
    strewn()
    stand = lambda x, y, z, yaw, pitch: {'x': x, 'y': y, 'z': z, 'yaw': yaw, 'pitch': pitch}
    thing = lambda id, at, r, s: {'id': id, 'at': [round(float(q), 3) for q in at], 'r': r, 'stand': stand(*s)}
    return {
        'start': stand(67.75, 30.55, 1.0, 155, -9),
        'roam': [[60.9, 72.6], [29.5, 33.2], [-8.5, 8.5]],
        'above': {'at': [58.6, 40.2, 5.6], 'to': [66.3, 29.2, -.2], 'angle': 36},
        'things': [
            thing('steering', (65.70, 30.05, 0), .35, (66.75, 30.25, .72, 146, -14)),
            thing('sill', (67.24, 29.42, 1.9), .25, (68.5, 30.25, 2.7, 148, -32)),
            thing('wheel', (66.05, 30.35, 0), .5, (67.6, 30.45, -.7, -156, -7)),
            thing('telegraphs', (70.54, 30.35, -1.6), 1.6, (69.0, 30.7, .0, 46, -16)),
            thing('forewheel', (70.85, 30.4, 0), 1.6, (69.3, 30.7, .9, 30, -14)),
            thing('telephones', (62.92, 30.35, 0), 1.6, (64.6, 30.5, -.5, -163, -6)),
            thing('doors', (71.6, 30.3, .92), 1.6, (70.2, 30.6, 1.9, 35, -12)),
            thing('course', (66.95, 30.9, .5), 1.8, (68.3, 30.9, 1.5, 143, 0)),
            thing('mast', (68.4, 30.1, -4.45), .5, (67.0, 30.95, -2.2, 58, -20)),
            thing('bath', (61.0, 29.75, 5.55), .5, (61.75, 31.35, 5.2, 205, -62)),
        ],
    }
