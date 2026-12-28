"""Draws the two pictures of the Marconi rooms: instrument faces and papers. Needs Pillow:

    python wireless_dials.py            writes wireless_faces.png and wireless_papers.png beside this file

Everything is drawn from scratch. FACES and PAPERS give each drawing's place as (left, top, right, bottom) in pixels.
"""
import math
import random
from pathlib import Path

SIZE = 1024
FACES = {
    'clock': (0, 0, 512, 512),
    'volts_dc': (512, 0, 768, 256), 'amps_dc': (768, 0, 1024, 256), 'volts_ac': (512, 256, 768, 512), 'amps_ac': (768, 256, 1024, 512),
    'knob_180': (0, 512, 256, 768), 'knob_100': (256, 512, 512, 768), 'metres': (512, 512, 1024, 640),
    'letters': (512, 640, 1024, 704), 'plate': (512, 704, 896, 832), 'arc': (0, 768, 256, 1024), 'gauge': (256, 768, 512, 1024),
    'plate_small': (512, 832, 768, 896), 'bone': (768, 832, 1024, 896),
}
PAPERS = {
    'form': (0, 0, 400, 590), 'log': (400, 0, 860, 590), 'chart': (0, 590, 700, 1024), 'notice': (700, 590, 1024, 1024), 'written': (860, 0, 1024, 240),
    'envelope': (860, 240, 1024, 350), 'calendar': (860, 350, 1024, 590),
}
INK, BLACK, BONE = (24, 22, 20), (17, 16, 15), (222, 214, 192)


def draw():
    from PIL import Image, ImageDraw, ImageFont
    here, K = Path(__file__).resolve().parent, 3
    fonts = Path('/System/Library/Fonts/Supplemental')
    font = lambda name, s: ImageFont.truetype(str(fonts / name), int(s * K))
    roman, bold, grot = (lambda s: font('Times New Roman.ttf', s)), (lambda s: font('Times New Roman Bold.ttf', s)), (lambda s: font('Arial Narrow Bold.ttf', s))
    rnd = random.Random(1912)

    def sheet(cells, paint, out, ground):
        im = Image.new('RGB', (SIZE, SIZE), ground)
        for name, (x0, y0, x1, y1) in cells.items():
            w, h = (x1 - x0) * K, (y1 - y0) * K
            tile = Image.new('RGB', (w, h), ground)
            paint[name](ImageDraw.Draw(tile), w, h, tile)
            im.paste(tile.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
        im.save(here / out, optimize=True)

    def turned(tile, text, f, cx, cy, r, ang, fill):
        """Lettering at a clock angle, its feet towards the centre."""
        bb = f.getbbox(text)
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        t = Image.new('L', (w + 8, h + 8), 0)
        ImageDraw.Draw(t).text((4 - bb[0], 4 - bb[1]), text, font=f, fill=255)
        t = t.rotate(-ang, expand=True, resample=Image.BICUBIC)
        a = math.radians(ang)
        x, y = cx + r * math.sin(a), cy - r * math.cos(a)
        tile.paste(Image.new('RGB', t.size, fill), (int(x - t.width / 2), int(y - t.height / 2)), t)

    def tick(d, cx, cy, r0, r1, ang, w, fill):
        a = math.radians(ang)
        s, c = math.sin(a), math.cos(a)
        d.line([(cx + r0 * s, cy - r0 * c), (cx + r1 * s, cy - r1 * c)], fill=fill, width=max(1, int(w * K)))

    def clock(d, w, h, t):
        d.rectangle([0, 0, w, h], fill=(240, 236, 222))
        c = w / 2
        for r in (.445, .418):
            d.ellipse([c - r * w, c - r * w, c + r * w, c + r * w], outline=INK, width=int(1.3 * K))
        for m in range(60):
            tick(d, c, c, w * .418, w * .445, m * 6, 3.4 if m % 5 == 0 else 1.2, INK)
        for k, n in enumerate('XII I II III IIII V VI VII VIII IX X XI'.split()):
            turned(t, n, bold(50), c, c, w * .345, k * 30, INK)

    def meter(word, top, step, at):
        def paint(d, w, h, t):
            d.rectangle([0, 0, w, h], fill=(238, 234, 220))
            c, cy = w / 2, h * .62
            r = w * .40
            d.arc([c - r, cy - r, c + r, cy + r], 180 + 38, 360 - 38, fill=INK, width=int(1.6 * K))
            ang = lambda v: -52 + 104 * v / top
            n = round(top / step)
            for k in range(n * 5 + 1):
                big = k % 5 == 0
                tick(d, c, cy, r, r + (12 if big else 7) * K, ang(k * step / 5), 1.8 if big else 1, INK)
            for k in range(n + 1):
                turned(t, str(k * step), roman(17), c, cy, r - 14 * K, ang(k * step), INK)
            f = grot(20)
            d.text((c, h * .43), word, font=f, fill=INK, anchor='mm')
            tick(d, c, cy, -12 * K, r + 4 * K, ang(at), 2.2, INK)
            d.pieslice([w * .04, h * .66, w * .96, h * 1.35], 180, 360, fill=INK)
        return paint

    def knob(top, step):
        def paint(d, w, h, t):
            d.rectangle([0, 0, w, h], fill=BLACK)
            c = w / 2
            n = top // step
            for k in range(n * 5):
                a = k * 330 / (n * 5)
                tick(d, c, c, w * .455, w * (.40 if k % 5 == 0 else .43), a, 1.7 if k % 5 == 0 else 1, BONE)
            for k in range(n):
                turned(t, str(k * step), grot(18), c, c, w * .345, k * 330 / n, BONE)
        return paint

    def metres(d, w, h, t):
        d.rectangle([0, 0, w, h], fill=BLACK)
        d.line([(w * .04, h * .62), (w * .96, h * .62)], fill=BONE, width=2 * K)
        for k in range(41):
            x = w * (.04 + .92 * k / 40)
            d.line([(x, h * .62), (x, h * (.40 if k % 5 == 0 else .5))], fill=BONE, width=int((1.6 if k % 5 == 0 else .9) * K))
        for k in range(9):
            s, f = str(k * 500), grot(15)
            d.text((w * (.04 + .92 * k / 8), h * .24), s, font=f, fill=BONE, anchor='mm')

    def words(string, size, ink=BONE, ground=BLACK, border=False):
        def paint(d, w, h, t):
            d.rectangle([0, 0, w, h], fill=ground)
            if border:
                d.rectangle([4 * K, 4 * K, w - 4 * K, h - 4 * K], outline=ink, width=int(1.4 * K))
            lines = string.split('\n')
            f = grot(size)
            for k, s in enumerate(lines):
                y = h * (k + .5) / len(lines)
                d.text((w / 2, h / 2 + (y - h / 2) * .82), s, font=f, fill=ink, anchor='mm')
        return paint

    def letters(d, w, h, t):
        d.rectangle([0, 0, w, h], fill=BLACK)
        for k, s in enumerate('ETTA'):
            d.text((w * (.125 + .25 * k), h / 2), s, font=grot(38), fill=BONE, anchor='mm')

    def arc(d, w, h, t):
        d.rectangle([0, 0, w, h], fill=BLACK)
        for k in range(17):
            turned(t, str(k), grot(19), w / 2, h / 2, w * .43, -135 + 270 * k / 16, BONE)

    def bone(d, w, h, t):
        d.rectangle([0, 0, w, h], fill=BONE)
    brass = (196, 158, 86)
    sheet(FACES, {
        'clock': clock, 'volts_dc': meter('VOLTS', 150, 25, 101), 'amps_dc': meter('AMPERES', 100, 20, 46), 'volts_ac': meter('VOLTS', 400, 100, 296),
        'amps_ac': meter('AMPERES', 30, 5, 15.5), 'knob_180': knob(180, 20), 'knob_100': knob(100, 10), 'metres': metres, 'letters': letters,
        'plate': words("MARCONI'S WIRELESS\nTELEGRAPH CO. LTD.\nLONDON", 25, INK, brass, True), 'arc': arc, 'gauge': meter('VOLTS', 10, 2, 6.2),
        'plate_small': words("MARCONI'S WIRELESS\nTELEGRAPH CO. LTD.", 18, INK, brass, True), 'bone': bone,
    }, 'wireless_faces.png', BLACK)

    def paper(d, w, h, c=(233, 222, 192)):
        d.rectangle([0, 0, w, h], fill=c)

    def form(d, w, h, t):
        paper(d, w, h, (231, 220, 188))
        blue = (44, 52, 74)
        f = bold(21)
        d.text((w / 2, h * .055), 'The Marconi International', font=f, fill=blue, anchor='mm')
        d.text((w / 2, h * .095), 'Marine Communication Company', font=f, fill=blue, anchor='mm')
        d.line([(w * .06, h * .13), (w * .94, h * .13)], fill=blue, width=2 * K)
        y0, y1, y2 = h * .16, h * .25, h * .34
        for y in (y0, y1, y2):
            d.line([(w * .06, y), (w * .94, y)], fill=blue, width=int(1.2 * K))
        for x in (.06, .28, .50, .72, .94):
            d.line([(w * x, y0), (w * x, y2)], fill=blue, width=int(1.2 * K))
        for k in range(8):
            y = h * (.42 + .066 * k)
            d.line([(w * .06, y), (w * .94, y)], fill=(120, 122, 126), width=K)

    def wave(d, x0, x1, y, a, c=(52, 50, 54)):
        """A line that only suggests handwriting: no words are invented."""
        p, x = [], x0
        while x < x1:
            p.append((x, y + a * math.sin(x * .16 / K * 3) * rnd.uniform(.3, 1.3)))
            x += 1.6 * K
        if len(p) > 1:
            d.line(p, fill=c, width=int(1.1 * K))

    def scrawl(d, w, h, y0, dy, n, x0, x1):
        for k in range(n):
            x, end = w * x0, w * (x1 - rnd.choice([0, .02, .1, .28]))
            while x < end:
                l = w * rnd.uniform(.03, .1)
                wave(d, x, min(x + l, end), h * (y0 - .008 + dy * k), h * .006)
                x += l + w * .018

    def log(d, w, h, t):
        paper(d, w, h, (236, 229, 208))
        red, blue = (164, 92, 82), (128, 146, 168)
        for k in range(26):
            y = h * (.12 + .033 * k)
            d.line([(w * .03, y), (w * .97, y)], fill=blue, width=K)
        for x in (.14, .27, .80):
            d.line([(w * x, h * .03), (w * x, h * .97)], fill=red, width=int(1.2 * K))
        d.line([(w * .03, h * .09), (w * .97, h * .09)], fill=red, width=int(1.4 * K))
        scrawl(d, w, h, .12, .033, 17, .29, .78)
        for k in range(17):
            y = h * (.112 + .033 * k)
            wave(d, w * .16, w * rnd.uniform(.21, .25), y, h * .005)
            wave(d, w * .045, w * rnd.uniform(.09, .12), y, h * .005)

    def written(d, w, h, t):
        paper(d, w, h, (232, 224, 200))
        scrawl(d, w, h, .16, .1, 7, .08, .92)

    def chart(d, w, h, t):
        paper(d, w, h, (229, 220, 192))
        x0, x1, y0, y1 = w * .05, w * .95, h * .13, h * .93
        for k in range(1, 30):
            x = x0 + (x1 - x0) * k / 30
            d.line([(x, y0), (x, y1)], fill=(170, 164, 146), width=K)
        for k in range(1, 12):
            y = y0 + (y1 - y0) * k / 12
            d.line([(x0, y), (x1, y)], fill=(170, 164, 146), width=K)
        # crossings of the North Atlantic as slanting lines: one ship's track against the days of the month
        for k in range(44):
            a, run = rnd.uniform(-.2, 1.0), rnd.uniform(.17, .30)
            p, q = ((a, y0), (a + run, y1)) if k % 2 else ((a, y1), (a + run, y0))
            s, e = max(0., -a / run), min(1., (1 - a) / run)
            if s >= e:
                continue
            at = lambda v: (x0 + (a + run * v) * (x1 - x0), p[1] + (q[1] - p[1]) * v)
            d.line([at(s), at(e)], fill=rnd.choice([(40, 40, 48), (40, 40, 48), (142, 48, 42), (44, 74, 116)]), width=int(1.5 * K))
        d.rectangle([x0, y0, x1, y1], outline=INK, width=2 * K)
        d.text((w / 2, h * .05), 'NORTH ATLANTIC', font=bold(22), fill=INK, anchor='mm')
        for k in range(30):
            d.text((x0 + (x1 - x0) * (k + .5) / 30, h * .11), str(k + 1), font=grot(11), fill=INK, anchor='mm')

    def notice(d, w, h, t):
        paper(d, w, h, (228, 221, 198))
        d.rectangle([w * .06, h * .05, w * .94, h * .95], outline=INK, width=int(1.6 * K))
        d.rectangle([w * .08, h * .065, w * .92, h * .935], outline=INK, width=K)
        for k, wd in enumerate((.5, .62)):
            y = h * (.12 + .045 * k)
            d.rectangle([w * (.5 - wd / 2), y, w * (.5 + wd / 2), y + h * .02], fill=(70, 66, 62))
        for k in range(25):
            y = h * (.245 + .026 * k)
            e = .88 if k % 6 != 5 else rnd.uniform(.4, .7)
            x = w * .12
            while x < w * e:
                l = w * rnd.uniform(.02, .07)
                d.rectangle([x, y, min(x + l, w * e), y + h * .0075], fill=(96, 92, 86))
                x += l + w * .012

    def envelope(d, w, h, t):
        paper(d, w, h, (214, 196, 156))
        d.line([(0, 0), (w / 2, h * .55), (w, 0)], fill=(172, 152, 112), width=int(1.4 * K))

    def calendar(d, w, h, t):
        paper(d, w, h, (238, 233, 218))
        d.rectangle([0, 0, w, h * .2], fill=(126, 34, 30))
        d.text((w / 2, h * .1), 'APRIL', font=bold(26), fill=(240, 232, 214), anchor='mm')
        d.text((w / 2, h * .56), '14', font=bold(108), fill=INK, anchor='mm')
        d.text((w / 2, h * .9), 'SUNDAY', font=bold(22), fill=INK, anchor='mm')
    sheet(PAPERS, {'form': form, 'log': log, 'chart': chart, 'notice': notice, 'written': written, 'envelope': envelope, 'calendar': calendar},
          'wireless_papers.png', (231, 220, 188))


if __name__ == '__main__':
    draw()
