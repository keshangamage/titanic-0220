"""Boilers, uptakes, bunkers, engines, turbine, dynamos and shafting."""
import math

import numpy as np

from . import kit as k
from . import plan as p
from .plan import dy, under
from .shell import cut_rect, facing, inner

HALF = (-math.pi / 2, math.pi / 2)      # lathe angles that keep the port half of an x-axis solid
FULL = (0, k.TAU)
R = p.BOILER_R
FURNACES = ((1.3, -0.42), (-1.3, -0.42), (0.0, -1.3))   # (dz, dy) from the boiler's axis


def disc(x, y, z, r, e, half=False, n=24):
    """Flat round end facing e (+1 forward, −1 aft)."""
    g = k.lathe((x, y, z), (1, 0, 0), [(0, 0), (r * .5, 0), (r, 0)], n // 2 if half else n, *(HALF if half else FULL))
    return facing(g, (e, 0, 0))


# ------------------------------------------------------------------ boilers

def furnace_front(M, x, y, z, e, half=False):
    back = 'l' if e > 0 else 'r'
    prof = [(.66, 0), (.66, .16), (.52, .16), (.52, .06), (0, .06)]
    M.add('machinery', 'engine', k.lathe((x, y, z), (e, 0, 0), prof, 7 if half else 14, *((math.pi / 2, 1.5 * math.pi) if half and e < 0 else HALF if half else FULL)))
    z1 = 0.0 if half else z + .4
    x0, x1 = sorted((x + e * .06, x + e * .24))
    M.add('machinery', 'boiler', k.box(x0, x1, y - .02, y + .36, z - .4, z1, back))
    M.add('machinery', 'boiler', k.box(x0, x1, y - .42, y - .1, z - .36, z1 - (0 if half else .04), back), .8)
    if not half:
        x2, x3 = sorted((x + e * .24, x + e * .3))
        M.add('machinery', 'brass', k.box(x2, x3, y + .12, y + .18, z - .25, z + .2, back))


def smokebox(M, x, y, z, e, half):
    prof = [(0, .28), (.62, .5), (.84, 1.1), (.84, 2.55), (0, 2.55)]
    pts = [(x + e * a, y + b) for a, b in prof]
    z1 = 0.0 if half else z + 1.75
    M.add('machinery', 'boiler', k.plate(pts, z - 1.75, z1, skip='f' if half else ''), .92)
    if half:
        M.add('section', 'cut', k.ribbon([(x + e * (a - .04 * (a > 0)), y + b) for a, b in prof[:4]], .08))
        M.add('machinery', 'boiler', k.plate(pts, z - 1.72, z - 1.7, skip='ks'), .5)
    for j in ((-.85,) if half else (-1.1, 0.0, 1.1) if z > -8 else ()):             # smokebox doors
        a, b = sorted((x + e * .84, x + e * .9))
        M.add('machinery', 'engine', k.box(a, b, y + 1.2, y + 2.3, z + j - .45, z + j + .45, 'l' if e > 0 else 'r'), .9)


def boiler(M, x, z, L, ends):
    """One boiler. On the centreline it is cut open to show how it worked."""
    y, h = p.BOILER_Y, L / 2
    half = z == 0
    tone = 1.0 if half else M.tone(.1)
    a = HALF if half else (math.pi / 2 - .35, 1.5 * math.pi + .35)   # only the side that can be seen
    M.add('machinery', 'boiler', k.lathe((x - h, y, z), (1, 0, 0), [(R, t) for t in np.linspace(0, L, 6)], 16 if half else 20, *a, crease=False), tone)
    for t in (.06, L * .36, L * .64, L - .3):                     # butt straps
        M.add('machinery', 'boiler', k.lathe((x - h + t, y, z), (1, 0, 0), [(R, 0), (R + .05, 0), (R + .05, .24), (R, .24)], 14 if half else 18, *a), tone * .93)
    for e in (-1, 1):
        M.add('machinery', 'boiler', disc(x + e * h, y, z, R, e, half), tone * .95)
    for e in ends:
        smokebox(M, x + e * h, y, z, e, half)
        for dz, dyy in FURNACES:
            if not (half and dz > 0) and z > -8:
                furnace_front(M, x + e * h, y + dyy, z + dz, e, half and dz == 0)
    for sx in (-.32, .32):                                        # saddles
        z1 = 0.0 if half else z + 1.35
        M.add('machinery', 'engine', k.box(x + sx * L - .16, x + sx * L + .16, p.FLOOR_BR - .1, y - R - .01 if half else y - R + .42, z - 1.35, z1, 'bt'), .8)
    if not half:
        M.add('machinery', 'pipe', k.cyl((x + .4, y + R - .05, z), (x + .4, y + R + .5, z), .24, n=9, caps='1'))
        M.add('machinery', 'brass', k.cyl((x + .4, y + R + .5, z), (x + .4, y + R + .72, z), .09, n=6, caps='1'))
        return
    # The sectioned boiler: water space, furnaces, combustion chamber, tubes.
    t = .13
    shell = k.lathe((x - h + t, y, 0), (1, 0, 0), [(R - t, s) for s in np.linspace(0, L - 2 * t, 5)], 14, *HALF, crease=False)
    M.add('machinery', 'pipe', k.flip(shell), .55)
    for s in (-1, 1):
        cut_rect(M, x - h, x + h, y + s * R - (t if s > 0 else 0), y + s * R + (0 if s > 0 else t), cell=1.2)
        cut_rect(M, x + s * h - (t if s > 0 else 0), x + s * h + (0 if s > 0 else t), y - R + t, y + R - t, cell=1.2)
        M.add('machinery', 'pipe', disc(x + s * (h - t), y, 0, R - t, -s, True, 20), .55)
    c = .5                                                        # combustion chambers, back to back
    for e in ends:
        xc = x + e * (.14 + c / 2) if len(ends) == 2 else x - e * (h - t - .35 - c / 2)
        cx0, cx1, y0, y1 = xc - c / 2, xc + c / 2, y - 1.92, y + .95
        for q in ((cx0 - .05, cx0 + .03, y0, y1), (cx1 - .03, cx1 + .05, y0, y1), (cx0, cx1, y1 - .04, y1 + .05), (cx0, cx1, y0 - .05, y0 + .04)):
            cut_rect(M, *q)
        M.add('machinery', 'boiler', k.rect('z', -1.0, cx0, cx1, y0, y1, 1, .9), .5)
        for q, f in ((cx0, 1), (cx1, -1)):
            M.add('machinery', 'boiler', k.rect('x', q, -1.0, 0, y0, y1, f, .9), .5)
        xe = x + e * (h - t)
        xa, xb = sorted((xe, cx1 if e > 0 else cx0))
        fy, r, n = y - 1.3, .54, 13                               # the corrugated furnace
        cor = [(r + (.045 if i % 2 else -.02), s) for i, s in enumerate(np.linspace(0, xb - xa, n))]
        M.add('machinery', 'boiler', k.flip(k.lathe((xa, fy, 0), (1, 0, 0), cor, 8, *HALF, crease=False)), .8)
        for s in (-1, 1):
            M.add('section', 'cut', k.ribbon([(xa + d, fy + s * q) for q, d in cor], .075))
        M.add('machinery', 'coal', k.box(xa + .1, xb - .35, fy - .1, fy + .05, -.42, -.01, 'b', .5))
        for yy in np.arange(y - .42, y + .82, .2):                # fire tubes
            for zz in (-.07, -.42):
                M.add('machinery', 'pipe', k.cyl((xa, yy, zz), (xb, yy, zz), .062, n=5), 1.0 if zz > -.2 else .7)
        M.add('machinery', 'pipe', k.cyl((xa, y - .42, -1.3), (xb, y - .42, -1.3), .5, n=10), .8)
    for yy in (y + 1.35, y + 1.75):                               # longitudinal stays
        for zz in (-.12, -.7):
            M.add('machinery', 'pipe', k.cyl((x - h + t, yy, zz), (x + h - t, yy, zz), .045, n=5))


# ------------------------------------------------------------------ uptakes

def duct(M, secs, half):
    """Sheet-iron flue through rectangles (x, y, z, length, width)."""
    S = np.array(secs, float)
    x0, x1 = S[:, 0] - S[:, 3] / 2, S[:, 0] + S[:, 3] / 2
    zb = S[:, 2] - S[:, 4] / 2
    zf = np.zeros(len(S)) if half else np.minimum(S[:, 2] + S[:, 4] / 2, -.02)
    y = S[:, 1]
    A, B, C, D = (np.column_stack(v) for v in ((x0, y, zf), (x1, y, zf), (x1, y, zb), (x0, y, zb)))

    def wall(P, Q, d, tone=1.0):
        mid = (P + Q) / 2
        for a, b in ((P, mid), (mid, Q)):
            M.add('machinery', 'boiler', facing(k.quads(a[:-1], b[:-1], b[1:], a[1:]), d), tone)
    wall(D, A, (-1, 0, 0))
    wall(B, C, (1, 0, 0))
    if not half:
        wall(A, B, (0, 0, 1))
        for j in range(1, len(S) - 1):                            # stiffening bands
            cx, cy, _, sx, _ = S[j]
            M.add('machinery', 'boiler', k.box(cx - sx / 2 - .06, cx + sx / 2 + .06, cy - .07, cy + .07, zb[j] - .06, min(zf[j] + .06, -.01), 'k'), .85)
        return
    i = .07
    A2, B2, C2, D2 = A + [i, 0, 0], B - [i, 0, 0], C + [-i, 0, i], D + [i, 0, i]
    wall(D2, A2, (1, 0, 0), .55)
    wall(B2, C2, (-1, 0, 0), .55)
    wall(C2, D2, (0, 0, 1), .55)
    M.add('section', 'cut', k.ribbon(A[:, :2] + [i / 2, 0], .1))
    M.add('section', 'cut', k.ribbon(B[:, :2] - [i / 2, 0], .1))


def uptakes(M):
    for i, F in enumerate(p.FUNNEL_X[:3]):
        e0 = float(dy('E', F))
        y_in = e0 + 1.1
        for room, x, zs, single in p.BOILER_ROOMS:
            if room not in ((6, 5), (4, 3), (2, 1))[i]:
                continue
            L = p.BOILER_L1 if single else p.BOILER_L
            sg = 1 if x > F else -1
            for e in ((1,) if single else (-1, 1)):
                xs = x + e * (L / 2 + .42)
                far = abs(xs - F) > abs(x - F)
                xf = xs * .55 + F * .45
                xt = F - 1.9 if single else F + sg * (2.55 if far else .95)
                for z in zs:
                    duct(M, [(xs, p.BOILER_Y + 2.5, z, .84, 3.4), (xs + (xf - xs) * .3, 8.9, z * .93, 1.1, 2.9),
                             (xf, float(dy('F', xf)) + .3, z * .42, 1.45, 2.1), (xt + (xf - xt) * .25, e0 - .7, z * .27, 1.5, 1.7),
                             (xt, y_in, z * .2, 1.55, 1.5)], z == 0)
        trunk(M, F, y_in, p.FUNNEL_BASE + .3)


def trunk(M, F, y_in, top, room='boiler', div=(-1.2, 1.2)):
    """The common flue up to the foot of the funnel, open along the cut."""
    a, b, w = F - 3.62, F + 3.62, -2.6
    ys = np.linspace(y_in, top, 11)
    th = np.linspace(0, math.pi, 9)
    prof = np.column_stack([F + 3.62 * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .55, w * np.sin(th) ** .55])
    for s, tone, d in ((1.0, .6, 1),):                            # one sheet: two would flicker at a distance
        G = np.array([[(F + (q[0] - F) * s, y, q[1] * s) for y in ys] for q in prof])
        M.add('machinery', 'boiler', facing(k.sheet(G, smooth=True), (0, 0, d)), tone)
    for x in (a + .05, b - .05):
        cut_rect(M, x - .06, x + .06, y_in, top, cell=2.0)
    M.add('machinery', 'boiler', k.rect('y', y_in, a, b, w, 0, -1, 1.2), .7)
    for q in div:                                                 # division plates between boiler rooms
        M.add('machinery', 'boiler', k.box(F + q - .03, F + q + .03, y_in, top - 1.5, w + .1, -.02, 'tbkf', 2.0), .7)
        cut_rect(M, F + q - .035, F + q + .035, y_in, top - 1.5, cell=3)
    for y in np.arange(y_in + 1.4, top, 2.75):                    # angle-iron rings
        r = np.column_stack([F + (prof[:, 0] - F) * .965, np.full(9, y), prof[:, 1] * .965])
        M.add('machinery', 'boiler', facing(k.sheet(np.stack([r + [0, .07, 0], r - [0, .07, 0]], 1)), (0, 0, 1)), .75)


# ------------------------------------------------------------------ bunkers

def bunkers(M):
    rng = M.rng
    wt = list(p.BX.values())
    for a, b, fill in p.BUNKERS:
        at_a = min(abs(a - x) for x in wt) < .05
        wall, bh = (b, a) if at_a else (a, b)
        s = 1 if at_a else -1                                     # direction out into the stokehold
        y0, y1, ym = p.FLOOR_BR, float(under('F', wall)), 8.3
        lean_ = [(wall, y0), (wall, ym), (wall - s * 1.35, y1)]
        M.add('section', 'cut', k.ribbon(lean_, .13))
        for f in (-1, 1):
            rows = []
            for x, y in (lean_[0], (wall, 5.3), lean_[1], lean_[2]):
                w = float(inner(x, y))
                rows.append([(x + f * .06, y, -z * w) for z in np.linspace(0, 1, 9)])
            M.add('structure', 'int_wall', facing(k.sheet(np.array(rows), smooth=False), (f, 0, 0)))
        for z in np.arange(1.1, 13, 1.9):                         # stiffeners towards the stokehold
            if inner(wall, y0 + 1) > z + .2:
                x0, x1 = sorted((wall + s * .06, wall + s * .2))
                M.add('structure', 'int_wall', k.box(x0, x1, y0 + 1.2, ym, -z - .05, -z + .05, 'tb' + ('l' if s > 0 else 'r')))
        if fill <= 0:
            for _ in range(26):                                   # sweepings on the floor of the empty bunker
                M.add('machinery', 'coal', k.xf(LUMP, (rng.uniform(a + .3, b - .3), y0, -rng.uniform(.2, 5)), rng.uniform(0, 6), s=rng.uniform(.12, .3)))
            continue
        lo, hi = min(a, b), max(a, b)
        x0, x1 = lo + (p.BULKHEAD_T / 2 if at_a else .07), hi - (.07 if at_a else p.BULKHEAD_T / 2)
        H = (y1 - y0) * fill
        nx = max(5, int((x1 - x0) / .42))
        X = np.linspace(x0, x1, nx + 1)
        u = np.abs(X - bh) / (x1 - x0)
        prof = y0 + H * (1.06 - .22 * u) + rng.normal(0, .09, nx + 1)
        ny = max(4, int(H / .45))
        G = np.zeros((nx + 1, ny + 1, 3))
        for i in range(nx + 1):
            for j in range(ny + 1):
                G[i, j] = (X[i] + (0 if i in (0, nx) else rng.normal(0, .08)),
                           y0 + (prof[i] - y0) * j / ny + (0 if j in (0, ny) else rng.normal(0, .07)), -rng.uniform(0, .22))
        for i in range(nx):
            for j in range(ny):
                q = [G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]]
                M.add('machinery', 'coal', k.quads(*(q if (i + j) % 2 else q[1:] + q[:1])), .72 + .28 * rng.random())
        zs = [0, .9, 1.9, 3.4, 5.4, 8, 11, 13.6]
        ix = list(range(0, nx, 2)) + [nx]
        T = np.zeros((len(ix), len(zs), 3))
        for i, ii in enumerate(ix):
            for j, z in enumerate(zs):
                yy = min(prof[ii] + (0 if j == 0 else rng.normal(.15 * math.sin(z), .2)), y1 - .3)
                T[i, j] = (X[ii], yy, G[ii, -1, 2] if j == 0 else -min(z, float(inner(X[ii], yy))))
        g = facing(k.sheet(T, smooth=False), (0, 1, 0))
        M.add('machinery', 'coal', g, .7 + .3 * rng.random(len(g[0])))


def _lump():
    P = np.array([(1, 0, 0), (-1, 0, .1), (.1, 0, 1), (-.1, 0, -1), (.1, .9, .1)], float) * .5
    g = k.flat(np.array([[P[i] for i in q] for q in [(0, 4, 2), (2, 4, 1), (1, 4, 3), (3, 4, 0)]]))
    wrong = np.einsum('ij,ij->i', g[1][:, 0], g[0].mean(1) - P.mean(0)) < 0
    g[0][wrong] = g[0][wrong][:, ::-1]
    g[1][wrong] = -g[1][wrong]
    return g


LUMP = _lump()


# -------------------------------------------------------- stokehold fittings

def ladder(M, x, z, y0, y1, mat='pipe', node='machinery', w=.42):
    for s in (-w / 2, w / 2):
        M.add(node, mat, k.box(x + s - .025, x + s + .025, y0, y1, z - .03, z + .03, 'bt'))
    for y in np.arange(y0 + .3, y1, .33):
        M.add(node, mat, k.rect('z', z + .01, x - w / 2, x + w / 2, y - .018, y + .018, 1))


def boiler_rooms(M):
    for room, x, zs, single in p.BOILER_ROOMS:
        L = p.BOILER_L1 if single else p.BOILER_L
        ends = (1,) if single else (-1, 1)
        for z in zs:
            boiler(M, x, z, L, ends)
        for e in ends:                                            # trunks from the fan flats
            xv = x + e * (L / 2 + 1.75)
            for z in (-3.1, -7.6):
                yb = p.FLOOR_BR + 2.6
                M.add('machinery', 'pipe', k.box(xv - .32, xv + .32, yb + .5, float(under('F', xv)), z - .3, z + .3, 'tb', 1.6), .95)
                M.add('machinery', 'pipe', _flare(xv, yb, z), .95)
        ladder(M, x + ends[-1] * (L / 2 + 2.3), -1.7, p.FLOOR_BR, float(under('F', x)))
    # Main steam pipes along the boiler tops and through every bulkhead.
    for z, y, x0 in ((-2.45, 8.55, 66.5), (-7.5, 8.75, 64.5)):
        M.add('machinery', 'pipe', k.cyl((x0, y, z), (-26.9, y, z), .21, n=9, rings=34))
        for b in p.BULKHEADS[4:9]:
            for s in (-1, 1):
                M.add('machinery', 'pipe', k.cyl((b[1] + s * .18, y, z), (b[1] + s * .32, y, z), .36, n=10, caps='01'))
        for _, x, zs, _ in p.BOILER_ROOMS:
            for q in zs:
                if q and abs(q - z) < 3.2:
                    M.add('machinery', 'pipe', k.tube(k.bend([(x + .4, 7.95, q), (x + .4, y, q), (x + .4, y, z)], .4, 3), .12, 7))


def _flare(x, y, z):
    a = [(x - .5, y, z - .45), (x + .5, y, z - .45), (x + .5, y, z + .45), (x - .5, y, z + .45)]
    b = [(x - .32, y + .5, z - .3), (x + .32, y + .5, z - .3), (x + .32, y + .5, z + .3), (x - .32, y + .5, z + .3)]
    return k.join(*[facing(k.quads(a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]), d)
                    for i, d in enumerate(((0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0)))])


# ------------------------------------------------------ reciprocating engine

def lean(g, y0, dz):
    """Lean a part in z with height, for the splayed columns."""
    P = g[0].copy()
    P[..., 2] += (P[..., 1] - y0) * dz
    return P, g[1]


def engine(M):
    z, S = p.ENGINE_Z, p.SHAFT_Y
    a, b = -46.9, -28.0
    base = 2.0
    for s in (-1, 1):                                             # bedplate: long girders, a cross girder per bearing
        M.add('machinery', 'engine', k.box(a, b, base, 3.15, z + s * 1.75 - .34, z + s * 1.75 + .34, 'b', 1.6))
    for x in sorted({round(c[1] + s * 1.15, 2) for c in p.CYLINDERS for s in (-1, 1)}):
        M.add('machinery', 'engine', k.box(x - .3, x + .3, base, 3.45, z - 1.45, z + 1.45, 'b', 1.5), .9)
        M.add('machinery', 'engine', k.cyl((x - .32, S, z), (x + .32, S, z), .6, n=12, caps='01'), .95)
    M.add('machinery', 'pipe', k.cyl((a - 1.4, S, z), (b + .4, S, z), .34, n=12, rings=14, caps='1'), 1.15)
    top_y, bot_y = 12.75, 9.95
    for (kind, x, r), ang in zip(p.CYLINDERS, (25, 205, 115, 295)):
        th = math.radians(ang)
        c, s = math.cos(th), math.sin(th)
        cr = .953                                                 # half of the 75-inch stroke
        pin = np.array([x, S + cr * c, z + cr * s])
        for q in (-.52, .52):                                     # crank webs
            M.add('machinery', 'engine', k.xf(k.box(-.2, .2, -.55, cr + .5, -.5, .5), (x + q, S, z), rx=th))
        M.add('machinery', 'pipe', k.cyl(pin - [.34, 0, 0], pin + [.34, 0, 0], .36, n=10), 1.15)
        L = 3.45
        ych = pin[1] + math.sqrt(L * L - (cr * s) ** 2)
        head = np.array([x, ych, z])
        M.add('machinery', 'pipe', k.beam(pin, head, .3, .34, up=(0, 0, 1)), 1.2)
        M.add('machinery', 'pipe', k.cyl(pin - [.3, 0, 0], pin + [.3, 0, 0], .52, n=12, caps='01'), 1.1)
        M.add('machinery', 'engine', k.cbox(x, ych - .3, z, .9, .62, .8))
        M.add('machinery', 'engine', k.cbox(x, ych - .42, z, .7, .86, 2.5), .9)
        M.add('machinery', 'pipe', k.cyl(head, (x, bot_y, z), .15, n=8), 1.25)
        # Split columns, front and back: the engine's signature shape.
        out = [(-1.72, 3.15), (-.52, 7.1), (-.62, 9.6), (.62, 9.6), (.52, 7.1), (1.72, 3.15), (1.08, 3.15), (.62, 4.7), (0, 6.15), (-.62, 4.7), (-1.08, 3.15)]
        for f in (-1, 1):
            M.add('machinery', 'engine', k.xf(lean(k.plate(out, -.24, .24), 9.6, -.105 * f), (x, 0, z + f * 1.28)))
        rim = k.plate([(-.24, 6.7), (-.24, 9.6), (.24, 9.6), (.24, 6.7)], .24, .32, skip='k')
        M.add('machinery', 'engine', k.xf(lean(rim, 9.6, -.105), (x, 0, z + 1.28)), .9)
        # Cylinder, lagging bands, cover and studs.
        M.add('machinery', 'engine', k.cyl((x, bot_y, z), (x, top_y - .25, z), r, n=26, rings=4))
        for y, m in ((bot_y + .12, 'engine'), (bot_y + 1.25, 'brass'), (top_y - .55, 'brass')):
            M.add('machinery', m, k.lathe((x, y - .05, z), (0, 1, 0), [(r, 0), (r + .05, 0), (r + .05, .1), (r, .1)], 26))
        M.add('machinery', 'engine', k.lathe((x, top_y - .28, z), (0, 1, 0), [(r, 0), (r + .13, 0), (r + .13, .16), (r * .9, .2), (r * .5, .34), (0, .36)], 26))
        for t in np.linspace(0, k.TAU, 14, endpoint=False):
            M.add('machinery', 'pipe', k.cbox(x + (r + .04) * math.cos(t), top_y - .13, z + (r + .04) * math.sin(t), .1, .1, .1, 'b'))
        M.add('machinery', 'engine', k.lathe((x, bot_y - .36, z), (0, 1, 0), [(r * .55, 0), (r + .1, .2), (r + .1, .4)], 26))
    M.add('machinery', 'engine', k.box(-46.3, -28.7, 9.58, 9.78, z - 1.5, z + 1.5, '', 1.8), .9)     # entablature
    # Valve chests, their spindles, and the eccentrics that drive them.
    for x, r, h in ((-32.95, .62, 2.3), (-37.4, .7, 2.5), (-42.05, .78, 2.4), (-46.3, .5, 2.2)):
        M.add('machinery', 'engine', k.cyl((x, bot_y - .1, z + .75), (x, bot_y - .1 + h, z + .75), r, n=16, caps='01', rings=2), .92)
        M.add('machinery', 'pipe', k.cyl((x, 6.9, z + .75), (x, bot_y, z + .75), .08, n=6), 1.2)
        for q in (-.18, .18):
            M.add('machinery', 'engine', k.cyl((x + q - .12, S, z), (x + q + .12, S, z), .72, n=14, caps='01'))
            M.add('machinery', 'pipe', k.beam((x + q, S + .3, z + .55), (x + q * .3 - q * 1.7, 6.75, z + .78), .1, .14), 1.2)
        arc = [(x + .55 * t, 6.85 - .16 * t * t, z + .8) for t in np.linspace(-1, 1, 6)]
        M.add('machinery', 'pipe', k.tube(arc, .08, 5), 1.2)

    def pipe(pts, r, n=10, tone=1.0):
        M.add('machinery', 'pipe', k.tube(k.bend(pts, r * 2.2, 4), r, n), tone)
    # Receiver pipes over the back of the engine.
    pipe([(-35.2, 12.1, z - 1.0), (-35.2, 12.1, z - 2.5), (-39.8, 12.1, z - 2.5), (-39.8, 12.1, z - 1.3)], .34)
    pipe([(-39.8, 10.9, z - 1.3), (-39.8, 10.9, z - 2.9), (-30.6, 10.9, z - 2.9), (-30.6, 10.9, z - 1.4)], .46)
    pipe([(-41.0, 10.9, z - 2.7), (-44.4, 10.9, z - 2.7), (-44.4, 10.9, z - 1.4)], .46)
    # Main steam to the high-pressure cylinder; exhaust aft towards the turbine.
    pipe([(-26.9, 8.55, -2.45), (-28.4, 8.55, -2.45), (-28.4, 13.35, -2.45), (-33.0, 13.35, -3.3), (-33.0, 12.0, z + .75)], .24, 9, 1.1)
    pipe([(-44.4, 11.4, z - 1.2), (-44.4, 11.4, z - 3.2), (-47.0, 9.4, z - 3.2), (-50.2, 9.4, z - 2.6), (-51.8, 8.3, -3.4), (-53.0, 6.9, -1.6)], .62, 12)
    platforms(M)
    auxiliaries(M)


def platforms(M):
    """Gratings and handrails: the scale of the engine."""
    for y, z0, z1 in ((6.55, -2.75, -1.95), (9.7, -3.1, -2.3), (12.85, -2.9, -2.2)):
        M.add('machinery', 'pipe', k.box(-47.3, -28.0, y - .06, y, z0, z1, '', 2.4), .8)
        rail(M, -47.3, -28.0, y, z1)
    for x, y0, y1, d in ((-29.2, 2.2, 6.55, -1), (-46.2, 6.55, 9.7, 1), (-29.2, 9.7, 12.85, -1)):
        steps(M, 'machinery', 'pipe', x, y0, x + d * (y1 - y0) * .62, y1, -2.15, -1.55, 12)


def rail(M, x0, x1, y, z, node='machinery', mat='pipe', top='brass', h=1.0, step=1.9):
    for t, m in ((.5, mat), (h, top)):
        M.add(node, m, k.box(x0, x1, y + t - .025, y + t + .025, z - .025, z + .025, 'kb', 6))
    for x in np.linspace(x0, x1, max(2, int(abs(x1 - x0) / step) + 1)):
        M.add(node, mat, k.box(x - .02, x + .02, y, y + h, z - .02, z + .02, 'tbk'))


def steps(M, node, mat, x0, y0, x1, y1, z0, z1, n, rails=True):
    """Open ladder-stair with strings and treads."""
    for z in (z0, z1):
        M.add(node, mat, k.beam((x0, y0, z), (x1, y1, z), .05, .2))
        if rails:
            M.add(node, mat, k.beam((x0, y0 + .9, z), (x1, y1 + .9, z), .04, .04))
            for t in (.05, .5, .95):
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                M.add(node, mat, k.box(x - .015, x + .015, y, y + .9, z - .015, z + .015, 'tb'))
    for i in range(1, n):
        x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        M.add(node, mat, k.box(x - .13, x + .13, y - .03, y, z0, z1, 'k'), .9)


def pump(M, x, y, z, s=1.0, tone=1.0):
    """Vertical direct-acting pump: steam cylinder over water cylinder."""
    def put(mat, g, t=tone):
        M.add('machinery', mat, k.xf(g, (x, y, z), s=s), t)
    put('engine', k.cbox(0, 0, 0, 1.3, .25, 1.0, 'b'))
    for d in (-.32, .32):
        put('engine', k.cyl((d, .25, 0), (d, 1.25, 0), .26, n=10, caps='1'))
        put('engine', k.cyl((d, 2.0, 0), (d, 2.95, 0), .24, n=10, caps='01'))
        put('pipe', k.cyl((d, 1.25, 0), (d, 2.0, 0), .06, n=5), 1.2)
    for d in (-.62, .62):
        put('engine', k.box(d - .06, d + .06, .25, 2.1, -.1, .1, 'tb'))


def auxiliaries(M):
    y = 2.0
    for i, x in enumerate(np.arange(-46.4, -30, 1.75)):
        pump(M, x, y, -min(float(inner(x, y + 1.0)) - 1.6, 11.4), 1.0 + .25 * (i % 3 == 0), M.tone(.15))
    # Direct-contact heater, high on the forward bulkhead; feed filters below it.
    M.add('machinery', 'engine', k.cyl((-28.3, 6.4, -10.6), (-28.3, 10.2, -10.6), .85, n=16, caps='01', rings=3))
    for x in (-29.6, -31.4):
        M.add('machinery', 'engine', k.cyl((x, 2.0, -9.2), (x, 3.7, -9.2), .5, n=12, caps='1'))
    M.add('machinery', 'pipe', k.tube(k.bend([(-46.5, 5.9, -12.2), (-28.4, 5.9, -12.2), (-28.4, 7.2, -11.2)], .6), .2, 8))
    M.add('machinery', 'pipe', k.tube([(-46.5, 6.6, -12.4), (-28.4, 6.6, -12.4)], .14, 7))
    for x in (-36.2, -38.4):                                      # engine-room telegraphs
        M.add('machinery', 'engine', k.cyl((x, 2.0, -1.25), (x, 3.05, -1.25), .07, n=7))
        M.add('machinery', 'brass', k.cyl((x, 3.3, -1.34), (x, 3.3, -1.16), .27, n=14, caps='01'))


# ------------------------------------------------------------------ turbine

def turbine(M):
    """Low-pressure Parsons turbine, cut along its axis like the ship."""
    y, drum = 4.5, 1.78
    groups = [(-53.4, -54.4, .34), (-54.5, -55.5, .42), (-55.6, -56.7, .53), (-56.8, -58.1, .65)]
    cas = [(.62, -52.5), (1.0, -52.7), (1.95, -53.0)]             # casing: steps outward as the steam expands
    for x0, x1, h in groups:
        cas += [(drum + h + .06, x0 + .05), (drum + h + .06, x1 - .05)]
    cas = (cas + [(drum + 1.05, -58.5), (drum + 1.05, -60.5), (1.2, -61.0), (.62, -61.1)])[::-1]
    x0 = cas[0][1]
    prof = [(r, x - x0) for r, x in cas]
    M.add('machinery', 'engine', k.lathe((x0, y, 0), (1, 0, 0), [(r + .14, x) for r, x in prof], 18, *HALF))
    M.add('machinery', 'engine', k.flip(k.lathe((x0, y, 0), (1, 0, 0), prof, 18, *HALF)), .7)
    for s in (-1, 1):
        M.add('section', 'cut', k.ribbon([(x, y + s * (r + .07)) for r, x in cas], .17))
    ro = [(.3, -61.9), (.3, -60.6), (.62, -60.4), (drum, -58.3), (drum, -53.2), (.62, -52.9), (.3, -52.7), (.3, -50.4)]
    M.add('machinery', 'pipe', k.lathe((ro[0][1], y, 0), (1, 0, 0), [(r, x - ro[0][1]) for r, x in ro], 18, *HALF), 1.05)
    ri = [(.0, -60.0), (drum - .15, -58.2), (drum - .15, -53.35), (.0, -53.15)]
    M.add('machinery', 'boiler', k.flip(k.lathe((ri[0][1], y, 0), (1, 0, 0), [(r, x - ri[0][1]) for r, x in ri], 18, *HALF)), .7)
    for s in (-1, 1):
        M.add('section', 'cut', k.ribbon([(x, y + s * (drum - .075)) for x in np.linspace(-58.25, -53.25, 6)], .15))
        M.add('section', 'cut', k.ribbon([(-58.25, y + s * (drum - .1)), (-60.4, y + s * .5), (-60.6, y + s * .2)], .14))
        M.add('section', 'cut', k.ribbon([(-53.25, y + s * (drum - .1)), (-53.0, y + s * .5), (-52.7, y + s * .2)], .14))
    cut_rect(M, -61.9, -60.6, y - .3, y + .3)
    cut_rect(M, -52.7, -50.4, y - .3, y + .3)
    for x0, x1, h in groups:
        for i, x in enumerate(np.linspace(x0 - .06, x1 + .06, 7)):
            fixed = i % 2                                         # fixed rows between moving rows
            r0, r1 = (drum + .08, drum + h + .05) if fixed else (drum + .05, drum + h)
            tone = .75 if fixed else 1.0
            M.add('machinery', 'brass', k.both(k.lathe((x, y, 0), (1, 0, 0), [(r0, 0), (r1, 0)], 16, *HALF)), tone)
            for s in (-1, 1):
                M.add('machinery', 'brass', k.rect('z', -.001, x - .035, x + .035, *sorted((y + s * r0, y + s * r1)), 1), tone)
    for x in (-62.0, -51.4):                                      # bearing pedestals
        M.add('machinery', 'engine', k.box(x - .55, x + .55, 1.6, y - .3, -1.1, 0, 'bf', 1.2), .9)
        M.add('machinery', 'engine', k.lathe((x - .55, y, 0), (1, 0, 0), [(.31, 0), (.62, 0), (.62, 1.1), (.31, 1.1)], 8, *HALF))
        M.add('machinery', 'engine', k.rect('z', 0, x - .55, x + .55, 1.6, y - .62, 1, .8), .95)
        for s in (-1, 1):
            cut_rect(M, x - .55, x + .55, *sorted((y + s * .4, y + s * .62)))
    for x in (-60.0, -54.4):
        M.add('machinery', 'engine', k.box(x - .3, x + .3, 1.6, y - 1.4, -2.3, -1.2, 'bt', 1.2), .85)
    # Exhaust branch across to the port condenser.
    g = [[(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)] for x0, x1, y0, y1, z0 in
         ((-60.6, -57.9, 5.2, 8.35, -.9), (-60.9, -57.6, 5.3, 8.5, -3.0), (-61.6, -57.2, 5.6, 8.1, -5.4))]
    G = np.array(g)
    for j, d in enumerate(((-1, 0, 0), (0, 1, 0), (1, 0, 0), (0, -1, 0))):
        M.add('machinery', 'engine', facing(k.sheet(G[:, j:j + 2], smooth=False), d))
    M.add('machinery', 'engine', k.box(-60.6, -57.9, 6.9, 8.35, -.9, 0, 'bkf', 1.1))
    M.add('machinery', 'engine', k.rect('z', -.88, -60.5, -58.0, 5.4, 8.25, 1, 1.0), .6)
    for q in ((-60.6, -60.46, 6.9, 8.35), (-58.04, -57.9, 6.9, 8.35), (-60.6, -57.9, 8.21, 8.35)):
        cut_rect(M, *q)
    condenser(M)


def condenser(M):
    """Main condenser: pear-shaped in section."""
    t = np.linspace(-.62 * math.pi, .62 * math.pi, 15) - math.pi / 2
    pear = [(-7.9 + 2.05 * math.cos(a), 3.95 + 2.05 * math.sin(a)) for a in t] + [(-7.2, 7.4), (-8.6, 7.4)]
    big = [(-7.9 + (a + 7.9) * 1.05, 3.95 + (b - 3.95) * 1.05) for a, b in pear]
    M.add('machinery', 'engine', k.plate(pear, -62.4, -56.5, axis='x'))
    for x in np.linspace(-62.3, -56.6, 7):
        M.add('machinery', 'engine', k.plate(big, x - .06, x + .06, axis='x'), .88)
    M.add('machinery', 'engine', k.box(-61.8, -57.1, 7.3, 8.2, -8.7, -5.0, 'b', 1.4))
    for x in (-52.2, -54.4):                                      # circulating pumps
        zz = -min(9.4, float(inner(x, 2.6)) - 1.7)
        M.add('machinery', 'engine', k.lathe((x - .35, 3.0, zz), (1, 0, 0), [(.3, 0), (1.05, .05), (1.2, .35), (1.05, .65), (.3, .7)], 18))
        M.add('machinery', 'pipe', k.tube(k.bend([(x, 3.9, zz), (x, 6.3, zz), (-56.6, 6.3, zz + .8)], .6), .36, 9))
        pump(M, x + 1.1, 1.6, zz + .3)


# ------------------------------------------------------- dynamos and shafts

def dynamo(M, x, z):
    """400 kW set: three-crank engine coupled to its dynamo. x is the middle."""
    y = 1.6
    M.add('machinery', 'engine', k.box(x - 3.4, x + 3.3, y, y + .5, z - 1.05, z + 1.05, 'b', 1.4), .8)
    M.add('machinery', 'engine', k.box(x - .4, x + 3.1, y + .5, y + 2.15, z - .7, z + .7, 'b', .9))
    for q, r in ((.25, .5), (1.35, .38), (2.45, .5)):
        M.add('machinery', 'engine', k.cyl((x + q, y + 2.15, z), (x + q, y + 3.45, z), r, n=14, caps='1', rings=2))
        M.add('machinery', 'brass', k.lathe((x + q, y + 3.2, z), (0, 1, 0), [(r, 0), (r + .05, 0), (r + .05, .1), (r, .1)], 14))
        M.add('machinery', 'pipe', k.box(x + q - .28, x + q + .28, y + .75, y + 1.75, z + .7, z + .73, 'k'), .9)
    cy = y + 1.45
    M.add('machinery', 'engine', k.lathe((x - .95, cy, z), (1, 0, 0), [(.2, 0), (1.12, 0), (1.12, .34), (.2, .34)], 22), .9)     # flywheel
    M.add('machinery', 'engine', k.lathe((x - 2.35, cy, z), (1, 0, 0), [(.98, 0), (1.32, 0), (1.32, .95), (.98, .95), (.98, 0)], 24))
    for a in np.linspace(0, k.TAU, 8, endpoint=False):
        M.add('machinery', 'brass', k.xf(k.box(-.35, .35, .72, 1.0, -.2, .2, 'b'), (x - 1.88, cy, z), rx=a))
    M.add('machinery', 'pipe', k.cyl((x - 2.3, cy, z), (x - 1.45, cy, z), .7, n=18, caps='01'))
    M.add('machinery', 'brass', k.cyl((x - 2.85, cy, z), (x - 2.3, cy, z), .45, n=16, caps='0'))
    M.add('machinery', 'engine', k.box(x - 3.3, x - 2.95, y + .5, cy + .25, z - .35, z + .35, 'b'))


def shafting(M):
    near = lambda x: min(abs(x - b[1]) for b in p.BULKHEADS) < .7
    # Centre shaft, sliced on its axis, running aft from the turbine.
    y0, y1, xa, xb, r = 4.5, 3.95, -61.9, -128.6, .33
    line = lambda x: y0 + (y1 - y0) * (x - xa) / (xb - xa)
    xs = np.linspace(xb, xa, 28)
    G = np.array([[(x, line(x) + r * math.sin(a), -r * math.cos(a)) for x in xs] for a in np.linspace(*HALF, 8)])
    M.add('machinery', 'pipe', facing(k.sheet(G), (0, 0, -1)), 1.1)
    ends = [xa - 1.1] + [b[1] for b in p.BULKHEADS if xb < b[1] < xa] + [xb]
    for u, v in zip(ends[:-1], ends[1:]):                         # sliced between one bulkhead and the next
        seg = np.linspace(v + (.19 if v > xb else 0), u - (.19 if u < xa - 1.1 else 0), 8)
        M.add('machinery', 'pipe', k.ribbon([(x, line(x)) for x in seg], 2 * r - .16), 1.2)
        for s in (-1, 1):
            M.add('section', 'cut', k.ribbon([(x, line(x) + s * (r - .04)) for x in seg], .08))
    for x in np.arange(-66.2, -117, -4.6):
        if near(x):
            continue
        yb = float(dy('tank', x))
        w = min(.75, float(inner(x, yb + .1)))
        M.add('machinery', 'engine', k.box(x - .38, x + .38, yb, line(x) - r, -w, 0, 'bf'))
        M.add('machinery', 'engine', k.lathe((x - .3, line(x), 0), (1, 0, 0), [(r, 0), (r + .22, 0), (r + .22, .6), (r, .6)], 7, *HALF))
        M.add('machinery', 'engine', k.rect('z', 0, x - .38, x + .38, yb, line(x) - r, 1), .9)
    for a, b in ((p.BX['O'] + .2, p.BX['N'] - .2), (p.BX['P'] + .2, p.BX['O'] - .2)):     # tunnel over it
        y = float(dy('tank', a)) + 3.55
        w = -min(1.5, float(inner(a, 3.0)) - .1)
        M.add('structure', 'int_wall', k.rect('z', w, a, b, float(dy('tank', a)), y, 1, 1.4))
        M.add('structure', 'int_wall', k.rect('y', y, a, b, w, 0, -1, 1.6))
        M.add('structure', 'int_wall', k.rect('y', y + .12, a, b, w, 0, 1, 1.6))
        cut_rect(M, a, b, y, y + .12, cell=3)
    # Port shaft: thrust block and plummer blocks, as far as it stays inside the lines.
    z0, x0 = p.ENGINE_Z, -47.8
    z_at = lambda x: z0 - .9 * (x0 - x) / 55
    end = next(x for x in np.arange(-70, -125, -.5) if inner(x, p.SHAFT_Y) < -z_at(x) + .75)
    M.add('machinery', 'pipe', k.tube([(x, p.SHAFT_Y, z_at(x)) for x in np.linspace(x0, end, 16)], .34, 10, caps=True), 1.1)
    M.add('machinery', 'engine', k.box(-53.0, -49.0, 1.6, 2.9, z_at(-51) - .95, z_at(-51) + .95, 'b', 1.2), .9)
    for x in np.linspace(-52.6, -49.4, 11):
        M.add('machinery', 'pipe', k.cyl((x - .07, p.SHAFT_Y, z_at(x)), (x + .07, p.SHAFT_Y, z_at(x)), .62, n=14, caps='01'), 1.15)
    for x in np.arange(-56.5, end, -4.6):
        if near(x):
            continue
        M.add('machinery', 'engine', k.box(x - .4, x + .4, 1.6, 3.5, z_at(x) - .55, z_at(x) + .55, 'b'))
        M.add('machinery', 'engine', k.cyl((x - .32, p.SHAFT_Y, z_at(x)), (x + .32, p.SHAFT_Y, z_at(x)), .56, n=12, caps='01'))
    for x in (-70.6, -79.2):
        dynamo(M, x, -2.75)


def upper_casings(M):
    """What stood in the light shafts over the engines and the turbine."""
    _, x0, x1, zf, _ = p.HOLES['engineUp']
    for d in ('D', 'C', 'B', 'A', 'boat'):
        x = (x0 + x1) / 2
        y = float(dy(d, x))
        M.add('machinery', 'pipe', k.box(x0, x1, y - .06, y, zf, zf + .8, 'k', 1.6), .85)
        rail(M, x0, x1, y, zf + .8, step=1.6)
        up = float(dy(p.above(d), x))
        s = 1 if p.ORDER.index(d) % 2 else -1
        steps(M, 'machinery', 'pipe', x - s * 2.2, y, x + s * 1.2, up, zf + .12, zf + .68, 13)
        M.lamps.append((x, up - .7, -1.0, 'engines', .5))
    yb = float(under('roof', -33)) - .35
    M.add('machinery', 'engine', k.box(x0, x1, yb - .32, yb, -1.75, -1.5, '', 2), .9)      # lifting beam and tackle
    M.add('machinery', 'engine', k.box(-33.4, -32.6, yb - .75, yb - .1, -1.95, -1.3, ''), 1.1)
    for q in (-.12, .12):
        M.add('machinery', 'pipe', k.cyl((-33 + q, yb - 3.2, -1.6), (-33 + q, yb - .7, -1.6), .025, n=5))
    M.add('machinery', 'pipe', k.tube(k.bend([(-29.7, 13.2, -2.1), (-29.7, 29.8, -2.1)], .3), .26, 9), .95)
    # The fourth funnel drew air out of the turbine room and the galleys.
    _, x0, x1, zf, _ = p.HOLES['turbineUp']
    y0, y1 = 14.2, 31.0
    for a, b, tone in ((-57.0, -54.6, 1.0), (-54.2, -51.8, .92)):
        M.add('machinery', 'pipe', k.box(a, b, y0, y1, zf + .05, -.55, 'tk', 1.5), tone)
        for y in np.arange(y0 + 1.0, y1, 2.4):
            M.add('machinery', 'pipe', k.box(a - .06, b + .06, y - .06, y + .06, zf + .05, -.49, 'k'), tone * .85)
        for y in np.arange(y0 + 2.0, y1 - 1, 4.8):                # louvred openings
            for j in range(5):
                M.add('machinery', 'boiler', k.rect('z', -.54, a + .5, b - .5, y + j * .2, y + j * .2 + .1, 1), .9)
    ladder(M, -50.2, zf + .25, 11.6, y1)
    for d in ('D', 'C', 'B', 'A', 'boat'):
        y = float(dy(d, -50))
        M.add('machinery', 'pipe', k.box(-51.6, x1, y - .06, y, zf, -.5, 'k', 1.6), .85)
        M.lamps.append((-50.6, y + 1.9, -.6, 'turbine', .35))


def lamps(M):
    def at(x, y, z, room, power=1.0):
        M.lamps.append((x, y, z, room, power))
    for a, b, _ in p.BUNKERS:                                     # from the viewer's side, so the coal can be read
        at((a + b) / 2, 7.0, 2.6, None, 1.1)
        at((a + b) / 2, 4.2, 2.6, None, .8)
    for F in p.FUNNEL_X[:3]:                                      # and inside the flues
        for y in (17.5, 22, 26.5):
            for q in (-2.4, 0, 2.4):
                at(F + q, y, -.9, None, .22)
    for room, x, zs, single in p.BOILER_ROOMS:
        L = p.BOILER_L1 if single else p.BOILER_L
        for e in ((1,) if single else (-1, 1)):
            for z in (-1.5, -6.4, -10.6):
                at(x + e * (L / 2 + 1.5), 7.7, z, f'br{room}', 1.5)
            at(x + e * (L / 2 + 1.3), 3.5, -1.2, None, .5)        # glow thrown on the plates
        if single:
            at(x - 2.6, 6.8, -2.5, None, 1.1); at(x - 2.6, 6.8, -7.5, None, 1.1)
        for dx in ((-1.6, 1.6) if not single else (0,)):          # over the boilers, under the deck
            at(x + dx, 9.4, -2.5, None, .9)
    for x in (-45.4, -41.2, -37.0, -32.8, -29.2):
        at(x, 9.0, -1.0, 'engines', 1.6)
        at(x, 5.6, -1.0, 'engines', 1.2)
        at(x, 14.6, -1.6, 'engines', 1.5)
        at(x, 7.8, -9.6, 'engines', 1.4)
    for x, y, z in ((-49.8, 7.8, -1.2), (-52.0, 5.4, -5.6), (-55.5, 9.6, -1.4), (-55.5, 9.6, -7.0), (-60.0, 9.8, -2.2), (-63.8, 7.4, -1.4), (-63.2, 8.0, -8.0)):
        at(x, y, z, 'turbine', 1.4)
    for x in (-67.6, -72.2, -76.8, -81.6):
        for z in (-.9, -5.4):
            at(x, 5.7, z, 'dynamo', 1.0)
    for a, b in ((p.BX['O'], p.BX['N']), (p.BX['P'], p.BX['O'])):
        for x in np.arange(a + 2.4, b - 1, 4.2):
            at(x, float(dy('tank', x)) + 3.3, -.8, 'tunnel', .45)
    for deck, a, b, z in (('tank', 72.0, 101.0, -2.6), ('tank', 102.5, 115.0, -.5), ('lorlop', 102.5, 115.0, -.5), ('orlop', 72.0, 115.0, -.5), ('orlop', -118.0, -86.0, -.5)):
        up = 'orlop' if deck == 'tank' and a < 100 else p.above(deck)
        n = max(1, round((b - a) / 4.4))
        for i in range(n):                                        # working lamps in the holds, for legibility
            x = a + (i + .5) * (b - a) / n
            if min(abs(x - q[1]) for q in p.BULKHEADS) > .5:
                at(x, float(under(up, x)) - .3, z, None, .45)


def build(M):
    boiler_rooms(M)
    uptakes(M)
    bunkers(M)
    engine(M)
    turbine(M)
    shafting(M)
    upper_casings(M)
    lamps(M)
