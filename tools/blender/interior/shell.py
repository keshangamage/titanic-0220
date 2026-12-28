"""Cut edges, decks, bulkheads, plating, double bottom, casings and trunks."""
import numpy as np

from . import kit as k
from . import plan as p
from .plan import dy, hull, thick, under

HB = hull.half_breadth
INSET = 0.18               # inner face of the plating


def inner(x, y):
    """Half-breadth available inside the plating."""
    return np.maximum(HB(x, np.minimum(y, hull.TOP)) - INSET, 0.0)


def facing(g, d):
    """Turn a sheet over if it faces away from d."""
    if len(g[0]) and (g[1][:, 0] @ np.asarray(d, float)).sum() < 0:
        return k.flip(g)
    return g


def cut_rect(M, x0, x1, y0, y1, mat='cut', cell=None):
    M.add('section', mat, k.rect('z', 0.0, x0, x1, y0, y1, 1, cell))


# -------------------------------------------------------------------- decks

def _depth(deck, x):
    """How far to port a deck needs drawing at x."""
    d = 0.0
    i = p.ORDER.index(deck)
    for level in (deck, p.ORDER[i - 1] if i else None):
        for r in p.ROOMS:
            if r[0] == level and r[1] - 0.3 <= x <= r[2] + 0.3:
                d = max(d, 99.0 if r[4] == 0 else r[4] + 0.4)
    if deck in ('tank', 'lorlop', 'orlop') or (deck in ('G', 'F') and p.BX['P'] < x < 116):
        return 99.0
    if deck in ('E', 'D') and p.BX['M'] < x < p.BX['K']:
        return 99.0
    return max(d, 3.6)


def decks(M):
    for deck, a, b in p.EXTENT:
        holes = p.holes_in(deck)
        t = thick(deck)
        xs = set(np.linspace(a, b, max(2, int((b - a) / 2.3) + 1)).tolist())
        edges = [h[i] for h in holes for i in (1, 2) if a < h[i] < b]
        xs = {x for x in xs if all(abs(x - e) > 0.5 for e in edges)} | set(edges) | {a, b}
        xs = sorted(xs)
        top, bot = [], []
        for x0, x1 in zip(xs[:-1], xs[1:]):
            xm = (x0 + x1) / 2
            here = [h for h in holes if h[1] - 1e-6 <= xm <= h[2] + 1e-6]
            lim = _depth(deck, xm)
            zl = {0.0, 1.4, 3.0, 4.9, 7.0, 9.4, 11.8, 14.2}
            for h in here:
                near = {-h[3], -h[4]}
                zl = {z for z in zl if all(abs(z - n) > 0.45 for n in near) or z == 0} | near
            zl = sorted(zl)
            y0, y1 = float(dy(deck, x0)), float(dy(deck, x1))
            L0, L1 = (min(lim, float(inner(x, y))) for x, y in ((x0, y0), (x1, y1)))
            for z0, z1 in zip(zl[:-1], zl[1:]):
                zm = -(z0 + z1) / 2
                if any(h[3] < zm < h[4] for h in here):
                    continue
                q = [(x0, -min(z0, L0)), (x1, -min(z0, L1)), (x1, -min(z1, L1)), (x0, -min(z1, L0))]
                if abs(q[0][1] - q[3][1]) + abs(q[1][1] - q[2][1]) < 1e-6:
                    continue
                ys = (y0, y1, y1, y0)
                top.append([(x, y, z) for (x, z), y in zip(q, ys)])
                bot.append([(x, y - t, z) for (x, z), y in zip(q, ys)][::-1])
        for quad in (top, bot):
            Q = np.array(quad, float)
            M.add('structure', 'int_deck', k.quads(Q[:, 0], Q[:, 1], Q[:, 2], Q[:, 3]))
        for n, x0, x1, zf, zn in holes:                    # the lip at the back of an opening
            if a - 0.1 <= x0 and x1 <= b + 0.1:
                y = float(dy(deck, (x0 + x1) / 2))
                M.add('structure', 'int_deck', k.rect('z', zf, x0, x1, y - t, y, 1, 2.0))
                for x, f in ((x0, 1), (x1, -1)):
                    ya = float(dy(deck, x))
                    M.add('structure', 'int_deck', k.rect('x', x, zf, zn, ya - t, ya, f))
    for deck in p.ORDER:                                    # the cut edge itself
        t = thick(deck)
        for a, b in p.solid_ranges(deck):
            xs = np.linspace(a, b, max(2, int((b - a) / 3.0) + 2))
            y = dy(deck, xs)
            z = np.zeros_like(xs)
            lo, hi = np.column_stack([xs, y - t, z]), np.column_stack([xs, y, z])
            M.add('section', 'cut', k.quads(lo[:-1], lo[1:], hi[1:], hi[:-1]))


# ---------------------------------------------------------------- bulkheads

def bulkheads(M):
    t = p.BULKHEAD_T
    for b in p.BULKHEADS:
        spans = p.bulkhead_spans(b)
        for y0, y1, x in spans:
            tun = p.TUNNEL_TOP if b[0] == 'C' else 0          # the firemen's passage goes through this one
            M.add('section', 'bulkhead', k.rect('z', 0.0, x - t / 2, x + t / 2, max(y0, tun), y1, 1, 1.6))
            parts = [(y0, y1, 0.0)] if not tun else [(y0, tun, p.TUNNEL_W), (tun, y1, 0.0)]
            for f in (-1, 1):
                X = x + f * t / 2
                for a, c, z0 in parts:
                    rows = []
                    for y in np.linspace(a, c, max(2, int((c - a) / 1.25) + 1)):
                        w = float(inner(X, y))
                        zs = np.append(np.minimum(np.maximum(np.arange(0, 14.5, 1.75), z0), w), w)
                        rows.append(np.column_stack([np.full_like(zs, X), np.full_like(zs, y), -zs]))
                    M.add('structure', 'int_wall', facing(k.sheet(np.array(rows), smooth=False), (f, 0, 0)))
            for z in np.arange(0.9, 14, 1.75):             # stiffeners on the after face
                ok = [y for y in np.linspace(y0, y1, 9) if inner(x, y) > z + 0.25]
                if len(ok) > 2:
                    M.add('structure', 'int_wall', k.box(x - t / 2 - 0.16, x - t / 2, ok[0], ok[-1], -z - 0.05, -z + 0.05, 'rtb', 3.0))
        for (_, y, xa), (_, _, xb) in zip(spans[:-1], spans[1:]):    # the flat where it steps
            lo, hi = sorted((xa, xb))
            M.add('section', 'bulkhead', k.rect('z', 0.0, lo - t / 2, hi + t / 2, y - 0.14, y + 0.14, 1))


# ------------------------------------------------------- plating and framing

def _top(x):
    if x >= 89.6 or -94.3 <= x <= 74.7 or x <= -106.4:
        return 'B'
    return 'C'


def keel(x):
    """Height of the bottom of the hull on the centreline."""
    y = np.linspace(0, 10, 80)
    return float(np.interp(x, hull.stem_x(y), y)) if x > 90 else 0.0


def plating(M):
    seams = [-137.9, -106.4, -94.3, 74.7, 89.6, 130.3]
    for a, b in zip(seams[:-1], seams[1:]):
        deck = _top((a + b) / 2)
        n = max(3, int((b - a) / 2.6))
        G = []
        for x in np.linspace(a, b, n + 1):
            y0, y1 = float(dy('tank', np.clip(x, -118.6, 116))) - 0.1, float(dy(deck, x)) - 0.05
            if x > 101 or x < -118:
                y0 = keel(x) + 0.2
            row = []
            for y in np.concatenate([np.linspace(y0, 12, 9), np.linspace(12, y1, 6)[1:]]):
                X = float(np.clip(x, hull.stern_x(y) + 0.35, hull.stem_x(y) - 0.35))
                if y < 17.3:
                    X = max(X, -128.4)                       # stop at the stern frame
                row.append((X, y, -max(float(inner(X, y)), 0.0)))
            G.append(row)
        g = k.sheet(np.array(G), smooth=True)
        M.add('structure', 'int_wall', facing(g, (0, 0, 1)))
    # Frames, every second one, in the spaces that show the bare plating.
    for x in np.arange(-117.5, 115, 1.83):
        if min(abs(x - b[1]) for b in p.BULKHEADS) < 0.5:
            continue
        top = 'orlop' if -101 < x < p.BX['M'] else 'F'
        if p.BX['L'] < x < p.BX['K']:
            top = 'E'
        ys = np.linspace(float(dy('tank', x)), float(under(top, x)), 8)
        w = inner(x, ys)
        d = 0.42 if int(round(x / 1.83)) % 4 == 0 else 0.24
        if w.max() < 1.2:
            continue
        o = np.column_stack([np.full(8, x), ys, -w])
        i = np.column_stack([np.full(8, x), ys, -np.maximum(w - d, 0)])
        e = np.array([0.07, 0, 0])
        M.add('structure', 'int_wall', facing(k.quads(o[:-1], o[1:], i[1:], i[:-1]), (1, 0, 0)))
        M.add('structure', 'int_wall', facing(k.quads(o[:-1], o[1:], i[1:], i[:-1]), (-1, 0, 0)))
        M.add('structure', 'int_wall', facing(k.quads(i[:-1] - e, i[:-1] + e, i[1:] + e, i[1:] - e), (0, 0, 1)))


def outline(M):
    """The plating itself where the plane slices it: keel, stem and stern."""
    y = np.concatenate([[0.17], np.linspace(0.4, 5, 12), np.linspace(6.5, 26.0, 12)])
    stem = np.column_stack([hull.stem_x(y) - 0.2, y])
    stem = stem[np.argsort(y)]
    ytop = float(dy('B', 130)) + 1.05
    stem = stem[stem[:, 1] <= ytop]
    ys = np.concatenate([[17.4, 17.9, 18.4, 19.1, 19.75, 20.5, 21.1, 21.8, 22.5, 23.1], [float(dy('B', -138)) + 0.9]])
    stern = np.column_stack([hull.stern_x(ys) + 0.2, ys])
    post = [(-129.28, 17.2), (-129.28, 9), (-129.28, 0.5), (-128.7, 0.17)]
    path = np.vstack([stern[::-1], post, [(x, 0.17) for x in np.linspace(-120, 100, 60)], stem])
    M.add('section', 'cut', k.ribbon(path, 0.34))
    # Solid stem bar, forefoot chocks and stern frame.
    cut_rect(M, -129.4, -128.7, 0.3, 17.4, cell=2.5)


def double_bottom(M):
    xs = np.arange(-117.6, 113.5, 1.83)
    for i, x in enumerate(xs):
        y1 = float(under('tank', x))
        y0 = keel(x) + 0.34
        if y1 - y0 < 0.2:
            continue
        if min(abs(x - b[1]) for b in p.BULKHEADS) > 0.35:
            cut_rect(M, x - 0.045, x + 0.045, y0, y1)
        z = -min(1.7, float(inner(x, 1.0)))
        if z > -0.4:
            continue
        x2 = min(x + 1.83, 114.5)
        M.add('structure', 'int_wall', k.rect('x', x + 0.045, z, 0, y0, y1, 1, 0.9))
        M.add('structure', 'int_wall', k.rect('x', x2 - 0.045, z, 0, y0, y1, -1, 0.9))
        # Longitudinal girder with its lightening hole.
        cx, cy, rx, ry = (x + x2) / 2, (y0 + y1) / 2, 0.5, (y1 - y0) * 0.3
        far = -min(2.7, float(inner(x, 1.0)), float(inner(x2, 1.0)))
        if far >= z - 0.1:                                 # too narrow for a hole
            M.add('structure', 'int_wall', k.rect('z', z, x, x2, y0, max(y1, float(under('tank', x2))), 1, 1.0))
            M.add('structure', 'int_wall', k.rect('y', y0, x, x2, z, 0, 1, 1.0))
            continue
        th = np.linspace(0, k.TAU, 11)
        hole = np.column_stack([cx + rx * np.cos(th), cy + ry * np.sin(th)])
        s = np.maximum(np.abs(np.cos(th)) / (0.87), np.abs(np.sin(th)) / 0.8)
        rim = np.column_stack([cx + np.cos(th) / s * (x2 - x) / 2 / 0.87 * 0.95, cy + np.sin(th) / s * (y1 - y0) / 2 / 0.8])
        rim[:, 0] = np.clip(rim[:, 0], x + 0.045, x2 - 0.045)
        rim[:, 1] = np.clip(rim[:, 1], y0, y1)
        M.add('structure', 'int_wall', k.ring_wall(rim, hole, z))
        M.add('structure', 'int_wall', k.rect('y', y0, x, x2, far, 0, 1, 1.4))
        M.add('structure', 'int_wall', k.rect('z', far, x, x2, y0, max(y1, float(under('tank', x2))), 1, 1.0), 0.7)


def beams(M):
    """Deck beams over the holds and machinery."""
    def row(deck, a, b, step=1.83, z1=99.0, h=0.26, ticks=True):
        holes = p.holes_in(deck)
        for x in np.arange(a + 0.9, b - 0.4, step):
            y = float(under(deck, x))
            zs = 0.0
            for _, x0, x1, zf, zn in holes:
                if zn == 0 and x0 - 0.1 < x < x1 + 0.1:
                    zs = max(zs, -zf)
            w = min(float(inner(x, y - 0.1)) - 0.05, z1)
            if w - zs < 0.6:
                continue
            M.add('structure', 'int_wall', k.box(x - 0.06, x + 0.06, y - h, y, -w, -zs, 'tkf' if zs == 0 else 'tk', 3.2))
            if zs == 0 and ticks:
                cut_rect(M, x - 0.06, x + 0.06, y - h, y)
    row('F', p.BX['K'], p.BX['D'])
    row('D', p.BX['L'], p.BX['K'])
    row('E', p.BX['M'], p.BX['L'])
    for d in ('orlop', 'G', 'F'):
        row(d, p.BX['D'], p.BX['A'])
    row('lorlop', p.BX['B'], p.BX['A'])
    for d in ('orlop', 'G'):
        row(d, p.BX['P'], p.BX['M'])


def pillars(M):
    def at(x, z, lo, hi, r=0.11):
        y0, y1 = float(dy(lo, x)), float(under(hi, x))
        if inner(x, y0 + 0.3) < -z + 0.3:
            return
        M.add('structure', 'int_wall', k.cyl((x, y0, z), (x, y1, z), r, n=7, rings=3))
        M.add('structure', 'int_wall', k.cbox(x, y1 - 0.12, z, 0.4, 0.12, 0.4, 't'))
    levels = {'tank': 'orlop', 'orlop': 'G', 'G': 'F'}
    for lo, hi in levels.items():
        for x in (75.4, 79.9, 84.4, 91.2, 95.0, 98.6):
            for z in (-3.2, -6.6):
                at(x, z, lo, hi)
        for x in (-89.0, -93.4, -103.4, -111.5, -115.0):
            at(x, -3.0, lo if lo != 'tank' else 'tank', hi)
    for x in (103.4, 108.8, 112.4):
        at(x, -2.2, 'tank', 'lorlop'); at(x, -2.2, 'lorlop', 'orlop'); at(x, -2.6, 'orlop', 'G')


# ---------------------------------------------------------- shafts of space

def _shaft(M, x0, x1, zf, y0, y1, wall='int_wall', w=0.12, cell=1.5, ends=True):
    """Walls round an opening, seen from the centreline, with their cut edges."""
    M.add('structure', wall, k.rect('z', zf - .15, x0, x1, y0, y1, 1, cell))    # deck edges stand just proud of it
    if ends:
        for x, f in ((x0, 1), (x1, -1)):
            M.add('structure', wall, k.rect('x', x, zf - .15, 0, y0, y1, f, cell))
            cut_rect(M, x - w if f > 0 else x, x if f > 0 else x + w, y0, y1, cell=3.0)


def casings(M):
    gap = 0.0
    for name, lo in (('casing1', 'E'), ('casing2', 'E'), ('casing3', 'E')):
        _, x0, x1, zf, _ = p.HOLES[name]
        _shaft(M, x0, x1, zf, float(dy(lo, x0)) - p.DECK_T, 31.0 + gap)
    for name in ('casing1f', 'casing1g', 'casing2f', 'casing2g', 'casing3f', 'casing3g'):
        _, x0, x1, zf, _ = p.HOLES[name]
        x = (x0 + x1) / 2
        _shaft(M, x0, x1, zf, float(dy('F', x)) - p.DECK_T, float(under('E', x)))
    _, x0, x1, zf, _ = p.HOLES['engineF']
    _shaft(M, x0, x1, zf, float(dy('F', -38)) - p.DECK_T, float(under('D', -38)), ends=False)
    _, x0, x1, zf, _ = p.HOLES['engineUp']
    _shaft(M, x0, x1, zf, float(dy('D', -38)) - p.DECK_T, 31.2)
    _, x0, x1, zf, _ = p.HOLES['turbineF']
    _shaft(M, x0, x1, zf, float(dy('F', -56)) - p.DECK_T, float(under('E', -56)))
    _, x0, x1, zf, _ = p.HOLES['turbineUp']
    _shaft(M, x0, x1, zf, float(dy('E', -56)) - p.DECK_T, 31.2)
    for name in ('aftHatchA', 'aftHatchB'):
        _, x0, x1, zf, _ = p.HOLES[name]
        _shaft(M, x0, x1, zf, float(dy('G', x0)), float(dy('C', x0)) + 0.9)
    _, x0, x1, zf, _ = p.HOLES['hatch1']
    _shaft(M, x0, x1, zf, float(dy('G', x0)), float(dy('B', x0)) + 0.7)
    for name, lo, hi in (('hatch2', 'F', 'D'), ('hatch3', 'F', 'D')):
        _, x0, x1, zf, _ = p.HOLES[name]
        _shaft(M, x0, x1, zf, float(dy(lo, x0)), float(under(hi, x0)))
    # Hatch coamings and covers on the open decks.
    for name, decks_ in (('hatch2', ('C', 'D', 'G', 'orlop')), ('hatch3', ('C', 'D', 'G', 'orlop'))):
        _, x0, x1, zf, _ = p.HOLES[name]
        for d in decks_:
            y = float(dy(d, (x0 + x1) / 2))
            h = 0.75 if d == 'C' else 0.3
            for x in (x0 - 0.1, x1 + 0.1):
                cut_rect(M, x - 0.05, x + 0.05, y, y + h)
            M.add('structure', 'int_wall', k.box(x0 - 0.05, x1 + 0.05, y, y + h, zf - 0.1, zf, 'b'))
            if d in ('C', 'D'):
                M.add('structure', 'int_deck', k.box(x0 - 0.1, x1 + 0.1, y + h, y + h + 0.1, zf - 0.1, 0, 'f', 1.3))
                cut_rect(M, x0 - 0.1, x1 + 0.1, y + h, y + h + 0.1)
    # Ends of the superstructure and of the raised decks.
    for x, lo, hi in ((74.7, 'C', 'B'), (89.65, 'C', 'B'), (-106.4, 'C', 'B'), (68.3, 'A', 'boat'), (71.7, 'B', 'A')):
        y0, y1 = float(dy(lo, x)), float(under(hi, x))
        cut_rect(M, x - 0.07, x + 0.07, y0, y1)
        w = float(inner(x, y0))
        for f in (-1, 1):
            M.add('structure', 'int_white', k.rect('x', x + 0.07 * f, -min(w, 13.0), 0, y0, y1, f, 1.8))


def roofs(M):
    """Ends of the boat-deck houses, and the raised roofs over the public rooms."""
    for a, b in [(a, b) for d, a, b in p.EXTENT if d == 'roof']:
        for x, s in ((a, 1), (b, -1)):
            y0, y1 = float(dy('boat', x)), float(under('roof', x))
            y0 += next((h for q, r, h in p.RAISED if q < x < r), 0)
            cut_rect(M, *sorted((x, x + s * 0.12)), y0, y1, cell=1.6)
            M.add('structure', 'int_white', k.rect('x', x + s * 0.12, -3.3, 0, y0, y1, s, 1.5))
            M.add('structure', 'int_white', k.rect('x', x, -3.3, 0, y0, y1, -s, 1.5))
        spans = [(a, b)]                                      # plain back wall wherever nothing else stands
        for r in [q[1:3] for q in p.ROOMS if q[0] == 'boat'] + [h[1:3] for h in p.HOLES.values() if 'roof' in h[0] and h[2] - h[1] > 5] + [p.HOLES['turbineUp'][1:3]]:
            spans = p.cut_out(spans, *r)
        for q, r in spans:
            if r - q > 0.2:
                y0, y1 = float(dy('boat', q)), float(under('roof', r))
                M.add('structure', 'int_wall', k.rect('z', -3.0, q, r, y0, y1, 1, 1.0))
                M.lamps.append(((q + r) / 2, y1 - 0.5, -0.9, None, 0.35))
    for a, b, h in p.RAISED:
        n = max(3, int((b - a) / 2))
        for x0, x1 in zip(np.linspace(a, b, n + 1)[:-1], np.linspace(a, b, n + 1)[1:]):
            lo = [float(under('boat', x)) + h for x in (x0, x1)]
            for q, f in ((0.0, -1), (0.14, 1)):
                for z0, z1 in ((0, 1.5), (1.5, 3.2), (3.2, 5.6), (5.6, 8.5)):
                    g = k.quads((x0, lo[0] + q, -z0), (x1, lo[1] + q, -z0), (x1, lo[1] + q, -z1), (x0, lo[0] + q, -z1))
                    M.add('structure', 'int_white', facing(g, (0, f, 0)))
            M.add('section', 'cut', k.quads((x0, lo[0], 0), (x1, lo[1], 0), (x1, lo[1] + 0.14, 0), (x0, lo[0] + 0.14, 0)))
        for x, s in ((a, 1), (b, -1)):
            y0, y1 = float(under('boat', x)), float(under('boat', x)) + h
            cut_rect(M, *sorted((x, x - s * 0.1)), y0, y1 + 0.14)
            M.add('structure', 'int_white', k.rect('x', x, -8.5, 0, y0, y1, s, 1.2))


def peaks(M):
    """Breast hooks and panting beams in the narrow ends of the hull."""
    for x0, x1, ys in ((115.8, 128.6, np.arange(3.6, 8, 1.9)), (-128.6, -118.9, np.arange(9.2, 11, 1.4))):
        for y in ys:
            a, b = (x0, float(hull.stem_x(y)) - 0.7) if x0 > 0 else (x0, x1)
            if x0 > 0:
                a = max(a, x0)
            if b - a < 1:
                continue
            xs = np.linspace(a, b, max(3, int((b - a) / 1.4)))
            w = np.array([float(inner(x, y)) for x in xs])
            P = np.array([[(x, y, -v * q) for q in (0, .5, 1)] for x, v in zip(xs, w)])
            M.add('structure', 'int_wall', facing(k.sheet(P, smooth=False), (0, 1, 0)))
            M.add('structure', 'int_wall', facing(k.sheet(P - [0, .07, 0], smooth=False), (0, -1, 0)))
            cut_rect(M, a, b, y - .07, y)
        if x0 > 0:
            for x in np.arange(x0 + 1.2, x1, 1.83):
                y1 = float(under('orlop', x))
                y0 = keel(x) + .4
                if y1 - y0 > 1:
                    M.add('structure', 'int_wall', k.box(x - .05, x + .05, y0, y1, -.16, -.04, 'btk', 2))


def trunk_lights(M):
    """A little light in the hatch trunks, for legibility."""
    for n in ('hatch1', 'hatch2', 'hatch3', 'aftHatchA', 'aftHatchB'):
        ds, x0, x1, zf, _ = p.HOLES[n]
        for d in ds:
            M.lamps.append(((x0 + x1) / 2, float(dy(d, x0)) + 1.6, -.5, None, .22))
    for x in np.arange(-116, 112, 4.0):                      # so the cells of the double bottom can be read
        M.lamps.append((x, 0.9, 1.5, None, .3))


def boiler_plates(M):
    """Stokehold floor plates, 0.8 m above the tank top."""
    for room, x, _, _ in p.BOILER_ROOMS:
        c = next(c for c in p.COMPARTMENTS if c[0] == f'br{room}')
        a, b = c[1] + 0.2, c[2] - 0.2
        xs = np.linspace(a, b, max(2, int((b - a) / 1.6)))
        G = [[(X, p.FLOOR_BR, -z * float(inner(X, p.FLOOR_BR))) for z in np.linspace(0, 1, 8)] for X in xs]
        g = facing(k.sheet(np.array(G), smooth=False), (0, 1, 0))
        M.add('structure', 'int_deck', g)
        cut_rect(M, a, b, p.FLOOR_BR - 0.09, p.FLOOR_BR, cell=3.0)


def build(M):
    decks(M)
    bulkheads(M)
    plating(M)
    outline(M)
    double_bottom(M)
    beams(M)
    pillars(M)
    casings(M)
    roofs(M)
    peaks(M)
    trunk_lights(M)
    boiler_plates(M)
