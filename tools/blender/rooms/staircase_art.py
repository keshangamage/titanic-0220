"""Pictures for the grand staircase, all drawn here: the clock's dial, two landscapes and a chart.

    python3 tools/blender/rooms/staircase_art.py        writes staircase_dial.png, staircase_painting.png, staircase_chart.png beside itself

The dial follows Olympic's: Roman numerals on white enamel. The subjects of Titanic's paintings are unknown; Olympic had mostly
Italian landscapes, so these are two of our own in that manner. The chart shows coasts and tracks as rough outlines.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).parent


# ------------------------------------------------------------------ dial

def dial(n=512, k=4):
    N = n * k
    im = Image.new('RGB', (N, N), '#efe9da')
    d = ImageDraw.Draw(im)
    m, R = N / 2, N / 2
    ink = '#17130f'
    P = lambda a, r: (m + r * R * math.sin(a), m - r * R * math.cos(a))

    def ring(r, w):
        d.ellipse([m - r * R, m - r * R, m + r * R, m + r * R], outline=ink, width=max(1, round(w * R)))
    ring(.955, .006)
    ring(.895, .006)
    for i in range(60):
        a = i * math.tau / 60
        w = .013 if i % 5 == 0 else .004
        d.polygon([P(a - w / .92, .90), P(a + w / .92, .90), P(a + w / .92, .955), P(a - w / .92, .955)], fill=ink)

    def glyph(a, s):
        """One numeral, its foot towards the middle."""
        wide = {'I': .050, 'V': .105, 'X': .105}
        L = sum(wide[q] for q in s) + .012 * (len(s) - 1)
        x = -L / 2
        r0, r1 = .620, .835
        Q = lambda u, v: (m + R * (u * math.cos(a) + (r0 + (r1 - r0) * v) * math.sin(a)), m - R * (-u * math.sin(a) + (r0 + (r1 - r0) * v) * math.cos(a)))
        stroke = lambda u0, u1, w: d.polygon([Q(u0 - w / 2, 0), Q(u0 + w / 2, 0), Q(u1 + w / 2, 1), Q(u1 - w / 2, 1)], fill=ink)
        serif = lambda u, v, w: d.polygon([Q(u - w / 2, v - .018), Q(u + w / 2, v - .018), Q(u + w / 2, v + .018), Q(u - w / 2, v + .018)], fill=ink)
        for q in s:
            w = wide[q]
            c = x + w / 2
            if q == 'I':
                stroke(c, c, .026)
                serif(c, .015, .050)
                serif(c, .985, .050)
            elif q == 'V':
                stroke(c + .006, c - .034, .027)
                stroke(c + .002, c + .036, .010)
                serif(c - .034, .985, .050)
                serif(c + .036, .985, .036)
            else:
                stroke(c + .034, c - .034, .027)
                stroke(c - .034, c + .034, .010)
                for u, v in ((-.034, .985), (.034, .985), (-.034, .015), (.034, .015)):
                    serif(c + u, v, .042)
            x += w + .012
    for i, s in enumerate('XII I II III IIII V VI VII VIII IX X XI'.split()):
        glyph(i * math.tau / 12, s)
    im.resize((n, n), Image.LANCZOS).save(HERE / 'staircase_dial.png', optimize=True)


# ------------------------------------------------------------------ paintings

W, H = 768, 588


def noise(rng, w, h, cells, octaves=4):
    out, amp = np.zeros((h, w)), 1.0
    for o in range(octaves):
        c = cells * 2 ** o
        g = rng.random((max(2, round(c * h / w)) + 2, c + 2)).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC))
        amp *= .5
    out -= out.min()
    return out / out.max()


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def scene(kind, rng):
    y, x = np.mgrid[0:H, 0:W]
    x, y = x / W, y / H
    n1, n2, n3 = noise(rng, W, H, 5), noise(rng, W, H, 14), noise(rng, W, H, 40, 3)
    low = np.array([238, 206, 150]) if kind == 0 else np.array([232, 214, 188])
    high = np.array([112, 142, 168]) if kind == 0 else np.array([128, 158, 180])
    hz = .54 if kind == 0 else .50
    im = mix(low, high, 1 - (y / hz) ** .9)
    sx = .34 if kind == 0 else .70
    im = mix(im, (250, 230, 182), np.exp(-(((x - sx) / .30) ** 2 + ((y - hz + .05) / .20) ** 2)) * .8)
    cloud = np.clip((n1 - .50) * 3.2 + (n2 - .5) * .7, 0, 1) * np.clip(1.25 - y / hz, 0, 1)
    im = mix(im, np.array([246, 226, 196]), cloud * .75)
    im = mix(im, np.array([150, 146, 158]), np.clip((np.roll(cloud, -8, 0) - cloud) * 2.2, 0, .5))
    ridge = lambda base, amp, f, ph: base - amp * (.55 * np.sin(x * f + ph) + .30 * np.sin(x * f * 2.3 + ph * 2) + .15 * np.sin(x * f * 5.1 + ph * 3))
    # far to near
    for base, amp, f, ph, col in ((hz - .035, .055, 5, .4, (146, 158, 172)), (hz + .005, .035, 7, 2.2, (120, 136, 142)), (hz + .03, .022, 9, 4.0, (104, 116, 98))):
        r = ridge(base, amp, f, ph)
        m = 1 / (1 + np.exp(-(y - r) * 260))
        im = mix(im, np.array(col) * (.90 + .22 * n2[..., None]), m)
    # water, giving back the sky
    wy = hz + .055
    sky = im[np.clip((2 * wy * H - y * H), 0, H - 1).astype(int), (x * W).astype(int)]
    m = (y > wy) * 1.0
    im = im * (1 - m[..., None]) + (sky * .80 + np.array([16, 26, 34])) * m[..., None] * (1 + .10 * (n3[..., None] - .5))
    # banks
    bank = lambda r, c0, c1: mix(im, mix(c0, c1, n2 * .7 + n3 * .4), 1 / (1 + np.exp(-(y - r) * 200)))
    if kind == 0:
        im = bank(.70 + .10 * (x - .1) + .02 * np.sin(x * 9) - .13 * np.exp(-((x - .02) / .20) ** 2), (70, 74, 40), (124, 112, 62))
        im = bank(.86 - .22 * np.clip(x - .55, 0, 1) + .012 * np.sin(x * 21), (48, 46, 26), (102, 86, 48))
    else:
        im = bank(.66 - .20 * np.clip(.42 - x, 0, 1) + .012 * np.sin(x * 13), (84, 88, 52), (148, 134, 84))
        im = bank(.88 + .05 * np.sin(x * 4 + 1) + .01 * np.sin(x * 25), (52, 48, 30), (112, 92, 56))
    pic = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(pic)
    S = lambda *P: [(a * W, b * H) for a, b in P]
    if kind == 0:                                                               # a broken temple on the left, umbrella pines on the right
        for i in range(4):
            a = .075 + i * .048
            d.polygon(S((a, .60), (a + .015, .60), (a + .014, .385), (a + .001, .385)), fill=(206, 178, 134))
            d.polygon(S((a + .010, .60), (a + .015, .60), (a + .014, .385), (a + .010, .385)), fill=(142, 118, 88))
            d.polygon(S((a - .005, .388), (a + .020, .388), (a + .020, .374), (a - .005, .374)), fill=(214, 186, 142))
        d.polygon(S((.062, .374), (.215, .374), (.210, .345), (.150, .340), (.140, .328), (.062, .332)), fill=(196, 168, 126))
        d.polygon(S((.055, .600), (.26, .600), (.27, .622), (.045, .622)), fill=(168, 144, 106))
        for tx, ty, w in ((.80, .24, .115), (.905, .175, .13), (.70, .335, .075)):
            d.line(S((tx + .012, .80), (tx + .004, .58), (tx - .004, ty + .02)), fill=(70, 48, 32), width=round(w * 52))
            for a, b in ((-.5, .02), (.5, .03), (0, .06)):
                d.line(S((tx - .002, ty + .10), (tx + a * w, ty + b)), fill=(66, 46, 30), width=3)
            for _ in range(150):
                a, b = rng.normal(0, .42), rng.normal(0, .5)
                q = w * rng.uniform(.10, .20)
                l = np.clip(.45 - b * .5 - a * .25 + rng.normal(0, .12), 0, 1)
                col = tuple(int(v) for v in np.array([34, 44, 24]) * (1 - l) + np.array([112, 116, 58]) * l)
                if abs(a) < 1.05:
                    d.ellipse([(tx + a * w - q) * W, (ty + b * .032 - q * .42) * H, (tx + a * w + q) * W, (ty + b * .032 + q * .42) * H], fill=col)
    else:                                                                       # a tower and roofs above the bay, cypresses in front
        for a, b, w, h, col in ((.10, .34, .050, .20, (214, 184, 140)), (.15, .43, .085, .11, (222, 196, 152)), (.235, .455, .060, .09, (200, 168, 124)), (.05, .45, .055, .10, (196, 166, 126))):
            d.rectangle([a * W, b * H, (a + w) * W, (b + h) * H], fill=col)
            d.rectangle([(a + w * .66) * W, b * H, (a + w) * W, (b + h) * H], fill=tuple(int(v * .72) for v in col))
            d.polygon(S((a - .008, b), (a + w / 2, b - .035), (a + w + .008, b)), fill=(168, 96, 64))
            for i in range(2):
                for j in range(max(1, int(h / .05))):
                    d.rectangle([(a + w * (.18 + .30 * i)) * W, (b + .02 + j * .045) * H, (a + w * (.28 + .30 * i)) * W, (b + .036 + j * .045) * H], fill=(86, 66, 52))
        for tx, t0, t1, w in ((.335, .30, .74, .020), (.375, .36, .75, .017), (.300, .40, .72, .015), (.90, .20, .92, .030), (.845, .33, .92, .024)):
            for _ in range(260):
                v = rng.random()
                hw = w * (math.sin(math.pi * min(1, v * 1.02) ** .62) ** .8 + .05)
                a = rng.normal(0, .45) * hw
                l = np.clip(.35 - a / w * .5 + rng.normal(0, .12), 0, 1)
                col = tuple(int(q) for q in np.array([26, 38, 26]) * (1 - l) + np.array([88, 100, 56]) * l)
                yy = t0 + (t1 - t0) * v
                d.ellipse([(tx + a - .006) * W, (yy - .016) * H, (tx + a + .006) * W, (yy + .016) * H], fill=col)
        d.polygon(S((.56, .640), (.585, .640), (.592, .628), (.552, .628)), fill=(96, 64, 46))       # a sail on the bay
        d.polygon(S((.570, .626), (.572, .545), (.590, .620)), fill=(236, 214, 176))
    return np.asarray(pic).astype(float)


def paint(target, rng):
    """Lays the picture down again in brush strokes, broad ones first."""
    base = Image.fromarray(np.clip(target, 0, 255).astype(np.uint8))
    out = base.filter(ImageFilter.GaussianBlur(14))
    for size, count, blur in ((16, 2600, 6), (8, 9000, 3), (4.2, 26000, 1.2)):
        ref = np.asarray(base.filter(ImageFilter.GaussianBlur(blur))).astype(float)
        g = np.asarray(base.convert('L').filter(ImageFilter.GaussianBlur(blur * 1.6))).astype(float)
        gy, gx = np.gradient(g)
        d = ImageDraw.Draw(out)
        for _ in range(count):
            x, y = rng.integers(0, W), rng.integers(0, H)
            a = math.atan2(gx[y, x], -gy[y, x]) if math.hypot(gx[y, x], gy[y, x]) > .35 else rng.normal(0, .35)
            L, w = size * rng.uniform(1.0, 2.2), size * rng.uniform(.28, .5)
            c = ref[y, x] * rng.normal(1, .045) + rng.normal(0, 3.5, 3)
            ux, uy = math.cos(a), math.sin(a)
            P = [(x - ux * L - uy * w * .5, y - uy * L + ux * w * .5), (x - uy * w, y + ux * w), (x + ux * L, y + uy * L), (x + uy * w, y - ux * w)]
            d.polygon(P, fill=tuple(int(v) for v in np.clip(c, 0, 255)))
    a = np.asarray(out).astype(float)
    # thin old varnish: warmer and a little darker towards the edges
    y, x = np.mgrid[0:H, 0:W]
    v = 1 - .28 * (np.abs(x / W * 2 - 1) ** 3 + np.abs(y / H * 2 - 1) ** 3) / 2
    return np.clip(a * v[..., None] * [1.0, .965, .87], 0, 255).astype(np.uint8)


def paintings():
    rng = np.random.default_rng(1912)
    Image.fromarray(np.vstack([paint(scene(1, rng), rng), paint(scene(0, rng), rng)])[:1024 if 2 * H > 1024 else None]).save(HERE / 'staircase_painting.png') if 2 * H <= 1024 else \
        Image.fromarray(np.vstack([paint(scene(1, rng), rng), paint(scene(0, rng), rng)])).resize((668, 1022), Image.LANCZOS).save(HERE / 'staircase_painting.png', optimize=True)


# ------------------------------------------------------------------ chart

COASTS = [
    [(-74.5, 38), (-74, 40.4), (-72, 41), (-70, 41.6), (-70.6, 42.6), (-69, 44), (-66.9, 44.8), (-64.8, 45.6), (-66.1, 43.8), (-64.2, 44.4), (-61.2, 45.2), (-60, 46.2), (-61, 47), (-64.2, 46.2), (-65, 47.4), (-64.3, 48.8), (-67, 49.4), (-60, 50.2), (-57, 51.5), (-55.7, 53), (-57.5, 55), (-61, 56.5), (-62, 58), (-64.5, 60.3), (-80, 62), (-80, 38)],
    [(-59.3, 47.6), (-57.5, 47.6), (-55.8, 46.9), (-54, 47.4), (-53.6, 46.6), (-52.9, 47.2), (-53.6, 48.6), (-55.6, 49.8), (-55.5, 51.5), (-57.3, 50.6), (-58.3, 49)],
    [(-52, 63), (-50, 61.5), (-48, 60.8), (-44, 59.8), (-42.6, 61.5), (-40, 65), (-40, 66), (-54, 66)],
    [(-24, 65.5), (-22.6, 63.9), (-18.8, 63.4), (-14.5, 64.4), (-14.7, 65.8), (-18, 66), (-22, 66)],
    [(-10.2, 51.7), (-8.4, 51.7), (-6.3, 52.2), (-6, 53.5), (-5.6, 54.6), (-7.2, 55.3), (-8.6, 54.6), (-10, 54.2), (-9.4, 53.2)],
    [(-5.6, 50.1), (-3.5, 50.3), (-1.3, 50.7), (1.4, 51.2), (1.7, 52.6), (.2, 53), (-1.4, 55), (-2, 57.6), (-4, 57.7), (-3.1, 58.6), (-5, 58.6), (-6.2, 56.7), (-4.8, 55.5), (-3.2, 54.9), (-3, 53.5), (-4.6, 53.2), (-4.2, 52.2), (-5.2, 51.8), (-3, 51.4)],
    [(3, 51.3), (1.5, 50.2), (-1.3, 49.7), (-1.9, 48.7), (-4.7, 48.4), (-2, 47.2), (-1.2, 45.5), (-1.6, 43.4), (-8.2, 43.7), (-9.2, 43), (-8.8, 40), (-9.4, 38.7), (-8.9, 37), (10, 37), (10, 52)],
]


def chart(w=640, h=448, k=3):
    im = Image.new('RGB', (w * k, h * k), '#e9dfc4')
    d = ImageDraw.Draw(im)
    x0, x1, lo, hi = -76, 4, 37.5, 61
    mer = lambda q: math.log(math.tan(math.pi / 4 + math.radians(q) / 2))
    m = 22 * k
    P = lambda lon, lat: (m + (lon - x0) / (x1 - x0) * (w * k - 2 * m), h * k - m - (mer(lat) - mer(lo)) / (mer(hi) - mer(lo)) * (h * k - 2 * m))
    sea = Image.new('RGB', im.size, '#dfe0cd')
    im.paste(sea.crop((0, 0, w * k - 2 * m, h * k - 2 * m)), (m, m))
    for lon in range(-75, 5, 5):
        d.line([P(lon, lo), P(lon, hi)], fill='#b9b394', width=2 if lon % 10 == 0 else 1)
    for lat in range(40, 62, 5):
        d.line([P(x0, lat), P(x1, lat)], fill='#b9b394', width=2)
    for C in COASTS:
        Q = [P(a, b) for a, b in C]
        for off, col in ((11, '#cfd3bd'), (6, '#c0c7b0')):
            d.line(Q + Q[:1], fill=col, width=off * 2, joint='curve')
        d.polygon(Q, fill='#d9bf86', outline='#5a4a30')
        d.line(Q + Q[:1], fill='#5a4a30', width=3, joint='curve')
    # the southern track for westbound mail steamers in April: Fastnet, 42 N 47 W, Nantucket, New York
    T = [(-1.4, 50.6), (-1.7, 49.7), (-5.8, 49.8), (-8.3, 51.7), (-9.7, 51.2)]
    for i in range(1, 21):
        T.append((-9.7 - 37.3 * i / 20, 51.2 - 9.2 * (i / 20) ** 1.45))
    T += [(-58, 41.4), (-69.6, 40.6), (-73.8, 40.4)]
    d.line([P(a, b) for a, b in T], fill='#a03226', width=5, joint='curve')
    d.rectangle([0, 0, w * k, m], fill='#e9dfc4')
    d.rectangle([0, h * k - m, w * k, h * k], fill='#e9dfc4')
    d.rectangle([0, 0, m, h * k], fill='#e9dfc4')
    d.rectangle([w * k - m, 0, w * k, h * k], fill='#e9dfc4')
    d.rectangle([m, m, w * k - m, h * k - m], outline='#3d3324', width=4)
    d.rectangle([m - 20, m - 20, w * k - m + 20, h * k - m + 20], outline='#3d3324', width=2)
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    a *= .955 + .06 * noise(np.random.default_rng(4), w, h, 6)[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(HERE / 'staircase_chart.png', optimize=True)


if __name__ == '__main__':
    dial()
    paintings()
    chart()
