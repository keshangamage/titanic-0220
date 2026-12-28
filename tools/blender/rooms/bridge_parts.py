"""The instruments of the bridge. Each is built standing on its own spot: x towards the bow, y up, z to starboard.

Sizes come from docs/research/room-bridge.md: telegraph dials 20 in, wheel about 1.15 m across the handles, Kelvin
binnacles with a 10 in card. Shapes follow the Olympic photographs listed there.
"""
import math

import numpy as np

from rooms import common as c
from rooms import bridge_kit as k
from rooms.bridge_dials import TILES

PI = math.pi
CARD_TURN = 23                                          # degrees west: variation and deviation, so N 71 W stands at 266 true


def tile(name):
    p, *box = TILES[name]
    return f'dial_{p}', tuple(box)


def dial(name, r, z, seg=40, turn=0.0, at=(0, 0), light='map'):
    m, t = tile(name)
    k.disc(r, z, m, t, seg=seg, turn=turn, at=at, light=light)


def screws(r, n, z, size=.006, mat='metal_brass', turn=0.0):
    for i in range(n):
        a = 2 * PI * (i + turn) / n
        with k.lying((r * math.cos(a), r * math.sin(a), z), (0, 0, 1), right=(1, 0, 0)):
            c.lathe([(size, 0), (size * .8, size * .45), (0, size * .6)], mat, seg=6)


# ------------------------------------------------------------------ telegraphs

DRUM = 1.03                                             # height of the drum's axis
FACE = .222                                             # distance of each dial from the middle
R_DIAL = .254


def pedestal(top=.80):
    c.lathe([(0, 0), (.238, 0), (.243, .006), (.243, .024), (.236, .032), (.226, .034)], 'paint_iron', seg=34)
    c.lathe(k.turned([(.226, .032), (.224, .046), (.198, .070), (.155, .125), (.124, .210), (.105, .330), (.095, .480), (.089, .640), (.087, .738)], 3), 'paint_white', seg=34)
    c.lathe([(.087, .732), (.101, .736), (.106, .746), (.106, .754), (.100, .764), (.090, .768), (.090, .782), (.098, .790), (.112, .798), (.112, .806), (.096, .814)], 'metal_brass', seg=34)
    for i in range(6):
        a = 2 * PI * (i + .5) / 6
        with c.frame((.212 * math.sin(a), .050, .212 * math.cos(a))):
            c.lathe([(.011, -.012), (.011, .002), (.008, .008), (0, .009)], 'metal_brass', seg=6)


def drum():
    """The brass body with its two rimmed faces, axis athwart the ship."""
    half = [(.196, 0), (.196, .070), (.204, .075), (.204, .085), (.198, .090), (.202, .108), (.214, .132), (.236, .156), (.262, .176), (.286, .195),
            (.298, .212), (.298, .230), (.290, .240), (.270, .242), (.261, .234), (.259, FACE - .002)]
    P = [(r, -h) for r, h in half[::-1]] + half[1:]
    with k.lying((0, DRUM, 0), (0, 0, 1), right=(1, 0, 0)):
        c.lathe(P, 'metal_brass', seg=38)
    for s in (1, -1):
        with c.frame((0, DRUM, s * .243), right=(s, 0, 0)):
            screws(.280, 8, -.001, .0065, turn=.5)
    # saddle on the pedestal
    c.lathe(k.turned([(.088, .808), (.090, .820), (.112, .842), (.150, .862)], 3), 'metal_brass', seg=30)


def lever(far=.436):
    """One handle, standing up at STOP, seen from its own face. z is the distance from the middle of the drum."""
    z = FACE + .034
    with k.lying((0, 0, 0), (0, 0, 1), right=(1, 0, 0)):
        c.lathe(k.turned([(.012, FACE), (.014, z - .010), (.034, z - .006), (.036, z + .004), (.030, z + .012), (.018, z + .019), (.008, z + .022), (0, z + .023)], 3), 'metal_brass', seg=24)
    k.slab([(-.013, -.060), (.013, -.060), (.019, -.02), (.019, .02), (.013, .10), (.010, .235), (-.010, .235), (-.013, .10), (-.019, .02), (-.019, -.02)], z - .004, z + .004, 'metal_brass', .002, back=True)
    k.slab([(-.010, .230), (.010, .230), (.008, .322), (-.008, .322)], z - .004, z + .004, 'metal_brass', .002, back=True)
    with c.frame((0, .316, z)):
        c.lathe(k.turned([(.007, 0), (.011, .006), (.011, .014), (.0075, .020)], 3), 'metal_brass', seg=16)
        c.lathe(k.turned([(.008, .018), (.0125, .034), (.0145, .062), (.0125, .088), (.0145, .102), (.0155, .112), (.011, .121), (0, .123)], 3), 'wood_dark', seg=16)


def reply():
    """The pointer the engine room moves."""
    z = FACE + .010
    k.slab([(-.006, -.05), (.006, -.05), (.005, .085), (.014, .085), (0, .128), (-.014, .085), (-.005, .085)], z, z + .003, 'metal_brass', .001, back=True)
    with k.lying((0, 0, z), (0, 0, 1), right=(1, 0, 0)):
        c.lathe([(.016, -.004), (.016, .004), (.012, .007)], 'metal_brass', seg=20)


def both(build):
    """The same on both faces. A lever on one side moves with its twin, towards the bow together."""
    for s in (1, -1):
        with c.frame((0, 0, 0), scale=(1, 1, s)):
            build()


def telegraph(name, port, stbd, x, z, y, tell=False, moves=True):
    with k.plumb(x, z):
        with c.frame((x, y, z)):
            pedestal()
            drum()
            for s, t in ((1, stbd), (-1, port)):
                with c.frame((0, DRUM, 0), right=(s, 0, 0)):
                    dial(t, R_DIAL + .006, FACE, seg=46)
            # lantern that slides on at the fore side, with its chimney
            with c.frame((.215, DRUM - .03, 0)):
                c.lathe([(0, 0), (.042, 0), (.046, .006), (.046, .10), (.040, .112), (.022, .120), (.022, .150), (.030, .152), (.030, .158), (0, .170)], 'metal_brass', seg=24)
                c.box((-.045, 0), (.02, .08), (-.022, .022), 'metal_brass', .003)
            # cover of the opening for the chains, on the after side
            with c.frame((-.0925, .50, 0), right=(0, 0, 1), up=(.045, 1, 0)):
                k.slab(k.loop(-.034, .034, -.075, .075, .010, 3), -.012, .004, 'paint_white', .002)
                for a in (-.062, .062):
                    with k.lying((0, a, .004), (0, 0, 1), right=(1, 0, 0)):
                        c.lathe([(.006, 0), (.005, .003), (0, .004)], 'metal_brass', seg=8)
            # ball switch for the dial lamps, under the head
            with k.lying((-.085, .775, 0), (-1, 0, 0)):
                c.lathe(k.turned([(.012, 0), (.008, .012), (.007, .022), (.014, .032), (.018, .044), (.012, .056), (0, .060)], 3), 'metal_brass', seg=16)
            if tell:
                with k.lying((-.170, DRUM, 0), (-1, 0, 0)):
                    c.lathe([(.082, 0), (.082, .044), (.092, .048), (.096, .056), (.093, .064), (.084, .067), (.079, .060)], 'metal_brass', seg=30)
                with c.frame((-.170, DRUM, 0), right=(0, 0, 1)):
                    dial('tell', .081, .060, seg=30, light='fine')
                    screws(.087, 6, .064, .0035)
                    k.slab([(-.05, -.004), (.05, -.004), (.05, .004), (-.05, .004)], .064, .0655, 'metal_brass', 0)
                    k.disc(.010, .0662, 'metal_brass', seg=16)
            if not moves:
                with c.frame((0, DRUM, 0)):
                    both(lever)
                    both(reply)
        if moves:
            for part, build in (('handle', lever), ('pointer', reply)):
                with c.moving(f'telegraph_{name}_{part}', (x, y + DRUM, z)):
                    both(build)


# ------------------------------------------------------------------ wheels

def wheel(size=1.0, spokes=8):
    """Seen from the helmsman's side: z towards the helmsman. size 1 is 1.15 m across the handles."""
    R = .405
    with c.frame((0, 0, 0), scale=size):
        ring = [(R * math.cos(t), R * math.sin(t), 0) for t in np.linspace(0, 2 * PI, 65)[:-1]]
        w, b = .036, .027
        P = [(-w, -b + .008), (-w + .008, -b), (w - .010, -b), (w, -b + .010), (w, b - .010), (w - .010, b), (-w + .008, b), (-w, b - .008)]
        c.sweep(P, ring, 'wood_dark', up=(0, 0, 1), closed=True, light='fine')
        for z0, z1 in ((.0262, .0290), (-.0290, -.0262)):          # brass let into both sides of the rim
            c.sweep([(-.012, z0), (.012, z0), (.012, z1), (-.012, z1)], ring, 'metal_brass', up=(0, 0, 1), closed=True, light='fine')
        for i in range(16):
            a = 2 * PI * (i + .5) / 16
            for s in (1, -1):
                with c.frame((R * math.cos(a), R * math.sin(a), s * .0288), right=(s, 0, 0)):
                    with k.lying((0, 0, 0), (0, 0, 1), right=(1, 0, 0)):
                        c.lathe([(.0055, 0), (.0045, .0018), (0, .0022)], 'metal_brass', seg=6)
        spoke = c.record(lambda: (
            c.lathe(k.turned([(.021, .070), (.021, .115), (.0175, .122), (.0215, .130), (.0165, .140), (.0135, .165), (.0150, .205), (.0195, .255), (.0205, .285), (.0160, .315),
                              (.0215, .324), (.0165, .334), (.0200, .345), (.0200, .376)], 2), 'wood_dark', seg=12),
            c.lathe(k.turned([(.0150, .438), (.0195, .444), (.0195, .450), (.0125, .457), (.0120, .468), (.0165, .492), (.0180, .515), (.0150, .540), (.0125, .553), (.0150, .561), (.0140, .570), (.0070, .575), (0, .576)], 2), 'wood_dark', seg=12),
        ))
        for i in range(spokes):
            a = 2 * PI * i / spokes
            c.stamp(spoke, right=(math.cos(a), -math.sin(a), 0), up=(math.sin(a), math.cos(a), 0))
        # the king spoke, which the hand finds in the dark
        c.lathe([(.0168, .478), (.0190, .482), (.0190, .488), (.0168, .492)], 'metal_brass', seg=16)
        c.lathe([(.0155, .552), (.0165, .556), (.0165, .568), (.0120, .577), (0, .580)], 'metal_brass', seg=16)
        with k.lying((0, 0, 0), (0, 0, 1), right=(1, 0, 0)):
            c.lathe([(0, -.040), (.060, -.040), (.066, -.034), (.090, -.030), (.094, -.024), (.094, .024), (.090, .030), (.066, .034), (.060, .040), (.052, .046),
                     (.046, .058), (.034, .064), (.024, .066), (.022, .078), (.014, .086), (0, .088)], 'metal_brass', seg=34)
        for i in range(spokes):
            a = 2 * PI * (i + .5) / spokes
            with k.lying((.078 * math.cos(a), .078 * math.sin(a), .031), (0, 0, 1), right=(1, 0, 0)):
                c.lathe([(.0065, 0), (.0055, .004), (0, .005)], 'metal_brass', seg=6)


def wheel_stand(hub, back=.18):
    """White cast stand of the open-bridge wheel: a trumpet foot, a bearing head, and the shaft that goes up to the deckhead."""
    c.lathe([(0, 0), (.205, 0), (.210, .006), (.210, .026), (.200, .032)], 'paint_iron', seg=34)
    c.lathe(k.turned([(.198, .030), (.192, .045), (.150, .085), (.118, .150), (.098, .270), (.088, .420), (.082, .600), (.080, hub - .13)], 4), 'paint_white', seg=34)
    c.lathe(k.turned([(.080, hub - .135), (.096, hub - .125), (.100, hub - .100), (.100, hub + .060), (.092, hub + .092), (.060, hub + .108), (.040, hub + .112)], 3), 'paint_white', seg=30)
    with k.lying((0, hub, 0), (-1, 0, 0)):
        c.lathe([(.060, .080), (.068, .084), (.068, .108), (.052, .114), (.036, .118), (.030, .122), (.030, back)], 'metal_brass', seg=28)
    for i in range(5):
        a = 2 * PI * i / 5
        with c.frame((.178 * math.sin(a), .046, .178 * math.cos(a))):
            c.lathe([(.011, -.012), (.011, .004), (.008, .010), (0, .011)], 'metal_brass', seg=6)


def telemotor(hub):
    """Brown Brothers' telemotor: a dark stand, two gunmetal rams with their pipes, a gear case and a pressure gauge."""
    c.box((-.17, .17), (0, .030), (-.235, .235), 'paint_iron', .008)
    for x in (-.145, .145):
        for z in (-.195, .195):
            with c.frame((x, .030, z)):
                c.lathe([(.014, 0), (.014, .010), (.010, .016), (0, .017)], 'metal_brass', seg=6)
    P = [(-.200, 0), (.200, 0), (.186, .030), (.128, .180), (.112, .420), (.118, .640), (.150, .740), (.150, .770), (-.150, .770), (-.150, .740), (-.118, .640), (-.112, .420), (-.128, .180), (-.186, .030)]
    with c.frame((0, .028, 0), right=(0, 0, 1)):           # two cheeks and what lies between
        for d in (.095, -.119):
            k.slab(P, d, d + .024, 'paint_iron', .005, back=True)
    c.box((-.10, .10), (.028, .76), (-.055, .055), 'paint_iron', .01, light='fine')
    for z in (-.105, .105):                                # the rams
        with c.frame((-.128, 0, z)):
            c.lathe([(0, .12), (.040, .12), (.046, .126), (.046, .150), (.036, .156), (.036, .600), (.046, .606), (.046, .632), (.038, .640), (.030, .646), (.018, .650), (.018, .740)], 'metal_brass', seg=24)
            c.tube(c.curve([(0, .125, 0), (-.004, .085, 0), (-.014, .055, .012 * np.sign(z)), (-.014, .0, .02 * np.sign(z))], 6), .0085, 'metal_brass', seg=8)
    # gear case with its round cover
    c.box((-.105, .105), (hub - .125, hub + .105), (-.135, .135), 'metal_brass', .022, light='fine')
    with k.lying((0, hub, 0), (-1, 0, 0)):
        c.lathe([(.098, .100), (.104, .106), (.104, .116), (.092, .122), (.050, .126), (.036, .134), (.030, .140), (.030, .200)], 'metal_brass', seg=30)
        for i in range(8):
            a = 2 * PI * i / 8
            with c.frame((.090 * math.cos(a), .121, .090 * math.sin(a))):
                c.lathe([(.007, 0), (.007, .005), (.004, .008), (0, .009)], 'metal_brass', seg=6)
    # oil cup and gauge
    with c.frame((.03, hub + .105, .075)):
        c.lathe(k.turned([(.012, 0), (.012, .012), (.026, .022), (.030, .034), (.030, .060), (.024, .068), (.010, .074), (.008, .084), (0, .086)], 2), 'metal_brass', seg=20)
    with c.frame((-.02, hub + .105, -.060)):
        c.lathe([(.016, 0), (.016, .012), (.010, .016), (.010, .060)], 'metal_brass', seg=16)
        with k.lying((.012, .118, 0), (-1, .35, 0)):
            c.lathe([(0, 0), (.060, 0), (.066, .006), (.066, .034), (.070, .038), (.068, .046), (.060, .048), (.057, .042)], 'metal_brass', seg=30)
        with c.frame((.012, .118, 0), right=(0, 0, 1), up=(.35, 1, 0)):
            dial('gauge', .058, .042, seg=28, light='fine')


# ------------------------------------------------------------------ binnacles

def binnacle(name, x, z, y, second_mark=False, light=.4):
    """Kelvin's patent binnacle: a round mahogany stand with brass bands, the bowl, the helmet hood open aft, two iron globes."""
    with k.plumb(x, z):
        with c.frame((x, y, z)):
            c.lathe([(0, 0), (.268, 0), (.272, .006), (.272, .040), (.262, .052)], 'wood_dark', seg=34)
            c.lathe([(.258, .048), (.262, .052), (.262, .074), (.254, .080)], 'metal_brass', seg=34)
            c.lathe(k.turned([(.250, .078), (.236, .100), (.216, .140), (.206, .190), (.203, .260), (.203, .560), (.203, .820), (.206, .860), (.220, .880)], 3), 'wood_dark', seg=34)
            for h in (.196, .806):
                c.lathe([(.202, h - .016), (.2075, h - .013), (.2075, h + .013), (.202, h + .016)], 'metal_brass', seg=34)
                for i in range(8):
                    a = 2 * PI * (i + .5) / 8
                    with k.lying((.207 * math.sin(a), h, .207 * math.cos(a)), (math.sin(a), 0, math.cos(a))):
                        c.lathe([(.0045, 0), (.0035, .002), (0, .0026)], 'metal_brass', seg=6)
            c.lathe([(.216, .876), (.224, .880), (.228, .890), (.224, .900), (.206, .906), (.188, .910), (.186, .930)], 'metal_brass', seg=34)
            # the door to the correcting magnets, aft
            with c.frame((-.2035, .50, 0), right=(0, 0, 1)):
                V, F = [], []
                for j, h in enumerate((-.175, .175)):
                    for i in range(9):
                        a = (i - 4) / 4 * .38
                        V.append((.2065 * math.sin(a), h, .2065 * math.cos(a) - .2035))
                F = [[i, i + 1, 10 + i, 9 + i] for i in range(8)]
                c.mesh(V, F, 'wood_teak', light='fine')
                for a in (-.38, .38):
                    k.bar((.2065 * math.sin(a), -.18, .2065 * math.cos(a) - .2030), (.2065 * math.sin(a), .18, .2065 * math.cos(a) - .2030), .008, .006, 'metal_brass', up=(0, 0, 1), bevel=.002)
                with k.lying((.050, 0, .001), (0, 0, 1), right=(1, 0, 0)):
                    c.lathe(k.turned([(.012, 0), (.007, .006), (.006, .012), (.012, .018), (.011, .026), (0, .030)], 2), 'metal_brass', seg=14)
            # bowl, ring and glass
            c.lathe([(.186, .928), (.186, .945), (.178, .952), (.165, .954), (.160, .985), (.150, .989), (.146, .984), (.146, .940), (.150, .930)], 'metal_brass', seg=34)
            c.lathe([(.146, .945), (.1365, .950), (.1365, .974)], 'paint_iron', seg=34)
            with c.frame((0, .9705, 0), right=(0, 0, 1), up=(1, 0, 0)):          # the lubber line, on the bow side
                k.slab([(-.0018, .1285), (.0018, .1285), (.0018, .1455), (-.0018, .1455)], 0, .0012, 'paint_white', 0)
            with c.frame((0, .982, 0), right=(0, 0, 1), up=(1, 0, 0)):
                k.disc(.1465, 0, 'glass_clear', seg=34)
            # hood: closed on three sides, open to the helmsman
            gap = 58
            a0 = math.radians(270 + gap)
            with c.frame((0, 0, 0), right=(math.cos(a0), 0, -math.sin(a0))):
                c.lathe([(.180, 1.040), (.180, 1.170), (.180, 1.255)], 'metal_brass', seg=38, arc=360 - 2 * gap)
                c.lathe([(.176, 1.255), (.176, 1.170), (.176, 1.040)], 'paint_iron', seg=38, arc=360 - 2 * gap)
            c.lathe([(.186, .945), (.188, .950), (.188, 1.034), (.184, 1.042), (.176, 1.042), (.174, 1.034), (.174, .952)], 'metal_brass', seg=34)
            for s in (1, -1):
                a = math.radians(270 + s * gap)
                p = np.array([.178 * math.sin(a), 0, .178 * math.cos(a)])
                k.bar(p + [0, 1.036, 0], p + [0, 1.262, 0], .012, .016, 'metal_brass', up=(-math.sin(a), 0, -math.cos(a)), bevel=.003)
            c.lathe([(.174, 1.262), (.174, 1.252), (.184, 1.250), (.190, 1.256), (.190, 1.266), (.184, 1.272), (.180, 1.282), (.174, 1.312), (.158, 1.346), (.132, 1.374), (.098, 1.394), (.060, 1.404),
                     (.046, 1.408), (.044, 1.428), (.052, 1.432), (.054, 1.440), (.046, 1.450), (.020, 1.458), (0, 1.460)], 'metal_brass', seg=34)
            c.lathe([(0, 1.392), (.060, 1.388), (.120, 1.366), (.156, 1.330), (.172, 1.286), (.174, 1.262)], 'paint_iron', seg=34)
            # the little lamp inside, forward of the card, and the dome that shades it
            with c.frame((.118, 1.128, 0)):
                c.lathe([(0, -.022), (.012, -.018), (.0165, 0), (.012, .018), (0, .022)], 'glow_compass', seg=16)
                c.lathe([(.020, .016), (.026, .018), (.022, .034), (.010, .044), (0, .046)], 'metal_brass', seg=16)
                k.bar((.004, .040, 0), (.056, .040, 0), .010, .006, 'metal_brass', bevel=.0015)
                c.lamp((-.012, -.006, 0), light, color='#ffb870', radius=.012)
            # globes of soft iron on their arms
            for s in (1, -1):
                k.bar((0, .902, s * .190), (0, .902, s * .335), .060, .014, 'metal_brass', bevel=.004)
                with c.frame((0, .902, s * .225), right=(1, 0, 0)):
                    pts = [(0, -.10, 0), (0, -.092, s * .020), (0, -.040, s * .050), (0, -.008, s * .082)]
                    c.tube(c.curve(pts, 5), .008, 'metal_brass', seg=8)
                with c.frame((0, 1.012, s * .302)):
                    c.lathe([(.034, -.104), (.036, -.098), (.030, -.092)], 'metal_brass', seg=20)
                    c.lathe([(.096 * math.cos(t), .096 * math.sin(t)) for t in np.linspace(-PI / 2 + .3, PI / 2 - .12, 15)] + [(0, .096)], 'paint_iron', seg=28)
                    c.lathe([(.012, .092), (.012, .100), (.007, .106), (0, .107)], 'metal_brass', seg=12)
            # Flinders bar in its tube, on the bow side
            with c.frame((.232, 0, 0)):
                c.lathe([(0, .330), (.034, .330), (.038, .336), (.038, .350), (.032, .356), (.032, .890), (.038, .896), (.038, .912), (.030, .920), (.010, .924), (0, .925)], 'metal_brass', seg=24)
        with c.moving(f'compass_{name}', (x, y + .9705, z), right=(0, 0, 1), up=(1, 0, 0)):
            dial('compass', .1335, 0, seg=46, turn=math.radians(CARD_TURN), light='fine')


# ------------------------------------------------------------------ on the walls (frame: the wall at z = 0)

def helm_indicator():
    """Evershed and Vignoles' electric rudder indicator, high above the windows. Origin at the middle of its back."""
    k.slab(k.loop(-.150, .150, -.185, .150, .045, 5), 0, .105, 'paint_iron', .010)
    k.slab(k.loop(-.160, .160, .145, .205, .028, 4), 0, .112, 'paint_iron', .008)
    m, t = tile('helm')
    with k.lying((0, .030, .100), (0, 0, 1), right=(1, 0, 0)):
        c.lathe([(.112, 0), (.122, .004), (.126, .012), (.120, .020), (.110, .022), (.106, .012)], 'metal_brass', seg=40)
    dial('helm', .109, .108 + .004, seg=40, at=(0, .030))
    k.slab([(-.003, .000), (.003, .000), (.0012, .076), (-.0012, .076)], .1135, .1145, 'paint_iron', 0)
    with k.lying((0, .012, .112), (0, 0, 1), right=(1, 0, 0)):
        c.lathe([(.020, 0), (.018, .006), (.010, .010), (0, .011)], 'metal_brass', seg=20)
    k.disc(.040, .1055, 'metal_brass', seg=24, at=(0, -.125))
    for x in (-.075, .075):
        with c.frame((x, -.185, .052)):
            c.lathe([(0, -.050), (.012, -.050), (.022, -.044), (.026, -.030), (.026, -.012), (.018, 0)], 'metal_brass', seg=20)
    c.tube(c.curve([(0, .200, .05), (0, .225, .05), (0, .260, .045)], 4), .016, 'paint_iron', seg=12)


def course_holder(z=0.0, lit=False, size=1.0, light=.35):
    """A shaped board with slides for the figures of the course. Origin at its middle."""
    with c.frame((0, 0, z), scale=size):
        top = [(.150, .056), (.120, .070), (.080, .078), (.050, .100), (.026, .118), (0, .124)]
        P = [(.150, -.056)] + top + [(-x, y) for x, y in top[::-1][1:]] + [(-x, -y) for x, y in top[1:]] + [(0, -.124)] + [(x, -y) for x, y in top[::-1][1:-1]]
        P = [(.150, -.056), *top, *[(-x, y) for x, y in top[::-1][1:]], *[(-x, -y) for x, y in top], *[(x, -y) for x, y in top[::-1][1:-1]]]
        k.slab(P, 0, .016, 'wood_dark', .005, light='fine')
        m, t = tile('course')
        k.slab(k.loop(-.138, .138, -.050, .050, .004, 2), .014, .021, 'metal_brass', .002, light='fine')
        k.card(-.126, .126, -.040, .040, .0215, m, t, (8, 3))
        for y in (-.044, .044):
            k.bar((-.138, y, .024), (.138, y, .024), .010, .010, 'metal_brass', up=(0, 0, 1), bevel=.002)
        for y in (-.100, .100):
            with k.lying((0, y, .016), (0, 0, 1), right=(1, 0, 0)):
                c.lathe([(.007, 0), (.006, .003), (0, .004)], 'metal_brass', seg=10)
    if lit:
        with c.frame((0, .150 * size, z)):
            c.tube(c.curve([(0, -.02, .012), (0, .018, .016), (0, .040, .050), (0, .034, .092)], 6), .006, 'metal_brass', seg=8)
            # a trough of a shade over a small tube of a lamp. It opens down, on to the board, and keeps the wall behind it dark
            t = math.radians(-150)
            for r, m in ((.030, 'metal_brass'), (.0285, 'paint_white')):
                with c.frame((-.055, .022, .094), right=(0, -math.sin(t), math.cos(t)), up=(1, 0, 0)):
                    c.lathe([(r, 0), (r, .037), (r, .073), (r, .110)], m, seg=18, arc=260)
            for x in (-.055, .055):
                with c.frame((x, .022, .094), right=(1 if x > 0 else -1, 0, 0)):
                    with c.frame((0, 0, 0), right=(0, 0, -1)):
                        k.disc(.030, .0005, 'metal_brass', seg=20)
            with k.lying((-.034, .032, .094), (1, 0, 0)):
                c.lathe([(0, 0), (.009, .004), (.011, .012), (.011, .056), (.009, .064), (0, .068)], 'glow_compass', seg=12)
            c.lamp((0, .012, .094), light, color='#ffb870', radius=.012)


def door_switch():
    """The switch that let the watertight doors fall: a cast box with a throw lever, and the push for the warning bells."""
    k.slab(k.loop(-.200, .200, -.150, .150, .018, 4), 0, .020, 'wood_dark', .004)
    k.slab(k.loop(-.165, .165, -.115, .120, .020, 4), .018, .105, 'paint_iron', .009)
    k.slab(k.loop(-.150, .150, -.100, .105, .014, 4), .104, .112, 'paint_iron', .004)
    for x in (-.135, .135):
        for y in (-.085, .090):
            with k.lying((x, y, .112), (0, 0, 1), right=(1, 0, 0)):
                c.lathe([(.009, 0), (.009, .004), (.006, .007), (0, .008)], 'metal_brass', seg=6)
    with c.frame((-.045, .005, 0)):                        # quadrant and lever, thrown to the left when the doors are shut
        with k.lying((0, 0, .110), (0, 0, 1), right=(1, 0, 0)):
            c.lathe([(.062, 0), (.066, .004), (.064, .010), (.030, .014), (.026, .030), (.018, .038), (0, .040)], 'metal_brass', seg=28)
        a = math.radians(38)
        with c.frame((0, 0, .134), right=(math.cos(a), -math.sin(a), 0), up=(math.sin(a), math.cos(a), 0)):
            k.slab([(-.013, -.030), (.013, -.030), (.010, .150), (-.010, .150)], 0, .010, 'metal_brass', .003, back=True)
            with c.frame((0, .142, .006)):
                c.lathe(k.turned([(.008, 0), (.013, .012), (.016, .034), (.0175, .056), (.013, .078), (0, .084)], 3), 'rubber_black', seg=18)
    with k.lying((.092, -.020, .110), (0, 0, 1), right=(1, 0, 0)):
        c.lathe([(.036, 0), (.038, .004), (.036, .012), (.026, .016), (.022, .012)], 'metal_brass', seg=24)
        c.lathe(k.turned([(.020, .010), (.020, .022), (.014, .027), (0, .028)], 2), 'rubber_black', seg=20)
    for x in (-.10, .10):
        c.tube([(x, .118, .055), (x, .150, .055), (x, .190, .055)], .010, 'metal_brass', seg=10)


def whistle_control():
    """Willett Bruce's electric whistle control. Origin at the middle of its back."""
    with k.lying((0, 0, 0), (0, 0, 1), right=(1, 0, 0)):
        c.lathe([(.092, 0), (.096, .006), (.096, .040), (.090, .050), (.080, .054)], 'metal_brass', seg=34)
        c.lathe([(.050, .053), (.048, .062), (.036, .070), (.020, .074), (.018, .090), (.010, .094), (0, .095)], 'metal_brass', seg=28)
    m, t = tile('whistle')
    k.disc(.082, .0545, m, t, seg=34)
    k.bar((0, -.020, .086), (0, .080, .086), .014, .008, 'metal_brass', up=(0, 0, 1), bevel=.002)
    with c.frame((0, .078, .086)):
        with k.lying((0, 0, 0), (0, 0, 1), right=(1, 0, 0)):
            c.lathe(k.turned([(.006, 0), (.009, .010), (.013, .022), (.011, .036), (0, .040)], 2), 'rubber_black', seg=14)


def telephone():
    """Graham's loud-speaking ship's telephone: mouth trumpet, two ear pieces on cords, a call lamp, on a teak back."""
    k.slab(k.loop(-.135, .135, -.270, .250, .016, 3), 0, .022, 'wood_teak', .006)
    k.slab(k.loop(-.085, .085, -.135, .120, .030, 5), .020, .115, 'metal_brass', .012)
    k.slab(k.loop(-.092, .092, .075, .100, .006, 2), .020, .120, 'metal_brass', .003)
    with k.lying((0, .010, .112), (0, -.22, 1), right=(1, 0, 0)):
        c.lathe(k.turned([(.044, -.004), (.044, .008), (.030, .016), (.024, .034), (.025, .062), (.034, .092), (.054, .118), (.074, .132)], 2), 'metal_brass', seg=26)
        c.lathe(k.turned([(.074, .132), (.076, .135), (.072, .136), (.052, .118), (.032, .092), (.022, .060)], 2), 'paint_iron', seg=26)
    for s in (1, -1):
        c.tube(c.curve([(s * .080, .060, .070), (s * .108, .064, .070), (s * .120, .048, .070)], 4), .006, 'metal_brass', seg=8)
        with k.lying((s * .118, .000, .070), (s * .9, 0, .5)):
            c.lathe(k.turned([(.012, -.040), (.026, -.030), (.030, -.012), (.036, 0), (.038, .010), (.032, .014), (.014, .010), (0, .009)], 2), 'rubber_black', seg=18)
        c.tube(c.curve([(s * .108, -.012, .052), (s * .116, -.090, .050), (s * .108, -.185, .046), (s * .066, -.232, .042), (s * .030, -.190, .044), (s * .026, -.132, .050)], 4), .0045, 'cable_dark', seg=6)
    with c.frame((0, .180, .022)):
        with k.lying((0, 0, 0), (0, 0, 1), right=(1, 0, 0)):
            c.lathe([(.040, 0), (.042, .004), (.040, .014), (.032, .018)], 'metal_brass', seg=20)
            c.lathe([(.031, .014), (.031, .030), (.025, .044), (.012, .051), (0, .053)], 'glowb_lamp', seg=16)
        for q in range(4):
            a = PI / 4 + q * PI / 2
            s, t = math.cos(a), math.sin(a)
            c.tube(c.curve([(.036 * s, .036 * t, .014), (.036 * s, .036 * t, .036), (.018 * s, .018 * t, .056), (0, 0, .059)], 2), .0026, 'metal_brass', seg=4)
    for x in (-.045, .045):
        with k.lying((x, -.085, .115), (0, 0, 1), right=(1, 0, 0)):
            c.lathe([(.013, 0), (.013, .004), (.008, .007), (0, .008)], 'metal_brass', seg=14)
    c.tube([(0, .245, .012), (0, .262, .012), (0, .270, .012)], .011, 'metal_brass', seg=10)


def switch_box(w=.15, h=.19, d=.075, mat='wood_teak'):
    k.slab(k.loop(-w / 2, w / 2, -h / 2, h / 2, .004, 2), 0, d, mat, .005)
    k.slab(k.loop(-w / 2 - .008, w / 2 + .008, h / 2 - .006, h / 2 + .010, .003, 2), 0, d + .010, mat, .004)
    with k.lying((w * .30, 0, d), (0, 0, 1), right=(1, 0, 0)):
        c.lathe(k.turned([(.009, 0), (.005, .006), (.009, .014), (.008, .020), (0, .023)], 2), 'metal_brass', seg=12)
    for y in (-h * .3, h * .3):
        c.box((-w / 2 - .003, -w / 2 + .030), (y - .008, y + .008), (d - .002, d + .002), 'metal_brass', .0008)


def clock(node, x, y, z, right, gmt=False):
    """A brass-cased clock. (x, y, z) on the wall; its hands are the app's."""
    n = f'clock_{"gmt_" if gmt else ""}{node}'
    with c.frame((x, y, z), right=right):
        with k.lying((0, 0, 0), (0, 0, 1), right=(1, 0, 0)):
            c.lathe([(.150, 0), (.156, .006), (.156, .016), (.146, .024), (.140, .030), (.140, .062), (.146, .066), (.148, .074), (.142, .082), (.132, .084), (.126, .078), (.124, .066)], 'metal_brass', seg=46)
        dial('clock', .1255, .064, seg=40)
        disc_at = .0655
        k.disc(.009, disc_at + .0085, 'metal_brass', seg=16)
        with k.lying((.142, 0, .050), (1, 0, 0)):
            c.lathe([(.006, 0), (.006, .010), (.010, .014), (.010, .020), (0, .022)], 'metal_brass', seg=12)
        with k.lying((0, .150, .040), (0, 1, 0)):
            c.lathe([(.007, 0), (.007, .014), (0, .016)], 'metal_brass', seg=10)
        with c.moving(f'{n}_hour', (0, 0, .067)):
            k.slab([(-.0040, -.016), (.0040, -.016), (.0030, .040), (.0095, .050), (0, .074), (-.0095, .050), (-.0030, .040)], 0, .0016, 'paint_iron', .0005)
        with c.moving(f'{n}_minute', (0, 0, .070)):
            k.slab([(-.0032, -.022), (.0032, -.022), (.0022, .080), (0, .108), (-.0022, .080)], 0, .0016, 'paint_iron', .0005)


def commutator():
    """The clinometer: a white dial with a hanging pointer. The app may turn list_1 with the ship."""
    with k.lying((0, 0, 0), (0, 0, 1), right=(1, 0, 0)):
        c.lathe([(.098, 0), (.104, .006), (.104, .030), (.108, .034), (.106, .044), (.096, .048), (.090, .042)], 'metal_brass', seg=40)
    dial('list', .092, .034, seg=34)
    k.slab([(-.0022, .012), (.0022, .012), (.0035, -.050), (.0075, -.054), (0, -.076), (-.0075, -.054), (-.0035, -.050)], .037, .0385, 'paint_iron', .0005)
    with k.lying((0, 0, .037), (0, 0, 1), right=(1, 0, 0)):
        c.lathe([(.008, 0), (.008, .004), (.004, .007), (0, .0075)], 'metal_brass', seg=14)


def deadlight(w=.735, h=.885):
    """A storm shutter stowed under a window: dark panel, small round glass, brass hooks. Origin at its middle."""
    k.slab(k.loop(-w / 2, w / 2, -h / 2, h / 2, .010, 2), 0, .030, 'wood_dark', .006, light='map')
    P = k.loop(-w / 2 + .055, w / 2 - .055, -h / 2 + .055, h / 2 - .055)
    k.frame_run([(-.012, -.001), (.012, -.001), (.012, .003), (.004, .008), (-.004, .008), (-.012, .003)], P, .030, 'wood_dark')
    with k.lying((0, 0, .028), (0, 0, 1), right=(1, 0, 0)):
        c.lathe([(.150, 0), (.156, .004), (.154, .014), (.144, .019), (.128, .017), (.122, .008), (.122, .003)], 'metal_brass', seg=28)
    k.disc(.124, .0320, 'paint_glass', seg=24)
    with c.frame((0, 0, .046)):
        screws(.140, 8, 0, .006, turn=.5)


def hook(side):
    """The turn-button that holds a shutter: a brass bracket on the stile. side: +1 when the shutter lies to the right."""
    k.slab(k.loop(-.022, .022, -.045, .045, .008, 3), 0, .005, 'metal_brass', .0015)
    c.tube(c.curve([(-side * .010, .030, .004), (-side * .010, .030, .040), (side * .006, .030, .052), (side * .030, .030, .050)], 2), .006, 'metal_brass', seg=6)
    c.tube(c.curve([(-side * .010, -.030, .004), (-side * .010, -.030, .040), (side * .006, -.030, .052), (side * .030, -.030, .050)], 2), .006, 'metal_brass', seg=6)
    c.tube([(side * .028, -.036, .050), (side * .028, 0, .050), (side * .028, .036, .050)], .0065, 'metal_brass', seg=6)


# ------------------------------------------------------------------ outside

def morse_lamp():
    """Wightman's signal lamp on its post. Origin on the roof of the cab."""
    c.lathe([(0, 0), (.070, 0), (.072, .006), (.060, .012), (.028, .018), (.024, .030), (.022, .60), (.022, .86)], 'paint_white', seg=12)
    c.lathe([(.022, .84), (.050, .860), (.090, .870), (.094, .880), (.088, .890)], 'metal_brass', seg=18)
    c.lathe(k.turned([(.070, .888), (.082, .910), (.086, .960), (.082, 1.010), (.070, 1.032)], 3), 'glowb_lamp', seg=18)
    c.lathe([(.088, 1.030), (.094, 1.036), (.092, 1.048), (.060, 1.075), (.030, 1.085), (.030, 1.110), (.040, 1.114), (.040, 1.122), (0, 1.140)], 'metal_brass', seg=18)
    for i in range(6):
        a = 2 * PI * i / 6
        s, q = .093 * math.sin(a), .093 * math.cos(a)
        c.tube([(s, .876, q), (s, .960, q), (s, 1.040, q)], .0035, 'metal_brass', seg=5)
    for h in (.925, .995):
        c.tube([(.094 * math.sin(t), h, .094 * math.cos(t)) for t in np.linspace(0, 2 * PI, 25)[:-1]], .003, 'metal_brass', seg=6, closed=True)
    c.tube(c.curve([(.02, .20, 0), (.06, .5, .01), (.05, .80, 0), (.05, .87, 0)], 3), .006, 'cable_dark', seg=5)


def lifebuoy(R=.300, r=.062):
    """Cork buoy in white canvas, four bands and a grab line. Frame: its back at z = 0."""
    ring = [(R * math.cos(t), R * math.sin(t), r * .86) for t in np.linspace(0, 2 * PI, 37)[:-1]]
    c.tube(ring, r, 'cloth_canvas', seg=12, closed=True)
    for q in range(4):
        a = PI / 4 + q * PI / 2
        arc = [(R * math.cos(a + d), R * math.sin(a + d), r * .86) for d in np.linspace(-.10, .10, 5)]
        c.tube(arc, r + .0035, 'cloth_band', seg=12)
    pts = []
    for q in range(4):
        a = PI / 4 + q * PI / 2
        pts.append((*(np.array([math.cos(a), math.sin(a)]) * (R + r * .86)), r * .9))
        pts.append((*(np.array([math.cos(a + PI / 4), math.sin(a + PI / 4)]) * (R + r * 1.02)), r * .5))
    c.tube(c.curve(pts, 5, closed=True), .0065, 'cable_rope', seg=6, closed=True)


def pelorus(x, z, y):
    """A teak stand with the bearing plate on top."""
    with k.plumb(x, z):
        with c.frame((x, y, z)):
            c.lathe([(0, 0), (.165, 0), (.170, .006), (.170, .024), (.160, .030)], 'metal_brass', seg=30)
            c.lathe(k.turned([(.150, .028), (.146, .050), (.110, .090), (.090, .150), (.078, .300), (.074, .600), (.078, .860), (.092, .930), (.110, .950)], 3), 'wood_teak', seg=28)
            c.lathe([(.108, .944), (.150, .952), (.156, .960), (.156, .990), (.150, .998), (.134, 1.000), (.130, .994)], 'metal_brass', seg=34)
            with c.frame((0, .9955, 0), right=(0, 0, 1), up=(1, 0, 0)):
                dial('compass', .131, 0, seg=34)
            k.bar((-.14, 1.006, 0), (.14, 1.006, 0), .016, .008, 'metal_brass', bevel=.002)
            for s in (1, -1):
                k.bar((s * .128, 1.008, 0), (s * .128, 1.085, 0), .018, .004, 'metal_brass', up=(1, 0, 0), bevel=.001)


def grating(x0, x1, z0, z1, y=0.0, pitch=.075, w=.036, h=.045):
    """Teak lattice underfoot, halved together inside a frame."""
    e = .062
    for a, b in (((x0, z0 + e / 2), (x1, z0 + e / 2)), ((x0, z1 - e / 2), (x1, z1 - e / 2))):
        k.bar((a[0], y + h / 2, a[1]), (b[0], y + h / 2, b[1]), e, h, 'grating_teak', bevel=.006)
    for x in (x0 + e / 2, x1 - e / 2):
        k.bar((x, y + h / 2, z0 + e - .002), (x, y + h / 2, z1 - e + .002), e, h, 'grating_teak', bevel=.006)
    n = max(1, round((x1 - x0 - 2 * e) / pitch))
    for i in range(1, n):
        x = x0 + e + (x1 - x0 - 2 * e) * i / n
        k.bar((x, y + h * .5, z0 + e - .004), (x, y + h * .5, z1 - e + .004), w, h * .72, 'grating_teak', bevel=.004)
    n = max(1, round((z1 - z0 - 2 * e) / pitch))
    for i in range(1, n):
        z = z0 + e + (z1 - z0 - 2 * e) * i / n
        k.bar((x0 + e - .004, y + h * .52, z), (x1 - e + .004, y + h * .52, z), w, h * .84, 'grating_teak', bevel=.004)
