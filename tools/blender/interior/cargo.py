"""Holds, baggage, mail and the firemen's passage. Contents are ILLUSTRATIVE."""
import math

import numpy as np

from . import kit as k
from . import plan as p
from .plan import dy, under
from .shell import cut_rect, inner


def crate(w, h, d, detail=True):
    out = [('cargo', k.box(-w / 2, w / 2, 0, h, -d / 2, d / 2, 'bk'))]
    if detail:
        b, t = .09, .035
        z0, z1 = d / 2, d / 2 + t
        for q in ((-w / 2, w / 2, 0, b), (-w / 2, w / 2, h - b, h), (-w / 2, -w / 2 + b, b, h - b), (w / 2 - b, w / 2, b, h - b)):
            out.append(('int_wood', k.box(*q, z0, z1, 'k'), .8))
        if w > 1.15:
            out.append(('int_wood', k.box(-b / 2, b / 2, b, h - b, z0, z1, 'ktb'), .8))
        for y in (h * .36, h * .66):
            out.append(('int_wood', k.rect('z', z0 + .004, -w / 2 + b, w / 2 - b, y - .012, y + .012, 1), .35))
    return out


def barrel(r=.34, h=.95, lying=False, n=10):
    prof = [(r * .8, 0), (r * .97, h * .25), (r, h * .5), (r * .97, h * .75), (r * .8, h)]
    g = k.lathe((0, 0, 0), (0, 1, 0), prof, n, crease=False)
    top = k.lathe((0, h - .04, 0), (0, 1, 0), [(r * .78, 0), (0, 0)], n)
    out = [('int_wood', k.join(g, top), .85)]
    for y in (h * .14, h * .34, h * .66, h * .86):
        rr = r * (1.0 if .3 < y / h < .7 else .93)
        out.append(('cargo', k.lathe((0, y - .02, 0), (0, 1, 0), [(rr + .008, 0), (rr + .008, .045)], n), .45))
    if lying:                                                     # axis athwartships, head to the viewer
        out = [(m[0], k.xf(m[1], (0, r, -h / 2), rx=math.pi / 2), m[2]) for m in out]
    return out


def bale(w=1.15, h=.7, d=.8):
    c = .1
    o = [(-w / 2 + c, 0), (w / 2 - c, 0), (w / 2, c), (w / 2, h - c), (w / 2 - c, h), (-w / 2 + c, h), (-w / 2, h - c), (-w / 2, c)]
    out = [('cargo', k.plate(o, -d / 2, d / 2, skip='k'), 1.12)]
    for x in (-w * .25, w * .25):
        out.append(('cargo', k.box(x - .025, x + .025, 0, h + .012, -d / 2, d / 2 + .012, 'bk'), .5))
    return out


def sack(mat='cargo'):
    th = np.linspace(0, k.TAU, 9)
    ph = np.linspace(-math.pi / 2, math.pi / 2, 5)
    G = np.array([[(.42 * math.cos(a) * math.cos(b) ** .7, .16 + .16 * math.sin(b), -.26 * math.sin(a) * math.cos(b) ** .7) for b in ph] for a in th])
    return [(mat, k.sheet(G, close_u=True), 1.15)]


def trunk(w=.95, h=.55, d=.55):
    out = [('int_wood', k.box(-w / 2, w / 2, 0, h, -d / 2, d / 2, 'bk'), .75)]
    for x in (-w * .3, w * .3):
        out.append(('int_wood', k.box(x - .03, x + .03, 0, h + .015, -d / 2, d / 2 + .015, 'bk'), 1.2))
    out.append(('brass', k.box(-.05, .05, h * .6, h * .78, d / 2, d / 2 + .025, 'k')))
    return out


def motor_crate():
    """Large slatted case on skids, the size a motor car travelled in."""
    w, h, d = 4.7, 2.15, 1.95
    out = [('cargo', k.box(-w / 2, w / 2, .16, h, -d / 2, d / 2, 'bk', 1.2), .95)]
    for x in np.linspace(-w / 2 + .07, w / 2 - .07, 6):
        out.append(('int_wood', k.box(x - .07, x + .07, .1, h + .03, d / 2, d / 2 + .05, 'k'), .85))
    for y in (.2, h * .5, h - .08):
        out.append(('int_wood', k.box(-w / 2, w / 2, y - .06, y + .06, d / 2 + .05, d / 2 + .09, 'k'), .8))
    a = np.array([-w / 2 + .1, .28, d / 2 + .03])
    for q in range(5):
        x0, x1 = -w / 2 + .14 + q * .914, -w / 2 + .14 + (q + 1) * .914 - .14
        out.append(('int_wood', k.beam((x0, .3, d / 2 + .03), (x1, h - .2, d / 2 + .03), .04, .1), .75))
    for z in (-.6, .6):
        out.append(('int_wood', k.box(-w / 2 - .1, w / 2 + .1, 0, .16, z - .1, z + .1, 'bk'), .6))
    return out


def fill(M, x0, x1, deck, level, mix, clear=(), z0=-.02, step=1.45, ceiling=None, front_rows=2):
    """Stow cargo in rows from the centreline to the side, higher at the back."""
    rng = M.rng
    ceil_ = ceiling or p.above(deck)
    row, z = 0, z0
    while True:
        d = step * rng.uniform(.85, 1.0)
        zc = z - d / 2
        xm = (x0 + x1) / 2
        if inner(xm, float(dy(deck, xm)) + .3) < -z + d * .8 or row > 6:
            break
        x = x0 + rng.uniform(.05, .3)
        while x < x1 - .6:
            kind = mix[rng.integers(len(mix))]
            w = {'crate': rng.uniform(.85, 1.75), 'barrel': .72, 'cask': .8, 'bale': 1.2, 'trunk': rng.uniform(.8, 1.1), 'sack': .9}[kind]
            if x + w > x1 - .05:
                break
            xc = x + w / 2
            blocked = any(a - w / 2 < xc < b + w / 2 and zc > zf - .1 for a, b, zf in clear)
            y = float(dy(deck, xc))
            room = float(under(ceil_, xc)) - y - .35
            top = min(room, room * level * (0.62 + .16 * row) * rng.uniform(.75, 1.15))
            if blocked:
                x += w
                continue
            h_ = 0.0
            fine = row < front_rows
            while True:
                if kind == 'crate':
                    h = rng.uniform(.65, 1.15)
                    item = crate(w * rng.uniform(.9, .98), h, d * .9, fine)
                elif kind == 'barrel':
                    h, item = .97, barrel(n=10 if fine else 7)
                elif kind == 'cask':
                    h, item = .74, barrel(.38, 1.05, True, 11 if fine else 7)
                elif kind == 'bale':
                    h, item = .72, bale(w * .97, .7, d * .8)
                elif kind == 'trunk':
                    h = rng.uniform(.4, .65)
                    item = trunk(w * .95, h, .6)
                else:
                    h, item = .27, sack()
                if h_ and h_ + h > top or h_ + h > room:
                    break
                zz = min(zc + rng.uniform(-.08, .08), -d * .5 - .06)
                if -zz + d * .45 > inner(xc, y + h_ + .05):
                    break
                M.place('cargo', item, (xc, y + h_, zz), ry=rng.uniform(-.05, .05), val=M.tone(.3))
                h_ += h
                if kind == 'cask' and h_ > 2:
                    break
            x += w + rng.uniform(.02, .14)
        z -= d
        row += 1


def passage(M):
    """The firemen's passage from the spiral stairs to boiler room 6."""
    a, b, w, top = p.BX['D'] + .2, 99.4, -1.55, 4.75
    y0 = p.Y['tank']
    M.add('structure', 'int_white', k.rect('z', w, a, b, y0, top, 1, 1.5))
    M.add('structure', 'int_white', k.rect('y', top, a, b, w, 0, -1, 1.5))
    M.add('structure', 'int_deck', k.rect('y', top + .12, a, b, w, 0, 1, 1.5))
    cut_rect(M, a, b, top, top + .12, cell=3)
    cut_rect(M, b, b + .12, y0, top + .12)
    M.add('structure', 'int_deck', k.box(a, b, y0 + .32, y0 + .38, w, -.02, 'k', 1.6))
    for y, r in ((4.35, .11), (4.05, .07), (3.8, .07)):
        M.add('structure', 'pipe', k.cyl((a, y, w + .2), (b, y, w + .2), r, n=6, rings=8))
    for x in np.arange(a + 1.8, b, 3.9):
        M.lamps.append((x, top - .22, -.75, 'firemensPassage', .07))
    spiral(M, 98.6, -2.2, y0, float(dy('D', 98.6)))


def over_passage(M, ranges):
    """Low stowage on top of the passage, where the section would look empty."""
    rng = M.rng
    for a, b in ranges:
        for z in (-.55, -1.25):
            x = a
            while x < b - 1.0:
                w = rng.uniform(.8, 1.7)
                if rng.random() < .82 and x + w < b:
                    it = crate(w * .95, rng.uniform(.5, .95), .6, z > -1) if rng.random() < .75 else bale(w * .95, .62, .6)
                    M.place('cargo', it, (x + w / 2, 4.88, z), val=M.tone(.3))
                x += w + rng.uniform(.03, .3)


def spiral(M, x, z, y0, y1, r=.62):
    M.add('structure', 'int_wall', k.cyl((x, y0, z), (x, y1 + 1.0, z), .06, n=6, rings=10))
    n = int((y1 - y0) / .2)
    path = []
    for i in range(n):
        a, b = i * k.TAU / 13, (i + 1.15) * k.TAU / 13
        y = y0 + (i + 1) * (y1 - y0) / n
        P = [(x, y, z), (x + r * math.cos(a), y, z + r * math.sin(a)), (x + r * math.cos(b), y, z + r * math.sin(b))]
        M.add('structure', 'int_wall', k.both(k.flat(np.array([P]))))
        q = [(c[0], c[1] - .05, c[2]) for c in P]
        M.add('structure', 'int_wall', k.quads(P[1], P[2], q[2], q[1]))
        path.append((x + r * math.cos(a), y + .85, z + r * math.sin(a)))
    M.add('structure', 'pipe', k.tube(path, .022, 4))


def racks(M, x0, x1, deck, z, rows=4):
    """Mail sorting pigeon-holes."""
    y = float(dy(deck, x0))
    M.add('cargo', 'int_wood', k.box(x0, x1, y + .75, y + 2.0, z - .35, z, 'kb'), .8)
    n = max(2, int((x1 - x0) / .32))
    for i in range(n):
        for j in range(rows):
            a = x0 + (i + .12) * (x1 - x0) / n
            b = x0 + (i + .88) * (x1 - x0) / n
            c = y + .8 + j * .3
            M.add('cargo', 'int_wood', k.rect('z', z + .005, a, b, c, c + .23, 1), .3)
    M.add('cargo', 'int_wood', k.box(x0, x1, y + .68, y + .75, z - .35, z + .4, 'k'), 1.0)
    for x in (x0 + .05, x1 - .05):
        M.add('cargo', 'int_wood', k.box(x - .04, x + .04, y, y + .68, z + .3, z + .38, 'tb'))


def mail(M):
    y = lambda x: float(dy('orlop', x))
    rng = M.rng
    for i in range(130):                                          # sacks heaped in the mail room
        x, z = rng.uniform(72.0, 76.4), -rng.uniform(.45, 5.2)
        h = max(0, 1.5 - .55 * abs(x - 74) - .12 * -z) * rng.uniform(.2, 1)
        M.place('cargo', sack('int_white'), (x, y(x) + h, z), ry=rng.uniform(0, 3), val=.62 + .2 * rng.random(), rz=rng.uniform(-.25, .25))
    racks(M, 76.9, 79.7, 'orlop', -2.4)
    racks(M, 84.3, 85.9, 'G', -1.6)
    for i in range(8):
        x = rng.uniform(84.5, 85.7)
        M.place('cargo', sack('int_white'), (x, float(dy('G', x)) + .15 * (i % 3), -rng.uniform(.4, 1.0)), ry=rng.uniform(0, 3), val=.7)


def build(M):
    H1, H2, H3 = ((h[1], h[2], h[3]) for h in (p.HOLES['hatch1'], p.HOLES['hatch2'], p.HOLES['hatch3']))
    B = p.BX
    tun = (60, 99.6, -1.75)
    # Hold No. 1
    fill(M, B['B'] + .3, B['A'] - .6, 'tank', .85, ['crate', 'cask', 'crate', 'bale'], step=1.2)
    fill(M, B['B'] + .3, B['A'] - .5, 'lorlop', .7, ['crate', 'barrel', 'bale'], [H1], step=1.25)
    fill(M, B['B'] + .3, B['A'] - .5, 'orlop', .7, ['crate', 'bale', 'barrel', 'crate'], [H1], step=1.3)
    # Hold No. 2: the lower hold beside the passage, then the orlop deck.
    fill(M, B['C'] + .3, B['B'] - .4, 'tank', .95, ['crate', 'cask', 'barrel', 'bale'], [tun], z0=-1.9)
    M.place('cargo', motor_crate(), (93.7, float(dy('orlop', 93.7)), -1.35), rz=math.atan(float(dy('orlop', 95) - dy('orlop', 92.4)) / 2.6))
    fill(M, 96.6, B['B'] - 2.6, 'orlop', .7, ['crate', 'crate', 'barrel'], [(97.6, 99.6, -3.2)])
    fill(M, B['C'] + .3, 96.6, 'orlop', .75, ['crate', 'bale', 'cask'], [H2, (91.0, 96.4, -2.6)])
    # Hold No. 3: cargo below, mail and baggage on the orlop.
    fill(M, B['D'] + .3, B['C'] - .3, 'tank', .95, ['crate', 'crate', 'cask', 'bale'], [tun], z0=-1.9)
    fill(M, 84.0, B['C'] - .3, 'orlop', .8, ['trunk'], [], step=.8)
    fill(M, 77.0, 80.2, 'orlop', .9, ['trunk', 'trunk', 'crate'], [(70, 81, -3.4)], step=.9)
    # Cold and general cargo above the shaft tunnels.
    for a, b, h in ((B['O'] + .3, B['N'] - .4, 'aftHatchA'), (B['P'] + 1.2, B['O'] - .4, 'aftHatchB')):
        hh = p.HOLES[h]
        fill(M, a, b, 'orlop', .85, ['crate', 'barrel', 'crate', 'bale'], [(hh[1], hh[2], hh[3])], step=1.3)
    passage(M)
    over_passage(M, [(71.2, 80.0), (84.0, 86.0), (89.6, 97.4)])
    mail(M)
