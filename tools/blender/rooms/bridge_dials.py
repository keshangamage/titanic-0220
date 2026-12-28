"""Draws the dials, cards and flag colours of the bridge: python3 tools/blender/rooms/bridge_dials.py [outdir]

Needs Pillow and NumPy. Lettering and layout are redrawn from the published studies of the originals listed in
docs/research/room-bridge.md; nothing is copied from them. The font is the project's Libre Franklin (SIL OFL).
Writes three pictures next to this script. bridge.py finds each dial through TILES.
"""
import math
import sys
from pathlib import Path

import numpy as np

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:                                    # inside Blender, which only wants TILES
    Image = ImageDraw = ImageFont = None

HERE = Path(__file__).resolve().parent
FONT = HERE.parents[2] / 'node_modules/@fontsource-variable/libre-franklin/files/libre-franklin-latin-wght-normal.woff2'
SERIF = HERE.parents[2] / 'node_modules/@fontsource/libre-caslon-text/files/libre-caslon-text-latin-400-normal.woff2'
SS = 3                                                 # drawn three times as large, then reduced
BLACK, WHITE, RED, GREEN = '#0b0b0c', '#ece7d9', '#b3271b', '#1d6b3a'
CREAM, INK = '#e8e1cd', '#15140f'

# name: (picture, x0, y0, x1, y1) in parts of the picture, from the top left
TILES = {
    'main_port': ('a', 0, 0, .5, .5), 'main_stbd': ('a', .5, 0, 1, .5),
    'dock_port': ('a', 0, .5, .5, 1), 'dock_stbd': ('a', .5, .5, 1, 1),
    'man_port': ('b', 0, 0, .5, .5), 'man_stbd': ('b', .5, 0, 1, .5), 'compass': ('b', 0, .5, .5, 1),
    'tell': ('b', .5, .5, .75, .75), 'clock': ('b', .75, .5, 1, .75), 'list': ('b', .5, .75, .75, 1), 'whistle': ('b', .75, .75, 1, 1),
    'helm': ('c', 0, 0, .5, .5), 'course': ('c', .5, 0, 1, .25), 'gauge': ('c', .5, .25, .75, .5),
    'log': ('c', 0, .5, .5, 1), 'flags': ('c', .5, .5, 1, 1),
}


def font(px, weight=600, path=FONT):
    f = ImageFont.truetype(str(path), px)
    if path == FONT:
        f.set_variation_by_axes([weight])
    return f


def word(text, weight=600, px=160):
    """A word as a tight grey picture, 0 to 1."""
    f = font(px, weight)
    x0, y0, x1, y1 = f.getbbox(text)
    top, foot = f.getbbox('H')[1], f.getbbox('H')[3]
    im = Image.new('L', (x1 - x0 + 4, foot - top + 4), 0)
    ImageDraw.Draw(im).text((2 - x0, 2 - top), text, fill=255, font=f)
    return np.asarray(im, np.float32) / 255


class Dial:
    """A round face. Angles in degrees clockwise from the top, radii as parts of the face."""

    def __init__(self, px, ground=BLACK, edge=None):
        self.n = n = px * SS
        self.im = Image.new('RGB', (n, n), edge or ground)
        self.d = ImageDraw.Draw(self.im)
        self.d.ellipse([0, 0, n - 1, n - 1], fill=ground)
        y, x = np.mgrid[0:n, 0:n].astype(np.float32)
        x, y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
        self.r, self.a = np.hypot(x, y), np.degrees(np.arctan2(x, y))

    def at(self, r, a):
        q = math.radians(a)
        return (self.n / 2 * (1 + r * math.sin(q)), self.n / 2 * (1 - r * math.cos(q)))

    def line(self, r0, r1, a, w, col):
        self.d.line([self.at(r0, a), self.at(r1, a)], fill=col, width=max(1, round(w * self.n / 2)))

    def ring(self, r, w, col, a0=0, a1=360):
        k = self.n / 2 * (1 - r)
        b = [k, k, self.n - k, self.n - k]
        w = max(1, round(w * self.n / 2))
        if a1 - a0 >= 360:
            self.d.ellipse(b, outline=col, width=w)
        else:
            self.d.arc(b, a0 - 90, a1 - 90, fill=col, width=w)

    def disc(self, r, col):
        k = self.n / 2 * (1 - r)
        self.d.ellipse([k, k, self.n - k, self.n - k], fill=col)

    def wedge(self, r, a0, a1, col):
        k = self.n / 2 * (1 - r)
        self.d.pieslice([k, k, self.n - k, self.n - k], a0 - 90, a1 - 90, fill=col)

    def bend(self, text, r0, r1, a0, a1, col, weight=600, inward=False, wide=None):
        """Sets a word in the ring r0-r1 between two angles, the letters stretched to fill it as a sign-writer did.
        inward: feet of the letters to the outside, for words along the foot of a dial. wide: no wider than so many times its height."""
        w = word(text, weight)
        mid = (a0 + a1) / 2
        span = a1 - a0
        if wide:
            span = min(span, math.degrees((r1 - r0) * w.shape[1] / w.shape[0] * wide / ((r0 + r1) / 2)))
        d = (self.a - mid + 180) % 360 - 180
        u, v = d / span + .5, (self.r - r0) / (r1 - r0)
        if inward:
            u, v = 1 - u, 1 - v
        m = (u > 0) & (u < 1) & (v > 0) & (v < 1)
        px = np.clip((u[m] * w.shape[1]).astype(int), 0, w.shape[1] - 1)
        py = np.clip(((1 - v[m]) * w.shape[0]).astype(int), 0, w.shape[0] - 1)
        k = w[py, px][:, None]
        arr = np.asarray(self.im).astype(np.float32)
        c = np.array([int(col[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
        arr[m] = arr[m] * (1 - k) + c * k
        self.im = Image.fromarray(arr.astype(np.uint8))
        self.d = ImageDraw.Draw(self.im)

    def words(self, text, r, a, px, col, weight=600, path=FONT):
        """Upright lettering centred on a point."""
        self.d.text(self.at(r, a), text, fill=col, font=font(round(px * self.n / 2), weight, path), anchor='mm')

    def done(self, px):
        return self.im.resize((px, px), Image.LANCZOS)


def maker(d, col, r=.62, k=1.0):
    d.bend('J.W.RAY & Co', r - .20 * k, r - .11 * k, 160, 200, col, 500, inward=True, wide=.95)
    d.words('PATENTEES', r - .02 * k, 180, .055 * k, col, 500)
    d.bend('17 SOUTH CASTLE St', r + .035 * k, r + .095 * k, 158, 202, col, 500, inward=True, wide=1.05)
    d.bend('LIVERPOOL', r + .13 * k, r + .215 * k, 155, 205, col, 500, inward=True, wide=1.35)


def orders(px, right, left):
    """Main and emergency engine telegraph. right, left: AHEAD or ASTERN for each half."""
    d, W = Dial(px), 304 / 11
    a = W / 2
    for k in range(6):
        for s in (1, -1):
            d.line(.62, .965, s * (a + k * W), .013, WHITE)
    d.line(0, .965, 152, .013, WHITE)
    d.line(0, .965, -152, .013, WHITE)
    d.ring(.965, .012, WHITE)
    d.ring(.62, .012, WHITE, -152, 152)
    d.ring(.50, .010, WHITE, a, 152)
    d.ring(.50, .010, WHITE, 208, 360 - a)
    d.line(.50, .62, a, .012, WHITE)
    d.line(.50, .62, -a, .012, WHITE)
    d.bend('STOP', .655, .935, -a + 2, a - 2, WHITE, 640)
    for s in (1, -1):
        for k, w in enumerate((('STAND', 'BY'), ('DEAD', 'SLOW'), ('SLOW',), ('HALF',), ('FULL',)), 1):
            lo, hi = s * k * W - a + 2.2, s * k * W + a - 2.2
            if len(w) == 2:
                d.bend(w[0], .81, .935, lo, hi, WHITE, 600)
                d.bend(w[1], .65, .775, lo + (4 if w[1] == 'BY' else 0), hi - (4 if w[1] == 'BY' else 0), WHITE, 600)
            else:
                d.bend(w[0], .655, .935, lo + .6, hi - .6, WHITE, 640)
    for s, w in ((1, right), (-1, left)):
        n = len(w)
        for i, ch in enumerate(w):                       # widely spaced letters along the inner arc
            q = s * 82 + (i - (n - 1) / 2) * (92 / (n - 1))
            d.bend(ch, .525, .595, q - 4, q + 4, WHITE, 520, wide=1.15)
    maker(d, WHITE)
    return d.done(px)


def docking(px, words, steering):
    d, W = Dial(px), 34.9
    r0 = .60
    for k in range(8):
        d.line(r0, .965, -3.5 * W + k * W, .013, WHITE)
    d.line(0, .965, 122, .013, WHITE)
    d.line(0, .965, -122, .013, WHITE)
    d.ring(.965, .012, WHITE)
    d.ring(r0, .012, WHITE, -122, 122)
    for k, w in enumerate(words):
        c, rows = (k - 3) * W, w.split('|')
        h = (.945 - r0 - .03) / len(rows)
        for i, t in enumerate(rows):
            top = .945 - i * h
            pad = 2.4 if len(t) > 3 else 5
            d.bend(t, top - h + .022, top - .008, c - W / 2 + pad, c + W / 2 - pad, WHITE, 560, wide=1.7)
    if steering:                                          # the ring for steering from the after bridge
        d.ring(.475, .010, WHITE, -122, 122)
        d.ring(.40, .008, WHITE, -122, 122)
        for k, t in enumerate(('HARD', 'PORT', 'STEADY', 'COURSE', 'STEADY', 'STARBD', 'HARD')):
            c = (k - 3) * W
            d.bend(t, .50, .575, c - W / 2 + 3, c + W / 2 - 3, WHITE, 520, wide=1.25)
            if k:
                d.line(.475, r0, c - W / 2, .010, WHITE)
        for k in range(-8, 9):
            q = k * 14.4
            d.line(.40, .425, q, .008, WHITE)
            if k % 2 == 0:
                d.bend(str(abs(k) * 5), .432, .468, q - 5, q + 5, WHITE, 520, wide=1.2)
        d.wedge(.36, -116, -4, GREEN)
        d.wedge(.36, 4, 116, RED)
    maker(d, WHITE)
    return d.done(px)


def manoeuvre(px, right, left):
    d, W = Dial(px), 28.0
    for k in range(6):
        d.line(.62, .965, -70 + k * W, .013, RED)
    d.line(0, .965, 70, .013, RED)
    d.line(0, .965, -70, .013, RED)
    d.ring(.965, .012, RED, -70, 70)
    d.ring(.62, .012, RED, -70, 70)
    d.ring(.50, .010, RED, 14, 70)
    d.ring(.50, .010, RED, 290, 346)
    d.line(.50, .62, 14, .012, RED)
    d.line(.50, .62, -14, .012, RED)
    for k, t in enumerate(('FULL', 'SLOW', 'STOP', 'SLOW', 'FULL')):
        c = (k - 2) * W
        d.bend(t, .655, .935, c - W / 2 + 2.4, c + W / 2 - 2.4, RED, 640)
    d.bend(right, .525, .595, 20, 66, RED, 520, wide=1.6)
    d.bend(left, .525, .595, -66, -20, RED, 520, wide=1.6)
    maker(d, RED)
    return d.done(px)


def telltale(px):
    d = Dial(px)
    d.ring(.95, .02, WHITE)
    d.ring(.60, .02, WHITE)
    for a in (72, 108, 252, 288, 0, 180):
        d.line(.60, .95, a, .02, WHITE)
    for a0, a1, t, inward in ((292, 356, 'AHEAD', False), (4, 68, 'AHEAD', False), (112, 176, 'ASTERN', True), (184, 248, 'ASTERN', True)):
        d.bend(t, .65, .90, a0, a1, WHITE, 600, inward=inward)
    d.bend('STOP', .65, .90, 75, 105, WHITE, 600)
    d.bend('STOP', .65, .90, 255, 285, WHITE, 600)
    d.wedge(.58, 258, 282, RED)
    d.wedge(.58, 78, 102, GREEN)
    d.disc(.2, BLACK)
    d.words('J.W.RAY & Co', .36, 0, .13, WHITE, 500)
    d.words('LIVERPOOL', .36, 180, .13, WHITE, 500)
    return d.done(px)


def clock(px):
    d = Dial(px, CREAM, CREAM)
    d.ring(.94, .010, INK)
    d.ring(.88, .010, INK)
    for k in range(60):
        d.line(.88, .94, k * 6, .022 if k % 5 == 0 else .009, INK)
    f = font(150, path=SERIF)
    for k, t in enumerate(('XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')):
        x0, y0, x1, y1 = f.getbbox(t)
        im = Image.new('L', (x1 - x0 + 8, y1 - y0 + 8), 0)
        ImageDraw.Draw(im).text((4 - x0, 4 - y0), t, fill=255, font=f)
        h = d.n / 2 * .235
        im = im.resize((round(im.width * h / im.height * .82), round(h)), Image.LANCZOS).rotate(-k * 30, expand=True, resample=Image.BICUBIC)
        x, y = d.at(.725, k * 30)
        d.im.paste(INK, (round(x - im.width / 2), round(y - im.height / 2)), im)
    return d.done(px)


def compass(px):
    """The light paper card of a Kelvin compass, marked in quadrants as steering cards then were."""
    d = Dial(px, '#1c1a15')
    d.disc(.99, CREAM)
    d.disc(.40, '#1c1a15')
    for k in range(32):                                   # silk threads to the hub
        d.line(.05, .42, k * 11.25, .004, '#b9b09a')
    d.ring(.985, .008, INK)
    d.ring(.90, .006, INK)
    d.ring(.42, .012, INK)
    for k in range(360):
        d.line(.90 if k % 5 else .87, .985, k, .012 if k % 10 == 0 else .005, INK)
    for k in range(0, 360, 10):
        q = min(k % 180, 180 - k % 180)
        if k % 90:
            d.bend(str(q), .80, .86, k - 5, k + 5, INK, 560, wide=1.1)
    for k in range(32):                                   # the points
        a = k * 11.25
        r1 = .78 if k % 8 == 0 else .74 if k % 4 == 0 else .69 if k % 2 == 0 else .63
        w = 4.6 if k % 8 == 0 else 4.0 if k % 4 == 0 else 3 if k % 2 == 0 else 1.8
        if k % 8:
            d.d.polygon([d.at(r1, a), d.at(.44, a - w), d.at(.44, a + w)], fill=INK)
    for a, t in ((0, 'N'), (90, 'E'), (180, 'S'), (270, 'W')):
        d.bend(t, .66, .86, a - 7, a + 7, INK, 640, wide=1.1)
        d.d.polygon([d.at(.65, a), d.at(.44, a - 5), d.at(.44, a + 5)], fill=INK)
    d.disc(.05, '#a8894a')
    return d.done(px)


def clinometer(px):
    d = Dial(px, CREAM, CREAM)
    d.ring(.95, .012, INK)
    d.ring(.80, .008, INK, 130, 230)
    for k in range(-40, 41):
        big = k % 10 == 0
        d.line(.80, .90 if big else .87 if k % 5 == 0 else .845, 180 + k, .014 if big else .007, INK)
        if big:
            d.words(str(abs(k)), .72, 180 + k, .072, INK, 560)
    d.words('PORT', .36, 262, .12, INK, 520)
    d.words('STARBD', .36, 98, .12, INK, 520)
    return d.done(px)


def whistle(px):
    """The cast ring round a Willett Bruce whistle controller."""
    d = Dial(px, '#2a2723')
    d.ring(.97, .03, '#b08d4a')
    d.ring(.60, .03, '#b08d4a')
    for t, a0, a1, inward in (('SILENT', -30, 30, False), ('SIGNAL CONTROL', 118, 200, True), ('TIME CONTROL', 205, 275, True)):
        d.bend(t, .68, .88, a0, a1, '#d9c48c', 560, inward=inward, wide=1.2)
    return d.done(px)


def helm(px):
    n = px * SS
    im = Image.new('RGB', (n, n), '#111112')
    d = Dial(px, '#efe9d8', '#111112')
    c = Dial(px, '#efe9d8', '#efe9d8')
    for k in range(-35, 36):
        big = k % 5 == 0
        c.line(.72, .84 if big else .79, k * 1.7, .012 if big else .006, INK)
        if k % 10 == 0 or abs(k) == 35:
            c.words('M' if k == 0 else str(abs(k)), .92, k * 1.7, .095, INK, 560)
    c.ring(.72, .008, INK, 300.5, 419.5)
    c.words('PORT', .42, 292, .12, RED, 600)
    c.words('STARBD', .42, 68, .12, GREEN, 600)
    d.im = c.im
    im.paste(c.im)
    return im.resize((px, px), Image.LANCZOS)


def course(w, h):
    n = SS
    im = Image.new('RGB', (w * n, h * n), '#17130f')
    dr = ImageDraw.Draw(im)
    f = font(round(h * n * .50), 600)
    for t, x in (('N', .17), ('71', .5), ('W', .83)):
        dr.rounded_rectangle([(x - .15) * w * n, .12 * h * n, (x + .15) * w * n, .88 * h * n], h * n * .05, fill='#1d1a17', outline='#3a342b', width=n)
        dr.text((x * w * n, .5 * h * n), t, fill=WHITE, font=f, anchor='mm')
    return im.resize((w, h), Image.LANCZOS)


def gauge(px):
    d = Dial(px, '#efe9d8', '#efe9d8')
    d.ring(.94, .02, INK)
    for k in range(51):
        d.line(.74 if k % 5 == 0 else .80, .88, -130 + k * 5.2, .02 if k % 5 == 0 else .01, INK)
    d.d.polygon([d.at(.70, -96), d.at(.10, 0), d.at(.16, 84 + 90), d.at(.10, 180)], fill=INK)
    d.disc(.09, INK)
    return d.done(px)


def log(px):
    """An open book with ruled pages and no writing: what stood in it is not known."""
    n = px * SS
    im = Image.new('RGB', (n, n), '#ddd3bb')
    d = ImageDraw.Draw(im)
    for k in range(6, 46):
        d.line([(0, k * n / 48), (n, k * n / 48)], fill='#a9b0ae', width=2)
    for x in (.06, .14, .30, .44, .56, .64, .80, .94):
        d.line([(x * n, n * .08), (x * n, n * .97)], fill='#b88274', width=2)
    a = np.asarray(im).astype(np.float32)
    g = np.abs(np.linspace(-1, 1, n))
    a *= (.62 + .38 * np.clip(g * 9, 0, 1) ** .5)[None, :, None]
    return Image.fromarray(a.astype(np.uint8)).resize((px, px), Image.LANCZOS)


def flags(px):
    """Sixteen cloth colours and stripes for the rolled flags in the locker, four to a row."""
    n = px * SS
    q = n // 4
    im = Image.new('RGB', (n, n))
    d = ImageDraw.Draw(im)
    R, B, Y, W, K = '#8f1f1c', '#1e2e5c', '#c29a2c', '#d8d0bc', '#1b1b1d'
    sets = [(R,), (B,), (Y,), (W,), (R, W), (B, W), (Y, B), (W, R), (B, Y), (R, Y), (W, B), (K, Y), (W, W, R), (B, W, B), (R, W, B), (Y, R)]
    for k, s in enumerate(sets):
        x, y = k % 4 * q, k // 4 * q
        for i in range(8):
            d.rectangle([x, y + i * q / 8, x + q, y + (i + 1) * q / 8], fill=s[i % len(s)])
    return im.resize((px, px), Image.LANCZOS)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    size = {'a': 1024, 'b': 1024, 'c': 512}
    pic = {k: Image.new('RGB', (n, n), BLACK) for k, n in size.items()}
    port = ('HOLD|ON|PORT', 'ALL|CLEAR|PORT', 'LET GO|ALL AFT', 'SET OFF|NIGHT|SIGNALS', 'LET GO|TUG', 'NOT|CLEAR|PORT', 'SLACK|AWAY|PORT')
    stbd = ('SLACK|AWAY|STARBD', 'NOT|CLEAR|STARBD', 'LET GO|TUG', 'SET OFF|NIGHT|SIGNALS', 'LET GO|ALL AFT', 'ALL|CLEAR|STARBD', 'HOLD|ON|STARBD')
    draw = {
        'main_port': lambda p: orders(p, 'ASTERN', 'AHEAD'), 'main_stbd': lambda p: orders(p, 'AHEAD', 'ASTERN'),
        'dock_port': lambda p: docking(p, port, False), 'dock_stbd': lambda p: docking(p, stbd, True),
        'man_port': lambda p: manoeuvre(p, 'ASTERN', 'AHEAD'), 'man_stbd': lambda p: manoeuvre(p, 'AHEAD', 'ASTERN'),
        'compass': compass, 'tell': telltale, 'clock': clock, 'list': clinometer, 'whistle': whistle, 'helm': helm, 'gauge': gauge, 'log': log, 'flags': flags,
    }
    for name, (k, x0, y0, x1, y1) in TILES.items():
        n = size[k]
        w, h = round((x1 - x0) * n), round((y1 - y0) * n)
        pic[k].paste(course(w, h) if name == 'course' else draw[name](w), (round(x0 * n), round(y0 * n)))
    for k, im in pic.items():
        im.save(out / f'{k}.png', optimize=True)
        print(out / f'{k}.png', im.size, (out / f'{k}.png').stat().st_size)


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'bridge_dials')
