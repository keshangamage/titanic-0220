"""The apparatus of the operating room. Each builder works in local axes: +x right, +y up, +z to the viewer, origin at the foot
(things on the table) or at the middle of the back (things on a wall). Sizes in metres, from the Oxford museum's records where known."""
import math

import numpy as np

from rooms import common as c
from rooms.wireless_kit import B, E, M, S, ST, T, UP, along, helix, knob, knurl, lathe, out, picture, plinth, put, ring, round_picture, sheet, twin, windings, wire

fine = {'light': 'fine'}


def four_screws(x, y, z, face=True, scale=1.0):
    for sx in (-x, x):
        for sy in (-y, y):
            put('screw', sx, sy, z, face, scale) if face else put('screw', sx, z, sy, False, scale)


# ------------------------------------------------------------------ receiving

def detector():
    """Marconi's magnetic detector, 480 x 210 x 130, on the wall. Its two discs are moving nodes; origin at the middle of the back."""
    w, h, d = .48, .21, .115
    c.box((-w / 2 - .018, w / 2 + .018), (-h / 2 - .018, h / 2 + .018), (0, .012), M, bevel=.004, drop='z-', light='map')
    c.box((-w / 2, w / 2), (-h / 2, h / 2), (.012, d), M, bevel=.003, drop='z-', light='map')
    ring(-w / 2 - .008, w / 2 + .008, -h / 2 - .008, h / 2 + .008, .012, [(0, 0), (0, .006), (.004, .010), (.008, .011), (.008, 0)], M, 'map')
    # a raised edge round the front, as if the glazed lid had been lifted off
    ring(-w / 2, w / 2, -h / 2, h / 2, d, [(0, 0), (0, .006), (.003, .009), (.009, .009), (.012, .005), (.012, 0)], M, 'map')
    # block with the two horseshoe magnets, feet down at the band
    c.box((-.074, .074), (-.03, .088), (d, d + .02), M, bevel=.003, drop='z-', **fine)
    for s in (-1, 1):
        P = c.curve([(s * .013 - .017, -.044, 0), (s * .030 - .021, .02, 0), (s * .036 - .021, .052, 0), (s * .036, .073, 0), (s * .036 + .021, .052, 0),
                     (s * .030 + .021, .02, 0), (s * .013 + .017, -.044, 0)], 4)
        c.tube(P + np.array([0, 0, d + .0265]), .0058, E, seg=8, **fine)
        put('screw', s * .036, .045, d + .0325, True, 1.5)
        c.box((s * .036 - .016, s * .036 + .016), (.037, .053), (d + .02, d + .0325), B, bevel=.0015, **fine)
    c.box((-.07, .07), (.012, .024), (d + .02, d + .034), M, bevel=.002, **fine)
    # bobbin of the two coils round the band, with its glass tube
    with along(-.026, -.0555, d + .021):
        lathe([(.0045, 0), (.013, 0), (.013, .004), (.006, .004)], E, seg=20, **fine)
        windings(.0085, .004, .022, 9, 'cable_green', seg=18)
        lathe([(.006, .022), (.0135, .022), (.0135, .030), (.006, .030)], E, seg=20, **fine)
        windings(.0085, .030, .048, 9, 'cable_green', seg=18)
        lathe([(.006, .048), (.013, .048), (.013, .052), (.0045, .052)], E, seg=20, **fine)
        lathe([(.0035, -.03), (.0035, .082)], 'glass_clear', seg=12, **fine)
    # ebonite strip with its lettered terminals: earth, telephones, telephones, aerial
    c.box((-.102, .102), (-.099, -.071), (d, d + .012), E, bevel=.002, drop='z-', **fine)
    picture('letters', (-.1, .1), (-.0985, -.0875), d + .0123)
    for k in range(4):
        put('terminal', -.075 + .05 * k, -.079, d + .012, True)
    for s in (-1, 1):
        wire([(s * .026, -.052, d + .021), (s * .03, -.06, d + .03), (s * .026, -.072, d + .022)], .0009, 'cable_green')
        put('screw', s * .096, -.085, d + .012, True)
    picture('plate_small', (-.032, .032), (.0735, .0865), d + .0204)
    # discs, with the wire band led round both
    R = .0555
    for n, s in ((1, -1), (2, 1)):
        with out(s * .155, 0, d):
            lathe([(.03, 0), (.03, .004), (.012, .008), (.012, .012)], B, seg=24, **fine)
        with c.moving(f'turn_detector_{n}', (s * .155, 0, d + .021)):
            with out(0, 0, -.009):
                lathe([(0, 0), (.059, 0), (.0595, .003), (.0555, .006), (.0595, .009), (.0555, .012), (.0595, .015), (.059, .018), (.052, .0195), (.018, .0195), (.016, .017), (0, .017)], E, seg=56, light='fine', angle=30)
                lathe([(.013, .017), (.013, .022), (.010, .024), (0, .024)], B, seg=6, **fine)
                for k in range(3):
                    q = 2 * math.pi * k / 3
                    c.stamp(ST['screw'], (.036 * math.sin(q), .0195, .036 * math.cos(q)), scale=1.3)
                for k in range(6):
                    q = 2 * math.pi * (k + .5) / 6
                    with c.frame((.045 * math.sin(q), .0196, .045 * math.cos(q))):
                        lathe([(.004, 0), (0, .0003)], B, seg=10, **fine)
    arc = [(-.155 + R * math.cos(q), R * math.sin(q), d + .021) for q in np.linspace(math.pi / 2, 3 * math.pi / 2, 20)]
    P = arc + [(.155 + R * math.cos(q), R * math.sin(q), d + .021) for q in np.linspace(-math.pi / 2, math.pi / 2, 20)]
    c.tube(P, .0013, 'cable_green', seg=6, closed=True, **fine)
    # winding key of the clockwork, and the starting lever
    with along(w / 2, .0, .055):
        lathe([(0, 0), (.016, 0), (.016, .003), (.0055, .005), (.0055, .062), (.008, .064), (.008, .074), (0, .075)], B, seg=20, **fine)
    c.tube([(w / 2 + .069, -.028, .055), (w / 2 + .069, .028, .055)], .0042, B, seg=10, **fine)
    for s in (-1, 1):
        with c.frame((w / 2 + .069, s * .028, .055), up=(0, s, 0), right=(1, 0, 0)):
            lathe([(.0042, 0), (.0062, .002), (.0062, .006), (0, .008)], B, seg=12, **fine)
    four_screws(w / 2 + .008, h / 2 + .008, .012, scale=1.3)


def drum(x, z, y, r=.04, h=.046, dial='knob_180'):
    """A round variable condenser in its brass drum, with a scaled ebonite knob."""
    with c.frame((x, y, z)):
        lathe([(r + .005, 0), (r + .005, .003), (r, .004), (r, h - .005), (r + .003, h - .004), (r + .003, h), (r - .004, h + .001), (0, h + .001)], B, seg=40, **fine)
        for k in range(3):
            q = 2 * math.pi * k / 3 + .5
            c.stamp(ST['screw'], ((r - .001) * math.sin(q), h, (r - .001) * math.cos(q)), scale=.8)
        with c.frame((0, h + .001, 0), right=(math.cos(x * 40), 0, math.sin(x * 40))):
            knob(r * .82, .026, dial)
        c.box((-.0012, .0012), (h, h + .008), (r - .004, r + .001), B, bevel=.0004, **fine)


def contact_arc(r, n, arm, picture_name=None, a0=-135, a1=135, face=(0, 0, 0)):
    """Studs in an arc with a sliding arm and its knob, on a panel facing +z. arm: angle in degrees, clockwise from the top."""
    x, y, z = face
    for k in range(n):
        q = math.radians(a0 + (a1 - a0) * k / (n - 1))
        put('stud', x + r * math.sin(q), y + r * math.cos(q), z, True)
    q = math.radians(arm)
    s, k = math.sin(q), math.cos(q)
    c.tube([(x, y, z + .006), (x + s * r * .6, y + k * r * .6, z + .0065), (x + s * (r + .003), y + k * (r + .003), z + .0042)], [.0045, .0036, .003], B, seg=8, flat=.45, **fine)
    with out(x, y, z + .002):
        with c.frame((0, 0, 0), right=(k, 0, s)):
            knob(r * .66, .026, picture_name)


def multiple_tuner():
    """The multiple tuner, 480 wide, 200 deep: three condensers in brass drums on an ebonite and mahogany case."""
    w, d, h = .48, .195, .125
    plinth(w, d, 0, M, .012, .009)
    c.box((-w / 2, w / 2), (.012, h), (0, d - .008), M, bevel=.003, drop='y-', light='map')
    c.box((-w / 2, w / 2), (.012, h), (d - .008, d), E, bevel=.002, drop='z-', light='map')
    plinth(w, d, h, E, .008, .006)
    top = h + .008
    for x in (-.155, 0, .155):
        drum(x, .092, top)
    # front: stud switch at the left, tuning knob in the middle, change-over levers at the right
    round_picture('arc', .060, (-.165, .066, d + .0003), seg=40)
    contact_arc(.043, 17, 40, 'knob_100', face=(-.165, .066, d))
    with out(-.01, .064, d):
        knob(.036, .03, 'knob_180')
    c.box((.055, .222), (.093, .099), (d + .003, d + .006), B, bevel=.001, **fine)
    for k, x in enumerate((.068, .208)):
        with c.frame((x, .062, d + .001), up=(.28, 1, 0), right=(1, -.28, 0)):
            c.box((-.0045, .0045), (-.03, .038), (.001, .0035), B, bevel=.0008, **fine)
            with out(0, -.028, .003):
                knurl(.0075, 0, .011, E, 12)
        put('screw', x, .062, d + .0045, True, 1.4)
        for q in (-1, 0, 1):
            put('stud', x + .013 * q - .010, .029 if k else .031, d, True)
            put('stud', x + .013 * q + .008, .103, d, True)
    picture('plate', (.108, .168), (.040, .060), d + .0004)
    for x, y in ((-.228, .115), (.228, .115), (-.228, .022), (.228, .022), (-.08, .115), (-.08, .022)):
        put('screw', x, y, d, True, .9)
    # end knob
    with along(w / 2, .06, .1):
        knob(.024, .03)
    # terminals and the small protective spark gap
    for x in (-.223, .223):
        put('terminal', x, top, .045)
        put('terminal', x, top, .155)
    c.box((-.098, -.058), (top, top + .006), (.150, .172), E, bevel=.0015, **fine)
    for s in (-1, 1):
        with c.frame((-.078 + s * .013, top + .006, .161)):
            lathe([(.005, 0), (.005, .016), (.0035, .018), (0, .018)], B, seg=10, **fine)
        with along(-.078 + s * .012, top + .018, .161):
            lathe([(.0022, -.010 if s < 0 else .002), (.0022, -.002 if s < 0 else .012)], B, seg=8, **fine)
    with along(-.078 + .025, top + .018, .161):
        knurl(.006, 0, .006, B, 10)


def valve_tuner():
    """The valve receiver's tuner, with two glow-lamp valves standing on its top."""
    w, d, h = .40, .22, .15
    plinth(w, d, 0, M, .012, .009)
    c.box((-w / 2, w / 2), (.012, h), (0, d), M, bevel=.003, drop='y-', light='map')
    plinth(w, d, h, E, .008, .006)
    top = h + .008
    drum(-.115, .11, top, .042, .05)
    drum(.105, .11, top, .042, .05)
    c.box((-.17, -.035), (.024, .140), (d, d + .006), E, bevel=.0015, drop='z-', **fine)
    round_picture('arc', .055, (-.103, .080, d + .0063), seg=40)
    contact_arc(.040, 17, -60, 'knob_100', face=(-.103, .080, d + .006))
    for x in (-.163, -.042):
        for y in (.031, .133):
            put('screw', x, y, d + .006, True, .8)
    # sliding resistances: two wire-wound tubes with brass rods, on the front at the right
    for y in (.112, .062):
        with along(.02, y, d + .017):
            windings(.0095, .008, .132, 30, 'cable_green', seg=11)
            for q in (0, .132):
                lathe([(0, q), (.014, q), (.014, q + .008), (0, q + .008)], E, seg=16, **fine)
        c.tube([(.026, y + .017, d + .017), (.154, y + .017, d + .017)], .0026, B, seg=8, **fine)
        x = .075 if y > .1 else .115
        c.box((x - .007, x + .007), (y + .009, y + .023), (d + .008, d + .026), B, bevel=.001, **fine)
        with out(x, y + .016, d + .026):
            knurl(.0065, 0, .010, E, 12)
    picture('plate_small', (.062, .118), (.022, .034), d + .0004)
    # two valves: a glass bulb with a filament and a metal cylinder, on ebonite sockets
    for k, x in enumerate((-.022, .020)):
        with c.frame((x, top, .075)):
            lathe([(.017, 0), (.017, .010), (.013, .013), (.013, .026), (0, .026)], E, seg=20, **fine)
            lathe([(.0135, .022), (.0135, .034), (.011, .036), (0, .0362)], B, seg=20, **fine)
            lathe([(.0085, .036), (.012, .044), (.0145, .058), (.014, .074), (.010, .086), (.004, .092), (0, .0945)], 'glass_clear', seg=20, **fine)
            lathe([(.0062, .052), (.0062, .070)], S, seg=14, **fine)
            lathe([(.0058, .070), (.0058, .052)], S, seg=14, **fine)
            c.tube([(-.002, .036, 0), (-.0022, .066, 0), (0, .073, 0), (.0022, .066, 0), (.002, .036, 0)], .0006, 'glow_pilot' if k else S, seg=5, **fine)
            wire([(.0062, .06, 0), (.012, .05, .002), (.02, .035, .008), (.026, .004, .016)], .0007, 'cable_black')
    for x in (-.185, -.06, .055, .185):
        put('terminal', x, top, .035 if abs(x) > .1 else .18)


def key(moving=True, wood=M, side=True):
    """A manipulating key, 280 deep. The operator's end is +z. With `moving`, its lever is the node key_arm."""
    w, d = .13, .235
    with c.frame((0, 0, -d / 2)):
        plinth(w, d, 0, wood, .012, .007)
        c.box((-w / 2, w / 2), (.012, .026), (0, d), wood, bevel=.003, drop='y-', **fine)
        picture('plate', (-.034, .034), (.0135, .0255), d + .0004)
    y = .026
    # brass rails under the lever, the trunnion, the front and back contacts
    c.box((-.018, .018), (y, y + .003), (-.085, .055), B, bevel=.0008, drop='y-', **fine)
    c.box((-.058, .058), (y, y + .004), (.018, .034), B, bevel=.001, drop='y-', **fine)
    for s in (-1, 1):
        c.prism([(s * .009, -.052), (s * .018, -.052), (s * .018, -.026), (s * .009, -.026)][:: 1 if s < 0 else -1], y, y + .032, B, bevel=.0015, light='fine')
        with along(s * .018 if s > 0 else -.03, y + .024, -.039):
            knurl(.0065, 0, .012, B, 10)
    with c.frame((0, y + .003, .026)):
        lathe([(.009, 0), (.009, .004), (.006, .005), (.006, .013), (.004, .014), (0, .014)], B, seg=16, **fine)
    with c.frame((0, y + .003, -.078)):
        lathe([(.007, 0), (.007, .012), (.004, .013), (0, .013)], B, seg=14, **fine)

    def lever():
        # local axes of the lever: +x towards the operator, +y up; pivot at the origin
        c.box((-.05, .062), (-.0055, .0045), (-.0065, .0065), B, bevel=.0012, **fine)
        c.tube([(0, 0, -.02), (0, 0, .02)], .004, S, seg=10, **fine)
        for x, h in ((-.042, .024), (.034, .014), (-.02, .014)):
            with c.frame((x, .0045, 0)):
                lathe([(.003, 0), (.003, h)], B, seg=8, **fine)
                knurl(.0072, h * .30, h * .30 + .005, B, 12)
                knurl(.0062, h * .72, h, B, 12)
        with c.frame((.065, -.004, 0)):                                      # the double knob: a wide skirt and a mushroom above it
            lathe([(.006, -.006), (.030, -.003), (.0315, 0), (.030, .003), (.014, .005), (.009, .008), (.0085, .015), (.013, .019), (.0235, .022), (.025, .025), (.0235, .028), (.012, .0305), (0, .031)], E, seg=40, **fine)
    pivot = ((0, y + .024, -.039), (0, 0, 1), UP)
    if moving:
        with c.moving('key_arm', *pivot):
            lever()
    else:
        with c.frame(*pivot):
            lever()
    # the coiled spring behind the pivot
    with c.frame((0, y + .003, -.062)):
        helix(.005, 0, .017, 6, .0007, S, seg=4, steps=12)
    for x, z in ((-.052, -.1), (0, -.104), (.052, -.1), (-.052, -.055), (.052, -.055), (.050, .026)):
        put('terminal', x, y, z)
    if side:                                                                # the long side lever that puts the aerial on the receiver
        c.tube([(-.076, y + .010, -.094), (-.076, y + .008, .05), (-.077, y + .002, .13)], [.0055, .005, .0045], B, seg=8, flat=.6, **fine)
        with along(-.082, y + .010, -.094):
            lathe([(.011, 0), (.011, .012), (.008, .014), (.004, .03), (0, .03)], B, seg=18, **fine)
        with c.frame((-.077, y, .130)):
            lathe([(.005, -.012), (.0055, .008), (.011, .012), (.012, .016), (.008, .019), (.020, .026), (.021, .029), (.019, .032), (0, .034)], E, seg=28, **fine)
        c.box((-.082, -.062), (y - .012, y - .002), (.026, .044), B, bevel=.001, **fine)
    for x in (-.055, .055):
        put('screw', x, y, .105, scale=1.4)


def ten_inch_coil():
    """The emergency transmitter: a ten-inch induction coil with its spark rods, 620 long."""
    w, d, h = .62, .24, .085
    plinth(w, d, 0, T, .014, .010)
    c.box((-w / 2, w / 2), (.014, h), (0, d), T, bevel=.004, drop='y-', light='map')
    plinth(w, d, h - .002, T, .010, .007)
    y, z = h + .008 + .098, d / 2
    with along(-.13, y, z):
        lathe([(.055, -.012), (.055, 0), (.094, 0), (.096, .003), (.096, .013), (.093, .016), (.080, .016), (.080, .030), (.084, .032), (.084, .036)], E, seg=48, **fine)
        lathe([(.082, .036), (.082, .374)], E, seg=48, **fine)
        lathe([(.084, .374), (.084, .378), (.080, .380), (.080, .394), (.093, .394), (.096, .397), (.096, .407), (.094, .410), (.040, .410), (.040, .416), (0, .416)], E, seg=48, **fine)
        lathe([(0, -.03), (.021, -.03), (.021, -.012), (.055, -.012)], S, seg=28, **fine)      # the bundle of iron wires that is its core
        for k in range(18):
            q = 2 * math.pi * k / 18
            with c.frame((.013 * math.sin(q), -.0305, .013 * math.cos(q)), up=(0, -1, 0)):
                lathe([(.0022, 0), (0, .001)], S, seg=6, **fine)
    for x in (-.115, .264):                                                  # feet under the cheeks
        c.box((x - .012, x + .012), (h + .006, h + .032), (z - .06, z + .06), E, bevel=.002, **fine)
    # discharge rods on ebonite pillars
    for s, x in ((1, -.075), (-1, .235)):
        with c.frame((x, y + .080, z)):
            lathe([(.013, 0), (.012, .01), (.009, .014), (.009, .072), (.011, .076), (.011, .080), (0, .080)], E, seg=20, **fine)
            lathe([(.0095, .080), (.0095, .098), (.006, .102), (0, .103)], B, seg=16, **fine)
            c.stamp(ST['wing'], (0, .102, 0), scale=.8)
        a, b = x - s * .045, x + s * .105
        c.tube([(a, y + .170, z), (b, y + .170, z)], .003, B, seg=8, **fine)
        with along(b, y + .170, z):
            lathe([(0, -.008), (.006, -.006), (.008, 0), (.006, .006), (0, .008)], B, seg=14, **fine)
        with along(a - (.04 if s > 0 else 0), y + .170, z):
            lathe([(0, 0), (.008, .002), (.009, .038), (.006, .040), (0, .040)], E, seg=14, **fine)
        wire([(x, y + .162, z), (x + s * .012, y + .13, z - .03), (x + s * .004, y + .09, z - .02)], .0014, 'cable_green')
    # hammer break at the left end
    t = h + .008
    c.box((-.292, -.180), (t, t + .010), (z - .075, z + .075), E, bevel=.002, **fine)
    c.box((-.226, -.208), (t + .010, t + .108), (z - .010, z + .010), B, bevel=.0015, **fine)
    c.box((-.2005, -.1985), (t + .010, t + .09), (z - .008, z + .008), S, bevel=.0004, **fine)
    with along(-.199, y, z):
        lathe([(0, 0), (.018, 0), (.019, .003), (.019, .018), (.017, .021), (0, .021)], S, seg=24, **fine)
    with along(-.262, t + .078, z):
        lathe([(.0035, 0), (.0035, .06)], B, seg=8, **fine)
        knurl(.013, -.004, .004, B, 18)
        knurl(.009, .018, .024, B, 14)
    with along(-.258, t + .044, z):
        lathe([(.003, 0), (.003, .05)], B, seg=8, **fine)
        knurl(.009, -.004, .003, E, 14)
    # commutator and terminals
    with along(-.285, t + .034, z + .052):
        lathe([(0, 0), (.014, 0), (.014, .030), (0, .030)], E, seg=20, **fine)
        lathe([(.0145, .006), (.0145, .024)], B, seg=20, arc=130, **fine)
        lathe([(.004, .030), (.004, .046), (0, .046)], B, seg=10, **fine)
    c.box((-.244, -.238), (t + .026, t + .044), (z + .036, z + .068), E, bevel=.002, **fine)
    for x in (-.288, -.252, -.216):
        put('terminal', x, t + (.010 if x > -.293 else 0), z - .058)
    for x in (-.29, .29):
        for q in (.02, d - .02):
            put('terminal' if x > 0 else 'screw', x, h + .008, q, scale=1.1)
    for x in (.1, .16):
        put('terminal', x, h + .008, d - .018)
    picture('plate', (-.045, .045), (.036, .066), d + .0004)


def relay():
    """The magnetic key: two electromagnets, an iron armature and heavy contacts that break the transformer's current."""
    w, d = .185, .155
    plinth(w, d, 0, T, .014, .008)
    c.box((-w / 2, w / 2), (.014, .024), (0, d), T, bevel=.003, drop='y-', **fine)
    y = .024
    for x in (-.034, .034):
        with c.frame((x, y, .05)):
            lathe([(.027, 0), (.028, .002), (.028, .006), (.014, .006)], E, seg=28, **fine)
            windings(.0245, .006, .060, 12, 'cable_green', seg=20)
            lathe([(.014, .060), (.028, .060), (.028, .064), (.027, .066), (.010, .066), (.010, .073), (0, .073)], E, seg=28, **fine)
            lathe([(.010, .066), (.010, .0735), (0, .0735)], S, seg=16, **fine)
    c.box((-.06, .06), (y + .076, y + .087), (.036, .064), S, bevel=.0015, **fine)
    c.box((-.012, .012), (y + .078, y + .084), (.06, .115), B, bevel=.001, **fine)
    for x in (-.074, .074):
        with c.frame((x, y, .05)):
            lathe([(.010, 0), (.010, .004), (.006, .006), (.006, .098), (.004, .1), (0, .1)], B, seg=16, **fine)
        with c.frame((x, y + .1, .05)):
            knurl(.0095, -.004, .004, B, 14)
    c.box((-.082, .082), (y + .101, y + .106), (.044, .056), B, bevel=.001, **fine)
    for x in (-.03, .03):
        with c.frame((x, y + .088, .05)):
            lathe([(.003, 0), (.003, .034)], B, seg=8, **fine)
            knurl(.008, .020, .026, B, 12)
            knurl(.0095, .031, .038, E, 14)
    with c.frame((0, y, .108)):                                              # the main contact, its faces wide against burning
        lathe([(.016, 0), (.016, .006), (.009, .009), (.009, .050), (.013, .052), (.013, .064), (0, .064)], B, seg=20, **fine)
        lathe([(.012, .067), (.012, .076), (.006, .078)], B, seg=20, **fine)
    for x in (-.075, -.042, .042, .075):
        put('terminal', x, y, .132, scale=1.15)
    picture('plate_small', (-.028, .028), (.0145, .0235), d + .0004)


def headphones(cord):
    """A pair of telephones on a sprung steel band, lying as they were put down. The band lies back along -z. cord: where it leads."""
    for s in (-1, 1):
        with c.frame((s * .068, .017, 0), up=(s * .30, 1, .10), right=(1, -s * .30, 0)):
            lathe([(0, -.015), (.024, -.015), (.029, -.012), (.0305, -.008), (.0305, -.002), (.0285, .0005), (.031, .002), (.031, .007), (.027, .0105), (.017, .011), (.008, .0085), (0, .008)], E, seg=36, **fine)
            lathe([(.0308, -.007), (.0315, -.006), (.0315, -.003), (.0308, -.002)], B, seg=36, **fine)
            lathe([(.0045, .0088), (0, .0089)], S, seg=12, **fine)
            knurl(.005, -.019, -.015, B, 10)
    for k, lift in enumerate((.0, .012)):
        q = np.linspace(-.12, math.pi + .12, 26)
        P = [((.074 + .004 * k) * math.cos(a), .020 + lift + .012 * math.sin(a), -.010 - (.125 - .012 * k) * math.sin(a)) for a in q]
        c.tube(P, .0021, S, seg=7, flat=.6, **fine)
    for s in (-1, 1):
        c.box((s * .074 - .004, s * .074 + .004), (.012, .036), (-.009, -.003), B, bevel=.001, **fine)
    j = np.array(cord[0], float)
    for s in (-1, 1):
        wire([(s * .068, .004, .026), (s * .06, .003, .045), (s * .025 + j[0] * .5, .003, .06), tuple(j)], .0014, 'cable_green')
    twin(cord, .0014, 'cable_green', 'cable_flex', pitch=.02)


# ------------------------------------------------------------------ on the walls

def clock(names, r=.125):
    """A round clock. names: nodes of the hour and minute hands. Origin at the middle of the back."""
    with out(0, 0, 0):
        lathe([(r + .026, 0), (r + .029, .006), (r + .029, .040), (r + .024, .048), (r + .016, .052)], E, seg=64, **fine)
        lathe([(r + .016, .052), (r + .013, .058), (r + .006, .060), (r - .001, .056), (r - .002, .044)], B, seg=64, **fine)
    round_picture('clock', r, (0, 0, .044), seg=64)
    for name, L, w, z, tail in ((names[0], .068, .0062, .0475, .016), (names[1], .101, .0042, .0505, .022)):
        with c.moving(name, (0, 0, z)):
            tip = L * .68
            P = [(-w * .35, -tail), (w * .35, -tail), (w * .5, 0), (w, tip * .9), (w * .5, tip), (0, L), (-w * .5, tip), (-w, tip * .9), (-w * .5, 0)]
            n = len(P)
            V = [(x, y, 0) for x, y in P] + [(x, y, .0012) for x, y in P]
            c.mesh(V, [[n + k for k in range(n)]] + [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)], E, light='fine', angle=20)
            with out(0, 0, .0012):
                lathe([(.0072, 0), (.0066, .0016), (0, .002)], E if name == names[0] else B, seg=18, **fine)
    with out(0, 0, .056):
        lathe([(r - .001, 0), (r * .7, .004), (r * .35, .006), (0, .0066)], 'glass_clear', seg=40, **fine)
    with out(r * .72, -r * .92, .02):
        lathe([(.006, .026), (.006, .031), (.0035, .033), (0, .033)], B, seg=12, **fine)


def gimbal_lamp(cord):
    """A cabin lamp in gimbals, with a glass shade. Origin at the middle of the wall plate. Returns the middle of the bulb."""
    with out(0, 0, 0):
        lathe([(.058, 0), (.058, .004), (.053, .008), (.050, .008), (.047, .012), (.036, .013), (.030, .019), (.014, .023), (.010, .030), (.010, .052), (.013, .054), (.013, .060), (0, .062)], B, seg=44, **fine)
    for k in range(3):
        q = 2 * math.pi * k / 3 + .5
        put('screw', .044 * math.sin(q), .044 * math.cos(q), .012, True, 1.2)
    z = .118
    q = np.linspace(0, 2 * math.pi, 37)[:-1]
    c.tube([(.052 * math.sin(a), 0, z + .052 * math.cos(a)) for a in q], .0045, B, seg=10, closed=True, **fine)     # outer ring
    for s in (-1, 1):
        with along(s * .052 - .008, 0, z):
            lathe([(0, 0), (.006, .001), (.006, .015), (0, .016)], B, seg=12, **fine)
        c.tube([(s * .036, 0, z), (s * .048, 0, z)], .003, B, seg=8, **fine)
    c.tube([(.036 * math.sin(a), 0, z + .036 * math.cos(a)) for a in q], .0035, B, seg=8, closed=True, **fine)
    with c.frame((0, 0, z)):
        # body: weight below, stem, gallery that holds the glass
        lathe([(0, -.112), (.006, -.110), (.009, -.104), (.005, -.099), (.020, -.090), (.031, -.072), (.033, -.058), (.029, -.044), (.018, -.034), (.012, -.028), (.017, -.020), (.017, .012), (.012, .018),
                 (.013, .036), (.026, .044), (.034, .050), (.034, .054), (.030, .056)], B, seg=36, **fine)
        for k in range(12):
            a = 2 * math.pi * k / 12
            with c.frame((.0335 * math.sin(a), .054, .0335 * math.cos(a)), right=(math.cos(a), 0, -math.sin(a))):
                lathe([(.003, 0), (.0024, .006), (0, .011)], B, seg=6, **fine)
        lathe([(.013, .048), (.013, .062), (0, .064)], B, seg=16, **fine)
        lathe([(.010, .062), (.013, .070), (.024, .088), (.027, .104), (.022, .120), (.010, .130), (0, .133)], 'glow_bulb', seg=24, **fine)
        # flared glass chimney and the conical shade above it
        lathe([(.029, .054), (.036, .068), (.040, .088), (.034, .112), (.030, .126), (.036, .150)], 'glass_clear', seg=32, **fine)
        with c.frame((0, .128, 0)):
            lathe([(.105, 0), (.103, .003), (.070, .040), (.040, .072), (.030, .080)], 'glow_opal', seg=44, **fine)
            lathe([(.030, .078), (.0675, .037), (.101, .001), (.105, 0)], 'glow_opal', seg=44, **fine)
            lathe([(.1055, -.002), (.108, 0), (.1055, .004), (.103, .003), (.1055, -.002)], B, seg=44, **fine)
            lathe([(.032, .078), (.032, .083), (.018, .088), (.010, .092), (.006, .098), (.009, .104), (.005, .112), (0, .120)], B, seg=28, **fine)
        for k in range(3):
            a = 2 * math.pi * k / 3
            s, t = math.sin(a), math.cos(a)
            c.tube(c.curve([(.034 * s, .052, .034 * t), (.062 * s, .078, .062 * t), (.082 * s, .118, .082 * t), (.09 * s, .138, .09 * t)], 4), .0017, B, seg=6, **fine)
    twin([(0, -.086, z - .02), (-.004, -.104, z - .05)] + cord, .0017, 'cable_flex', 'cable_green')
    return 0, .1, z


def clip_board(w=.215, h=.335):
    """A thin board with papers under a spring clip."""
    c.box((-w / 2, w / 2), (-h / 2, h / 2), (0, .006), T, bevel=.0015, drop='z-', **fine)
    for k, (n, dx, dy, tilt) in enumerate((('notice', .003, -.014, .02), ('written', -.004, -.022, -.03), ('form', .002, -.026, .012))):
        with c.frame((dx, dy, .0065 + .0012 * k), (math.cos(tilt), math.sin(tilt), 0), (-math.sin(tilt), math.cos(tilt), 0)):
            q = w * (.94 - .03 * k)
            sheet(n, (-q / 2, q / 2), (-h * .45 + .02 * k, h * .43), .009, seed=k)
    with c.frame((0, h * .42, .008)):
        c.box((-.033, .033), (-.010, .014), (0, .003), B, bevel=.001, **fine)
        c.tube([(-.026, .012, .006), (.026, .012, .006)], .0045, S, seg=10, **fine)
        c.box((-.030, .030), (-.016, .004), (.004, .006), B, bevel=.001, **fine)
        c.tube(c.curve([(-.012, .004, .006), (-.013, .022, .016), (0, .030, .020), (.013, .022, .016), (.012, .004, .006)], 5), .0018, S, seg=6, **fine)


def aerial_socket(lead=None, r=.076):
    """An ebonite wall socket for the aerial: disc, brass bush and plug with a wing nut."""
    with out(0, 0, 0):
        lathe([(r, 0), (r, .010), (r - .003, .014), (r - .012, .015), (r - .016, .019), (.034, .022), (.028, .027), (.022, .046), (.018, .050), (.013, .050)], E, seg=48, **fine)
        lathe([(.013, .046), (.013, .056), (.009, .060), (.009, .070), (0, .070)], B, seg=20, **fine)
        c.stamp(ST['wing'], (0, .070, 0), scale=1.2)
        for k in range(4):
            q = math.pi / 4 + k * math.pi / 2
            c.stamp(ST['screw'], ((r - .009) * math.sin(q), .0148, (r - .009) * math.cos(q)), scale=1.5)
    if lead:
        wire([(0, 0, .058)] + lead, .0075, 'cable_black', n=8, seg=12)


def battery_box(cord):
    """A six-volt accumulator for the valves, in a polished case with a plug. Back at z = 0, standing on y = 0."""
    w, h, d = .245, .235, .19
    c.box((-w / 2, w / 2), (0, h - .03), (0, d), T, bevel=.003, drop='y- z-', light='map')
    c.box((-w / 2 - .003, w / 2 + .003), (h - .029, h), (0, d + .003), T, bevel=.004, drop='z-', light='map')
    for x in (-.075, .075):                                                 # hook and eye
        c.tube(c.curve([(x, h - .012, d + .006), (x + .004, h - .03, d + .009), (x, h - .046, d + .006), (x - .005, h - .040, d + .005)], 4), .0018, B, seg=6, **fine)
        put('screw', x, h - .012, d + .003, True, 1.2)
    with out(-.02, h - .07, d):
        lathe([(.034, 0), (.034, .006), (.030, .009), (.022, .010), (.021, .034), (.016, .040), (0, .041)], E, seg=32, **fine)
        lathe([(.0245, .0095), (.0245, .013), (.0215, .013)], B, seg=32, **fine)
    c.tube([(w / 2 + .0, h * .62, d * .35), (w / 2 + .022, h * .62 - .006, d * .35), (w / 2 + .022, h * .62 - .006, d * .65), (w / 2, h * .62, d * .65)], .005, 'leather_brown', seg=8, flat=.5, **fine)
    twin([(-.02, h - .07, d + .036), (-.022, h - .10, d + .052)] + cord, .0017, 'cable_flex', 'cable_black')


def shelf(w, d=.24):
    """A bracketed shelf. Top at y = 0, back at z = 0."""
    plinth(w, d - .01, -.022, T, .022, .010)
    for x in (-w * .40, w * .40):
        c.box((x - .010, x + .010), (-.20, -.022), (0, .008), 'paint_machine', bevel=.002, drop='z-', **fine)
        c.box((x - .010, x + .010), (-.030, -.022), (0, d * .8), 'paint_machine', bevel=.002, **fine)
        c.tube(c.curve([(x, -.185, .008), (x, -.13, .03), (x, -.075, .09), (x, -.032, d * .74)], 6), .006, 'paint_machine', seg=8, **fine)
        with along(x - .005, -.075, .040):
            lathe([(.016, 0), (.021, 0), (.021, .010), (.016, .010), (.016, 0)], 'paint_machine', seg=20, **fine)


def bulb(scale=1.0, pilot=False):
    """A clear lamp with a pointed tip standing on +y, on a brass cap."""
    with c.frame((0, 0, 0), scale=scale):
        lathe([(.012, -.004), (.012, .020), (.010, .023)], B, seg=18, **fine)
        lathe([(.009, .023), (.013, .034), (.024, .052), (.027, .068), (.023, .084), (.011, .096), (.003, .102), (0, .107)], 'glow_pilot' if pilot else 'glow_bulb', seg=22, **fine)


def charging_board():
    """The slate board for charging the valves' batteries: two lamps, a small voltmeter, plug sockets and a switch."""
    w, h = .24, .32
    for y in (-h / 2 + .03, h / 2 - .03):
        c.box((-w / 2 - .02, w / 2 + .02), (y - .014, y + .014), (0, .020), T, bevel=.002, drop='z-', **fine)
    c.box((-w / 2, w / 2), (-h / 2, h / 2), (.020, .042), 'lino_slate', bevel=.004, drop='z-', **fine)
    four_screws(w / 2 - .016, h / 2 - .016, .042, scale=2)
    for s in (-1, 1):
        with out(s * .065, .105, .042):
            lathe([(.022, 0), (.022, .004), (.014, .007), (.014, .018), (0, .018)], B, seg=22, **fine)
            with c.frame((0, .016, 0)):
                bulb(.8, pilot=s > 0)
    with out(-.06, .018, .042):
        lathe([(.041, 0), (.041, .014), (.037, .018), (.034, .018), (.034, .015)], B, seg=36, **fine)
    round_picture('gauge', .036, (-.06, .018, .0575), seg=36)
    with out(.065, .018, .042):
        lathe([(.027, 0), (.027, .005), (.022, .007), (.017, .007), (.017, .003), (.010, .003), (.010, .011), (.006, .012), (0, .012)], B, seg=28, **fine)
    with out(0, -.095, .042):
        lathe([(.027, 0), (.027, .005), (.022, .007), (.022, .030), (.017, .036), (0, .036)], E, seg=28, **fine)
    for x in (-.075, .075):
        for y in (-.07, -.115):
            put('terminal', x, y, .042, True)
        c.tube([(x, -.115, .056), (x, -.07, .056)], .0012, 'metal_copper', seg=6, **fine)
    c.tube([(-.06, -.022, .043), (-.06, -.045, .043), (-.075, -.056, .043)], .0018, 'metal_copper', seg=6, **fine)


def marine_board():
    """The switchboard for charging the emergency battery, 410 x 560: resistance coils above, two lamps, a voltmeter and switches."""
    w, h = .41, .56
    for y in (-h / 2 + .05, h / 2 - .05):
        c.box((-w / 2 - .03, w / 2 + .03), (y - .018, y + .018), (0, .028), 'paint_machine', bevel=.003, drop='z-', light='map')
    c.box((-w / 2, w / 2), (-h / 2, h / 2), (.028, .052), 'lino_slate', bevel=.005, drop='z-', light='map')
    four_screws(w / 2 - .018, h / 2 - .018, .052, scale=2)
    for k in range(13):                                                     # the charging resistance: bare wire between two rows of studs
        x = -.158 + .0263 * k
        with c.frame((x, .055, .066)):
            helix(.0075, 0, .165, 13, .0013, S, seg=3, steps=5)
        put('stud', x, .235, .052, True, 1.5)
        put('stud', x, .045, .052, True, 1.5)
    c.box((-.175, .175), (.228, .242), (.052, .060), E, bevel=.002, drop='z-', **fine)
    c.box((-.175, .175), (.038, .052), (.052, .060), E, bevel=.002, drop='z-', **fine)
    with out(0, -.022, .052):
        lathe([(.056, 0), (.056, .026), (.052, .032), (.047, .033), (.046, .029)], B, seg=44, **fine)
    round_picture('gauge', .049, (0, -.022, .081), seg=44)
    for s in (-1, 1):
        with out(s * .125, -.022, .052):
            lathe([(.024, 0), (.024, .005), (.016, .009), (.016, .020), (0, .020)], B, seg=22, **fine)
            with c.frame((0, .018, 0)):
                bulb(.9, pilot=True)
    for x in (-.125, 0, .125):                                             # knife switches
        for y in (-.185, -.120):
            c.box((x - .010, x + .010), (y - .009, y + .009), (.052, .064), B, bevel=.001, drop='z-', **fine)
        with c.frame((x, -.185, .062), up=(0, 1, .0 if x else .75)):
            c.box((-.004, .004), (0, .072), (0, .003), 'metal_copper', bevel=.0006, **fine)
            with c.frame((0, .070, .0015)):
                lathe([(.005, 0), (.009, .006), (.0095, .024), (.006, .032), (0, .033)], E, seg=16, **fine)
    for x in (-.17, -.08, .08, .17):
        put('terminal', x, -.245, .052, True, 1.2)
        put('terminal', x, -.085, .052, True)
    picture('plate_small', (-.04, .04), (-.258, -.238), .0524)


def picture_frame(name, w, h, mat=T, glass=True):
    """A framed sheet on a wall."""
    c.box((-w / 2 - .02, w / 2 + .02), (-h / 2 - .02, h / 2 + .02), (0, .008), mat, bevel=0, drop='z-', **fine)
    ring(-w / 2 - .022, w / 2 + .022, -h / 2 - .022, h / 2 + .022, .004, [(0, -.004), (0, .012), (.005, .016), (.012, .016), (.018, .010), (.024, .009), (.024, .003)], mat, 'fine')
    picture(name, (-w / 2, w / 2), (-h / 2, h / 2), .0085)
    if glass:
        c.quad((-w / 2, -h / 2, .012), (w / 2, -h / 2, .012), (w / 2, h / 2, .012), (-w / 2, h / 2, .012), 'glass_clear', light='fine')


def distribution_box():
    """The electric distribution box: a teak case with a glazed door, six pairs of fuse handles inside."""
    w, h, d = .40, .46, .12
    c.box((-w / 2, w / 2), (-h / 2, h / 2), (0, .012), T, bevel=0, drop='z-', light='map')
    for a, b, e, f in ((-w / 2, -w / 2 + .016, -h / 2, h / 2), (w / 2 - .016, w / 2, -h / 2, h / 2), (-w / 2, w / 2, -h / 2, -h / 2 + .016), (-w / 2, w / 2, h / 2 - .016, h / 2)):
        c.box((a, b), (e, f), (0, d), T, bevel=.002, drop='z-', light='map')
    c.box((-w / 2 + .02, w / 2 - .02), (-h / 2 + .03, h / 2 - .03), (.012, .026), 'lino_slate', bevel=.002, drop='z-', **fine)
    for i in range(3):
        for j in range(2):
            x, y = -.105 + .105 * i, -.09 + .18 * j
            for q in (-.030, .030):
                c.box((x - .012, x + .012), (y + q - .012, y + q + .012), (.026, .040), B, bevel=.0015, drop='z-', **fine)
            c.box((x - .016, x + .016), (y - .042, y + .042), (.040, .062), 'paint_china', bevel=.005, **fine)
            c.box((x - .005, x + .005), (y - .03, y + .03), (.062, .078), 'paint_china', bevel=.003, **fine)
    # door frame, glazed
    for a, b, e, f in ((-w / 2, -w / 2 + .05, -h / 2, h / 2), (w / 2 - .05, w / 2, -h / 2, h / 2), (-w / 2 + .05, w / 2 - .05, -h / 2, -h / 2 + .055), (-w / 2 + .05, w / 2 - .05, h / 2 - .055, h / 2)):
        c.box((a, b), (e, f), (d + .001, d + .021), T, bevel=.002, light='map')
    ring(-w / 2 + .05, w / 2 - .05, -h / 2 + .055, h / 2 - .055, d + .021, [(-.004, -.002), (-.004, .003), (.003, .003), (.009, -.006), (.009, -.014)], T, 'fine')
    c.quad((-w / 2 + .05, -h / 2 + .055, d + .010), (w / 2 - .05, -h / 2 + .055, d + .010), (w / 2 - .05, h / 2 - .055, d + .010), (-w / 2 + .05, h / 2 - .055, d + .010), 'glass_clear', light='fine')
    with out(w / 2 - .025, 0, d + .021):
        lathe([(.013, 0), (.013, .003), (.006, .006), (.010, .014), (.008, .019), (0, .020)], B, seg=20, **fine)


def heater(w=.52, h=.50, d=.13):
    """An electric cabin heater: enamelled case, pierced brass front."""
    z = d
    for x in (-w / 2 + .03, w / 2 - .03):
        for q in (.03, d - .03):
            with c.frame((x, 0, q)):
                lathe([(.018, 0), (.018, .006), (.010, .014), (.013, .05)], B, seg=14, **fine)
    c.box((-w / 2, w / 2), (.05, h), (0, d - .02), 'paint_machine', bevel=.004, drop='z-', light='map')
    plinth(w, d - .012, h, 'paint_machine', .014, .010)
    ring(-w / 2, w / 2, .05, h, z - .02, [(0, 0), (0, .016), (.004, .020), (.040, .020), (.046, .014), (.046, 0)], 'paint_machine', 'map')
    n = 13
    for k in range(n):
        x = -w / 2 + .046 + (w - .092) * (k + .5) / n
        c.box((x - .005, x + .005), (.096, h - .046), (z - .010, z - .004), B, bevel=.0015, **fine)
    for y in (.16, .275, .39):
        c.box((-w / 2 + .046, w / 2 - .046), (y - .006, y + .006), (z - .014, z - .006), B, bevel=.0015, light='fine')
    for k in range(5):                                                      # heating coils on porcelain rods
        with along(-w / 2 + .05, .13 + .075 * k, z - .030):
            lathe([(.009, 0), (.009, w - .1)], 'paint_china', seg=10, **fine)


# ------------------------------------------------------------------ message tubes

def bell_mouth(r=.034):
    """The flared end of a message tube, its mouth at y = 0 and opening down."""
    lathe([(r - .003, .13), (r - .003, .10), (r + .001, .055), (r + .010, .018), (r + .024, -.003), (r + .029, -.004), (r + .030, 0), (r + .027, .003), (r + .015, .020), (r + .006, .055), (r + .002, .10), (r, .13)], B, seg=48, light='fine', angle=80)
    lathe([(r + .001, .118), (r + .006, .119), (r + .006, .131), (r + .001, .132)], B, seg=40, **fine)


def coupling(r=.034, h=.05):
    lathe([(r, 0), (r + .012, 0), (r + .012, .010), (r + .004, .012), (r + .004, h - .012), (r + .012, h - .010), (r + .012, h), (r, h)], B, seg=36, **fine)
    for k in range(4):
        q = math.pi / 4 + math.pi / 2 * k
        c.stamp(ST['stud'], ((r + .008) * math.sin(q), h, (r + .008) * math.cos(q)), scale=1.1)


def carrier():
    """A message carrier lying along +y: a brass case between two felt rings."""
    lathe([(0, 0), (.018, 0), (.022, .003), (.022, .006)], B, seg=26, **fine)
    lathe([(.022, .006), (.030, .007), (.031, .012), (.030, .017), (.022, .018)], 'cloth_blanket', seg=26, **fine)
    lathe([(.0245, .018), (.0245, .120)], B, seg=26, **fine)
    lathe([(.022, .120), (.030, .121), (.031, .126), (.030, .131), (.022, .132)], 'cloth_blanket', seg=26, **fine)
    lathe([(.022, .132), (.022, .136), (.018, .139), (0, .139)], B, seg=26, **fine)


def wire_basket(w=.26, d=.32, h=.13):
    """A tray of crossed wire that catches the carriers. Centred, standing on y = 0."""
    p, r = .026, .0011
    rail = lambda y, k, rr: c.tube([(-w / 2 * k, y, -d / 2 * k), (w / 2 * k, y, -d / 2 * k), (w / 2 * k, y, d / 2 * k), (-w / 2 * k, y, d / 2 * k)], rr, B, seg=8, closed=True, light='fine')
    rail(h, 1.0, .0032)
    rail(.004, .92, .0024)
    f = lambda v, y: v * (.92 + .08 * y / h)

    def weave(a0, a1, n, place):
        for k in range(n):                                                 # slanting wires both ways, leaning one mesh over the height
            for s in (-1, 1):
                a = a0 + (a1 - a0) * k / (n - 1)
                b = a + s * .07
                t1 = 1.0
                if not a0 <= b <= a1:
                    t1 = ((a1 if b > a1 else a0) - a) / (b - a)
                if t1 > .05:
                    c.tube([place(a, .004), place(a + (b - a) * t1, .004 + (h - .004) * t1)], r, B, seg=4, caps=False, light='fine')
    nx, nz = round(w / p) + 1, round(d / p) + 1
    for q in (-1, 1):
        weave(-w / 2, w / 2, nx, lambda a, y, q=q: (f(a, y), y, f(q * d / 2, y)))
        weave(-d / 2, d / 2, nz, lambda a, y, q=q: (f(q * w / 2, y), y, f(a, y)))
    for k in range(nx):
        x = (-w / 2 + w * k / (nx - 1)) * .92
        c.tube([(x, .004, -d / 2 * .92), (x, .004, d / 2 * .92)], r, B, seg=4, caps=False, light='fine')
    for k in range(nz):
        z = (-d / 2 + d * k / (nz - 1)) * .92
        c.tube([(-w / 2 * .92, .0055, z), (w / 2 * .92, .0055, z)], r, B, seg=4, caps=False, light='fine')


# ------------------------------------------------------------------ papers and small things. These lie on y = 0, their top towards -z

def flat_sheet(name, w, h, at=(0, 0, 0), turn=0.0, curl=.004, seed=0, under=False):
    q = math.radians(turn)
    with c.frame(at, (math.cos(q), 0, -math.sin(q)), (-math.sin(q), 0, -math.cos(q))):
        sheet(name, (-w / 2, w / 2), (-h / 2, h / 2), curl, seed=seed, under=under)


def pad(name, w, h, thick, turn=0.0):
    """A stack of sheets, slightly out of true."""
    q = math.radians(turn)
    with c.frame((0, 0, 0), (math.cos(q), 0, -math.sin(q))):
        rnd = np.random.default_rng(3)
        n = 4
        for k in range(n):
            dx, dz = rnd.uniform(-.0025, .0025, 2)
            c.box((-w / 2 + dx, w / 2 + dx), (thick * k / n, thick * (k + 1) / n), (-h / 2 + dz, h / 2 + dz), 'paper_white', bevel=.0004, drop='y-', **fine)
        flat_sheet(name, w, h, (0, thick, 0), 0, .004, 7)


def bar_weight(L=.19):
    """A flat brass bar that holds papers down, with a small knob."""
    c.box((-L / 2, L / 2), (0, .009), (-.014, .014), B, bevel=.002, drop='y-', **fine)
    with c.frame((0, .009, 0)):
        lathe([(.007, 0), (.004, .004), (.004, .008), (.009, .013), (.009, .017), (.005, .021), (0, .022)], B, seg=18, **fine)


def pencil(L=.165, mat='paint_machine'):
    """A six-sided pencil lying along +x."""
    r = .0037
    with along(0, r * .87, 0):
        lathe([(0, 0), (r, 0), (r, L - .022)], mat, seg=6, **fine)
        lathe([(r, L - .022), (.0011, L - .004)], T, seg=10, **fine)
        lathe([(.0011, L - .004), (0, L)], E, seg=8, **fine)


def spike(n=9):
    """A bill file: papers pushed on a steel spike."""
    lathe([(.042, 0), (.042, .004), (.036, .010), (.010, .013), (.0035, .016)], 'paint_machine', seg=30, **fine)
    lathe([(.0016, .012), (.0016, .150), (0, .160)], S, seg=7, **fine)
    rnd = np.random.default_rng(5)
    for k in range(n):
        q = ('written' if k % 3 else 'envelope', .09, .125, (rnd.uniform(-.012, .012), .020 + .0045 * k, rnd.uniform(-.015, .015)), rnd.uniform(-60, 60), .012, k)
        flat_sheet(*q)
        flat_sheet(*q, under=True)


def inkwell():
    c.box((-.032, .032), (0, .030), (-.032, .032), 'glass_clear', bevel=.006, **fine)
    lathe([(0, .004), (.022, .004), (.022, .016), (0, .016)], E, seg=20, **fine)
    lathe([(.017, .030), (.017, .040), (.019, .042), (.019, .048), (.012, .054), (0, .056)], B, seg=24, **fine)


def book(w, h, t, mat='leather_brown', turn=0.0):
    """A closed book lying flat, its spine at the left."""
    q = math.radians(turn)
    with c.frame((0, 0, 0), (math.cos(q), 0, -math.sin(q))):
        c.box((-w / 2, w / 2), (0, .003), (-h / 2, h / 2), mat, bevel=.0008, **fine)
        c.box((-w / 2, w / 2), (t - .003, t), (-h / 2, h / 2), mat, bevel=.0008, **fine)
        c.box((-w / 2 + .004, w / 2 - .005), (.003, t - .003), (-h / 2 + .005, h / 2 - .005), 'paper_white', bevel=0, drop='y- y+', **fine)
        c.tube([(-w / 2 + .001, t / 2, -h / 2), (-w / 2 + .001, t / 2, h / 2)], t / 2, mat, seg=12, flat=.5, **fine)


def open_log(w=.215, h=.30):
    """The procès-verbal: the log of signals, open, a pencil in its fold. Two pages side by side."""
    c.box((-w - .008, w + .008), (0, .004), (-h / 2 - .008, h / 2 + .008), 'leather_brown', bevel=.0015, drop='y-', **fine)
    mat, uv0 = 'dial_papers', PAGES()
    for s in (-1, 1):
        n, V, F, uv = 10, [], [], []
        for k in range(n + 1):
            u = k / n
            y = .006 + .014 * math.exp(-((u - .20) / .20) ** 2) + .006 * (1 - u) * (1 if u > .1 else u / .1)
            V += [(s * w * u, y, h / 2), (s * w * u, y, -h / 2)]
        for k in range(n):
            f = [2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1]
            F.append(f if s > 0 else f[::-1])
            a, b = k / n, (k + 1) / n
            if s < 0:
                a, b = 1 - a, 1 - b
            q = [(a, 0), (b, 0), (b, 1), (a, 1)]
            uv += [(uv0[0] + (uv0[1] - uv0[0]) * x, uv0[2] + (uv0[3] - uv0[2]) * y) for x, y in (q if s > 0 else q[::-1])]
        c.mesh(V, F, mat, uv=uv, light='fine', angle=80)
        for q in (-1, 1):                                                   # the edges of the leaves
            Z = q * h / 2
            pts = [(s * w * k / n, V[2 * k][1], Z) for k in range(n + 1)] + [(s * w * k / n, .004, Z) for k in range(n, -1, -1)]
            c.mesh(pts, [list(range(len(pts)))[:: -1 if s * q > 0 else 1]], 'paper_white', light='fine')
        c.quad(*[(s * w, y, z) for y, z in (((.004, h / 2), (.004, -h / 2), (V[-1][1], -h / 2), (V[-1][1], h / 2)) if s > 0 else ((.004, -h / 2), (.004, h / 2), (V[-1][1], h / 2), (V[-1][1], -h / 2)))], 'paper_white', light='fine')


def PAGES():
    from rooms.wireless_dials import PAPERS, SIZE
    l, t, r, b = PAPERS['log']
    return (l + 2) / SIZE, (r - 2) / SIZE, 1 - (b - 2) / SIZE, 1 - (t + 2) / SIZE


# ------------------------------------------------------------------ furniture

def chair():
    """A turning armchair of bent and turned wood on an iron pedestal. Faces +z, standing on y = 0."""
    for k in range(4):
        q = math.pi / 4 + math.pi / 2 * k
        s, t = math.sin(q), math.cos(q)
        c.tube(c.curve([(.03 * s, .115, .03 * t), (.10 * s, .085, .10 * t), (.19 * s, .040, .19 * t), (.235 * s, .016, .235 * t)], 5), np.linspace(.022, .013, 16), M, seg=12, flat=.8, **fine)
        with c.frame((.235 * s, 0, .235 * t)):
            lathe([(.017, 0), (.019, .004), (.017, .010), (.010, .020)], B, seg=16, **fine)
    lathe([(.030, .07), (.036, .09), (.036, .13), (.028, .15), (.020, .17), (.020, .30), (.016, .31), (.016, .40), (.055, .415), (.11, .425), (.11, .432)], 'paint_machine', seg=32, **fine)
    # saddled seat
    n, m, V, F = 36, 7, [], []
    shape = lambda a: .222 * (1 - .06 * math.cos(2 * a)) * (1.03 if math.cos(a) > 0 else 1)
    for j in range(m + 1):
        for k in range(n):
            a = 2 * math.pi * k / n
            u = j / m
            r = shape(a) * u
            dip = -.016 * math.sin(math.pi * min(1, u * 1.02)) ** 2 + (.006 * math.cos(a) * u if math.cos(a) > 0 else 0)
            V.append((r * math.sin(a), .468 + dip, r * math.cos(a)))
    for y, g in ((.462, 1.012), (.446, 1.0), (.432, .93)):
        for k in range(n):
            a = 2 * math.pi * k / n
            V.append((shape(a) * g * math.sin(a), y, shape(a) * g * math.cos(a)))
    for j in range(m + 3):
        for k in range(n):
            q = (k + 1) % n
            F.append([j * n + k, (j + 1) * n + k, (j + 1) * n + q, j * n + q])
    c.mesh(V, F, M, light='fine', angle=60)
    # curved arm rail on turned spindles
    rail = c.curve([(.235, .665, .150), (.262, .672, .06), (.262, .680, -.06), (.200, .700, -.185), (.085, .715, -.245), (-.085, .715, -.245), (-.200, .700, -.185), (-.262, .680, -.06), (-.262, .672, .06), (-.235, .665, .150)], 6)
    t = np.linspace(0, 1, len(rail))
    c.tube(rail, .017 + .012 * np.exp(-((t - .5) / .2) ** 2) + .006 * (np.exp(-(t / .05) ** 2) + np.exp(-((1 - t) / .05) ** 2)), M, seg=14, flat=.8, **fine)
    top = c.curve([(.205, .760, -.205), (.10, .800, -.262), (0, .808, -.276), (-.10, .800, -.262), (-.205, .760, -.205)], 6)
    k = np.linspace(-1, 1, len(top))
    c.tube(top, .012 + .026 * (1 - k ** 2) ** .5, M, seg=14, flat=.42, **fine)
    for i in range(11):
        u = i / 10
        a = math.radians(-118 - 124 * u + 180)
        foot = (.198 * math.sin(a + math.pi), .462, .198 * math.cos(a + math.pi))
        p = rail[int(round((.08 + .84 * u) * (len(rail) - 1)))]
        L = np.linalg.norm(np.array(p) - foot)
        with c.frame(foot, up=np.array(p) - foot, right=(1, 0, .01)):
            lathe([(.0085, 0), (.0085, .02), (.011, .03), (.0075, .045), (.0115, L * .45), (.0085, L * .72), (.011, L * .80), (.007, L - .015), (.007, L + .010)], M, seg=10, **fine)
    for x in (-.15, -.075, 0, .075, .15):
        with c.frame((x, .715, -.245 + .9 * x * x)):
            lathe([(.007, 0), (.009, .03), (.006, .075)], M, seg=8, **fine)
