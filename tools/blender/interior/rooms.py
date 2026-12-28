"""Rooms along the centreline: walls, panelling, lamps and furniture by kind.

Which rooms stood where follows the 1911 deck plans. What stands in them is
ILLUSTRATIVE: the right sort of furniture for each class, not an inventory.
"""
import math

import numpy as np

from . import furniture as f
from . import kit as k
from . import plan as p
from .cargo import bale, barrel, crate, trunk
from .plan import dy, under
from .shell import cut_rect, inner

STYLE = {}                 # kind -> (wall, trim, tone, stile spacing)
for kinds, wall, trim, tone, step in (                             # 'cargo' is the pale brown that stands for oak
    ('stateroom officer reading reception dining1', 'int_white', 'int_white', .88, 1.25),
    ('restaurant lounge smoke2 dining2 stairhall stair2', 'cargo', 'cargo', .92, 1.3),
    ('smoke1 bridge', 'cargo', 'int_wood', .85, 1.3),
    ('library stairE lobby2 marconi barber saloon3 hospital', 'int_white', 'int_wood', .82, 1.6),
    ('cabin2 cabin3 dining3 stair3 openspace lobby3 openberth smoke3', 'int_white', 'int_white', .74, 1.1),
    ('bath lav pantry galley linen squash provision', 'int_white', 'int_white', .9, 0),
    ('dorm mess store windlass steering fan mailroom', 'int_wall', 'int_wall', .95, 0),
):
    for q in kinds.split():
        STYLE[q] = (wall, trim, tone, step)
NODE = {'engine': 'machinery', 'boiler': 'machinery', 'pipe': 'machinery', 'coal': 'machinery', 'cargo': 'cargo'}
IN, OUT = -math.pi / 2, math.pi / 2       # turn something that faces +x towards, or away from, the viewer
GRAND = ('lounge', 'smoke1', 'dining1', 'reception', 'restaurant', 'reading', 'stairhall')


class Room:
    def __init__(self, M, r):
        self.M = M
        self.deck, self.x0, self.x1, self.kind, d, self.name = r
        self.up = 'E' if self.kind == 'squash' else p.above(self.deck)
        self.xm, self.w = (self.x0 + self.x1) / 2, self.x1 - self.x0
        self.y = float(dy(self.deck, self.xm))
        self.wide = float(min(inner(self.x0, self.y + .4), inner(self.x1, self.y + .4)))
        self.full = d == 0
        self.d = self.wide - .12 if d == 0 else min(d, self.wide - .12)
        # In the ends of the ship the plating itself is the back wall.
        self.bare = d == 0 and self.kind in ('store', 'windlass', 'dorm', 'steering') and abs(inner(self.x0, self.y + .4) - inner(self.x1, self.y + .4)) > .9
        if self.bare:
            self.d = float(inner(self.xm, self.y + .4)) - .12
        self.h = self.top(self.xm) - self.y

    def floor(self, x):
        return float(dy(self.deck, x))

    def top(self, x):
        t = float(under(self.up, x))
        if self.deck == 'A':
            for a, b, h in p.RAISED:
                if a <= x <= b:
                    return t + h
        return t

    def put(self, item, x, z, ry=0.0, up=0.0, val=1.0, y=None):
        """Stand something on the floor, unless the ship's side is in the way."""
        y = (self.floor(x) if y is None else y) + up
        if -z + .25 > inner(x, y + .2):
            return
        for m in item:
            self.M.add(NODE.get(m[0], 'rooms'), m[0], k.xf(m[1], (x, y, z), ry), val * (m[2] if len(m) > 2 else 1.0))

    def wall(self, mat, g, tone=1.0):
        self.M.add('rooms', mat, g, tone)

    def add(self, mat, g, tone=1.0):
        self.M.add(NODE.get(mat, 'rooms'), mat, g, tone)

    def lamp(self, x, z, power=1.0, drop=.28, show=True):
        y = self.top(x) - drop
        self.M.lamps.append((x, y, z, self.name, power))
        if show:
            self.add('brass', k.box(x - .025, x + .025, y + .1, y + drop, z - .025, z + .025, 'tbk'))
            self.add('int_white', k.lathe((x, y - .03, z), (0, 1, 0), [(0, 0), (.13, .07), (.04, .16)], 7, crease=False), 2.0)


def shell(r):
    M = r.M
    wall, trim, tone, step = STYLE[r.kind]
    z, x0, x1 = -r.d, r.x0 + .05, r.x1 - .05
    big = r.kind in GRAND
    seams = sorted({x0, x1} | {e for a, b, _ in p.RAISED if r.deck == 'A' for e in (a, b) if x0 < e < x1})
    for a, b in zip(seams[:-1], seams[1:]):
        e = 1e-3
        lo, hi = min(r.floor(a), r.floor(b)) - .02, max(r.top(a + e), r.top(b - e)) + .02
        if not r.bare:
            r.wall(wall, k.rect('z', z, a, b, lo, hi, 1, .7 if r.w < 8 else .85), tone)
    ym = r.floor((x0 + x1) / 2)
    if step and not r.bare:                                        # skirting, dado, cornice and stiles
        tilt = math.atan((r.floor(x1) - r.floor(x0)) / (x1 - x0))
        n = max(2, round((x1 - x0) / step))

        def strip(a, b, y0, y1, t, proud=.02, trim=trim):
            g = k.rect('z', z + proud, a - r.xm, b - r.xm, y0, y1, 1, 3.0)
            r.wall(trim, k.xf(g, (r.xm, ym, 0), rz=tilt), t)
        h = r.h
        strip(x0, x1, 0, .2, .72, .06)
        strip(x0, x1, .92, 1.0, 1.0, .07)
        strip(x0, x1, h - .2, h - .06, 1.0, .08)
        for i in range(n):
            a = x0 + (x1 - x0) * i / n
            b = x0 + (x1 - x0) * (i + 1) / n
            strip(a + .1, b - .1, .28, .84, min(1, tone * 1.1))
            strip(a + .1, b - .1, 1.08, h - .3, min(1, tone * 1.1), trim=wall)
            if big:
                strip(a + .2, b - .2, 1.18, h - .4, tone * .88, .025, wall)
        if big:
            for i in range(0, n + 1, 2):
                a = min(max(x0 + (x1 - x0) * i / n, x0 + .1), x1 - .1)
                y = r.floor(a)
                r.wall(trim, k.box(a - .09, a + .09, y, r.top(a), z, z + .09, 'kbt', 1.2), 1.1)
                r.wall(trim, k.box(a - .14, a + .14, r.top(a) - .3, r.top(a) - .12, z, z + .15, 'k'), 1.2)
    for x, s in ((x0, 1), (x1, -1)):
        lo, hi = r.floor(x), r.top(x)
        if r.bare:
            z = -max(.1, float(inner(x, lo + .4)) - .1)
        r.wall(wall, k.rect('x', x, z, 0, lo, hi, s, .85), tone)
        if step:
            for y0, y1, t, q in ((0, .2, .72, .02), (.92, 1.0, 1.0, .03), (hi - lo - .2, hi - lo - .06, 1.0, .04)):
                r.wall(trim, k.rect('x', x + s * q, z, 0, lo + y0, lo + y1, s, 2.0), t)
    for x in (r.x0, r.x1):
        key = (r.deck, round(x, 1))
        if key not in M.walls:
            M.walls.add(key)
            q = x + (.02 if x == r.x0 else -.02)
            cut_rect(M, x - .05, x + .05, r.floor(x), r.top(q), cell=1.6)


def door(r, side, z=-1.0, m=None, glazed=False):
    """In a cross wall: side −1 at the after end, +1 at the forward end."""
    m = m or ('int_wood' if STYLE[r.kind][1] == 'int_wood' or r.kind in ('stateroom', 'cabin2') else 'int_white')
    x = r.x1 - .06 if side > 0 else r.x0 + .06
    if r.d > -z + .5:
        r.put(f.screen_door(m, glazed=glazed), x, z, -side * math.pi / 2)


def back_door(r, x, m='int_wood', glazed=False):
    r.put(f.screen_door(m, glazed=glazed), x, -r.d + .1)


def carpet(r, tone=.75, m='int_wood', inset=.12):
    y0, y1 = r.floor(r.x0 + inset), r.floor(r.x1 - inset)
    a, b, z0, z1 = r.x0 + inset, r.x1 - inset, -r.d + inset, -.05
    n = max(1, int((b - a) / 2.2))
    for i in range(n):
        u, v = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        p0, p1 = (y0 + (y1 - y0) * i / n + .012, y0 + (y1 - y0) * (i + 1) / n + .012)
        for j in range(max(1, int(-z0 / 1.8))):
            m_ = max(1, int(-z0 / 1.8))
            q0, q1 = z0 + (z1 - z0) * j / m_, z0 + (z1 - z0) * (j + 1) / m_
            r.wall(m, k.quads((u, p0, q1), (v, p1, q1), (v, p1, q0), (u, p0, q0)), tone)


def set_table(r, x, z, w=1.35, d=.95, sides='bfaA', chair=None, lamp=True, item=None):
    """Table with chairs on the named sides: b(ack), f(ront), a(ft), A (forward)."""
    r.put(item or f.dining_table(w, d, lamp), x, z)
    c = chair or f.chair('int_wood', z > -5)
    n = max(1, int(w / .62))
    for i in range(n):
        q = x + (i - (n - 1) / 2) * w / n
        if 'b' in sides:
            r.put(c, q, z - d / 2 - .22, IN)
        if 'f' in sides and z + d / 2 + .5 < 0:
            r.put(c, q, z + d / 2 + .22, OUT)
    if 'a' in sides:
        r.put(c, x - w / 2 - .24, z)
    if 'A' in sides:
        r.put(c, x + w / 2 + .24, z, math.pi)


# ----------------------------------------------------------- first class

def stateroom(r):
    v = int(r.x0 * 10) % 3
    carpet(r, (.95, .7, .8)[v], ('int_wood', 'cargo', 'int_wood')[v], .35)
    s = 1 if v != 1 else -1
    a = r.x0 if s > 0 else r.x1
    b = r.x1 if s > 0 else r.x0
    turn = 0 if s > 0 else math.pi
    z = -r.d + .65
    r.put(f.brass_bed(), b - s * 1.2, z, turn)
    r.put(f.washstand(), a + s * .6, -r.d + .32)
    r.put(f.wardrobe(), a + s * 1.75, -r.d + .34)
    if r.w > 5:
        r.put(f.sofa(1.5), a + s * .5, -1.35, math.pi / 2 if s > 0 else -math.pi / 2)
        r.put(f.round_table(.36), a + s * 1.75, -.85)
        r.put(f.armchair(), a + s * 2.75, -.8, math.pi if s > 0 else 0)
        r.put(f.up(f.lamp_table(), .7), a + s * 1.75, -.85)
        r.put(f.desk(), b - s * .36, -1.75 + .2, -math.pi / 2 if s > 0 else math.pi / 2)
    else:
        r.put(f.armchair(), a + s * 1.1, -.8, 0 if s > 0 else math.pi)
    r.put(f.picture(), b - s * 1.2, -r.d + .12, up=1.45)
    door(r, -s, -.62 if r.w <= 5 else -2.5)


def officer(r):
    r.put(f.bunk(1.95, 1, h=.5), r.x1 - 1.1, -r.d + .42)
    r.put(f.wardrobe(.9), r.x0 + .6, -r.d + .34)
    r.put(f.desk(1.1), r.x0 + 1.9, -r.d + .36)
    r.put(f.chair(), r.x0 + 1.9, -r.d + 1.05, OUT)
    r.put(f.window(.7, .7, False, 'int_white', bars=2), r.x0 + 1.9, -r.d + .12, up=1.2)
    door(r, 1, -.8)
    if r.w > 5:
        r.put(f.washstand(), r.x0 + 3.1, -r.d + .32)


def bridge(r):
    r.put(f.ships_wheel(), 66.6, -.7)
    r.put(f.telegraph(), 66.4, -1.75)
    for x, z in ((69.6, -1.0), (69.6, -3.0)):
        r.put(f.telegraph(), x, z)
    r.put(f.sideboard(1.6), 65.0, -r.d + .32)
    r.put(f.window(1.0, 1.0, False), 66.4, -r.d + .12, up=1.05)
    r.put(f.window(1.0, .9, False), 65.0, -r.d + .12, up=1.75)
    r.add('brass', k.cyl((66.95, r.y, -.7), (66.95, r.y + 1.35, -.7), .13, .16, n=12, caps='1'))


def marconi(r):
    r.put(f.wireless(), r.x0 + 1.4, -r.d + .4)
    r.put(f.chair(), r.x0 + 1.4, -r.d + 1.1, OUT)
    r.put(f.switchgear(1.2), r.x1 - .8, -r.d + .13)
    r.put(f.bunk(1.9, 1), r.x1 - 1.05, -.9)
    for y in (1.9, 2.1):
        r.add('brass', k.cyl((r.x0 + .1, r.y + y, -r.d + .1), (r.x1 - .1, r.y + y, -r.d + .1), .015, n=4))


def lounge(r):
    carpet(r, .8, 'int_wood', 1.0)
    z = -r.d
    for x in (-10.1, .0):                                          # bay windows
        r.put(f.window(2.2, 2.0, True, bars=5), x, z + .14, up=.85, val=1)
    r.put(f.books(2.2, 2.3, rng=r.M.rng), -7.4, z + .24)
    r.put(f.books(2.2, 2.3, rng=r.M.rng), -2.6, z + .24)
    r.put(f.fireplace(), r.x1 - .3, -4.4, -math.pi / 2)
    r.put(f.sideboard(2.0), r.x0 + .36, -4.6, math.pi / 2)
    for i, x in enumerate((-10.4, -7.0, -3.5, -.1)):
        for j, zz in enumerate((-1.35, -4.2, -6.5)):
            r.put(f.round_table(.45), x, zz)
            r.put(f.up(f.lamp_table(), .7), x, zz)
            r.put(f.armchair(), x - .95, zz - .1, .15)
            r.put(f.armchair(), x + .95, zz - .1, math.pi - .15)
            if (i + j) % 2 and zz > -6:
                r.put(f.sofa(1.7), x, zz - 1.0)
    for x in (-8.7, -1.5):
        r.put(f.column(r.h, .13, 'cargo', 1.1), x, -5.4)
        r.put(f.palm(), x - .3, -7.3)
    chandelier(r, -5.05, -2.6, 1.5)


def chandelier(r, x, z, drop=1.2, s=1.0):
    y = r.top(x)
    r.add('brass', k.cyl((x, y - drop, z), (x, y, z), .025, n=5))
    for q, t in ((.55, 0.0), (.32, .28)):
        r.add('brass', k.lathe((x, y - drop + t, z), (0, 1, 0), [(q * s - .05, .04), (q * s, 0), (q * s + .02, .07), (q * s - .05, .04)], 14))
    for i in range(10):
        a = i * k.TAU / 10
        r.add('int_white', k.lathe((x + .52 * s * math.cos(a), y - drop + .05, z + .52 * s * math.sin(a)), (0, 1, 0), [(0, 0), (.06, .06), (.03, .14)], 6), 2.0)
    r.M.lamps.append((x, y - drop - .12, z, r.name, 1.8))


def reading(r):
    carpet(r, .8, 'cargo', 1.0)
    z = -r.d
    for x in (3.9, 9.6):
        r.put(f.window(2.3, 1.9, True, 'int_white', bars=5), x, z + .14, up=.9)
    r.put(f.fireplace('int_white', .95), r.x0 + .3, -4.2, math.pi / 2)
    for x in (4.1, 7.0, 10.6):
        for zz in (-1.4, -4.6):
            r.put(f.table(.95, .7), x, zz)
            r.put(f.up(f.lamp_table(), .75), x, zz)
            r.put(f.armchair('int_white', 'int_wood'), x - .95, zz)
            r.put(f.armchair('int_white', 'int_wood'), x + .95, zz, math.pi)
    r.put(f.sofa(1.8, 'int_white'), 6.8, z + .5)
    r.put(f.palm(), 11.9, z + .8)
    for x in (5.4, 9.0):
        r.put(f.column(r.h, .12), x, -3.2)


def smoke1(r):
    z = -r.d
    for x in (-64.3, -60.1):
        r.put(f.window(2.0, 2.0, True, bars=5, tone=1.2), x, z + .14, up=.8)
    r.put(f.fireplace(tone=1.3), r.x0 + .3, -3.6, math.pi / 2)
    for i, x in enumerate((-64.4, -61.7, -59.2)):
        for zz in (-1.3, -4.0, -6.3):
            r.put(f.table(.75, .75, .68, tone=1.25), x, zz)
            r.put(f.armchair(tone=1.15), x - .82, zz)
            r.put(f.armchair(tone=1.15), x + .82, zz, math.pi)
            if zz < -2:
                r.put(f.armchair(tone=1.15), x, zz - .8, IN)
    for x in (-63.0, -60.4):
        r.put(f.column(r.h, .12, 'int_wood', 1.3), x, -2.7)
        r.put(f.palm(), x, -7.2)


def dining1(r):
    z = -r.d
    for x in np.arange(-10.6, 12, 3.1):                            # leaded windows in pairs before the ports
        for q in (-.45, .45):
            r.put(f.window(.78, 1.55, True, 'int_white', bars=3), x + q, z + .14, up=.85)
    for i, x in enumerate(np.arange(-10.55, 11.8, 3.08)):
        for j, zz in enumerate((-1.25, -4.05, -6.8, -9.4)):
            if (i + j) % 2:
                set_table(r, x, zz, 1.35, .95, 'bfaA' if zz > -6 else 'bf')
            else:
                set_table(r, x, zz, 2.05, 1.0, 'bfaA' if zz > -6 else 'bf')
    for x in np.arange(-9.0, 12, 6.16):
        for zz in (-2.7, -8.1):
            r.put(f.column(r.h, .16), x, zz)
    r.put(f.sideboard(2.0), r.x1 - .36, -4.8, -math.pi / 2)
    r.put(f.sideboard(2.0), r.x0 + .36, -4.8, math.pi / 2)
    r.put(f.upright_piano(), r.x1 - .4, -8.3, -math.pi / 2)


def reception(r):
    carpet(r, .85, inset=1.0)
    z = -r.d
    for x in (25.5, 28.3, 33.0, 38.6):
        r.put(f.window(1.5, 1.6, True, 'int_white', bars=4), x, z + .14, up=.85)
    white = f.armchair('int_white', 'int_white', .85)
    for x, zz in ((25.2, -1.4), (28.2, -1.7), (25.6, -4.6), (28.8, -5.2), (32.5, -6.0), (36.2, -6.2), (39.6, -4.6), (39.4, -1.5), (34.4, -9.0), (28.0, -8.8)):
        r.put(f.round_table(.42), x, zz)
        r.put(white, x - .92, zz, .2)
        r.put(white, x + .92, zz, math.pi - .2)
        if zz < -3:
            r.put(white, x, zz - .9, IN)
    for x, zz in ((24.6, -.9), (30.2, -3.9), (35.6, -3.9), (40.9, -.7), (26.9, -7.2), (31.0, -8.2)):
        r.put(f.palm(), x, zz)
    r.put(f.grand_piano(), 38.0, -7.6, .4)
    for x in (26.9, 30.0, 35.0, 38.0):
        for zz in (-3.6, -7.4):
            r.put(f.column(r.h, .14), x, zz)


def stairhall(r):
    z = -r.d
    for x in np.linspace(r.x0 + 1.6, r.x1 - 1.6, max(2, int(r.w / 3.6))):
        if r.deck in ('boat', 'A'):
            r.put(f.window(1.4, 1.75, True, bars=4), x, z + .14, up=.8)
        else:
            r.put(f.picture(1.0, .8), x, z + .14, up=1.3)
    for x in (r.x0 + 1.3, r.x0 + 4.4):
        if not any(h[1] - .8 < x < h[2] + .8 for h in p.holes_in(r.deck)):
            r.put(f.sofa(1.7), x, z + .55)
            r.put(f.round_table(.4), x, -1.9)
            r.put(f.armchair(), x - .9, -1.8)
            r.put(f.armchair(), x + .9, -1.8, math.pi)
    if r.x1 > 38:
        r.put(f.sofa(1.5), r.x1 - 1.9, z + .55)
        r.put(f.armchair(), r.x1 - 1.2, -1.3, math.pi)
        r.put(f.palm(), r.x1 - .7, -2.6)
    r.put(f.palm(), r.x0 + .7, -.8)
    for x in (r.x0 + 2.9, 38.6 if r.x0 > 0 else -38.6):
        if x < r.x1 - .4:
            r.put(f.column(r.h, .14, 'cargo', 1.1), x, -3.6)


def restaurant(r):
    z = -r.d
    for x in np.arange(-66.6, -58, 2.0):
        r.put(f.window(1.5, 1.7, False, 'brass', .8, bars=3), x, z + .14, up=.7)
    for i, x in enumerate((-66.3, -63.9, -61.5, -59.2)):
        for j, zz in enumerate((-1.2, -3.6, -6.0, -8.4, -10.6)):
            set_table(r, x + .2 * (j % 2), zz, 1.05, .9, 'bfaA' if zz > -5 else 'bf')
    for x in (-65.1, -60.3):
        for zz in (-2.4, -7.2):
            r.put(f.column(r.h, .13, 'brass', .95), x, zz)
    r.put(f.sideboard(2.0), r.x1 - .36, -4.8, -math.pi / 2)


# ---------------------------------------------------- second and third class

def smoke2(r):
    for x in (-82.8, -79.6, -76.4):
        r.put(f.window(1.5, 1.4, True, bars=3), x, -r.d + .14, up=.95)
        for zz in (-1.3, -4.0):
            r.put(f.table(.8, .8, .7, tone=1.2), x, zz)
            r.put(f.chair(tone=1.2), x - .75, zz)
            r.put(f.chair(tone=1.2), x + .75, zz, math.pi)
            r.put(f.chair(tone=1.2), x, zz - .75, IN)
        r.put(f.sofa(2.2, tone=1.2), x, -r.d + .42)


def library(r):
    r.put(f.books(3.0, 2.2, 6, r.M.rng), -81.2, -r.d + .24)
    for x in (-86.4, -83.8, -78.8, -76.2):
        if abs(x + 81.2) > 2.2:
            r.put(f.window(1.4, 1.4, True, bars=3), x, -r.d + .14, up=.95)
        for zz in (-1.4, -4.5):
            r.put(f.table(1.0, .7, tone=1.2), x, zz)
            r.put(f.up(f.lamp_table(), .75), x, zz)
            r.put(f.chair(tone=1.25), x - .8, zz)
            r.put(f.chair(tone=1.25), x + .8, zz, math.pi)
    for x in (-85.1, -81.3, -77.5):
        r.put(f.column(r.h, .11, 'int_wood', 1.3), x, -3.0)


def dining2(r):
    z = -r.d
    for x in np.arange(-86.5, -66.5, 2.75):
        r.put(f.window(1.2, 1.2, True, bars=3), x, z + .14, up=1.05)
    for x in np.arange(-86.1, -74.4, 2.45).tolist() + [-68.0]:     # long tables athwartships, chairs fixed to the deck
        for z0, z1 in ((-.5, -3.6), (-4.9, -8.0), (-9.2, -11.4)):
            L, zm = z0 - z1, (z0 + z1) / 2
            r.put(f.dining_table(L, .8, False), x, zm, math.pi / 2)
            for q in np.arange(z1 + .35, z0, .68):
                c = f.chair(tone=1.15, full=zm > -3)
                r.put(c, x - .68, q)
                r.put(c, x + .68, q, math.pi)
    for x in (-84.9, -77.6):
        for zz in (-4.2, -8.6):
            r.put(f.column(r.h, .13, 'int_white', .9), x, zz)
    r.put(f.upright_piano(), r.x1 - .45, -5.0, -math.pi / 2)


def dining3(r):
    z = -r.d
    for x in (-5.2, -3.4, .4):
        for z0, z1 in ((-3.0, -6.2), (-7.0, -10.2)) if x > -3 else ((-.5, -3.4), (-4.2, -7.0), (-7.8, -10.4)):
            L, zm = z0 - z1, (z0 + z1) / 2
            r.put(f.dining_table(L, .7, False), x, zm, math.pi / 2)
            for q in np.arange(z1 + .3, z0, .62):
                r.put(f.chair(full=zm > -3), x - .6, q)
                r.put(f.chair(full=zm > -3), x + .6, q, math.pi)
    for x in (-5.0, -2.4, .2):
        r.put(f.picture(.9, .6), x, z + .14, up=1.35)
    r.put(f.column(r.h, .1), -4.3, -3.8)


def cabin2(r):
    s = 1 if int(r.x0 * 10) % 2 else -1
    a, b = (r.x0, r.x1) if s > 0 else (r.x1, r.x0)
    r.put(f.bunk(1.95, 2, 'int_wood', 1.25), b - s * 1.05, -r.d + .42)
    r.put(f.washstand(), a + s * .55, -r.d + .32)
    if r.w > 4:
        r.put(f.wardrobe(.85, 1.9, 'int_wood', 1.2), a + s * 1.55, -r.d + .33)
        r.put(f.sofa(1.5, 'int_wood', 1.1), a + s * .48, -1.25, s * math.pi / 2)
    r.put(f.bunk(1.8, 2, 'int_wood', 1.2, ends=True) if r.w > 4.6 else f.chair(), b - s * .5 if r.w > 4.6 else b - s * 1.2, -1.15, math.pi / 2 * -s if r.w > 4.6 else 0)
    door(r, -s, -.55)


def cabin3(r):
    r.put(f.bunk(1.9, 2, 'int_white', .85), r.x0 + 1.05, -r.d + .42)
    if r.w > 4.2:
        r.put(f.bunk(1.9, 2, 'int_white', .85), r.x1 - 1.05, -r.d + .42)
    r.put(f.basin(), r.xm, -r.d + .24)
    r.put(f.bunk(1.85, 2, 'int_white', .85, ends=True), r.x1 - .45, -1.05 if r.d > 2.2 else -.98, -math.pi / 2)
    r.put(f.bench(1.3, back=False), r.x0 + 1.1, -r.d + 1.35)
    r.put(trunk(.8, .4, .45), r.x0 + 1.7, -.6, .2)


def openberth(r):
    for x in np.arange(r.x0 + 1.15, r.x1 - .8, 2.25):
        for zz in (-1.1, -2.6, -4.1, -5.6):
            r.put(f.bunk(1.9, 2, 'int_wall', 1.0), x, zz, val=1.0)


def openspace(r):
    n = max(1, int(r.w / 2.6))
    for i in range(n):
        x = r.x0 + (i + .5) * r.w / n
        r.put(f.table(1.5, .7), x, -1.5)
        r.put(f.bench(1.5), x, -.85)
        r.put(f.bench(1.5), x, -2.15)
        r.put(f.bench(1.9, back=True), x, -4.2)
        r.put(f.table(1.5, .7), x, -5.6)
        r.put(f.bench(1.9, back=True), x, -6.6)
    if r.w > 6:
        r.put(f.upright_piano(), r.x1 - .5, -3.4, -math.pi / 2)


def lobby3(r):
    """The long working alleyway, Scotland Road, lay just to port of here."""
    back_door(r, r.xm, 'int_white')
    r.put(f.bench(1.8, back=True), r.x0 + 1.2, -2.0)
    for z in (-3.0, -3.25):
        r.add('int_wall', k.cyl((r.x0, r.y + r.h - .25, z), (r.x1, r.y + r.h - .25, z), .07, n=6, rings=4))


def smoke3(r):
    for x in (r.x0 + 1.4, r.x0 + 3.6, r.x0 + 5.6):
        r.put(f.table(1.2, .7), x, -1.3)
        r.put(f.bench(1.4, back=True), x, -2.0)
        r.put(f.chair(), x - .8, -1.3)
        r.put(f.chair(), x + .8, -1.3, math.pi)
        r.put(f.bench(1.6, back=True), x, -4.0)


# ------------------------------------------------------ crew and services

def dorm(r):
    z0 = -.7
    for x in np.arange(r.x0 + 1.15, r.x1 - .85, 2.15):
        inside = any(h[1] - 1.1 < x < h[2] + 1.1 and h[4] == 0 for h in p.holes_in(r.deck))
        for zz in ((-3.0, -4.6, -6.2) if inside else (z0, -2.3, -3.9, -5.5)):
            r.put(f.bunk(1.9, 2, 'int_wall', 1.1), x, zz)
        if not inside:
            r.put(f.bench(1.5), x, -1.5)


def mess(r):
    for x in np.arange(r.x0 + 1.2, r.x1 - .8, 2.3):
        for zz in (-1.3, -3.6):
            r.put(f.table(1.9, .75), x, zz)
            r.put(f.bench(1.9), x, zz + .65)
            r.put(f.bench(1.9), x, zz - .65)
    r.put(f.shelves(1.6, 1.0, 3, 'int_wall', 'int_white', r.M.rng, .3), r.xm, -r.d + .2, up=1.1)


def galley(r):
    if r.deck == 'C':
        r.put(f.range_cooker(3.2), r.xm - .3, -r.d + .62)
        r.put(f.counter(2.2), r.xm + 1.6, -1.2)
        r.put(f.shelves(1.8, 1.9, 5, 'int_wood', 'int_white', r.M.rng), r.x1 - 1.1, -r.d + .3)
        return
    for x in (-46.8, -42.4, -38.4):                                # ranges either side of the casing
        zz = -4.6
        r.put(f.range_cooker(3.0), x, zz)
        r.put(f.counter(2.6, 'int_white'), x, -2.4 if x < -38 else -6.4)
        r.put(f.counter(2.6, 'int_white'), x, -7.6)
        r.put(f.shelves(2.2, 1.9, 5, 'int_wood', 'brass', r.M.rng), x, -9.6)
    for x in (-47.4, -44.6, -41.8, -39.4):
        r.put([('brass', k.cyl((0, 0, 0), (0, .95, 0), .34, .36, n=12, caps='1'), 1.0), ('pipe', k.cyl((0, .95, 0), (0, 2.6, 0), .06, n=6))], x, -1.1)


def pantry(r):
    r.put(f.counter(r.w - 1.0, 'int_wood'), r.xm, -1.6)
    for x in np.arange(r.x0 + 1.0, r.x1 - .7, 1.75):
        r.put(f.shelves(1.6, 2.1, 6, 'int_wood', 'int_white', r.M.rng), x, -r.d + .26)
    r.put([('brass', k.cyl((0, 0, 0), (0, .55, 0), .2, n=10, caps='1'))], r.xm + .6, -1.6, up=.94)
    r.put([('brass', k.cyl((0, 0, 0), (0, .4, 0), .16, n=10, caps='1'))], r.xm - .2, -1.6, up=.94)


def hospital(r):
    for x in np.arange(r.x0 + 1.4, r.x1 - 1.0, 2.6):
        for zz in (-1.4, -r.d + .7):
            r.put([(('int_white' if m[0] == 'brass' else m[0]),) + tuple(m[1:]) for m in f.brass_bed()], x, zz)
    r.put(f.washstand(), r.xm, -r.d + .3)


def bath(r):
    r.put(f.bath_tub(), r.xm - .1, -r.d + .62)
    r.put(f.basin(), r.x0 + .55, -1.4, math.pi / 2)
    r.put(f.bench(.8, 'int_wood'), r.x1 - .7, -.9)


def lav(r):
    for x in np.arange(r.x0 + .65, r.x1 - .5, .95):
        r.put(f.stall(), x, -r.d + .95)
    r.put(f.basin(), r.x0 + .3, -1.0, math.pi / 2)
    for x in np.arange(r.x0 + 1.0, r.x1 - .7, 1.05):
        r.put(f.basin(), x, -.75, 0)


def linen(r):
    for x in np.arange(r.x0 + 1.0, r.x1 - .8, 1.85):
        r.put(f.shelves(1.75, 2.0, 6, 'int_wood', 'int_white', r.M.rng, .6), x, -r.d + .4)
        r.put(f.shelves(1.75, 1.0, 3, 'int_wood', 'int_white', r.M.rng, .6), x, -1.3)


def barber(r):
    r.put(f.armchair(), r.xm, -1.4, IN)
    r.put(f.shelves(1.9, 2.0, 6, 'int_wood', 'brass', r.M.rng), r.xm, -r.d + .3)


def saloon3(r):
    for x in np.arange(r.x0 + 1.5, r.x1 - 1.0, 2.5):
        for zz in (-1.3, -3.7):
            set_table(r, x, zz, 1.7, .8, 'bf', lamp=False)


def store(r):
    rng = r.M.rng
    x = r.x0 + .5
    z = -min(1.1, r.d * .5)
    while x < r.x1 - .8 and r.d > 1.3:
        q = rng.integers(5)
        blocked = any(h[1] - .5 < x < h[2] + .5 for h in p.holes_in(r.deck))
        if not blocked:
            if q == 0:
                r.put(barrel(), x, z, val=.9); r.put(barrel(), x + .75, z - .1, val=.8)
            elif q == 1:
                r.put(crate(1.0, .8, .8), x + .3, z)
                r.put(crate(.8, .6, .7), x + .3, z, .1, .8)
            elif q == 2:                                           # coiled rope
                for j in range(4):
                    g = k.lathe((0, .06 + j * .11, 0), (0, 1, 0), [(.22, -.05), (.46 - .02 * j, -.05), (.5 - .02 * j, 0), (.46 - .02 * j, .06), (.22, .06)], 12)
                    r.put([('cargo', g, 1.25 - .15 * (j % 2))], x + .3, z)
            elif q == 3:
                r.put(bale(), x + .4, z)
            else:
                r.put(barrel(.38, 1.0, True), x + .3, z)
        x += rng.uniform(1.2, 1.6)
    if r.d > 1.6:
        for x in np.arange(r.x0 + 1.1, r.x1 - .8, 2.3):
            r.put(f.shelves(1.9, min(2.0, r.h - .3), 4, 'int_wood', 'cargo', rng, wide=1.8), x, -(r.d - .3) if not r.full else -min(r.d - .5, 3.2))


def provision(r):
    rng = r.M.rng
    y = r.top(r.xm)
    if r.x0 > -76:                                                 # meat hung from rails
        for zz in (-1.0, -2.1, -3.2, -4.4):
            r.add('pipe', k.cyl((r.x0 + .3, y - .3, zz), (r.x1 - .3, y - .3, zz), .035, n=5))
            for x in np.arange(r.x0 + .6, r.x1 - .4, .62):
                if rng.random() < .85:
                    r.put(f.carcass(), x + rng.uniform(-.08, .08), zz, rng.uniform(0, 6), y=y - 1.72, val=rng.uniform(.75, 1))
        return
    for x in np.arange(r.x0 + 1.1, r.x1 - .8, 1.95):
        r.put(f.shelves(1.8, 1.9, 5, 'int_wood', 'cargo', rng, .6), x, -2.6)
        r.put(crate(1.1, .8, .8), x, -1.0)
        r.put(crate(.9, .6, .7) if rng.random() < .5 else barrel(), x, -1.0, .1, .8)


def fan(r):
    n = max(1, int(r.w / 2.9))
    for i in range(n):
        r.put(f.fan(), r.x0 + (i + .5) * r.w / n + .2, -1.4)


def squash(r):
    y0, y1 = r.floor(r.x0), r.floor(r.x1)
    carpet(r, 1.25, 'int_wood', .06)
    z = -r.d + .02
    for y, h in ((1.0, .08), (3.6, .08)):
        r.add('int_wood', k.rect('z', z, r.x0 + .1, r.x1 - .1, r.y + y, r.y + y + h, 1, 2.0), .8)
    r.add('int_wood', k.rect('x', r.x1 - .07, -r.d, 0, y1 + .55, y1 + .63, -1, 1.5), .9)
    r.add('int_wood', k.rect('x', r.x1 - .07, -r.d, 0, y1 + 2.4, y1 + 2.48, -1, 1.5), .9)
    for x in (r.x0 + 3.4,):
        r.add('int_wall', k.rect('y', r.floor(x) + .03, x, x + .06, -r.d, 0, 1, 1.5), .5)
    y = float(dy('F', r.x0 + .8))                                  # spectators' gallery at the after end
    r.add('int_wood', k.box(r.x0 + .06, r.x0 + 1.3, y - .14, y, -r.d, 0, 'f'), 1.0)
    cut_rect(r.M, r.x0 + .06, r.x0 + 1.3, y - .14, y)
    r.add('int_wood', k.box(r.x0 + 1.26, r.x0 + 1.32, y, y + 1.0, -r.d, -.02, 'b'), 1.1)


def windlass(r):
    r.put(f.windlass(), r.x1 - 6.6, -1.75)
    r.put(f.windlass(), r.x1 - 2.4, -1.4, val=.9)
    for x in (r.x1 - 7.95, r.x1 - 5.25):                           # cables going down to the locker
        for i in range(14):
            r.put([('pipe', k.lathe((0, 0, 0), (1, 0, 0) if i % 2 else (0, 0, 1), [(.07, -.03), (.13, -.03), (.13, .03), (.07, .03), (.07, -.03)], 8), .9)], x, -.65, up=.1 + .17 * i)


def steering(r):
    r.put(f.steering_gear(), -127.0, .0)
    r.put(f.bench(1.4), r.x1 - 1.4, -3.0)
    for x in (r.x1 - 1.1,):
        r.put(barrel(), x, -1.0)


def mailroom(r):
    r.put(f.shelves(1.5, 1.9, 6, 'int_wood', 'int_white', r.M.rng, .4), r.xm, -r.d + .3)


def lobby2(r):
    back_door(r, r.xm, glazed=True)
    r.put(f.sofa(1.5), r.x0 + 1.0, -r.d + .5)
    r.put(f.palm(), r.x1 - .5, -r.d + .7)


def stairs_(r):
    if r.x1 - r.x0 > 5:
        back_door(r, r.x0 + .8, 'int_white' if r.kind == 'stair3' else 'int_wood')


KINDS = dict(stateroom=stateroom, officer=officer, bridge=bridge, marconi=marconi, lounge=lounge, reading=reading, smoke1=smoke1, dining1=dining1,
             reception=reception, stairhall=stairhall, restaurant=restaurant, smoke2=smoke2, library=library, dining2=dining2, dining3=dining3, cabin2=cabin2,
             cabin3=cabin3, openberth=openberth, openspace=openspace, lobby3=lobby3, smoke3=smoke3, dorm=dorm, mess=mess, galley=galley, pantry=pantry,
             hospital=hospital, bath=bath, lav=lav, linen=linen, barber=barber, saloon3=saloon3, store=store, provision=provision, fan=fan, squash=squash,
             windlass=windlass, steering=steering, mailroom=mailroom, lobby2=lobby2, stairE=stairs_, stair2=stairs_, stair3=stairs_)
DIM = {'store': .45, 'provision': .5, 'fan': .55, 'mailroom': .7, 'dorm': .6, 'mess': .7, 'windlass': .6, 'steering': .6, 'openberth': .6, 'cabin3': .7,
       'stair3': .7, 'openspace': .75, 'linen': .6, 'lav': .7, 'bath': .7}


def lamps(r):
    power = DIM.get(r.kind, 1.0)
    big = r.d > 4.5
    nx = max(1, round(r.w / (3.4 if big else 3.6)))
    zs = [-min(1.3, r.d * .42)] if not big else np.arange(-1.5, -min(r.d, 9.5), -3.1)
    holes = [h for h in p.holes_in(r.up) if h[4] == 0] if r.up in p.ORDER else []
    for i in range(nx):
        x = r.x0 + (i + .5) * r.w / nx
        for z in zs:
            if any(h[1] - .2 < x < h[2] + .2 and z > h[3] - .2 for h in holes if not h[0].startswith('raised')):
                r.M.lamps.append((x, r.top(x) - .4, max(h[3] for h in holes) - .5, r.name, power * .7))
                continue
            r.lamp(x, float(z), power, .34 if r.h > 2.4 else .24, z > -5)


def build(M):
    M.walls = set()
    for spec in p.ROOMS:
        r = Room(M, spec)
        if r.d < .5:
            continue
        shell(r)
        KINDS[r.kind](r)
        lamps(r)
