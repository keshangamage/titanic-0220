"""The halls round the grand staircase: walls, ceilings, floors, the gallery under the dome, the dome, and what stands in them.

Heights are local, as in staircase_flight.py: A deck is 0, the decks are level.
"""
import math

import numpy as np

from rooms import common as c
from rooms import staircase_clock as CL
from rooms import staircase_parts as p
from rooms.staircase_flight import IN, OUT, STEP, WALL, strip
from rooms.staircase_parts import BRASS, GILT, IRON, OAK, Run

X0 = 25.36                                               # face of the after wall
WHITE = 'paint_white'


# ------------------------------------------------------------------ walls

FLUTE = [(-.5, 0), (-.40, 0), (-.36, -.014), (-.28, -.014), (-.24, 0), (-.16, 0), (-.12, -.014), (-.04, -.014), (0, 0)]


def pilaster(x, w, y0, y1, fluted=True, out=.036, dado=.90, head=True):
    """A flat column on the wall, middle at x. It breaks forward over the dado too."""
    if p.GRADE[0] < 2:                                                         # plainer below: a shaft with a sunk face
        q, o = w / 2, out
        with c.frame((x, 0, 0)):
            path = [(-q, 0, 0), (-q, 0, o), (q, 0, o), (q, 0, 0)]
            c.sweep([(.016, y0 - .02), (.016, y0 + .14), (0, y0 + .165)], path, OAK, shut=False, light='fine')
            c.sweep([(0, y0 + .165), (0, y1 - .10)], path, OAK, shut=False, light='map')
            c.sweep([(.0, y0 + dado - .02), (.030, y0 + dado + .004), (.030, y0 + dado + .022), (0, y0 + dado + .05)], path, OAK, shut=False, light='fine')
            c.sweep([(0, y1 - .10), (.012, y1 - .085), (.004, y1 - .06), (.026, y1 - .02), (.026, y1)], path, OAK, shut=False, light='fine')
        return
    with c.frame((x, 0, 0)):
        h = w / 2
        cap = .130 if head else .05
        prof = lambda q: [(q + a, b) for a, b in ((.018, y0 - .02), (.018, y0 + .13), (.008, y0 + .15), (0, y0 + .168))]
        path = [(-h, 0, 0), (-h, 0, out), (h, 0, out), (h, 0, 0)]
        L = lambda q: c.sweep(q, path, OAK, shut=False, light='fine')
        L(prof(0))
        c.sweep([(0, y0 + .168), (0, y0 + dado - .03)], path, OAK, shut=False, light='map')
        L([(0, y0 + dado - .034), (.013, y0 + dado - .010), (.031, y0 + dado + .004), (.031, y0 + dado + .022), (.012, y0 + dado + .036), (.012, y0 + dado + .058), (0, y0 + dado + .075)])
        a, b = y0 + dado + .075, y1 - cap
        if fluted:
            S = [(u * w, out + z) for u, z in FLUTE]
            S += [(-u, z) for u, z in S[::-1]][1:] if abs(S[-1][0]) < 1e-9 else [(-u, z) for u, z in S[::-1]]
            n = len(S)
            V = [(u, y, z) for y in (a, b) for u, z in S]
            c.mesh(V, [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)], OAK, light='map', angle=20)
            for s in (-1, 1):
                q = [(s * h, a, 0), (s * h, a, out), (s * h, b, out), (s * h, b, 0)]
                c.quad(*(q[::-1] if s > 0 else q), OAK, light='map')
        else:
            c.sweep([(0, a), (0, b)], path, OAK, shut=False, light='map')
        if head:
            L([(0, b), (.007, b + .004), (.007, b + .014), (0, b + .018), (0, y1)])
            with c.frame((0, b + .012, out - .004), scale=(w / .27, .118 / .162, .8)):
                p.carve(p.tidy('capital_lo'), OAK)
            L([(.010, y1 - .016), (.022, y1 - .010), (.022, y1)])
        else:
            L([(0, b), (.010, b + .006), (.010, b + .018), (.022, b + .034), (.026, y1), (0, y1)])


def wall(origin, right, L, y0, y1, segs, frieze=True, fluted=True, dado=.90):
    """Panelling L long. segs, from left to right: ('pan', w), ('pil', w), ('win', w), ('door', w, opening, height, kind, leaves), ('open', w)."""
    top = y1 - (.150 if frieze else .05)
    with c.frame(origin, right=right):
        x = 0.0
        runs = [[0.0, None]]
        for s in segs:
            kind, w = s[0], s[1]
            a, b = x, x + w
            if kind == 'pan':
                p.panel(p.rect(a, b, y0 + .16, y0 + dado - .02), min(.075, w * .18), light='map')
                p.panel(p.rect(a, b, y0 + dado + .02, top), min(.085, w * .20), light='map')
            elif kind == 'pil':
                pilaster((a + b) / 2, w, y0, top, fluted, dado=dado)
            elif kind == 'win':
                with c.frame(((a + b) / 2, 0, 0)):
                    h = w / 2
                    p.arched(.76, 1.63, y0 + .62, (-h, h, y0 + .16, top))
            elif kind == 'door':
                o, hh, what, leaves = s[2:6]
                m = (a + b) / 2
                q = o / 2 + .100
                c.quad((a, y0, 0), (m - q, y0, 0), (m - q, top, 0), (a, top, 0), OAK, light='map')
                c.quad((m + q, y0, 0), (b, y0, 0), (b, top, 0), (m + q, top, 0), OAK, light='map')
                if top - (y0 + hh + .1) > .16:
                    p.panel(p.rect(m - q, m + q, y0 + hh + .095, top), .05, light='map')
                else:
                    c.quad((m - q, y0 + hh + .09, 0), (m + q, y0 + hh + .09, 0), (m + q, top, 0), (m - q, top, 0), OAK, light='map')
                with c.frame((m, y0, 0)):
                    p.door(o, hh, what, leaves)
                runs[-1][1] = m - q
                runs.append([m + q, None])
            elif kind == 'open':
                runs[-1][1] = a
                runs.append([b, None])
            x = b
        assert abs(x - L) < .02, f'wall at {origin}: segments make {x:.3f} of {L:.3f}'
        runs[-1][1] = L
        for a, b in runs:
            if b - a > .03:
                line = [(a, 0, 0), (b, 0, 0)]
                c.sweep([(q, y0 + h) for q, h in p.SKIRT], line, OAK, step=.95, light='fine', shut=False, caps=False)
        # the dado rail runs between windows and doors
        x, cut = 0.0, [[0.0, None]]
        for s in segs:
            if s[0] in ('win', 'door', 'open'):
                g = .10 if s[0] == 'win' else (s[1] - s[2]) / 2 - .10 if s[0] == 'door' else 0
                cut[-1][1] = x + (g if s[0] == 'door' else 0)
                cut.append([x + s[1] - (g if s[0] == 'door' else 0), None])
            x += s[1]
        cut[-1][1] = L
        for a, b in cut:
            if b - a > .03:
                c.sweep([(q, y0 + dado + h) for q, h in p.DADO], [(a, 0, 0), (b, 0, 0)], OAK, step=.95, light='fine', shut=False, caps=False)
        if frieze:
            band(Run([(0, 0), (L, 0)], 0), top, 1)
            c.sweep([(0, top - .004), (.012, top), (.014, top + .010), (.006, top + .018), (.006, top + .118), (.016, top + .124), (.030, top + .138), (.034, top + .150)], [(0, 0, 0), (L, 0, 0)], OAK, step=.95, light='fine', shut=False, caps=False)
        else:
            c.sweep([(0, top - .004), (.014, top + .006), (.016, top + .02), (.034, top + .04), (.036, y1)], [(0, 0, 0), (L, 0, 0)], OAK, step=.95, light='fine', shut=False, caps=False)


def band(line, y, side, name='leaf', d=.006, pitch=.118, high=.092, a=0.0, b=None):
    """Carved leaves standing side by side along a line, from height y up."""
    b = line.L if b is None else b
    n = max(1, round((b - a) / pitch))
    q = (b - a) / n
    V, F, uv = [], [], []
    for i in range(n):
        s = a + (i + .5) * q
        k = len(V)
        w = q * .47
        # an acanthus leaf in few planes: broad shoulders, a curled tip; then the narrow leaf between
        P = [(0, .02, .009), (-w * .92, .34, .002), (-w * .74, .80, .006), (0, .98, .020), (w * .74, .80, .006), (w * .92, .34, .002), (0, .56, .017)]
        V += [(s + x, y + t * high, d + z) for x, t, z in P]
        F += [[k + (j + 1) % 6, k + j, k + 6] for j in range(6)]
        k = len(V)
        V += [(s + q / 2 - q * .16, y + high * .40, d), (s + q / 2 + q * .16, y + high * .40, d), (s + q / 2, y + high * .98, d + .005), (s + q / 2, y + high * .60, d + .010)]
        F += [[k, k + 3, k + 2], [k + 3, k + 1, k + 2]]
    V = np.array(V)
    P = line.at(V[:, 0], V[:, 1], side * V[:, 2])
    # turn all faces outwards
    G = [t if side < 0 else t[::-1] for t in F]
    q0, q1, q2 = P[G[0]]
    out = line.at(V[6, 0], 0, side * 1.0) - line.at(V[6, 0], 0, 0)
    if np.cross(q1 - q0, q2 - q0) @ out < 0:
        G = [t[::-1] for t in G]
    c.mesh(P, G, OAK, uv=np.zeros((3 * len(G), 2)), light='fine', angle=80)


# ------------------------------------------------------------------ the clock wall

def raked(z, y):
    return y + max(0, abs(z) - IN) / STEP


def clock_wall(f, above, kind):
    """The wall over one landing, up to `above` (a flight's soffit, or the ceiling). kind: clock or picture."""
    r = f.r
    y = f.land
    top_flat = isinstance(above, (int, float))
    up = (lambda z: above) if top_flat else (lambda z: above.land + above.r * (1 + max(0, abs(z) - IN) / STEP) - .285)
    rake = lambda z, h: y + h + (r * (1 + (abs(z) - IN) / STEP) if abs(z) > IN else 0)
    rail = 2.72 - 1.831
    with c.frame((WALL, 0, 0), right=(0, 0, 1)):
        for s in (1, -1):
            with c.frame((0, 0, 0), scale=(s, 1, 1)):
                zs = [0, IN, OUT]
                # skirting and dado rail, level on the landing, then with the stair
                line = lambda h, k=1: [(IN + .002, rake(IN + .001, h), 0), (OUT, rake(OUT, h), 0)]
                flat = lambda h: [(0, y + h, 0), (IN - .05, y + h, 0)]
                c.sweep([(q, h) for q, h in p.SKIRT], flat(0), OAK, step=.95, light='fine', shut=False, caps=False)
                c.sweep([(-.002, -.20), (.024, -.20), (.024, .07), (.018, .085), (.010, .095), (-.002, .11)], line(0), OAK, step=.95, light='fine', shut=False, caps=False)
                c.sweep(p.DADO, [(0, y + rail, 0), (IN, rake(IN + .001, rail - r), 0), (OUT, rake(OUT, rail - r), 0)], OAK, step=.95, light='fine', shut=False, caps=False)
                dd = lambda z: y + rail + r * max(0, z - IN) / STEP
                lo1 = lambda z: y - .01 if z < IN + .01 else rake(z, .05)
                hi2 = lambda z: up(z) - (.12 if top_flat else 0)
                with c.frame((0, 0, .008)):
                    pan = lambda P, st=.0: p.nest(P, [(0, -.008), (0, 0), (.003, .008), (.010, .013), (.018, .010), (.023, .003), (.032, -.006), (.055, -.006), (.075, .001)], OAK, light='map', quirk=(4, 5))
                    t = lambda z: up(z) - (.16 if top_flat else .10)
                    for z0, z1, a, b in ((1.1225, 2.19, 1.263, 2.10), (2.43, OUT, 2.52, 2.98)):
                        low, high = (lambda z: rake(z, .16)), (lambda z: rake(z, rail - r - .09))
                        P = [(a, low(a)), (b, low(b)), (b, high(b)), (a, high(a))]
                        pan(P)
                        ground(z0, z1, lo1, lambda z: dd(z) - .030, P, -.008)
                        P = None
                        if a < 2 or up(2.52) - rake(2.52, rail) > .5:
                            P = [(a, rake(a, rail - r + .09)), (b, rake(b, rail - r + .09)), (b, t(b)), (a, t(a))]
                            pan(P)
                        if hi2(z0) - dd(z0) > .06:
                            ground(z0, z1, lambda z: dd(z) + .032, hi2, P, -.008)
                # the great pilasters beside the clock, and the next beyond
                h1 = up(.96) - (.135 if top_flat else 0)
                pilaster(.955, .335, y, h1, fluted=False, dado=rail, head=False)
                lo, hi = rake(2.31, rail - r + .05), up(2.31) - (.15 if top_flat else .06)
                ground(2.19, 2.43, lo1, lambda z: dd(z) - .030, None, 0)
                if hi - lo > .6:
                    ground(2.19, 2.43, lambda z: dd(z) + .032, lambda z: max(lo + .02, dd(z) + .034), None, 0)
                    if not top_flat:
                        ground(2.19, 2.43, lambda z: hi - .02, hi2, None, 0)
                elif hi2(2.31) - dd(2.31) > .06:
                    ground(2.19, 2.43, lambda z: dd(z) + .032, hi2, None, 0)
                with c.frame((2.31, 0, 0)):
                    if hi - lo > .6:
                        w = .24
                        path = [(-w / 2, 0, 0), (-w / 2, 0, .034), (w / 2, 0, .034), (w / 2, 0, 0)]
                        c.sweep([(0, lo - .02), (.020, lo + .02), (.022, lo + .12), (.010, lo + .14), (.014, lo + .16), (0, lo + .18), ], path, OAK, shut=False, light='fine')
                        c.sweep([(0, lo + .18), (0, hi - .12)], path, OAK, shut=False, light='map')
                        c.sweep([(0, hi - .12), (0, hi)], path, OAK, shut=False, light='fine')
                        with c.frame((0, hi - .125, .030), scale=(.92, .74, .85)):
                            p.carve(p.tidy('capital_scroll'), OAK)
        # low panel under the clock or the picture
        ground(-.7875, .7875, lambda z: y + .10, lambda z: y + rail - .030, p.rect(-.606, .606, y + .24, y + rail - .195), 0)
        with c.frame((0, 0, .008)):
            p.nest(p.rect(-.606, .606, y + .24, y + rail - .195), [(0, -.008), (0, 0), (.003, .008), (.010, .013), (.018, .010), (.023, .003), (.032, -.006), (.055, -.006), (.075, .001)], OAK, light='map', quirk=(4, 5))
        if top_flat:
            band(Run([(-OUT, 0), (OUT, 0)], 0), above - .135, 1)
            c.sweep([(0, above - .14), (.012, above - .136), (.014, above - .126), (.006, above - .120), (.006, above - .030), (.016, above - .024), (.034, above - .008), (.038, above)], [(-OUT, 0, 0), (OUT, 0, 0)], OAK, step=.95, light='fine', shut=False, caps=False)
        clock(y + rail - .021) if kind == 'clock' else picture(y + rail - .021, kind, up(0))


def ground(z0, z1, lo, hi, panel, d):
    """The flat wood round one panel of the clock wall, cut to what is seen of it. lo, hi: its edges as functions of z."""
    zs = [z0, *([IN] if z0 < IN < z1 else []), z1]
    n = len(zs)
    V = [(z, lo(z), d) for z in zs] + [(z, hi(z), d) for z in zs]
    bot, top = list(range(n)), list(range(n, 2 * n))
    if panel is None:
        F = [bot + top[::-1]]
    else:
        V += [(a, b, d) for a, b in panel]
        a, b, e, f = range(2 * n, 2 * n + 4)
        F = [bot + [b, a], [bot[-1], top[-1], e, b], top[::-1] + [f, e], [top[0], bot[0], a, f]]
    c.mesh(V, F, OAK, light='map')


def clock(foot):
    """Honour and Glory crowning Time."""
    X, Y = lambda px: (px - CL.CX) * CL.PX, lambda py: foot + (CL.FOOT - py) * CL.PX
    put = lambda name, z=0.0, at=(0, 0), flip=False, angle=70, k=(1, 1, 1): _put(name, (at[0], foot + at[1], z), flip, angle, k)
    base = .012
    # ground of the whole panel, its arch and its frame
    half, spring = .600, Y(545)
    crown = Y(190)
    c.quad((-.788, foot, base), (.788, foot, base), (.788, Y(525), base), (-.788, Y(525), base), OAK, light='map')
    c.quad((-.788, Y(525), base), (.788, Y(525), base), (.788, foot + 2.585, base), (-.788, foot + 2.585, base), OAK, light='map')
    # the relief, in a moulded frame, set back a little
    fx, fy0, fy1 = .390, foot + .537, foot + 1.580
    p.nest(p.rect(-fx - .072, fx + .072, fy0 - .072, fy1 + .072), [(0, base), (0, base + .022), (.006, base + .032), (.020, base + .034), (.030, base + .026), (.040, base + .026), (.048, base + .034), (.056, base + .032), (.066, base + .016), (.072, base + .010)], OAK, light='fine', field=False)
    put('figures', base + .012)
    for s in (0, 1):
        put('spandrel', base, flip=bool(s))
        put('side_drop', base + .004, ((X(197) if not s else X(805)), 0), bool(s))
    put('tympanum', base + .006)
    put('apron', base + .004)
    # pilasters
    for s in (-1, 1):
        x = (X(38) + X(190)) / 2 * (1 if s < 0 else -1)
        with c.frame((x, 0, base)):
            w = .150
            lo, hi = foot + .02, Y(640)
            path = [(-w / 2, 0, 0), (-w / 2, 0, .040), (w / 2, 0, .040), (w / 2, 0, 0)]
            c.sweep([(.020, lo - .02), (.020, lo + .085), (.012, lo + .10), (.014, lo + .115), (.004, lo + .13), (0, lo + .15)], path, OAK, shut=False, light='fine')
            c.sweep([(0, lo + .15), (0, hi)], path, OAK, shut=False, step=.4, light='fine')
            with c.frame((0, 0, .040)):
                p.nest(p.rect(-w / 2 + .012, w / 2 - .012, lo + .17, hi - .02), [(0, 0), (.004, .005), (.010, .005), (.016, .0005)], OAK, light='map')
            c.sweep([(0, hi - .014), (.008, hi - .010), (.008, hi), (0, hi + .004), (0, hi + .19)], path, OAK, shut=False, light='fine')
            with c.frame((0, hi, .036), scale=(.80, 1, .8)):
                p.carve(p.tidy('clock_capital'), OAK, angle=70)
            t = hi + .188
            c.sweep([(-.01, t), (.012, t), (.020, t + .010), (.030, t + .018), (.030, t + .032), (0, t + .034)], path, OAK, shut=False, light='fine')
    # cornice over the relief, on dentils
    t = foot + 1.665
    c.sweep([(0, t), (.012, t + .004), (.012, t + .034), (.040, t + .040), (.046, t + .052), (.060, t + .066), (.064, t + .082), (.0, t + .086)], [(-.545, 0, base), (.545, 0, base)], OAK, step=.42, light='fine')
    for i in range(26):
        x = -.52 + 1.04 * i / 25
        c.box((x - .012, x + .012), (t + .006, t + .036), (base + .010, base + .032), OAK, bevel=0, drop='z- y+', light='fine')
    # the arch
    rad = .612
    yc = foot + 1.90
    arc = [(rad * math.cos(a), yc + rad * math.sin(a) * .985, base) for a in np.linspace(0, math.pi, 33)]
    c.sweep([(-.062, 0), (-.062, .014), (-.050, .024), (-.036, .022), (-.030, .012), (-.012, .012), (-.006, .026), (.010, .036), (.026, .034), (.034, .020), (.036, .0)][::-1], arc, OAK, up=(0, 0, 1), shut=False, light='fine')
    for i in range(41):                                                          # egg and dart, round the arch
        a = math.pi * (i + .5) / 41
        with c.frame(((rad - .021) * math.cos(a), yc + (rad - .021) * math.sin(a) * .985, base + .010), right=(-math.sin(a), math.cos(a), 0), up=(-math.cos(a), -math.sin(a), 0)):
            V = [(0, 0, .013)] + [(.014 * math.cos(b), .0095 * math.sin(b), 0) for b in np.arange(6) * math.pi / 3]
            c.mesh(V, [[0, 1 + k, 1 + (k + 1) % 6] for k in range(6)], OAK, light='fine', angle=80)
    put('keystone', base + .006, (0, 2.331))
    # the dial
    zf = base + .012 + .098
    with c.frame((0, foot + (CL.FOOT - 913) * CL.PX, zf)):
        n = 24
        V = [(R * math.cos(a), R * math.sin(a), .004) for R in (.009, .045, .085, .112, .1262) for a in (np.arange(n) + .5) * math.tau / n]
        F = [[i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n] for i in range(4) for k in range(n)]
        c.mesh(V, F, 'dial_clock', uv=[(.5 + .5 * V[i][0] / .129, .5 + .5 * V[i][1] / .129) for f in F for i in f], light='fine')
        ring = [(R, z) for R, z in ((.126, .004), (.129, .012), (.134, .017), (.140, .016), (.146, .008), (.148, -.02), (.148, -.06))]
        spun(ring, 40, GILT)
        for i in range(48):
            a = 2 * math.pi * i / 48
            x, y = .1405 * math.cos(a), .1405 * math.sin(a)
            V = [(x, y, .021)] + [(x + .0062 * math.cos(b), y + .0062 * math.sin(b), .012) for b in np.arange(5) * math.tau / 5]
            c.mesh(V, [[0, 1 + k, 1 + (k + 1) % 5] for k in range(5)], GILT, light='fine', angle=80)
        for node, L, w, z in (('clock_1_hour', .066, .0085, .007), ('clock_1_minute', .100, .0065, .0095)):
            with c.moving(node, (0, 0, z)):
                V = [(-w * .5, -.018, 0), (w * .5, -.018, 0), (w * .42, L * .55, 0), (w * 1.05, L * .70, 0), (0, L, 0), (-w * 1.05, L * .70, 0), (-w * .42, L * .55, 0)]
                c.mesh([(x, y, q) for q in (0, .0015) for x, y, _ in V], [[7, 8, 9, 13], [13, 9, 10, 12], [12, 10, 11]] + [[i, (i + 1) % 7, 7 + (i + 1) % 7, 7 + i] for i in range(7)], 'metal_iron', light='fine', angle=20)
        spun([(0, .0135), (.006, .013), (.008, .010), (.0105, .004)][::-1], 12, 'metal_iron')


def spun(prof, n, mat):
    """Turned about +z, which faces the viewer. prof: (radius, height), from the inside out."""
    V, F = [], []
    for R, z in prof:
        V += [(R * math.cos(a), R * math.sin(a), z) for a in np.arange(n) * math.tau / n]
    up = prof[-1][0] > prof[0][0]
    for i in range(len(prof) - 1):
        for k in range(n):
            q = (k + 1) % n
            f = [i * n + k, (i + 1) * n + k, (i + 1) * n + q, i * n + q]
            F.append(f if up else f[::-1])
    c.mesh(V, F, mat, light='fine', angle=40)


def _put(name, at, flip, angle, k):
    with c.frame(at, scale=k):
        p.carve(p.tidy(name), OAK, flip=flip, angle=angle)


def picture(foot, kind, top):
    """An oil painting in a carved oak frame, on the lower landings."""
    w, h = .60, .46
    y = foot + .16 + h
    c.quad((-.788, foot, .010), (.788, foot, .010), (.788, top, .010), (-.788, top, .010), OAK, light='map')
    with c.frame((0, y, 0)):
        p.nest(p.rect(-w - .11, w + .11, -h - .11, h + .11), [(0, .010), (0, .040), (.008, .056), (.022, .060), (.034, .050), (.046, .040), (.066, .036), (.074, .044), (.084, .042), (.092, .028)], OAK, light='fine', field=False)
        p.nest(p.rect(-w - .020, w + .020, -h - .020, h + .020), [(0, .030), (.004, .036), (.012, .036), (.020, .024)], GILT, light='fine', field=False)
        u0, u1 = (0, .5) if kind == 'picture' else (.5, 1)
        c.mesh([(-w, -h, .022), (w, -h, .022), (w, h, .022), (-w, h, .022)], [[0, 1, 2, 3]], 'dial_painting', uv=[(0, u0), (1, u0), (1, u1), (0, u1)], light='map')


# ------------------------------------------------------------------ ceilings

def coffer(x0, x1, z0, z1, y, deep=.16, rib=.05):
    """One field of a white ceiling between beams; y is the underside of the beams. Seen from below."""
    with c.frame((0, y, 0), right=(1, 0, 0), up=(0, 0, 1)):
        d = deep
        p.nest(p.rect(x0, x1, z0, z1), [(0, 0), (rib, 0), (rib + .010, -.014), (rib + .014, -d * .55), (rib + .030, -d * .80), (rib + .060, -d), *(((rib + .20, -d), (rib + .208, -d + .008), (rib + .220, -d)) if p.GRADE[0] == 2 else ())], WHITE, light='map')


def beam(a, b, y, top, w=.32, carved=True, ends=False):
    """A big oak beam from a to b (plan points), its underside at y."""
    R = Run([a, b], y)
    h = w / 2
    t = top - y
    R.sweep([(-h, t), (-h, t - .02), (-h + .012, t - .03), (-h + .012, .05), (-h + .022, .036), (-h + .030, .012), (-h + .055, 0), (h - .055, 0), (h - .030, .012), (h - .022, .036), (h - .012, .05), (h - .012, t - .03), (h, t - .02), (h, t)], OAK, shut=False, caps=True)


def lay_floor(polys, y, mat='lino_cream'):
    for P in polys:
        A = np.array([(x, y, z) for x, z in P], float)
        n = np.cross(A[1] - A[0], A[2] - A[0])
        F = list(range(len(P)))
        c.mesh(A, [F if n[1] > 0 else F[::-1]], mat, light='map')


def star(x, z, y, r=.235):
    """The compass star let into the linoleum: eight points, half of each dark."""
    V, F = [(x, y, z)], []
    for k in range(8):
        a = k * math.pi / 4
        R = r if k % 2 == 0 else r * .92
        V += [(x + R * math.cos(a), y, z + R * math.sin(a)), (x + r * .40 * math.cos(a + math.pi / 8), y, z + r * .40 * math.sin(a + math.pi / 8))]
        i = 1 + 2 * k
        F.append([0, i + 1, i])
    c.mesh(V, F, 'lino_black', uv=np.zeros((24, 2)), light='fine')


def ribbon(P, w, y, mat='lino_black', closed=False, light='fine'):
    P = np.asarray(P, float)
    P = P[np.concatenate([[True], np.hypot(*np.diff(P, axis=0).T) > 1e-6])]      # a point given twice has no direction
    if len(P) < 2:
        return
    if closed:
        P = np.vstack([P, P[:1]])
    T = np.gradient(P, axis=0) if len(P) > 2 else np.repeat(P[1:] - P[:1], 2, 0)
    if closed:
        T[0] = T[-1] = P[1] - P[-2]
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.column_stack([-T[:, 1], T[:, 0]]) * w / 2
    A, B = P + N, P - N
    strip([[(x, y, z) for x, z in A], [(x, y, z) for x, z in B]], mat, (0, 1, 0), light)


# ------------------------------------------------------------------ the dome

DX, RX, RZ = 31.08, 3.96, 2.895                          # centre, and the opening in the ceiling
GX, GZ, RISE = 3.70, 2.63, 1.10


def ellipse(rx, rz, n):
    a = np.arange(n) * math.tau / n
    return np.column_stack([DX + rx * np.cos(a), rz * np.sin(a)])


def dome(y, fine=True):
    """Glass and iron over an oval cornice; y is the level of the ceiling round it."""
    n = 60
    # oak band with leaves, then the white cornice stepping in
    E = ellipse(RX, RZ, n)
    ring = [(x, 0, z) for x, z in E]                                             # runs so that inwards is to the left
    s = -1                                                                       # profile x outwards is positive to the right
    q = lambda P: [(-a, b) for a, b in P]
    A = np.vstack([E, E[:1]])
    if fine:
        line = Run(A, 0)
        inward = -1 if (line.at(1.0, 0, 1.0)[0] - DX) ** 2 / RX ** 2 + line.at(1.0, 0, 1.0)[2] ** 2 / RZ ** 2 > 1 else 1
    c_ = lambda P, mat, shut=False: c.sweep([(a * inward, b) for a, b in (P if inward < 0 else P)], ring, mat, closed=True, shut=shut, light='fine')
    both = lambda P: P
    c_([(-.10, y + .0), (-.02, y - .012), (0, y - .02), (.010, y - .012), (.012, y + .004), (.002, y + .010), (.002, y + .108), (.014, y + .114), (.022, y + .126), (.020, y + .136)], OAK)
    band(line, y + .012, inward, d=.004, high=.094)
    c_([(.020, y + .136), (.026, y + .140), (.034, y + .152), (.034, y + .164), (.030, y + .172), (.036, y + .178), (.036, y + .232), (.100, y + .240), (.112, y + .262), (.118, y + .268), (.120, y + .300), (.150, y + .312), (.150, y + .345), (.170, y + .356), (.196, y + .392), (.206, y + .400), (.215, y + .410), (.262, y + .412)], WHITE)
    m = 116
    P = lambda i, k, d: line.at(line.L * (i + .5) / k, 0, inward * d)
    for i in range(m):                                                           # modillions, one long, over eggs
        for d0, d1, h0, h1, w, k, off in ((.034, .094, .196, .238, .052, m, 0),):
            o, e = P(i, k, d0), P(i, k, d1)
            r = np.array([e[2] - o[2], 0, -(e[0] - o[0])]) / (d1 - d0) * w / 2
            V = [o + r + [0, y + h0, 0], o - r + [0, y + h0, 0], e - r + [0, y + h0 + .016, 0], e + r + [0, y + h0 + .016, 0], e - r + [0, y + h1, 0], e + r + [0, y + h1, 0], o + r + [0, y + h1, 0], o - r + [0, y + h1, 0]]
            _solid(V, [[0, 1, 2, 3], [3, 2, 4, 5], [0, 3, 5, 6], [1, 7, 4, 2]], WHITE)
    m = 216
    for i in range(m):                                                           # dentils
        o, e = P(i, m, .118), P(i, m, .144)
        r = np.array([e[2] - o[2], 0, -(e[0] - o[0])]) / .026 * .029
        V = [o + r + [0, y + .272, 0], o - r + [0, y + .272, 0], e - r + [0, y + .272, 0], e + r + [0, y + .272, 0], e - r + [0, y + .309, 0], e + r + [0, y + .309, 0], o + r + [0, y + .309, 0], o - r + [0, y + .309, 0]]
        _solid(V, [[0, 1, 2, 3], [3, 2, 4, 5], [0, 3, 5, 6], [1, 7, 4, 2]], WHITE)
    glass(y + .41)


def _solid(V, F, mat):
    """Faces turned away from the middle of the points."""
    V = np.asarray(V, float)
    m = V.mean(0)
    G = []
    for f in F:
        q = V[f]
        G.append(f if np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(0) - m) > 0 else f[::-1])
    c.mesh(V, G, mat, uv=np.zeros((sum(map(len, G)), 2)), light='fine', angle=10)


def shell(u, v, y, d=0.0):
    """A point of the dome: u turns once round (0-1), v climbs from the rim (0) to the crown (1). d: inwards."""
    a = u * math.tau
    f = v * math.pi / 2
    k = math.cos(f) ** .92
    rx, rz, h = (GX - d) * k, (GZ - d) * k, (RISE - d) * math.sin(f)
    return np.array([DX + rx * math.cos(a), y + h, rz * math.sin(a)])


def iron(P, w, y, d=.018, closed=False):
    """A flat strip of iron under the glass along points (u, v)."""
    P = list(P) + ([P[0]] if closed else [])
    C = np.array([shell(u, v, y, d) for u, v in P])
    T = np.gradient(C, axis=0)
    if closed:
        T[0] = T[-1] = C[1] - C[-2]
    N = np.array([shell(u, v, y, d + .1) for u, v in P]) - C
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    S = np.cross(T, N)
    S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-9
    n = len(C)
    V = np.vstack([C + S * w / 2 - N * .006, C + N * .006, C - S * w / 2 - N * .006])
    F = [[a * n + i, a * n + i + 1, (a + 1) * n + i + 1, (a + 1) * n + i] for a in (0, 1) for i in range(n - 1)]
    q = V[F[0]]
    if np.cross(q[1] - q[0], q[3] - q[0]) @ N[0] < 0:
        F = [f[::-1] for f in F]
    c.mesh(V, F, IRON, uv=np.zeros((4 * len(F), 2)), light='fine', angle=20)


BAYS = 32


def glass(y):
    nu, nv = 64, 9
    top = .86
    vs = np.linspace(0, 1, nv + 1)
    V = [shell(i / nu, v, y) for v in vs[:-1] for i in range(nu)] + [shell(0, 1, y)]
    F = [[j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i] for j in range(nv - 1) for i in range(nu)] + [[(nv - 1) * nu + i, (nv - 1) * nu + (i + 1) % nu, nv * nu] for i in range(nu)]
    q = np.array([V[k] for k in F[0]])
    if np.cross(q[1] - q[0], q[2] - q[0]) @ (np.array([DX, y, 0]) - q[0]) < 0:
        F = [f[::-1] for f in F]
    c.mesh(V, F, 'glow_dome', uv=np.zeros((sum(map(len, F)), 2)), light='fine', angle=80)
    # height along the glass, so that the pattern keeps its shape: v per metre
    b = 1 / BAYS
    for i in range(BAYS):
        u0 = i * b
        iron([(u0, v) for v in np.linspace(0, top, 8)], .026, y, .022)
        m = u0 + b / 2
        W = lambda v: np.linalg.norm(shell(m + .001, v, y) - shell(m - .001, v, y)) / .002                 # metres round, to one turn
        H = lambda v: np.linalg.norm(shell(m, v + .01, y) - shell(m, v - .01, y)) / .02
        wide = W(.12)
        at = lambda x, h: (m + x / W(max(0, h / H(.2))), h / H(.2))                                      # metres on the glass
        half = b * W(0) / 2
        low = [(-half * .98, .075), (-half * .86, .075), (-half * .86, .115), (-half * .60, .115), (-half * .60, .150)]
        if i % 2 == 0:
            up = low + [(-half * .15, .150), (0, .185)]
            iron([at(x, h) for x, h in up], .014, y)
            iron([at(-x, h) for x, h in up], .014, y)
            iron([at(0, .185), at(0, .36)], .012, y)
            if i % 4 == 0:
                iron([at(half * .52 * math.cos(a), .60 + .235 * math.sin(a)) for a in np.arange(14) * math.tau / 14], .015, y, closed=True)
            else:
                k, h = half * .54, .225
                n_ = .055
                iron([at(x, .60 + z) for x, z in ((-k + n_, -h), (0, -h - .015), (k - n_, -h), (k - n_ * .8, -h + n_ * .8), (k, -h + n_), (k, h - n_), (k - n_ * .8, h - n_ * .8), (k - n_, h), (0, h + .015), (-k + n_, h), (-k + n_ * .8, h - n_ * .8), (-k, h - n_), (-k, -h + n_), (-k + n_ * .8, -h + n_ * .8))], .015, y, closed=True)
            for sx in (-1, 1):
                iron([at(sx * half * .745 + .038 * math.cos(a), .60 + .038 * math.sin(a)) for a in np.arange(6) * math.tau / 6], .010, y, closed=True)
            iron([at(0, .84), at(0, 1.02)], .014, y)
            spray(at, [(0, .86), (0, 1.0)], y, 3)
            for sx in (-1, 1):                                                   # the scroll that crowns the arches
                iron([at(sx * x, h) for x, h in ((0, 1.03), (half * .22, 1.00), (half * .34, 1.04), (half * .26, 1.09), (half * .16, 1.06))], .016, y)
        else:
            iron([at(half * .30 * math.cos(a), .155 + half * .30 * math.sin(a)) for a in np.arange(14) * math.tau / 14], .015, y, closed=True)
            for sx in (-1, 1):
                iron([at(sx * x, h) for x, h in ((half * .98, .075), (half * .86, .075), (half * .86, .115), (half * .62, .115), (half * .62, .155), (half * .30, .155))], .014, y)
            iron([at(0, .155 + half * .30), at(0, .74)], .012, y)
            iron([at(0, .74), at(0, .86)], .018, y)
            for sx in (-1, 1):                                                   # two leafy branches part and reach the next bay's middle
                P = [(0, .84), (.03, .96), (half * .40, 1.12), (half * .95, 1.22), (half * 1.5, 1.20), (half * 1.95, 1.06)]
                C = c.curve([(sx * x, h, 0) for x, h in P], 2)[:, :2]
                iron([at(x, h) for x, h in C[::1]], .013, y)
                spray(at, C, y, 6)
    for v, w in ((0.0, .03), (top, .05), (.70, .022)):
        iron([(k / 48, v + .002) for k in range(48)], w, y, .024, closed=True)
    # the fitting in the crown
    r0 = GZ * math.cos(top * math.pi / 2) ** .92
    chandelier(DX, y + RISE * math.sin(top * math.pi / 2) - .02, 0)
    for k in range(24):                                                          # weak lamps round the foot of the glass
        q = shell((k + .5) / 24, .02, y, .10)
        c.lamp((q[0], q[1] - .02, q[2]), 3.2, radius=.04, show=False)


def spray(at, P, y, n):
    """Small leaves in pairs along a stem."""
    P = np.asarray(P, float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    V, F = [], []
    for t in np.linspace(.08, .95, n) * s[-1]:
        q = np.array([np.interp(t, s, P[:, k]) for k in (0, 1)])
        e = np.array([np.interp(min(t + .02, s[-1]), s, P[:, k]) for k in (0, 1)])
        d = (e - q) / (np.linalg.norm(e - q) + 1e-9)
        g = np.array([-d[1], d[0]])
        for sd in (-1, 1):
            k = len(V)
            V += [shell(*at(*(q - d * .012)), y, .02), shell(*at(*(q + d * .004 + g * sd * .034)), y, .02), shell(*at(*(q + d * .034 + g * sd * .052)), y, .02), shell(*at(*(q + d * .024)), y, .02)]
            F.append([k + 3, k + 2, k + 1, k] if sd > 0 else [k, k + 1, k + 2, k + 3])
    c.mesh(V, F, IRON, uv=np.zeros((4 * len(F), 2)), light='fine', angle=20)


def chandelier(x, y, z):
    """A great bowl of beads in the crown of the dome."""
    with c.frame((x, y, z)):
        R = .46
        spin = lambda P, mat, n=24, ang=40: c.lathe(P, mat, seg=n, light='fine', angle=ang)
        spin([(.12, .02), (R * .9, .02), (R * 1.02, .0), (R * 1.06, -.02), (R * 1.02, -.045), (R * .90, -.05)][::-1], GILT)
        for k in range(12):
            a = k * math.tau / 12
            c.tube([(R * 1.0 * math.cos(a), -.03, R * 1.0 * math.sin(a)), (R * 1.04 * math.cos(a), -.16, R * 1.04 * math.sin(a))], .006, GILT, seg=5, caps=False, light='fine')
        spin([(R * 1.00, -.150), (R * 1.09, -.158), (R * 1.12, -.176), (R * 1.09, -.196), (R * 1.0, -.200), (R * .97, -.186)][::-1], GILT)
        n, rows = 36, [(1.0, -.198), (.97, -.255), (.89, -.330), (.74, -.398), (.53, -.450), (.28, -.483), (.05, -.496)]
        V = [(R * q * (1 + (.018 if (k + j) % 2 else -.008)) * math.sin(k * math.tau / n), h, R * q * (1 + (.018 if (k + j) % 2 else -.008)) * math.cos(k * math.tau / n)) for j, (q, h) in enumerate(rows) for k in range(n)]
        F = []
        for j in range(len(rows) - 1):
            for k in range(n):
                q = (k + 1) % n
                a, b, d, e = j * n + k, j * n + q, (j + 1) * n + q, (j + 1) * n + k
                F += [[a, e, b], [b, e, d]] if (k + j) % 2 else [[a, e, d], [a, d, b]]
        c.mesh(V, F, 'glow_bead', uv=np.zeros((3 * len(F), 2)), light='fine', angle=5)
        for q, h in ((.89, -.334), (.53, -.455)):
            spin([(R * (q - .02), h - .008), (R * (q + .015), h - .010), (R * (q + .03), h + .004), (R * (q + .012), h + .014)], GILT)
        c.lathe([(0, -.60), (.018, -.592), (.028, -.572), (.016, -.552), (.036, -.535), (.050, -.512), (.030, -.494)], GILT, seg=14, light='fine')
        c.lamp((0, -.66, 0), 120, radius=.28, show=False)
        c.lamp((0, -.30, 0), .001, radius=.34)
        c.lamp((0, -.08, 0), 60, radius=.30, show=False)


# ------------------------------------------------------------------ gallery and wells

ARC = (29.624, 2.554)
UNDER = [(-.185, -.235), (-.180, -.318), (-.165, -.335), (-.165, -.384), (-.15, -.396), (0, -.396)]


def gallery(y, top, fine=True):
    """The balustrade round the opening in the boat deck, with the columns that stand on it."""
    drops = ('drop0', 'drop1', 'drop2')
    cap = y + .862
    under = lambda L, side: L.sweep(UNDER if side > 0 else [(-a, b) for a, b in UNDER[::-1]], OAK, shut=False)
    for s in (1, -1):
        with c.frame((0, 0, 0), scale=(1, 1, s)):
            for a, b in ((28.75, 31.33), (31.33, 33.33)):
                L = Run([(a, OUT), (b, OUT)], y)
                p.balustrade(L, [(.150, L.L - .150, 'oval')], hang=(p.FASCIA, -1), fine=fine)
                band(L, y - .383, -1, d=.056)
                under(L, -1)
            L = Run([(28.75, OUT), (28.75, 2.40)], y)
            p.balustrade(L, [(.150, L.L - .150, 'oval')], hang=(p.FASCIA, 1), fine=fine)
            band(L, y - .383, 1, d=.056)
            under(L, 1)
            for i, (x, z, t) in enumerate(((28.75, OUT, 0), (31.33, OUT, 0), (33.33, OUT, 0), (27.345, 1.09, math.radians(25.2)))):
                p.post(x, z, y - .10, cap + .030, w=.215, carved='bd' if i < 2 or i == 3 else 'ab', drops=drops, seed=i, base=False, turn=t + (math.pi / 2 if i == 3 else 0), lesser='d' if i < 2 else 'b' if i == 3 else '')
                p.column(x, z, cap + .029, top, head='leaf', turn=t)
                foot_block(x, z, y, t, i < 3)
            p.post(28.75, 2.40, y - .10, cap + .045, w=.215, carved='ac', drops=drops, seed=4, base=False)
            p.finial(28.75, cap + .045, 2.40, fine)
            foot_block(28.75, 2.40, y, 0, False)
    a = math.asin(2.40 / ARC[1])
    A = np.linspace(a, -a, 49)
    L = Run(np.column_stack([ARC[0] - ARC[1] * np.cos(A), ARC[1] * np.sin(A)]), y)
    b = math.asin(1.09 / ARC[1])
    s1, s2 = (a - b) * ARC[1], (a + b) * ARC[1]
    p.balustrade(L, [(.155, s1 - .150, 'oval'), (s1 + .150, s2 - .150, 'oval'), (s2 + .150, L.L - .155, 'oval')], hang=(p.FASCIA, 1), fine=fine)
    band(L, y - .383, 1, d=.056)
    under(L, 1)


def foot_block(x, z, y, turn, brackets):
    """The foot of a gallery post, outside the fascia, on a pair of scroll brackets."""
    with c.frame((x, 0, z), right=(math.cos(turn), 0, -math.sin(turn))):
        w = .225
        p.square([(-.02, y - .235), (.008, y - .235), (.016, y - .222), (.016, y - .205), (.004, y - .190), (0, y - .172), (0, y + .0), (.012, y + .012), (.016, y + .030), (.006, y + .044), (0, y + .06)], w, OAK)
        if brackets:
            sides = [((0, 0, -w / 2 + .03), (-1, 0, 0))]
            for o, r in sides:
                with c.frame((o[0], y - .222, o[2]), right=r):
                    for q in (-.058, .058):
                        with c.frame((q, 0, 0), scale=(1, .92, .92)):
                            p.console(.10)


def well(y, top, fine=True, head='scroll'):
    """Round the head of the stairs that come up from below: guards, the pair of columns on a pedestal, the single column."""
    cap = y + .862
    drops = ('drop0', 'drop1', 'drop2') if fine else ('drop_far',)
    for s in (1, -1):
        with c.frame((0, 0, 0), scale=(1, 1, s)):
            L = Run([(31.55, OUT), (33.33, OUT)], y)
            p.balustrade(L, [(.075, L.L - .150, 'oval')], hang=(p.FASCIA, -1), fine=fine)
            if fine:
                band(L, y - .383, -1, d=.056)
            L.sweep([(-a, b) for a, b in UNDER[::-1]], OAK, shut=False)
            # between the newel and the pedestal
            N = Run([(31.13, 2.66), (31.13, 2.95)], y)
            p.balustrade(N, [(.050, N.L - .055, 'none')], hang=(p.FASCIA, -1), fine=fine, carved=())
            p.pedestal(31.305, OUT, y, y + .93, w=.52, d=.25, drops=('drop_lo',) if fine else ('drop_far',), seed=0)
            for x in (31.17, 31.455):
                p.column(x, OUT, y + .93, top, r=.075, head=head, fine=fine)
            p.post(33.33, OUT, y - .10, cap + .030, w=.215, carved='ab', drops=drops, seed=2, base=False)
            p.column(33.33, OUT, cap + .029, top, head=head, fine=fine)
            foot_block(33.33, OUT, y, 0, False)
