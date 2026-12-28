"""Furniture and fittings as light prototypes: lists of (material, Geo, tone).

Local axes: x along the ship, y up from the floor, z towards the viewer. Faces
that rest on a floor or stand against a wall are left out.
"""
import math

import numpy as np

from . import kit as k

W, O, S, BR, P = 'int_white', 'int_wood', 'int_wall', 'brass', 'pipe'


def b(m, x0, x1, y0, y1, z0, z1, skip='bk', tone=1.0, cell=None):
    return (m, k.box(x0, x1, y0, y1, z0, z1, skip, cell), tone)


def chair(m=O, full=True, tone=1.0):
    """Side chair facing +x."""
    out = [b(m, -.22, .22, .42, .48, -.21, .21, 'k', tone * 1.1), b(m, -.24, -.19, .48, .95, -.2, .2, 'bk', tone)]
    if full:
        for x in (-.2, .19):
            for z in (-.17, .17):
                out.append(b(m, x - .02, x + .02, 0, .42, z - .02, z + .02, 'btk' + 'rl'[x > 0], tone * .9))
    else:
        out.append(b(m, -.17, .17, 0, .42, -.15, .15, 'btk', tone * .6))
    return out


def armchair(m=O, seat=O, tone=1.0):
    """Upholstered chair facing +x."""
    return [b(seat, -.36, .36, .12, .42, -.34, .34, 'k', tone), b(m, -.42, -.24, .3, .98, -.36, .36, 'bk', tone * .9),
            b(m, -.3, .34, .42, .6, .27, .37, 'bk', tone * .85), b(m, -.3, .34, .42, .6, -.37, -.27, 'bk', tone * .85)]


def sofa(w=1.7, m=O, tone=1.0):
    h = w / 2
    return [b(m, -h, h, .12, .42, -.34, .34, 'k', tone * 1.1), b(m, -h, h, .42, .95, -.38, -.22, 'bk', tone * .95),
            b(m, -h, -h + .16, .3, .64, -.36, .36, 'bk', tone * .85), b(m, h - .16, h, .3, .64, -.36, .36, 'bk', tone * .85)]


def lamp_table():
    return [(BR, k.cyl((0, 0, 0), (0, .24, 0), .02, n=5)), (W, k.cyl((0, .2, 0), (0, .36, 0), .1, .055, n=8, caps='1'), 2.0)]


def up(item, y=0.0, x=0.0, z=0.0, ry=0.0):
    return [(m[0], k.xf(m[1], (x, y, z), ry)) + tuple(m[2:]) for m in item]


def dining_table(w=1.35, d=.95, lamp=True, cloth=W):
    out = [b(cloth, -w / 2, w / 2, .42, .76, -d / 2, d / 2, 'k', .97, .7), b(O, -.1, .1, 0, .42, -.1, .1, 'btk', .8)]
    if lamp:
        out += up(lamp_table(), .76)
    for x in (-w * .32, w * .32):
        out.append((W, k.cyl((x, .765, d * .2), (x, .785, d * .2), .12, .13, n=8, caps='1'), 1.0))
    return out


def round_table(r=.4, h=.7, m=O):
    return [(m, k.cyl((0, h - .04, 0), (0, h, 0), r, n=14, caps='1'), 1.1), (m, k.cyl((0, .04, 0), (0, h - .04, 0), .045, n=6), .9),
            (m, k.cyl((0, 0, 0), (0, .05, 0), r * .55, r * .4, n=10, caps='1'), .9)]


def table(w=1.4, d=.7, h=.75, m=O, tone=1.0):
    out = [b(m, -w / 2, w / 2, h - .05, h, -d / 2, d / 2, 'k', tone)]
    for x in (-w / 2 + .06, w / 2 - .06):
        for z in (-d / 2 + .06, d / 2 - .06):
            out.append(b(m, x - .03, x + .03, 0, h - .05, z - .03, z + .03, 'btk', tone * .85))
    return out


def bench(w=1.6, m=O, back=False):
    out = [b(m, -w / 2, w / 2, .4, .46, -.18, .18, 'k', 1.0)]
    for x in (-w / 2 + .1, w / 2 - .1):
        out.append(b(m, x - .03, x + .03, 0, .4, -.16, .16, 'btk', .8))
    if back:
        out.append(b(m, -w / 2, w / 2, .62, .95, -.2, -.15, 'bk', .95))
    return out


def brass_bed(w=2.0):
    out = [b(W, -w / 2 + .06, w / 2 - .06, .34, .6, -.48, .48, 'k', .95, .7), b(O, -w / 2 + .1, w / 2 - .5, .6, .66, -.47, .49, 'k', 1.15),
           b(W, w / 2 - .46, w / 2 - .12, .6, .73, -.36, .36, 'bk', 1.0)]
    for x, h in ((-w / 2, 1.0), (w / 2, 1.3)):
        for z in (-.5, .5):
            out.append((BR, k.cyl((x, 0, z), (x, h, z), .032, n=5)))
        for y in (h - .1, .45):
            out.append((BR, k.box(x - .018, x + .018, y - .018, y + .018, -.5, .5, 'k')))
        for z in (-.2, .2):
            out.append((BR, k.box(x - .01, x + .01, .45, h - .1, z - .01, z + .01, 'tbk')))
    return out


def bunk(w=1.95, tiers=2, m=O, tone=1.0, h=1.0, ends=False):
    """Berths one above another, with a leeboard."""
    d = .72
    e = '' if ends else 'lr'
    out = []
    for i in range(tiers):
        y = .3 + i * h
        out += [b(m, -w / 2, w / 2, y, y + .16, d / 2 - .04, d / 2, 'kb' + e, tone), b(m, -w / 2, w / 2, y - .02, y + .04, -d / 2, d / 2 - .04, 'kt' + e, tone * .7),
                b(W, -w / 2 + .05, w / 2 - .05, y + .04, y + .2, -d / 2 + .03, d / 2 - .05, 'bk' + e, .82), b(W, w / 2 - .42, w / 2 - .08, y + .2, y + .3, -.24, .22, 'bkr', .97)]
    for x in (-w / 2, w / 2):
        out.append(b(m, x - .03, x + .03, 0, .3 + tiers * h - .35, d / 2 - .05, d / 2 + .01, 'bk', tone * .95))
    return out


def wardrobe(w=1.05, h=1.95, m=O, tone=1.0):
    return [b(m, -w / 2, w / 2, 0, h, -.28, .28, 'bk', tone, 1.0), b(m, -w / 2 - .04, w / 2 + .04, h, h + .07, -.3, .32, 'bk', tone * 1.1),
            b(m, -w / 2 + .07, -.03, .14, h - .1, .28, .3, 'k', tone * 1.18), b(m, .03, w / 2 - .07, .14, h - .1, .28, .3, 'k', tone * 1.18),
            b(BR, -.05, -.02, h * .48, h * .56, .3, .33, 'k')]


def washstand(m=O):
    return [b(m, -.42, .42, 0, .82, -.25, .25, 'bk', .95), b(W, -.44, .44, .82, .87, -.27, .27, 'bk', 1.0),
            b(BR, -.31, .31, 1.02, 1.72, -.27, -.24, 'bk', .9), b(W, -.27, .27, 1.06, 1.68, -.235, -.23, 'bktlr', .75),
            (W, k.cyl((0, .87, .02), (0, .93, .02), .12, .16, n=9, caps='1'), 1.0)]


def desk(w=1.1, m=O):
    return [b(m, -w / 2, w / 2, .7, .76, -.3, .3, 'k', 1.05), b(m, -w / 2, -w / 2 + .3, 0, .7, -.28, .27, 'bk', .9), b(m, w / 2 - .3, w / 2, 0, .7, -.28, .27, 'bk', .9),
            b(m, -w / 2, w / 2, .76, 1.0, -.3, -.14, 'bk', .95)] + up(lamp_table(), .76, w * .3, -.02)


def shelves(w=1.6, h=2.0, rows=5, m=O, load=None, rng=None, d=.42, wide=1.0):
    out = [b(m, -w / 2, -w / 2 + .04, 0, h, -d / 2, d / 2, 'bk', .8), b(m, w / 2 - .04, w / 2, 0, h, -d / 2, d / 2, 'bk', .8),
           b(m, -w / 2 + .04, w / 2 - .04, 0, h, -d / 2 - .01, -d / 2, 'kbtlr', .4)]
    for i in range(rows + 1):
        y = i * h / rows
        out.append(b(m, -w / 2 + .04, w / 2 - .04, y - .03 * (i > 0), y + .02, -d / 2, d / 2, 'klr', 1.0))
        if load and i < rows:
            x = -w / 2 + .08
            while x < w / 2 - .2:
                q = rng.uniform(.14, .4) * wide
                if x + q > w / 2 - .06:
                    break
                if rng.random() < .85:
                    out.append(b(load, x, x + q * .92, y + .02, y + h / rows * rng.uniform(.45, .8), -d / 2 + .02, d / 2 - .06, 'bk', .65 + .4 * rng.random()))
                x += q
    return out


def books(w=1.5, h=2.1, rows=6, rng=None):
    out = [b(O, -w / 2, w / 2, 0, h, -.2, .0, 'bk', .55), b(O, -w / 2 - .05, w / 2 + .05, h, h + .1, -.22, .08, 'bk', 1.1), b(O, -w / 2, w / 2, 0, .5, 0, .06, 'bk', 1.0)]
    for i in range(rows - 1):
        y = .55 + i * (h - .6) / (rows - 1)
        out.append(b(O, -w / 2 + .03, w / 2 - .03, y, y + .025, 0, .05, 'k', 1.1))
        out.append((('int_wood', W, 'cargo')[i % 3], k.rect('z', .02, -w / 2 + .08, w / 2 - .08 - .2 * rng.random(), y + .025, y + .21, 1), .5 + .3 * rng.random()))
    for x in (-w / 2, 0, w / 2 - .05):
        out.append(b(O, x, x + .05, .5, h, 0, .07, 'bk', 1.05))
    return out


def fireplace(m=O, tone=1.0):
    return [b(m, -.95, -.55, 0, 1.15, -.25, .18, 'bk', tone), b(m, .55, .95, 0, 1.15, -.25, .18, 'bk', tone), b(m, -.55, .55, .85, 1.15, -.25, .16, 'k', tone),
            b(W, -1.05, 1.05, 1.15, 1.24, -.25, .26, 'bk', 1.0), ('coal', k.rect('z', -.2, -.55, .55, 0, .85, 1), .7), b(BR, -.4, .4, .08, .3, -.12, .02, 'k'),
            b(m, -.75, .75, 1.3, 2.2, -.25, -.1, 'bk', tone * .9), b(BR, -.55, .55, 1.42, 2.1, -.1, -.07, 'k'), b(W, -.47, .47, 1.5, 2.02, -.07, -.06, 'ktblr', .6)]


def palm():
    out = [(BR, k.cyl((0, 0, 0), (0, .42, 0), .17, .24, n=9), .9), ('engine', k.cyl((0, .4, 0), (0, 1.15, 0), .035, n=5), .8)]
    for i in range(9):
        a = i * 2.4
        q, r = np.array([math.cos(a), 0, math.sin(a)]), .62 + .1 * (i % 3)
        s = np.array([-q[2], 0, q[0]]) * .07
        c0, c1, c2 = np.array([0, 1.1, 0]), q * r * .55 + [0, 1.62 - .05 * (i % 3), 0], q * r + [0, 1.2 - .06 * (i % 4), 0]
        out.append(('engine', (k.quads([c0 - s * .3, c1 - s], [c0 + s * .3, c1 + s], [c1 + s, c2 + s * .2], [c1 - s, c2 - s * .2])), 1.25))
    return out


def grand_piano(m=O):
    o = [(-.75, -.7), (.75, -.7), (.75, -.1), (.45, .35), (.2, .75), (-.3, .85), (-.75, .6)]
    P_, t = k.triangulate(o)
    g = k.plate(o, .72, 1.0)
    g = k.xf(g, rx=-math.pi / 2)
    out = [(m, g, .7), b(W, -.68, .68, .76, .8, .7, .9, 'bk', 1.0)]
    for x, z in ((-.6, .55), (.6, .55), (0, -.6)):
        out.append(b(m, x - .06, x + .06, 0, .73, z - .06, z + .06, 'btk', .7))
    out.append((m, k.quads([(-.75, 1.0, -.55)], [(.55, 1.0, -.65)], [(.35, 1.7, -.75)], [(-.7, 1.7, -.7)]), .8))
    return out


def upright_piano(m=O):
    return [b(m, -.75, .75, 0, 1.25, -.3, 0, 'bk', .85), b(m, -.75, .75, .62, .72, 0, .28, 'bk', .95), b(W, -.66, .66, .72, .745, .06, .26, 'bk', 1.0),
            b(m, -.7, -.62, 0, .62, .18, .26, 'btk', .8), b(m, .62, .7, 0, .62, .18, .26, 'btk', .8)]


def sideboard(w=1.8, m=O):
    return [b(m, -w / 2, w / 2, 0, .95, -.28, .22, 'bk', .95), b(m, -w / 2 - .04, w / 2 + .04, .95, 1.0, -.3, .26, 'bk', 1.15), b(m, -w / 2, w / 2, 1.0, 1.75, -.3, -.2, 'bk', .8),
            b(m, -w / 2 + .08, -.04, .12, .82, .22, .24, 'k', 1.15), b(m, .04, w / 2 - .08, .12, .82, .22, .24, 'k', 1.15)] + \
        [(BR, k.cyl((x, 1.0, 0), (x, 1.0 + h, 0), .08, .05, n=7, caps='1')) for x, h in ((-.6, .2), (-.3, .3), (.35, .24), (.62, .16))]


def bath_tub():
    return [b(W, -.82, .82, .16, .62, -.36, .36, 'k', .95), b(W, -.86, .86, .6, .66, -.4, .4, 'k', 1.0), b(S, -.7, .7, .655, .662, -.28, .28, 'bklrf', .9),
            (BR, k.tube([(.7, .66, 0), (.7, 1.0, 0), (.55, 1.05, 0)], .02, 5))] + [b(BR, x - .04, x + .04, 0, .16, .2, .28, 'btk') for x in (-.7, .7)]


def basin():
    return [b(W, -.28, .28, .68, .84, -.2, .22, 'k', 1.0), b(W, -.07, .07, 0, .68, -.15, .0, 'btk', .85), b(BR, -.2, .2, 1.1, 1.6, -.22, -.2, 'bk'),
            b(W, -.17, .17, 1.13, 1.57, -.2, -.198, 'bktlr', .7)]


def stall(m=W):
    return [b(m, -.42, -.38, .12, 1.95, -.7, .55, 'bk', .85), b(O, -.34, .34, .15, 1.85, .5, .55, 'bk', .95), b(BR, .2, .26, 1.0, 1.06, .55, .59, 'k')]


def range_cooker(w=3.0):
    out = [b('engine', -w / 2, w / 2, 0, .85, -.5, .5, 'bk', .75, 1.0), b(P, -w / 2 - .05, w / 2 + .05, .85, .92, -.55, .55, 'k', 1.0),
           b(P, -w / 2, w / 2, 2.0, 2.12, -.6, .55, 'k', .9)]
    n = max(2, int(w / .8))
    for i in range(n):
        x = -w / 2 + (i + .5) * w / n
        out += [b('boiler', x - .3, x + .3, .18, .68, .5, .53, 'k', 1.3), b(BR, x - .22, x + .22, .6, .63, .55, .58, 'k')]
        r = .16 + .05 * (i % 2)
        out.append((BR if i % 2 else P, k.cyl((x, .92, .1), (x, 1.2 + .06 * (i % 3), .1), r, n=11, caps='1'), 1.1))
    out.append(b(P, -w / 2, -w / 2 + .05, .92, 2.0, -.5, -.44, 'btk'))
    for i in range(int(w / .35)):
        x = -w / 2 + .25 + i * .35
        out.append((BR, k.cyl((x, 1.62, .35), (x, 1.78, .35), .1, n=8, caps='0'), .9))
    out.append(b(P, -w / 2, w / 2, 1.9, 1.93, .34, .36, 'k'))
    return out


def counter(w=2.0, m=O):
    return [b(m, -w / 2, w / 2, 0, .88, -.3, .3, 'bk', .85, 1.0), b(W, -w / 2 - .03, w / 2 + .03, .88, .94, -.33, .34, 'k', 1.0)]


def screen_door(m=O, h=2.0, w=.82, tone=1.0, glazed=False):
    out = [b(m, -w / 2 - .09, -w / 2, 0, h + .09, 0, .05, 'bk', tone * 1.1), b(m, w / 2, w / 2 + .09, 0, h + .09, 0, .05, 'bk', tone * 1.1), b(m, -w / 2, w / 2, h, h + .09, 0, .05, 'bk', tone * 1.1),
           (m, k.rect('z', .012, -w / 2, w / 2, 0, h, 1), tone * .72)]
    if glazed:
        out.append((W, k.rect('z', .02, -w / 2 + .12, w / 2 - .12, .95, h - .12, 1), .8))
    else:
        out.append((m, k.rect('z', .02, -w / 2 + .1, w / 2 - .1, 1.05, h - .12, 1), tone * .95))
    out += [(m, k.rect('z', .02, -w / 2 + .1, w / 2 - .1, .15, .92, 1), tone * .95), b(BR, w / 2 - .12, w / 2 - .06, .97, 1.03, .012, .06, 'k')]
    return out


def window(w=1.0, h=1.5, arched=True, m=O, tone=1.0, bars=3):
    """Leaded window: pale glass behind a frame."""
    n = 7
    if arched:
        a = np.linspace(0, math.pi, n)
        top = [(w / 2 * math.cos(t), h - w / 2 * .55 + w / 2 * .55 * math.sin(t)) for t in a]
    else:
        top = [(w / 2, h), (-w / 2, h)]
    o = [(-w / 2, 0), (w / 2, 0)] + top
    big = [(x * (1 + .16 / w), -.08 + (y + .0) * (1 + .16 / h)) for x, y in o]
    out = [(m, k.plate(big, 0, .05, skip='k'), tone), (W, k.plate(o, 0, .056, skip='ks'), .92)]
    for i in range(1, bars):
        x = -w / 2 + w * i / bars
        out.append((m, k.rect('z', .062, x - .015, x + .015, 0, h * .95, 1), tone * .8))
    for y in (h * .33, h * .64):
        out.append((m, k.rect('z', .062, -w / 2, w / 2, y - .012, y + .012, 1), tone * .8))
    return out


def picture(w=.8, h=.55):
    return [b(BR, -w / 2, w / 2, 0, h, 0, .03, 'k', .9), (O, k.rect('z', .034, -w / 2 + .06, w / 2 - .06, .06, h - .06, 1), 1.3)]


def column(h, r=.13, m=W, tone=1.0):
    return [(m, k.cyl((0, .28, 0), (0, h - .22, 0), r, r * .86, n=10, rings=3), tone), b(m, -r * 1.35, r * 1.35, 0, .28, -r * 1.35, r * 1.35, 'bk', tone * .95),
            b(m, -r * 1.5, r * 1.5, h - .22, h, -r * 1.5, r * 1.5, 'tk', tone)]


def fan(tone=1.0):
    """Electric sirocco fan: scroll casing, motor and trunk."""
    t = np.linspace(0, 1.55 * math.pi, 13)
    o = [((.62 + .32 * a / 4.9) * math.cos(-a + math.pi * .5), 1.0 + (.62 + .32 * a / 4.9) * math.sin(-a + math.pi * .5)) for a in t]
    o += [(-1.05, 1.9), (-.45, 1.9)]
    return [('engine', k.plate(o, -.35, .35, skip='k'), tone * 1.1), ('boiler', k.lathe((0, 1.0, .35), (0, 0, 1), [(.42, .0), (.42, .06), (.34, .06), (.34, .01), (0, .01)], 14), .9),
            b('pipe', -1.05, -.45, 1.9, 2.42, -.33, .33, 'tbk', 1.0), (P, k.cyl((.0, 1.0, .02), (.0, 1.0, .6), .2, n=10, caps='1'), 1.1),
            b('engine', -.5, .5, 0, .3, -.3, .3, 'bk', .8)]


def carcass():
    prof = [(.05, 0), (.15, .12), (.2, .5), (.17, .9), (.09, 1.2), (.04, 1.35)]
    return [(W, k.lathe((0, 0, 0), (0, 1, 0), prof, 6, crease=False), .8), ('cargo', k.rect('z', .2, -.05, .05, .15, 1.0, 1), .9)]


def windlass():
    """Anchor windlass gear: engine, worm wheel and cable-lifter shafts."""
    out = [b('engine', -1.9, 1.9, 0, .35, -1.0, 1.0, 'bk', .85, 1.2)]
    for x in (-1.35, 1.35):
        out += [('engine', k.lathe((x - .16, 1.35, 0), (1, 0, 0), [(.2, 0), (.95, 0), (.95, .32), (.2, .32)], 20), 1.0),
                b('engine', x - .5, x - .35, .35, 1.55, -.4, .4, 'bk', .9), b('engine', x + .35, x + .5, .35, 1.55, -.4, .4, 'bk', .9),
                (P, k.cyl((x, .4, 0), (x, 2.75, 0), .13, n=8), 1.1)]
    out += [(P, k.cyl((-1.9, 1.35, 0), (1.9, 1.35, 0), .13, n=9, caps='01'), 1.15), ('engine', k.cyl((-.55, .35, .3), (-.55, 1.5, .3), .3, n=12, caps='1'), 1.0),
            ('engine', k.cyl((.55, .35, .3), (.55, 1.5, .3), .3, n=12, caps='1'), 1.0), (BR, k.cyl((0, .9, .7), (0, .9, .78), .22, n=12, caps='1'))]
    return out


def steering_gear():
    """Wilson-Pirrie quadrant tiller with its steam engine."""
    a = np.linspace(-.62, .62, 9)
    rim = [(2.6 * math.cos(t), 2.6 * math.sin(t)) for t in a]
    o = rim + [(2.2 * math.cos(t), 2.2 * math.sin(t)) for t in a[::-1]]
    q = k.xf(k.plate(o, 0, .3), rx=-math.pi / 2)
    out = [('engine', k.xf(q, (-2.0, 1.05, -1.6)), 1.1), ('engine', k.cyl((-2.0, .0, -1.6), (-2.0, 1.75, -1.6), .32, n=12, caps='1'), 1.0)]
    for t in (-.6, 0, .6):
        out.append(('engine', k.beam((-2.0, 1.2, -1.6), (-2.0 + 2.3 * math.cos(t), 1.2, -1.6 - 2.3 * math.sin(t)), .28, .26), 1.0))
    out += [b('engine', .55, 2.4, 0, .5, -2.3, -.7, 'bk', .85), ('engine', k.cyl((1.1, .5, -1.2), (1.1, 1.75, -1.2), .3, n=11, caps='1')), ('engine', k.cyl((1.9, .5, -1.2), (1.9, 1.75, -1.2), .3, n=11, caps='1')),
            (P, k.lathe((2.45, .9, -1.4), (1, 0, 0), [(.45, 0), (.6, 0), (.6, .12), (.45, .12), (.45, 0)], 14), 1.1), (P, k.cyl((.7, .9, -1.4), (2.5, .9, -1.4), .08, n=7), 1.1)]
    return out


def ships_wheel():
    out = [b(O, -.16, .16, 0, 1.0, -.16, .16, 'bk', .8), (BR, k.cyl((-.05, 1.15, 0), (.2, 1.15, 0), .14, n=10, caps='01')),
           (O, k.lathe((-.24, 1.15, 0), (1, 0, 0), [(.42, 0), (.5, 0), (.5, .06), (.42, .06), (.42, 0)], 18), 1.0)]
    for a in np.linspace(0, math.pi, 5)[:-1]:
        d = np.array([0, math.sin(a), math.cos(a)]) * .62
        out.append((O, k.beam(np.array([-.21, 1.15, 0]) - d, np.array([-.21, 1.15, 0]) + d, .035, .035), 1.0))
    return out


def telegraph():
    return [(BR, k.cyl((0, 0, 0), (0, .95, 0), .07, n=7)), (BR, k.cyl((-.07, 1.15, 0), (.07, 1.15, 0), .22, n=14, caps='01')), (BR, k.cyl((0, 0, 0), (0, .06, 0), .17, n=9, caps='1')),
            (W, k.cyl((-.078, 1.15, 0), (.078, 1.15, 0), .17, n=12, caps='01'), .9)]


def wireless():
    return [b(O, -1.1, 1.1, .72, .78, -.35, .35, 'k', 1.0), b(O, -1.05, -.98, 0, .72, .25, .32, 'btk', .8), b(O, .98, 1.05, 0, .72, .25, .32, 'btk', .8),
            (BR, k.cyl((-.7, 1.0, 0), (-.05, 1.0, 0), .15, n=11, caps='01')), b(O, -.8, .05, .78, .86, -.2, .2, 'k', .7), b('boiler', .2, .85, .78, 1.2, -.3, 0, 'bk', 1.4),
            b(BR, .28, .4, .84, .96, 0, .03, 'k'), b(BR, .62, .74, .84, .96, 0, .03, 'k'), b(BR, .3, .42, .78, .83, .14, .28, 'k'), b(O, -.95, .95, 1.55, 1.6, -.35, -.05, 'k', 1.0)]


def switchgear(w=1.4):
    out = [b(W, -w / 2, w / 2, .3, 1.9, -.1, 0, 'bk', .6)]
    for i in range(int(w / .28)):
        for y in (.75, 1.2, 1.6):
            out.append((BR, k.box(-w / 2 + .1 + i * .28, -w / 2 + .24 + i * .28, y, y + .14, 0, .03, 'k')))
    return out
