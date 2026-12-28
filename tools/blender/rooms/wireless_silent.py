"""The silent room: the five-kilowatt transmitter. Local axes and helpers as in wireless_kit."""
import math

import numpy as np

from rooms import common as c
from rooms.wireless_kit import B, E, M, S, ST, T, along, helix, knurl, lathe, out, picture, plinth, put, ring, round_picture, run, windings, wire
from rooms.wireless_desk import four_screws

fine = {'light': 'fine'}
BLACK, GREEN, ZINC, CU, CHINA, SLATE = 'paint_machine', 'paint_green', 'paint_zinc', 'metal_copper', 'paint_china', 'lino_slate'


# ------------------------------------------------------------------ motor-generator

def machine(L, r):
    """A motor or an alternator, its shaft along +x through the origin, L long over the frame."""
    with along(-L / 2, 0, 0):
        ends = [(r * .30, -.075), (r * .34, -.070), (r * .36, -.045), (r * .70, -.040), (r * .90, -.022), (r * .985, -.004), (r * .985, .010), (r * 1.02, .012), (r * 1.02, .034), (r * .985, .036)]
        P = ends + [(r * .985, L * .30), (r * 1.0, L * .32), (r * 1.0, L * .68), (r * .985, L * .70)] + [(a, L - b) for a, b in reversed(ends)]
        lathe(P, BLACK, seg=46, light='fine', angle=40)
        for y in (.023, L - .023):                                          # bolts round the end shields
            for q in range(8):
                a = 2 * math.pi * (q + .5) / 8
                with c.frame((r * 1.02 * math.sin(a), y, r * 1.02 * math.cos(a)), up=(math.sin(a), 0, math.cos(a)), right=(math.cos(a), 0, -math.sin(a))):
                    lathe([(.009, 0), (.009, .006), (.007, .008), (0, .008)], S, seg=6, **fine)
        for y in (-.105, L + .055):                                         # bearings with brass oil caps
            lathe([(.020, y), (.040, y + .002), (.043, y + .008), (.043, y + .042), (.040, y + .048), (.020, y + .050)], BLACK, seg=28, **fine)
        lathe([(.019, -.16), (.019, L + .16)], S, seg=20, **fine)
    for s in (-1, 1):
        with c.frame((s * (L / 2 + .08), .040, 0)):
            lathe([(.011, 0), (.011, .010), (.014, .012), (.014, .022), (.010, .026), (0, .027)], B, seg=14, **fine)
        # windows in the end shields, where the brushes are
        for a in (.0, .75):
            q = a
            x = s * (L / 2 + .032)
            with c.frame((x, r * .60 * math.cos(q), r * .60 * math.sin(q)), right=(0, -math.sin(q), math.cos(q)) if s < 0 else (0, math.sin(q), -math.cos(q)), up=(0, math.cos(q), math.sin(q))):
                c.box((-r * .20, r * .20), (-r * .17, r * .17), (0, .006), E, bevel=.002, drop='z-', **fine)
                c.box((-r * .11, r * .11), (-r * .10, r * .10), (.004, .020), B, bevel=.002, **fine)
                c.tube(c.curve([(0, r * .08, .018), (r * .06, r * .20, .024), (r * .12, r * .30, .006)], 4), .0035, CU, seg=6, **fine)
    # lifting ring
    with c.frame((0, r, 0)):
        lathe([(.022, -.006), (.022, .006), (.012, .012), (.010, .022)], BLACK, seg=20, **fine)
        c.tube([(.034 * math.sin(q), .055 + .034 * math.cos(q), 0) for q in np.linspace(0, 2 * math.pi, 29)[:-1]], .0085, BLACK, seg=10, closed=True, **fine)
    # feet
    for s in (-1, 1):
        c.prism([(-L * .36, s * r * .30), (L * .36, s * r * .30), (L * .36, s * r * 1.05), (-L * .36, s * r * 1.05)], -r - .045, -r - .018, BLACK, bevel=.005, light='fine')
        c.prism([(-L * .30, s * r * .42), (L * .30, s * r * .42), (L * .30, s * r * .80), (-L * .30, s * r * .80)], -r - .02, -r * .60, BLACK, bevel=0, top=False, light='fine')
        for x in (-L * .27, L * .27):
            put('bolt', x, -r - .018, s * r * .93, scale=1.15)
    # maker's plate and terminal box on the side towards the visitor
    with c.frame((0, .0, 0), right=(1, 0, 0), up=(0, math.cos(-.55), math.sin(-.55))):
        picture('plate', (-.062, .062), (-.021, .021), r + .0042)
        c.box((-.066, .066), (-.025, .025), (r - .02, r + .0036), B, bevel=.001, drop='z-', **fine)


def discharger():
    """The disc discharger in its thick teak box, lid thrown back. Shaft along x through the origin; the foot is at y = -.24."""
    w, d, y0, y1, t = .36, .37, -.235, -.030, .030
    # lower half of the box, lined with zinc
    for a, b, e, f in ((-w / 2, w / 2, d / 2 - t, d / 2), (-w / 2, w / 2, -d / 2, -d / 2 + t)):
        c.box((a, b), (y0, y1), (e, f), T, bevel=.005, drop='y-', **fine)
    for a, b in ((-w / 2, -w / 2 + t), (w / 2 - t, w / 2)):
        c.box((a, b), (y0, y1), (-d / 2 + t - .004, d / 2 - t + .004), T, bevel=.004, drop='y- z- z+', **fine)
    i, j = w / 2 - t, d / 2 - t
    P = [(-i, -j), (i, -j), (i, j), (-i, j)]
    for q in range(4):
        (xa, za), (xb, zb) = P[q], P[(q + 1) % 4]
        c.quad((xa, y0 + .01, za), (xb, y0 + .01, zb), (xb, y1 - .004, zb), (xa, y1 - .004, za), ZINC, light='fine')
    c.quad((-i, y0 + .012, j), (i, y0 + .012, j), (i, y0 + .012, -j), (-i, y0 + .012, -j), ZINC, light='fine')
    # the lid, hinged at the wall side and standing open
    with c.frame((0, y1 + .004, -d / 2 + .004), right=(1, 0, 0), up=(0, 1, -.16)):
        h, lt = d, .165
        c.box((-w / 2, w / 2), (0, h), (-lt, -lt + t), T, bevel=.005, **fine)
        for a, b, e, f in ((-w / 2, -w / 2 + t, 0, h), (w / 2 - t, w / 2, 0, h), (-w / 2, w / 2, 0, t), (-w / 2, w / 2, h - t, h)):
            c.box((a, b), (e, f), (-lt + .002, 0), T, bevel=.005, **fine)
        c.quad((-i, t, -lt + t + .001), (i, t, -lt + t + .001), (i, h - t, -lt + t + .001), (-i, h - t, -lt + t + .001), ZINC, light='fine')
        for (a, e), (b, f) in (((-i, h - t), (-i, t)), ((i, t), (i, h - t))):
            c.quad((b, f, -.004), (b, f, -lt + t), (a, e, -lt + t), (a, e, -.004), ZINC, light='fine')
        c.quad((-i, h - t, -.004), (-i, h - t, -lt + t), (i, h - t, -lt + t), (i, h - t, -.004), ZINC, light='fine')
        ring(-w / 2, w / 2, 0, h, 0, [(.004, 0), (.004, .003), (.026, .003), (.026, 0)], 'cloth_blanket', 'fine')
    # disc of steel with sixteen copper studs through its rim
    with along(-.006, 0, 0):
        lathe([(.012, -.028), (.034, -.026), (.034, -.002), (.040, 0), (.127, 0), (.129, .002), (.129, .010), (.127, .012), (.040, .012), (.034, .014), (.034, .038), (.012, .040)], S, seg=64, light='fine', angle=30)
        for q in range(16):
            a = 2 * math.pi * q / 16
            with c.frame((.110 * math.sin(a), 0, .110 * math.cos(a))):
                lathe([(0, -.016), (.0065, -.015), (.0075, -.012), (.0075, .024), (.0065, .027), (0, .028)], CU, seg=12, **fine)
    # two copper electrodes on ebonite pillars, one before each face of the disc
    a = math.radians(38)
    ez, ey = .110 * math.sin(a), .110 * math.cos(a)
    for s in (-1, 1):
        z = s * ez
        c.box((s * .048 - .015, s * .048 + .100 * 0 + .015), (y1 - .16, ey + .016), (z - .014, z + .014), E, bevel=.003, **fine)
        with along(s * .026 if s > 0 else -.070, ey, z):
            lathe([(0, 0), (.0085, .001), (.0095, .004), (.0095, .044), (0, .044)], CU, seg=16, **fine)
        with along(s * .070 if s > 0 else -.092, ey, z):
            knurl(.014, 0, .022, B, 16)
        with along(s * .092 if s > 0 else -.150, ey, z):                      # ebonite handle that sets the gap
            lathe([(0, 0), (.008, .002), (.011, .012), (.011, .046), (.008, .056), (0, .058)], E, seg=18, **fine)
        c.tube(c.curve([(s * .048, ey - .03, z + .014), (s * .055, ey - .06, z + .05), (s * .075, y1 + .03, s * .13 + .05), (s * .10, y1 - .02, d / 2 + .02), (s * .10, y1 - .14, d / 2 + .02)], 6), .0065, CU, seg=8, **fine)
    with c.moving('spark', (0, 0, 0)):
        rnd = np.random.default_rng(9)
        for s in (-1, 1):
            x0, x1 = s * .0265, s * (.021 if s > 0 else .0165)
            m = np.array([(x0 + x1) / 2, ey, s * ez])
            V, F, n = [], [], 10
            for j in range(5):                                             # a bright core
                f = math.pi * j / 4
                for q in range(n):
                    a_ = 2 * math.pi * q / n
                    r = .0085 * math.sin(f) * (1 + .3 * rnd.uniform(-1, 1))
                    V.append(m + np.array([.0045 * math.cos(f), r * math.cos(a_), r * math.sin(a_)]))
            for j in range(4):
                for q in range(n):
                    F.append([j * n + q, (j + 1) * n + q, (j + 1) * n + (q + 1) % n, j * n + (q + 1) % n])
            c.mesh(V, F, 'glowb_spark', light='fine')
            for q in range(5):                                             # and ragged threads round it
                P = [m + np.array([rnd.uniform(-.003, .003), 0, 0]) + rnd.normal(0, .0035, 3) * [.4, 1 + i * .8, 1 + i * .8] + np.array([0, .007 * i * math.cos(q * 1.26), .007 * i * math.sin(q * 1.26)]) for i in range(4)]
                c.tube(P, [.0014, .0012, .0009, .0004], 'glowb_spark', seg=4, light='fine')
    return (0, ey + .012, 0)


def motor_generator():
    """Bed plate, motor, alternator and discharger in one line, 1.70 long. Local x runs from the motor's end; back at z = 0."""
    L, D = 1.70, .50
    c.box((0, L), (0, .075), (0, D), GREEN, bevel=.007, drop='y-', light='map')
    c.box((-.015, L + .015), (-.01, .022), (-.015, D + .015), GREEN, bevel=.005, drop='y-', light='map')
    for x in (.05, .62, 1.12, L - .05):
        for z in (.045, D - .045):
            put('bolt', x, .075, z, scale=1.4)
    y, z = .325, D / 2
    with c.frame((.36, y, z)):
        machine(.40, .200)
    with c.frame((.93, y, z)):
        machine(.32, .185)
    with along(.650, y, z):                                                 # the coupling between the two machines
        lathe([(.019, -.03), (.044, -.028), (.046, -.024), (.046, .0), (.050, .001), (.050, .013), (.046, .014), (.046, .038), (.044, .042), (.019, .044)], S, seg=36, **fine)
        for q in range(6):
            a = math.pi * q / 3
            with c.frame((.034 * math.sin(a), .042, .034 * math.cos(a))):
                lathe([(.007, 0), (.007, .007), (0, .008)], S, seg=6, **fine)
    with along(1.215, y, z):                                                # rubber-bushed coupling to the disc
        lathe([(.019, -.03), (.042, -.027), (.044, -.022), (.044, .000), (.037, .002), (.037, .026), (.044, .028), (.044, .050), (.042, .055), (.0125, .058)], E, seg=36, **fine)
        lathe([(.0125, .05), (.0125, .30)], S, seg=16, **fine)
    with c.frame((1.475, y, z)):
        spark = discharger()
    for s in (-1, 1):                                                       # guards of brass rod by the shaft
        c.tube(c.curve([(.60, y - .02, z + s * .10), (.60, y + .07, z + s * .06), (.60, y + .10, z), ], 5) if s < 0 else c.curve([(.70, y - .02, z + s * .10), (.70, y + .07, z + s * .06), (.70, y + .10, z)], 5), .004, B, seg=8, **fine)
    return 1.475 + spark[0], y + spark[1], z + spark[2]


# ------------------------------------------------------------------ on the wall above it

def instrument(name, r=.068):
    """A round moving-iron meter in a brass case, on a panel."""
    with out(0, 0, 0):
        lathe([(r + .010, 0), (r + .010, .004), (r + .002, .006), (r + .002, .034), (r + .006, .036), (r + .006, .043), (r - .002, .046), (r - .005, .046), (r - .006, .040)], B, seg=48, **fine)
        lathe([(r - .006, .043), (r * .5, .0455), (0, .046)], 'glass_clear', seg=32, **fine)
    round_picture(name, r - .005, (0, 0, .039), seg=44)
    for q in range(3):
        a = 2 * math.pi * q / 3 + math.pi / 3
        put('screw', (r + .006) * math.sin(a), (r + .006) * math.cos(a), .004, True, .9)


def cartridge(y0, y1):
    """A tube fuse between two brass clips, upright."""
    with c.frame((0, y0, .018)):
        lathe([(.011, .010), (.011, y1 - y0 - .010)], CHINA, seg=16, **fine)
        for a in (0, y1 - y0 - .018):
            lathe([(0, a), (.0125, a), (.0125, a + .018), (0, a + .018)], B, seg=16, **fine)
    for y in (y0 + .009, y1 - .009):
        c.box((-.010, .010), (y - .009, y + .009), (0, .010), B, bevel=.001, drop='z-', **fine)
        for s in (-1, 1):
            c.box((s * .0135 - .0012, s * .0135 + .0012), (y - .007, y + .007), (.004, .026), B, bevel=.0004, **fine)


def knife_switch(h=.13, lean=0.0):
    """A two-blade switch, closed, hinged below, with one ebonite handle."""
    for x in (-.028, .028):
        for y in (0, h):
            c.box((x - .010, x + .010), (y - .013, y + .013), (0, .012), B, bevel=.0015, drop='z-', **fine)
            for s in (-1, 1):
                c.box((x + s * .0055 - .0014, x + s * .0055 + .0014), (y - .010, y + .010), (.010, .030), B, bevel=.0004, **fine)
    with c.frame((0, 0, .022), up=(0, math.cos(lean), math.sin(lean))):
        for x in (-.028, .028):
            c.box((x - .0035, x + .0035), (-.008, h + .022), (-.007, .009), CU, bevel=.0008, **fine)
        c.box((-.040, .040), (h + .020, h + .034), (-.008, .008), E, bevel=.002, **fine)
        with c.frame((0, h + .032, 0)):
            lathe([(.006, 0), (.006, .008), (.011, .014), (.013, .036), (.009, .048), (0, .050)], E, seg=20, **fine)


def main_board():
    """Double switchboard: direct current for the motor at the left, alternating current at the right. 0.96 wide, 0.64 high."""
    w, h = .47, .64
    for y in (.06, h - .06):
        c.box((-.50, .50), (y - .022, y + .022), (0, .035), T, bevel=.003, drop='z-', light='map')
    for s, volts, amps in ((-1, 'volts_dc', 'amps_dc'), (1, 'amps_ac', 'volts_ac')):
        with c.frame((s * (w / 2 + .004), 0, .035)):
            c.box((-w / 2, w / 2), (0, h), (0, .028), SLATE, bevel=.006, drop='z-', light='map')
            z = .028
            for x in (-w / 2 + .022, w / 2 - .022):
                for y in (.022, h / 2, h - .022):
                    with out(x, y, z):
                        lathe([(.012, 0), (.012, .003), (.009, .006), (.005, .010), (0, .011)], B, seg=14, **fine)
            for x, n in ((-.112, volts), (.112, amps)):
                with c.frame((x, h - .115, z)):
                    instrument(n)
            with c.frame((0, h - .290, z)):                           # small field switch
                c.box((-.034, .034), (-.026, .026), (0, .006), E, bevel=.0015, drop='z-', **fine)
                for q in (-.018, .018):
                    c.box((q - .006, q + .006), (-.014, -.002), (.006, .018), B, bevel=.001, **fine)
                with out(0, .006, .006):
                    lathe([(.013, 0), (.010, .010), (.006, .012), (.006, .022), (.009, .030), (0, .034)], E, seg=16, **fine)
            with c.frame((0, .080, z)):
                knife_switch()
            for x in (-.155, .155):
                with c.frame((x, .085, z)):
                    cartridge(0, .175)
                c.tube([(x, .26, z + .003), (x, h - .195, z + .003)], .0035, CU, seg=8, flat=.5, **fine)
            for x in (-.028, .028):
                c.tube([(x, .070, z + .003), (x, .046, z + .003), (x * 4.2, .046, z + .003)], .0035, CU, seg=8, flat=.5, **fine)
            for x in (-.17, -.06, .06, .17):
                put('terminal', x, .026, z, True, 1.25)
            picture('plate_small', (-.045, .045), (h - .240, h - .217), z + .0005)
            # pilot lamp on a brass arm over the top edge
            c.tube(c.curve([(0, h - .03, z), (0, h - .01, z + .055), (0, h + .035, z + .075), (0, h + .055, z + .075)], 6), .006, B, seg=10, **fine)
            with c.frame((0, h + .055, z + .075)):
                lathe([(.016, 0), (.020, .004), (.020, .022), (.014, .028)], B, seg=22, **fine)
                lathe([(.013, .026), (.030, .042), (.041, .066), (.040, .086), (.026, .108), (0, .116)], 'glow_pilot', seg=26, **fine)


def regulator(arm):
    """A field regulator: a slate square with a ring of studs and a crank. arm: degrees from the top, clockwise."""
    w = .27
    for y in (-w / 2 + .03, w / 2 - .03):
        c.box((-w / 2 - .018, w / 2 + .018), (y - .014, y + .014), (0, .075), BLACK, bevel=.003, drop='z-', **fine)
    c.box((-w / 2, w / 2), (-w / 2, w / 2), (.075, .100), SLATE, bevel=.005, drop='z-', **fine)
    z = .100
    four_screws(w / 2 - .018, w / 2 - .018, z, scale=2.2)
    for q in range(26):
        a = math.radians(-145 + 290 * q / 25)
        with out(.082 * math.sin(a), .082 * math.cos(a), z):
            lathe([(.0062, 0), (.0062, .004), (.005, .005), (0, .005)], B, seg=10, **fine)
    a = math.radians(arm)
    s, k = math.sin(a), math.cos(a)
    c.tube([(-s * .02, -k * .02, z + .016), (s * .05, k * .05, z + .016), (s * .088, k * .088, z + .009)], [.008, .007, .006], B, seg=10, flat=.5, **fine)
    with out(0, 0, z):
        lathe([(.020, 0), (.020, .006), (.014, .010), (.012, .022), (.022, .026), (.027, .034), (.027, .046), (.020, .054), (0, .056)], E, seg=28, **fine)
    for x in (-.03, .03):
        put('terminal', x, -.112, z, True, 1.1)


def fuse_board():
    """A narrow teak board with two carbon rods that take up surges."""
    c.box((-.045, .045), (-.125, .125), (0, .018), T, bevel=.003, drop='z-', **fine)
    for x in (-.020, .020):
        c.tube([(x, -.085, .032), (x, .085, .032)], .0055, 'rubber_ebonite', seg=10, **fine)
        for y in (-.088, .088):
            c.box((x - .010, x + .010), (y - .010, y + .010), (.018, .040), B, bevel=.0015, drop='z-', **fine)
            put('screw', x, y, .040, True)
    for y in (-.115, .115):
        put('screw', 0, y, .018, True, 1.4)


def starter():
    """The motor's automatic starter: an arm over a ring of studs, a solenoid and a no-volt release."""
    w, h = .44, .56
    for y in (.06, h - .06):
        c.box((-w / 2 - .02, w / 2 + .02), (y - .02, y + .02), (0, .040), BLACK, bevel=.003, drop='z-', **fine)
    c.box((-w / 2, w / 2), (0, h), (.040, .066), SLATE, bevel=.006, drop='z-', light='map')
    z = .066
    for x in (-w / 2 + .02, w / 2 - .02):
        for y in (.02, h - .02):
            put('bolt', x, y, z, True, .8)
    for q in range(11):
        a = math.radians(-80 + 150 * q / 10)
        with out(.13 * math.sin(a), .30 + .13 * math.cos(a), z):
            lathe([(.013, 0), (.013, .006), (.011, .008), (0, .008)], CU, seg=16, **fine)
    a = math.radians(70)
    c.tube([(0, .30, z + .022), (.07 * math.sin(a), .30 + .07 * math.cos(a), z + .022), (.142 * math.sin(a), .30 + .142 * math.cos(a), z + .013)], [.012, .010, .009], B, seg=10, flat=.5, **fine)
    with out(0, .30, z):
        lathe([(.024, 0), (.024, .008), (.016, .012), (.016, .032), (.010, .036), (0, .036)], B, seg=26, **fine)
    with out(.175 * math.sin(a), .30 + .175 * math.cos(a), z + .010):
        lathe([(.007, 0), (.011, .012), (.012, .034), (.008, .042), (0, .043)], E, seg=18, **fine)
    for x, y in ((-.10, .07), (.10, .10)):
        with c.frame((x, y, z + .034)):
            lathe([(.012, -.006), (.034, -.004), (.034, 0), (.026, .001)], E, seg=26, **fine)
            windings(.026, .001, .075, 13, 'cable_green', seg=20)
            lathe([(.026, .075), (.034, .076), (.034, .080), (.012, .082), (.010, .100), (0, .101)], E, seg=26, **fine)
    for x in (-.16, -.03, .04, .17):
        put('terminal', x, .028, z, True, 1.3)
    c.tube([(-.10, .165, z + .034), (-.10, .23, z + .034), (-.02, .29, z + .030)], .004, S, seg=8, **fine)


# ------------------------------------------------------------------ high tension

def lead(points, r=.0085, mat='rubber_ebonite', n=6, seg=9):
    c.tube(c.curve(points, n), r, mat, seg=seg, **fine)


def bushing(h=.075, r=.021, wing=True):
    """A ribbed ebonite insulator with a brass terminal on top."""
    P = [(r * 1.5, 0), (r * 1.5, .006), (r, .009)]
    n = 3 if h > .1 else 2
    for q in range(n):
        y = .012 + (h - .020) * q / n
        d = (h - .020) / n
        P += [(r, y), (r * 1.4, y + d * .45), (r, y + d * .9)]
    lathe(P + [(r * .9, h - .004), (r * .6, h), (0, h)], E, seg=18, **fine)
    lathe([(.007, h), (.007, h + .006), (.012, h + .007), (.012, h + .012), (.005, h + .013), (.005, h + .020), (0, h + .020)], B, seg=16, **fine)
    if wing:
        c.stamp(ST['wing'], (0, h + .014, 0), scale=1.1)


def tank(w=.385, d=.46, h=.42):
    """A condenser: glass plates in oil in a galvanised tank, with a bolted lid."""
    c.box((-w / 2, w / 2), (0, h), (0, d), ZINC, bevel=.006, drop='y- z- y+', light='map')
    c.box((-w / 2 - .014, w / 2 + .014), (h, h + .012), (-.002, d + .014), ZINC, bevel=.003, light='map')
    c.box((-w / 2 - .014, w / 2 + .014), (h - .014, h - .003), (-.002, d + .014), ZINC, bevel=.003, light='map')
    for x in (-w / 2 + .010, 0, w / 2 - .010):
        put('bolt', x, h + .012, d + .001, scale=.75)
    for x in (-w * .24, w * .24):
        with c.frame((x, h + .012, d * .40)):
            bushing()
    # a drop handle, and the seam down the front
    with c.frame((0, h * .62, d)):
        for s in (-1, 1):
            c.box((s * .055 - .010, s * .055 + .010), (-.010, .010), (0, .006), ZINC, bevel=.0015, drop='z-', **fine)
        c.tube(c.curve([(-.055, 0, .012), (-.053, -.034, .016), (0, -.040, .018), (.053, -.034, .016), (.055, 0, .012)], 5), .0048, S, seg=10, **fine)
    picture('plate_small', (-.050, .050), (h * .30, h * .30 + .025), d + .0006)


def condensers():
    """Four tanks on a teak stand, 1.68 long, joined by copper strip. Back at z = 0, local x from 0."""
    n, p, D = 4, .42, .50
    L, foot = n * p, .16
    for z in (.03, D - .09):
        c.box((-.02, L + .02), (foot - .06, foot), (z, z + .06), T, bevel=.004, light='map')
    for q in range(n + 1):
        x = min(max(q * p, .035), L - .035)
        c.box((x - .035, x + .035), (0, foot - .058), (.03, .09), T, bevel=.003, drop='y-', **fine)
        c.box((x - .035, x + .035), (0, foot - .058), (D - .09, D - .03), T, bevel=.003, drop='y-', **fine)
    for q in range(n):
        with c.frame(((q + .5) * p, foot, .012)):
            tank()
    y = foot + .42 + .012 + .082
    z = .012 + .46 * .40
    for s, col in ((-1, 0), (1, 1)):                                         # copper strips from tank to tank
        P = []
        for q in range(n):
            x = (q + .5) * p + s * .0924
            P += [(x - .03, y, z), (x + .03, y, z), (x + .10, y + .030 + .02 * col, z + .03 * s)]
        c.tube(c.curve(P[:-1], 3), .009, CU, seg=8, flat=.28, **fine)
    return foot + .42 + .012


def commutator():
    """The "Swiss" commutator: two layers of square brass bars crossing on ebonite standards, joined by plugs. 0.52 x 0.34."""
    w, d = .52, .34
    plinth(w, d, 0, T, .024, .006, light='map')
    for x in (-w / 2 + .035, w / 2 - .035):
        for z in (.045, d - .045):
            with c.frame((x, .024, z)):
                lathe([(.019, 0), (.019, .006), (.013, .010), (.013, .078), (.017, .082), (.017, .090), (0, .090)], E, seg=20, **fine)
    for z in (.045, d - .045):
        c.box((-w / 2 + .010, w / 2 - .010), (.112, .134), (z - .014, z + .014), E, bevel=.002, **fine)
    for q in range(5):                                                      # lower bars run back to front
        x = -.16 + .08 * q
        c.box((x - .011, x + .011), (.090, .112), (.015, d - .015), B, bevel=.0015, **fine)
    for q in range(4):                                                      # upper bars run across
        z = .085 + .0567 * q
        c.box((-w / 2 + .004, w / 2 - .004), (.134, .156), (z - .011, z + .011), B, bevel=.0015, **fine)
        put('terminal', w / 2 - .020, .156, z, scale=1.1)
        for r in range(5):
            with c.frame((-.16 + .08 * r, .156, z)):
                lathe([(.0070, .0003), (.0045, .0004)], E, seg=12, **fine)
    for r, q in ((0, 1), (1, 3), (2, 0), (3, 2), (4, 1)):                   # plugs with ebonite handles
        with c.frame((-.16 + .08 * r, .156, .085 + .0567 * q)):
            lathe([(.006, 0), (.0075, .012), (.012, .014), (.012, .022), (.008, .026), (.009, .040), (.012, .066), (.010, .080), (0, .082)], B, seg=18, **fine)
            lathe([(.0095, .026), (.0105, .040), (.0135, .066), (.0115, .081), (0, .083)], E, seg=20, **fine)


def spiral():
    """The high-frequency inductance: a coil of heavy square copper between two ebonite rings, 0.50 long, on a sloping bracket."""
    r, L, turns = .150, .46, 10
    with along(-L / 2, 0, 0):
        steps = 30
        n = turns * steps
        V, a = [], .0055
        for i in range(n + 1):
            q, y = 2 * math.pi * i / steps, .02 + (L - .04) * i / n
            s, k = math.sin(q), math.cos(q)
            for rr, yy in ((r - a, y - a), (r + a, y - a), (r + a, y + a), (r - a, y + a)):
                V.append((rr * s, yy, rr * k))
        F = [[i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j] for i in range(n) for j in range(4)]
        F = [f[::-1] for f in F]
        c.mesh(V, F, CU, light='fine', angle=30)
        for y in (0, L - .014):
            lathe([(.120, y), (r + .024, y), (r + .026, y + .003), (r + .026, y + .011), (r + .024, y + .014), (.120, y + .014), (.120, y)], E, seg=56, **fine)
        for q in range(4):
            t = math.pi / 4 + math.pi / 2 * q
            c.tube([((r - .016) * math.sin(t), .004, (r - .016) * math.cos(t)), ((r - .016) * math.sin(t), L - .004, (r - .016) * math.cos(t))], .010, E, seg=12, **fine)
        lathe([(.016, -.028), (.016, -.012), (.124, -.004), (.124, .010), (0, .010)], E, seg=36, **fine)          # the closed end, with its handle
        lathe([(0, -.080), (.012, -.078), (.018, -.066), (.016, -.050), (.009, -.036), (.009, -.026)], E, seg=22, **fine)
    c.tube([(-.10, r + .030, 0), (.12, r + .030, 0)], .006, B, seg=10, **fine)
    c.box((.0, .024), (r + .006, r + .042), (-.012, .012), B, bevel=.002, **fine)


def slab_case(w, h, d, sockets, front='mahogany'):
    """A wooden wall case with brass plug sockets in ebonite bushes on its face: jigger and tuning inductances. Origin: middle of the back."""
    mat = f'wood_{front}'
    for y in (-h / 2 + .06, h / 2 - .06):
        c.box((-w / 2 - .035, w / 2 + .035), (y - .03, y + .03), (0, .030), mat, bevel=.003, drop='z-', light='map')
        for s in (-1, 1):
            put('bolt', s * (w / 2 + .018), y, .030, True, .7)
    c.box((-w / 2, w / 2), (-h / 2, h / 2), (.030, .030 + d), mat, bevel=.005, drop='z-', light='map')
    z = .030 + d
    c.box((-w / 2 - .008, w / 2 + .008), (-h / 2 - .008, h / 2 + .008), (z - .001, z + .016), mat, bevel=.005, light='map')
    z += .016
    for x in (-w / 2 + .018, 0, w / 2 - .018):
        for y in (-h / 2 + .016, h / 2 - .016):
            put('screw', x, y, z, True, 1.4)
    for x, y in sockets:
        with out(x, y, z):
            lathe([(.020, 0), (.020, .003), (.0145, .006), (.0145, .058), (.012, .062), (.009, .062)], E, seg=15, **fine)
            lathe([(.0095, .058), (.0095, .072), (.006, .074), (.006, .066), (0, .066)], B, seg=11, **fine)
    return z


def plug(x, y, z, path, r=.0075):
    """A plug on a flexible lead, pushed into a socket at (x, y, z)."""
    with out(x, y, z + .070):
        lathe([(.006, -.004), (.0135, 0), (.0145, .006), (.0145, .050), (.010, .060), (.008, .060)], E, seg=20, **fine)
    lead([(x, y, z + .120), *path], r)


def jigger():
    """The oscillation transformer: the upper case slides on the lower to set the coupling. 0.81 high in all, as a wall piece."""
    a = [(-.105, .10), (-.105, .02), (-.100, -.06), (-.045, -.115), (.045, -.115), (.100, -.06), (.105, .02), (.105, .10)]
    z = slab_case(.42, .44, .22, a)
    picture('plate', (-.045, .045), (.155, .185), z + .0005)
    c.box((-.19, .19), (-.42, -.235), (0, .19), M, bevel=.005, drop='z-', light='map')
    for s in (-1, 1):                                                       # brass slides and thumb screws
        c.box((s * .222 - .006, s * .222 + .006), (-.40, .20), (.13, .16), B, bevel=.0015, **fine)
        with along(s * .228 if s > 0 else -.252, -.12, .145):
            knurl(.012, 0, .024, B, 16)
        with out(s * .08, -.33, .19):
            lathe([(.022, 0), (.022, .003), (.016, .006), (.016, .046), (.012, .050)], E, seg=22, **fine)
            lathe([(.010, .046), (.010, .060), (.016, .061), (.016, .066), (.006, .067), (.006, .078), (0, .078)], B, seg=18, **fine)
    picture('metres', (-.10, .10), (-.275, -.250), .1906)
    return z


def tuning_lamp():
    """A turn or two of the aerial lead in a coil, with a small lamp that glows brightest when the circuits agree. Stands on a wall."""
    c.box((-.082, .082), (-.082, .082), (0, .018), T, bevel=.004, drop='z-', **fine)
    with along(-.056, .030, .052):
        helix(.026, .004, .108, 13, .0032, CU, seg=6, steps=18)
        for y in (0, .108):
            lathe([(0, y), (.032, y), (.032, y + .005), (0, y + .005)], E, seg=26, **fine)
    c.tube([(.0, -.045, .022), (.0, -.045, .080), (-.004, .026, .084)], .004, B, seg=8, **fine)
    with out(-.004, .030, .080):
        lathe([(.005, 0), (.005, .008), (.011, .014), (.012, .024), (.007, .032), (0, .033)], E, seg=18, **fine)
    with out(.046, -.045, .018):
        lathe([(.012, 0), (.012, .018), (.009, .021)], B, seg=16, **fine)
        lathe([(.008, .020), (.014, .030), (.015, .040), (.009, .052), (0, .056)], 'glow_pilot', seg=18, **fine)
    for x in (-.055, .0):
        put('terminal', x, -.055, .018, True, 1.2)
    four_screws(.07, .07, .018)


def earth_arrester():
    """Two brass plates a hair apart on mica, with a crown of lugs: the aerial's way to earth."""
    c.box((-.105, .105), (-.105, .105), (0, .016), T, bevel=.004, drop='z-', **fine)
    with out(0, 0, .016):
        lathe([(.088, 0), (.088, .008), (.085, .010), (.060, .010)], B, seg=48, **fine)
        lathe([(.078, .010), (.078, .0115)], CHINA, seg=40, **fine)
        lathe([(.074, .0115), (.074, .020), (.071, .022), (.020, .022), (.016, .040), (0, .040)], B, seg=48, **fine)
        for q in range(8):
            a = 2 * math.pi * q / 8
            r = .055
            with c.frame((r * math.sin(a), .022, r * math.cos(a)), right=(math.cos(a), 0, -math.sin(a))):
                lathe([(.012, 0), (.012, .003), (.008, .004)], CHINA, seg=14, **fine)
                lathe([(.0085, .004), (.0085, .011), (.004, .012), (.004, .017), (0, .017)], B, seg=6, **fine)
                c.tube([(0, .006, .004), (0, .006, .030), (0, .010, .050)], [.007, .0055, .005], B, seg=8, flat=.45, **fine)
    four_screws(.092, .092, .016, scale=1.3)


def transformer(w=.56, d=.44, h=.56):
    """The transformer: an oil tank with a teak lid, two low-tension and two high-tension terminals. Back at z = 0."""
    c.box((-w / 2, w / 2), (.03, h), (0, d), ZINC, bevel=.008, drop='y- z-', light='map')
    for y in (.06, h * .5, h - .03):
        c.box((-w / 2 - .007, w / 2 + .007), (y - .016, y + .016), (0, d + .007), ZINC, bevel=.003, drop='z-', light='map')
    for x in (-w / 2 + .05, w / 2 - .05):
        c.box((x - .04, x + .04), (-.005, .034), (.02, d - .02), T, bevel=.003, drop='y-', **fine)
    plinth(w, d, h, T, .032, .018, light='map')
    y = h + .032
    for x in (-.17, .17):
        with c.frame((x, y, d * .34)):
            bushing(.13, .026)
    for x in (-.10, -.035, .035, .10):
        with c.frame((x, y, d * .80)):
            bushing(.045, .015, wing=False)
    for s in (-1, 1):                                                       # iron lifting handles, wooden plug of the oil inlet
        c.tube(c.curve([(s * .235, y, d * .62), (s * .235, y + .045, d * .60), (s * .235, y + .050, d * .5), (s * .235, y + .045, d * .40), (s * .235, y, d * .38)], 5), .006, BLACK, seg=10, **fine)
        for z in (.03, d - .02):
            put('bolt', s * (w / 2 - .02), y, z, scale=.9)
    with c.frame((0, y, d * .42)):
        lathe([(.022, 0), (.024, .010), (.016, .018), (.020, .032), (.012, .040), (0, .041)], T, seg=20, **fine)
    picture('plate', (-.07, .07), (h * .66, h * .66 + .047), d + .0006)
    c.box((-.074, .074), (h * .66 - .004, h * .66 + .051), (d - .01, d + .0003), B, bevel=.001, drop='z-', **fine)


def choke():
    """An air-cored choke in its long case on two porcelain insulators, 0.44 long."""
    c.box((-.25, .25), (0, .024), (.03, .19), T, bevel=.004, light='map')
    for x in (-.14, .14):
        with c.frame((x, .024, .11)):
            lathe([(.040, 0), (.046, .008), (.036, .018), (.046, .028), (.046, .034), (.034, .042), (0, .042)], CHINA, seg=28, **fine)
    c.box((-.22, .22), (.064, .224), (.022, .198), E, bevel=.004, light='map')
    for x in (-.205, .205):
        for y in (.080, .208):
            put('screw', x, y, .198, True, 1.3)
    for s in (-1, 1):
        with along(.22 if s > 0 else -.252, .145, .11):
            lathe([(0, 0), (.009, 0), (.009, .010), (.013, .011), (.013, .021), (.009, .022), (.007, .032), (0, .032)], B, seg=16, **fine)
    picture('plate_small', (-.040, .040), (.135, .155), .1986)


def iron_inductance():
    """A low-frequency inductance: a coil over a sliding iron core, on a teak board, 0.44 long."""
    plinth(.44, .12, 0, T, .020, .004)
    with along(-.16, .066, .06):
        lathe([(0, 0), (.044, 0), (.044, .012), (.020, .012)], E, seg=30, **fine)
        windings(.034, .012, .248, 30, 'cable_flex', seg=20)
        lathe([(.020, .248), (.044, .248), (.044, .260), (.018, .260), (.018, .330), (.012, .336), (0, .336)], E, seg=30, **fine)
    for x in (-.198, .195):
        for z in (.025, .095):
            put('terminal', x, .020, z)


def bradfield(L=.62):
    """The Bradfield tube, where the aerial comes down through the deck: hangs from the origin along -y."""
    with c.frame((0, 0, 0), up=(0, -1, 0)):
        lathe([(.105, 0), (.105, .008), (.098, .014), (.052, .016), (.050, .052), (.044, .058), (.024, .060)], B, seg=44, **fine)
        for q in range(6):
            a = 2 * math.pi * q / 6
            c.stamp(ST['bolt'], (.082 * math.sin(a), .013, .082 * math.cos(a)), scale=.8)
        lathe([(.024, .058), (.024, L - .09), (.030, L - .085), (.030, L - .030), (.022, L - .024)], E, seg=28, **fine)
        for y in (.19, .29, .39):
            lathe([(.024, y - .010), (.050, y - .004), (.056, y), (.050, y + .004), (.024, y + .010)], E, seg=36, **fine)
        lathe([(.019, L - .030), (.021, L - .010), (.017, L + .010), (.012, L + .026), (0, L + .028)], B, seg=22, **fine)
        c.stamp(ST['wing'], (0, L + .022, 0), scale=1.4)


def cage_lamp():
    """A white glazed fitting with a clear lamp in a wire guard, hanging along +y from a ceiling."""
    lathe([(.075, 0), (.077, .010), (.070, .022), (.046, .034), (.040, .052), (.046, .060), (.046, .070), (.034, .074)], CHINA, seg=36, **fine)
    lathe([(.022, .062), (.022, .088), (.018, .092)], B, seg=18, **fine)
    lathe([(.016, .090), (.024, .104), (.034, .128), (.035, .148), (.026, .172), (.010, .186), (0, .190)], 'glow_bulb', seg=26, **fine)
    for q in range(6):
        a = 2 * math.pi * q / 6
        s, k = math.sin(a), math.cos(a)
        c.tube(c.curve([(.044 * s, .064, .044 * k), (.058 * s, .10, .058 * k), (.056 * s, .165, .056 * k), (.030 * s, .206, .030 * k), (0, .216, 0)], 4), .0019, S, seg=5, **fine)
    for y, r in ((.105, .0585), (.165, .056)):
        c.tube([(r * math.sin(q), y, r * math.cos(q)) for q in np.linspace(0, 2 * math.pi, 25)[:-1]], .0019, S, seg=5, closed=True, **fine)


def grating(w, d, pitch=.062, bar=.040):
    """A teak duckboard. Centred, on y = 0."""
    for x in (-w / 2 + .05, 0, w / 2 - .05):
        c.box((x - .025, x + .025), (0, .020), (-d / 2 + .01, d / 2 - .01), 'grating_teak', bevel=.002, drop='y- y+', light='map')
    n = int(d / pitch)
    for q in range(n):
        z = -d / 2 + (q + .5) * d / n
        c.box((-w / 2, w / 2), (.020, .038), (z - bar / 2, z + bar / 2), 'grating_teak', bevel=.004, drop='y-', light='map')


def tool_chest(w=.50, h=.30, d=.30):
    """The kit of tools and spares, in a box with rope handles."""
    c.box((-w / 2, w / 2), (0, h - .05), (0, d), T, bevel=.005, drop='y-', light='map')
    c.box((-w / 2 - .006, w / 2 + .006), (h - .047, h), (-.0, d + .006), T, bevel=.006, light='map')
    for s in (-1, 1):
        with c.frame((s * w / 2, h * .55, d / 2), right=(0, 0, -s)):
            c.box((-.075, .075), (-.016, .016), (0, .018), T, bevel=.003, drop='z-', **fine)
            c.tube(c.curve([(-.055, 0, .018), (-.055, -.03, .030), (0, -.060, .038), (.055, -.03, .030), (.055, 0, .018)], 5), .008, 'cable_flex', seg=8, **fine)
        with c.frame((s * w * .28, h - .03, d + .006)):
            c.box((-.016, .016), (-.045, .016), (0, .004), B, bevel=.001, drop='z-', **fine)
            c.tube([(-.010, -.02, .009), (.010, -.02, .009)], .0045, B, seg=8, **fine)
    for x in (-w / 2 + .012, w / 2 - .012):
        c.box((x - .014, x + .014), (.005, h - .055), (d - .001, d + .003), B, bevel=.001, drop='z-', **fine)

