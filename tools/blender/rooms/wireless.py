"""The Marconi rooms on the boat deck: operating room, silent room, bedroom and the passage before them.

    Blender --background --factory-startup --python-exit-code 1 --python tools/blender/rooms/wireless.py -- [options]

    (none)            full bake, published into the site
    --draft DIR       quick bake into DIR, nothing published
    --look DIR a,b    clay-lit pictures of the named views, without a bake ("all" for every view)

Sources for the places and shapes: docs/research/room-wireless.md. Metres, ship frame: +x bow, +y up, +z starboard.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rooms import common as c                                                              # noqa: E402
from rooms import wireless_cabin as cabin                                                  # noqa: E402
from rooms import wireless_desk as desk                                                    # noqa: E402
from rooms import wireless_kit as k                                                        # noqa: E402
from rooms import wireless_silent as hv                                                    # noqa: E402
from rooms.wireless_kit import B, E, M, T, UP, W, lathe, out, put                                 # noqa: E402

H = 2.50                                                         # clear height, estimated
AFT, FWD = 41.10, 43.90                                          # faces of the after and forward walls
PORT, STBD = -1.21, 1.03                                         # operating room
SX, SZ = (41.19, 43.82), (-3.84, -1.375)                         # silent room, inside its double walls
BZ = (1.07, 3.01)                                                # bedroom
CX = (43.96, 44.87)                                              # cross passage
CZ = (-4.87, 3.94)
DOOR = 1.98
OUTER, SILENT, BED = (-.74, -.02), (43.08, 43.80), (43.06, 43.78)  # doorways: z, x, x
LIGHTWELL = (41.98, 42.96), (-.52, .62)
FY = 0.0
SAMPLES = 800                                                    # of the final bake

AFTER = dict(right=(0, 0, -1), up=UP)                            # frames of the walls, as one looks at them
FORE = dict(right=(0, 0, 1), up=UP)
TO_PORT = dict(right=(1, 0, 0), up=UP)
TO_STBD = dict(right=(-1, 0, 0), up=UP)
DOWN = dict(right=(1, 0, 0), up=(0, -1, 0))                      # local +y hangs from the ceiling


def on(x, y, z, **way):
    return c.frame((x, FY + y, z), **way)


def wall(x, z, way, L, holes=(), battens=(), style='flat', mat=W, cornice=True):
    """One wall of a room from the floor to the ceiling, seen from inside, with its skirting, cornice and battens."""
    with on(x, 0, z, **way):
        doors = [(a, b, -.01, h) for a, b, h in holes]
        with c.frame((-.01, -.01, 0)):
            shifted = [(a + .01, b + .01, 0 if lo < 0 else lo, h + .01) for a, b, lo, h in doors]
            (k.boarding if style == 'boards' else k.flat_wall)(L + .02, H + .02, mat, holes=shifted)
        skirt = [(a - .07, b + .07) for a, b, _ in holes]
        k.trim(L, 0, k.SKIRT, mat, skirt)
        if cornice:
            k.trim(L, H, k.CORNICE, mat)
        for x0 in battens:
            over = [h for a, b, h in holes if a - .09 < x0 < b + .09]
            k.batten(x0, over[0] + .07 if over else .13, H - .075, mat)
        for a, b, h in holes:
            k.frame_round(a, b, h, mat)


def ceiling(x, z, hole=None, pitch=.16):
    """Boarded ceiling over x and z ranges, facing down."""
    x0, z0 = min(x) - .02, min(z) - .02
    with c.frame((x0, FY + H, z0), (1, 0, 0), (0, 0, 1)):
        h = [(hole[0][0] - x0, hole[0][1] - x0, hole[1][0] - z0, hole[1][1] - z0)] if hole else []
        k.boarding(max(x) - min(x) + .04, max(z) - min(z) + .04, 'paint_ceiling', pitch=pitch, groove=.006, deep=.003, holes=h)


def beam(x, z, w=.11, d=.10):
    """A deck beam across the ceiling, cased in white."""
    c.box((x - w / 2, x + w / 2), (FY + H - d, FY + H + .01), (z[0] - .01, z[1] + .01), W, bevel=.006, drop='y+ z- z+')


def ceiling_lamp(x, z, power, drop=0.0, r=.105, seg=44):
    """An opal bowl in a brass ring, close under the ceiling."""
    with on(x, H - drop, z, **DOWN):
        lathe([(r + .030, 0), (r + .030, .010), (r + .022, .016), (r + .020, .026), (r + .012, .034), (r, .036)], B, seg=seg, light='fine')
        lathe([(r, .028), (r * .985, .045), (r * .88, .075), (r * .66, .100), (r * .35, .114), (0, .118)], 'glow_opal', seg=seg, light='fine')
        for q in range(3):
            a = 2 * math.pi * q / 3
            with c.frame(((r + .021) * math.sin(a), .024, (r + .021) * math.cos(a))):
                k.knurl(.006, 0, .012, B, 10)
        c.lamp((0, .10, 0), power, radius=.07)


def skylight():
    """The light over the operating room: a white well through the deck, and six dark panes above it."""
    (x0, x1), (z0, z1), y0, y1 = *LIGHTWELL, FY + H, FY + H + .34
    for a, b, way, L in (((x0, z1), None, AFTER, z1 - z0), ((x1, z0), None, FORE, z1 - z0), ((x0, z0), None, TO_PORT, x1 - x0), ((x1, z1), None, TO_STBD, x1 - x0)):
        with c.frame((a[0], y0 - .01, a[1]), **way):
            c.quad((-.01, 0, 0), (L + .01, 0, 0), (L + .01, y1 - y0 + .02, 0), (-.01, y1 - y0 + .02, 0), W, light='map')
    # a moulded edge below
    with c.frame((x0, y0, z0), (1, 0, 0), (0, 0, 1)):
        k.ring(0, x1 - x0, 0, z1 - z0, 0, [(-.055, 0), (-.055, .010), (-.040, .016), (-.012, .018), (.004, .014), (.004, 0)], W, 'map')
    # a low pitched roof with its ridge fore and aft, three panes a side
    zc, rise = (z0 + z1) / 2, .20
    half, L = (z1 - z0) / 2, x1 - x0
    for s in (-1, 1):
        slope = math.hypot(half, rise)
        # local x runs along the ridge, local y up the slope, +z down into the room
        o = (x0, y1, zc - half) if s < 0 else (x1, y1, zc + half)
        with c.frame(o, right=(1 if s < 0 else -1, 0, 0), up=(0, rise, half if s < 0 else -half)):
            for i in range(3):
                a, b = L * i / 3 + .022, L * (i + 1) / 3 - .022
                c.quad((a, .03, -.012), (b, .03, -.012), (b, slope - .03, -.012), (a, slope - .03, -.012), 'pane_night', light='fine')
            for i in range(4):
                x = min(max(L * i / 3, .012), L - .012)
                c.box((x - .024, x + .024), (-.01, slope + .01), (-.012, .024), W, bevel=.005, drop='z-', light='map')
            for y in (.016, slope - .016):
                c.box((-.01, L + .01), (y - .026, y + .026), (-.012, .020), W, bevel=.004, drop='z-', light='map')
    for x, way in ((x0, (0, 0, -1)), (x1, (0, 0, 1))):
        with c.frame((x, y1, zc), right=way):
            c.mesh([(-half - .01, -.01, 0), (half + .01, -.01, 0), (0, rise + .02, 0)], [[0, 1, 2]], W, light='map')
    # brass stay and cord that open the port side
    c.tube([(x1 - .10, y1 + .02, z0 + .03), (x1 - .10, y0 + .10, z0 + .02)], .005, B, seg=8, light='fine')
    c.tube(c.curve([(x1 - .10, y0 + .12, z0 + .025), (x1 - .10, y0 - .1, z0 + .04), (x1 - .11, y0 - .42, z0 + .02)], 6), .0022, 'cable_flex', seg=6, light='fine')
    with c.frame((x1 - .11, y0 - .44, z0 + .02)):
        lathe([(0, -.03), (.008, -.027), (.011, -.012), (.006, .008), (.003, .018), (0, .02)], T, seg=16, light='fine')


def floors():
    x0, x1, y = 40.95, 47.2, FY
    c.quad((x0, y, 4.0), (x1, y, 4.0), (x1, y, -4.95), (x0, y, -4.95), 'lino_floor', light='map')
    for (a, b), z in ((SILENT, (SZ[1], PORT)), (BED, (STBD, BZ[0]))):            # brass strips at the doors
        zc = sum(z) / 2
        c.box((a - .005, b + .005), (y - .002, y + .006), (zc - .035, zc + .035), B, bevel=.003, drop='y-', light='fine')
    xc = (FWD + CX[0]) / 2
    c.box((xc - .035, xc + .035), (y - .002, y + .006), (OUTER[0] - .005, OUTER[1] + .005), B, bevel=.003, drop='y-', light='fine')


def silent_door():
    """The thick double door of the silent room, folded right back against the wall."""
    w, h, t = .73, DOOR + .01, .075
    with on(SILENT[0] - .005, 0, PORT + .028, right=(-1, 0, 0), up=UP):
        # hinge at x = 0. Seen from the room is the side that faces the silent room when shut: local -z
        with c.frame((w, .012, -t), (-1, 0, 0), UP):
            k.panel_face(w, h - .012, (1,), (1, 1), W, stile=.11, rail=.12, deep=.010)
            k.ring(.012, w - .012, .012, h - .024, 0, [(0, 0), (0, .010), (.006, .014), (.022, .014), (.028, .010), (.028, 0)], 'cloth_blanket', 'map')   # felt packing
            with c.frame((.055, 1.02, 0)):
                k.lever_handle(1)
            for y in (.30, 1.0, 1.70):                          # long strap hinges
                c.box((w - .34, w + .012), (y - .020, y + .020), (0, .007), B, bevel=.002, light='fine')
                for q in (.06, .16, .27):
                    put('screw', w - .34 + q, y, .007, True, 1.7)
                c.tube([(w + .010, y - .03, -.004), (w + .010, y + .03, -.004)], .011, B, seg=12, light='fine')
        for x in (0, w):
            s = 1 if x else -1
            q = [(x, .012, 0), (x, .012, -t), (x, h, -t), (x, h, 0)]
            c.quad(*(q if s > 0 else q[::-1]), W, light='map')
        c.quad((0, h, 0), (w, h, 0), (w, h, -t), (0, h, -t), W, light='map')


def shell():
    floors()
    # operating room
    wall(AFT, STBD, AFTER, STBD - PORT, battens=(.71, 1.67))
    wall(FWD, PORT, FORE, STBD - PORT, holes=[(OUTER[0] - PORT, OUTER[1] - PORT, DOOR)], battens=(1.62,))
    wall(AFT, PORT, TO_PORT, FWD - AFT, holes=[(SILENT[0] - AFT, SILENT[1] - AFT, DOOR)], battens=(.62, 1.18))
    wall(FWD, STBD, TO_STBD, FWD - AFT, holes=[(FWD - BED[1], FWD - BED[0], DOOR)], battens=(1.10, 1.98))
    ceiling((AFT, FWD), (PORT, STBD), LIGHTWELL)
    skylight()
    beam(43.12, (PORT, STBD))
    # linings of the doorways
    with on(FWD, 0, PORT, **FORE):
        k.lining(OUTER[0] - PORT, OUTER[1] - PORT, DOOR, -(CX[0] - FWD), 0, W)
    with on(AFT, 0, PORT, **TO_PORT):
        k.lining(SILENT[0] - AFT, SILENT[1] - AFT, DOOR, SZ[1] - PORT, 0, W)
    with on(FWD, 0, STBD, **TO_STBD):
        k.lining(FWD - BED[1], FWD - BED[0], DOOR, STBD - BZ[0], 0, W)
    # silent room: close boarding on all sides
    wall(SX[0], SZ[1], AFTER, SZ[1] - SZ[0], style='boards')
    wall(SX[1], SZ[0], FORE, SZ[1] - SZ[0], style='boards')
    wall(SX[0], SZ[0], TO_PORT, SX[1] - SX[0], style='boards')
    wall(SX[1], SZ[1], TO_STBD, SX[1] - SX[0], holes=[(max(.0, SX[1] - SILENT[1]), SX[1] - SILENT[0], DOOR)], style='boards')
    ceiling(SX, SZ)
    beam(42.75, SZ)
    # bedroom
    wall(AFT, BZ[1], AFTER, BZ[1] - BZ[0], battens=(1.38,))
    wall(FWD, BZ[0], FORE, BZ[1] - BZ[0], battens=(1.36,))
    wall(AFT, BZ[0], TO_PORT, FWD - AFT, holes=[(BED[0] - AFT, BED[1] - AFT, DOOR)], battens=(.93, 1.86))
    wall(FWD, BZ[1], TO_STBD, FWD - AFT)
    ceiling((AFT, FWD), BZ)
    beam(43.12, BZ)
    # doors
    silent_door()
    q = math.radians(75)
    with on(CX[0] + .030, 0, OUTER[0] + .004, right=(math.sin(q), 0, -math.cos(q)), up=UP):
        k.door(OUTER[1] - OUTER[0] - .01, DOOR - .01, .036, M, rows=(.42, 1.0, .3))
    q = math.radians(87)
    with on(BED[1] - .004, 0, BZ[0] + .004, right=(-math.cos(q), 0, math.sin(q)), up=UP):
        k.door(BED[1] - BED[0] - .01, DOOR - .01, .036, M)


def table():
    """The operating table along the whole after wall, 0.73 deep, with drawers at the left and a cupboard at the right."""
    zc, L, D, top = (PORT + STBD) / 2, STBD - PORT, .73, .765
    with on(AFT, 0, zc, **AFTER):
        a, b = -L / 2 - .005, L / 2 + .005
        r = .017
        nose = [(D - r + r * math.sin(q), top - r - r * math.cos(q)) for q in [math.pi * i / 8 for i in range(9)]]
        P = [(0, top), (0, top - 2 * r)] + nose
        V = [(x, y, z) for x in (a, b) for z, y in P]
        n = len(P)
        c.mesh(V, [[i + 1, i, n + i, n + i + 1] for i in range(1, n - 1)] + [[0, n - 1, 2 * n - 1, n]], M, light='map', angle=50)
        c.box((a, b), (top - .001, top + .045), (0, .014), M, bevel=.004, drop='z- x- x+', light='map')     # upstand at the wall
        apron, front = top - .034, D - .035
        kneel, kneer = -.50, .42
        # drawers under the knee space
        c.box((kneel, kneer), (apron - .105, apron), (.10, front), M, bevel=.003, light='map')
        for x0, x1 in ((kneel + .012, (kneel + kneer) / 2 - .006), ((kneel + kneer) / 2 + .006, kneer - .012)):
            drawer(x0, x1, apron - .095, apron - .010, front)
        for x0, x1 in ((a, kneel), (kneer, b)):
            c.box((x0, x1), (.08, apron), (0, front), M, bevel=.004, drop='z-', light='map')
            c.box((x0, x1), (-.01, .085), (0, front - .045), M, bevel=0, drop='z- y+', light='map')          # kicking space
        ys = [.10, .30, .50, apron - .010]
        for y0, y1 in zip(ys[:-1], ys[1:]):
            drawer(a + .045, kneel - .020, y0, y1 - .012, front)
        m = (kneer + b) / 2 - .012
        for x0, x1, side in ((kneer + .020, m - .003, 1), (m + .003, b - .045, -1)):
            with c.frame((x0, .10, front + .014)):
                k.panel_face(x1 - x0, apron - .115, (1,), (1,), M, stile=.055, rail=.06, deep=.007)
                c.box((0, x1 - x0), (0, apron - .115), (-.018, -.0005), M, bevel=0, drop='z- z+', light='map')
                x = x1 - x0 - .028 if side > 0 else .028
                with out(x, .33, 0):
                    lathe([(.013, 0), (.013, .002), (.006, .005), (.011, .014), (.009, .019), (0, .020)], B, seg=20, light='fine')
                with out(x, .285, 0):
                    lathe([(.008, 0), (.008, .0015), (0, .002)], B, seg=14, light='fine')
        # a foot rail in the knee space
        c.tube([(kneel - .01, .14, .30), (kneer + .01, .14, .30)], .014, B, seg=14, light='fine')
    return FY + top


def drawer(x0, x1, y0, y1, z):
    """A drawer front with a sunk cup pull."""
    c.box((x0, x1), (y0, y1), (z - .002, z + .014), M, bevel=.004, drop='z-', light='map')
    x, y = (x0 + x1) / 2, (y0 + y1) / 2 + .002
    with c.frame((x, y, z + .014)):
        V, F, n = [], [], 9
        for j in range(5):
            q = math.pi / 2 * j / 4
            for i in range(n):
                a = math.pi * i / (n - 1)
                V.append((-.036 * math.cos(a) * math.cos(q * .55), .011 - .024 * math.sin(a) * math.cos(q) , .019 * math.sin(a) * math.sin(q) + .0015))
        for j in range(4):
            for i in range(n - 1):
                F.append([j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i])
        c.box((-.042, .042), (.010, .018), (0, .003), B, bevel=.001, drop='z-', light='fine')
        c.tube(c.curve([(-.036, .012, .002), (-.032, -.004, .012), (0, -.010, .019), (.032, -.004, .012), (.036, .012, .002)], 5), .004, B, seg=8, flat=1.6, light='fine')
        for s in (-1, 1):
            put('screw', s * .037, .014, .003, True, .8)


def operating_room():
    top = table() - FY
    wall_ = lambda z, y: on(AFT + .001, y, z, **AFTER)                         # on the after wall
    at = lambda z, d, y=0.0, turn=0.0: c.frame((AFT + d, FY + top + y, z), right=(math.sin(math.radians(turn)), 0, -math.cos(math.radians(turn))), up=UP)
    # --- wall
    with wall_(.06, 1.25):
        desk.detector()
    with wall_(.06, 2.185):
        desk.clock(('clock_1_hour', 'clock_1_minute'))
    with wall_(-.45, 2.185):
        desk.clock(('clock_ny_1_hour', 'clock_ny_1_minute'))
    with wall_(-.15, 1.70):
        bulb = desk.gimbal_lamp([(.03, -.165, .05), (.14, -.215, .035), (.36, -.225, .03), (.62, -.17, .03), (.84, -.10, .025), (.95, -.03, .02), (1.02, .03, .012), (1.056, .06, .004)])
        c.lamp(bulb, 9, radius=.03)
    with wall_(-.475, 1.79):
        desk.clip_board()
    for z, lead in ((-.46, [(.05, -.012, .085), (.16, -.055, .10), (.34, -.035, .085), (.56, .035, .075), (.76, .115, .06)]),
                    (-.72, [(.05, .004, .085), (.16, -.02, .10), (.32, .035, .08), (.50, .125, .06)])):
        with wall_(z, 1.29):
            desk.aerial_socket(lead)
    with wall_(.665, 1.505):
        desk.shelf(.60)
        with c.frame((-.135, 0, .012)):
            desk.battery_box([(-.03, .02, .06), (-.05, -.14, .07), (-.02, -.30, .10), (.04, -.44, .13), (.045, -.555, .17)])
        with c.frame((.135, 0, .012)):
            desk.battery_box([(-.03, .02, .06), (-.02, -.12, .07), (-.02, -.30, .10), (.01, -.42, .15), (.055, -.55, .17)])
    with wall_(.41, 1.93):
        desk.picture_frame('calendar', .105, .15, 'leather_brown', glass=False)
    # --- on the table, left to right
    with at(.56, .055):
        desk.valve_tuner()
    with at(.06, .055):
        desk.multiple_tuner()
    with at(-.60, .055):
        desk.ten_inch_coil()
    with wall_(.06, 1.25):                                                      # leads from the detector down to the tuners
        t = top + .142 - 1.25
        k.wire([(-.075, -.079, .142), (-.10, -.12, .16), (-.17, -.20, .15), (-.223, t + .012, .10)], .0013, 'cable_green')
        k.wire([(.075, -.079, .142), (.10, -.13, .17), (.19, -.20, .16), (.223, t + .012, .10)], .0013, 'cable_green')
        k.wire([(-.025, -.079, .142), (-.04, -.12, .17), (-.24, -.17, .19), (-.40, -.24, .24), (-.44, -.33, .245)], .0013, 'cable_green')
        k.wire([(.025, -.079, .142), (.0, -.14, .175), (-.22, -.19, .20), (-.38, -.26, .25), (-.42, -.335, .255)], .0013, 'cable_green')
    with at(-.10, .545):
        desk.key()
    with at(.20, .515, turn=-3):
        desk.open_log()
        with c.frame((.045, .0165, .02), right=(.62, 0, -.78)):
            desk.pencil(mat='paint_green')
    with at(.60, .50, turn=8):
        desk.headphones([(.0, .003, .075), (.07, .003, .10), (.15, .003, .05), (.16, .003, -.05), (.145, .012, -.115), (.13, .05, -.165)])
    with at(-.42, .345):
        desk.relay()
    with at(-.655, .485, turn=-4):
        desk.key(moving=False, wood=T, side=False)
    with at(-.262, .585, turn=4):
        desk.pad('form', .146, .216, .017)
        with c.frame((.03, .0195, .04), right=(.30, 0, -.95)):
            desk.pencil()
    with at(-.47, .605, turn=-7):
        for i, (dx, dz, q) in enumerate(((0, 0, 0), (.012, -.008, 5), (-.014, .006, -8))):
            desk.flat_sheet('form', .146, .216, (dx, .0012 * i, dz * .5), q + 90, .005, seed=i)
        with c.frame((0, .005, -.02), right=(1, 0, .06)):
            desk.bar_weight()
    with at(.80, .60):
        cabin.candle()
    with at(-.86, .60):
        desk.spike()
    with at(-.80, .365):
        desk.inkwell()
    with at(-.99, .33):
        desk.wire_basket(.20, .34)
        with c.frame((-.02, .034, .13), right=(1, 0, .1), up=(.25, .02, -1)):
            desk.carrier()
    with at(-1.0, .62, y=.031):
        with c.frame((.06, 0, 0), right=(0, 1, 0), up=(-1, 0, .25)):
            desk.carrier()
    with at(.93, .30):
        desk.book(.16, .24, .034, 'leather_brown', 4)
        with c.frame((.006, .034, .01)):
            desk.book(.15, .22, .022, 'cloth_blue', -6)
    with at(.90, .56, turn=20):
        desk.flat_sheet('envelope', .15, .10, (0, 0, 0), 0, .004, 3)
        desk.flat_sheet('written', .11, .16, (.05, .002, .02), 25, .006, 4)
    # --- message tubes
    with on(AFT, 0, 0, **AFTER):
        P = c.curve([(.60, 2.62, .34), (.735, 2.44, .34), (.860, 2.22, .34), (.945, 1.97, .34), (.985, 1.70, .34), (.99, 1.45, .34), (.99, 1.24, .34)], 9)
        c.tube(P, .034, B, seg=28, light='fine')
        with c.frame((.99, 1.115, .34)):
            desk.bell_mouth()
        for y in (1.72,):
            with c.frame((.986, y, .34)):
                desk.coupling()
        # stays that hold the tube off the wall
        c.tube([(.99, 1.40, .30), (1.03, 1.40, .16), (1.05, 1.40, 0)], .007, B, seg=10, light='fine')
        with out(1.05, 1.40, 0):
            lathe([(.022, 0), (.022, .004), (.010, .008), (0, .008)], B, seg=20, light='fine')
        with c.frame((.99, 1.385, .34)):
            lathe([(.034, 0), (.039, .001), (.039, .029), (.034, .030)], B, seg=32, light='fine')
        # two tubes for sending, upright behind
        for x, z, y in ((1.055, .062, .98), (.965, .062, 1.06)):
            c.tube([(x, y + .02, z), (x, 2.0, z), (x, H + .02, z)], .030, B, seg=24, light='fine')
            for q in (1.62, 2.12):
                with c.frame((x, q, z)):
                    desk.coupling(.030, .044)
            with c.frame((x, y, z)):                                       # closing door at the foot
                lathe([(0, -.006), (.026, -.006), (.036, 0), (.038, .006), (.038, .090), (.034, .096), (.030, .097)], B, seg=32, light='fine')
                c.box((-.021, .021), (.016, .080), (.034, .042), B, bevel=.003, light='fine')
                with out(.0, .048, .042):
                    lathe([(.006, 0), (.004, .006), (.009, .012), (.009, .017), (0, .020)], B, seg=14, light='fine')
    # --- starboard wall
    with on(41.60, 1.42, STBD - .001, **TO_STBD):
        desk.charging_board()
        k.run([(-.04, .16, 0), (-.04, 1.0, 0)], .005)
        k.run([(.03, .16, 0), (.03, 1.0, 0)], .005)
        k.twin([(0, -.095, .078), (.01, -.14, .10), (.08, -.24, .09), (.19, -.20, .08), (.26, -.02, .10), (.32, .10, .13)], .0017, 'cable_flex', 'cable_black')
    with on(42.36, 1.60, STBD - .001, **TO_STBD):
        desk.picture_frame('chart', .62, .385)
    with on(42.36, 1.22, STBD - .001, **TO_STBD):                              # a rail of brass hooks
        c.box((-.26, .26), (-.026, .026), (0, .016), M, bevel=.004, drop='z-', light='map')
        for x in (-.19, 0, .19):
            hook(x)
    # --- forward wall
    with on(FWD - .001, 1.60, .27, **FORE):
        desk.distribution_box()
        for x in (-.12, -.06, 0, .06, .12):
            k.run([(x, .235, 0), (x, .90, 0)], .0065, every=.30)
    with on(FWD - .001, 1.62, .75, **FORE):
        desk.marine_board()
        k.run([(-.08, .28, 0), (-.08, .88, 0)], .0065, every=.30)
        k.run([(.08, .28, 0), (.08, .88, 0)], .0065, every=.30)
    with on(FWD - .001, 0, .52, **FORE):
        desk.heater()
        k.run([(-.22, .50, 0), (-.22, 1.36, 0)], .0065, every=.28)
    with on(FWD - .001, 1.36, .085, **FORE):
        switch()
        k.run([(0, .05, 0), (0, .10, 0), (.06, .10, 0)], .005, every=0)
    # --- port wall
    with on(AFT, 0, PORT + .001, **TO_PORT):
        for x, y in ((.085, 1.415), (.085, 1.345)):                            # the aerial leads go through the partition
            with out(x, y, 0):
                lathe([(.034, 0), (.034, .006), (.024, .010), (.017, .012), (.017, .040), (.010, .044), (.009, .044)], E, seg=28, light='fine')
        for i, x in enumerate((.24, .275, .31)):
            k.run([(x, .80, 0), (x, 2.42, 0)], .0065, every=.32)
        with c.frame((.44, 1.55, 0)):
            desk.picture_frame('notice', .24, .32)
    # --- chair, pushed back and left
    with on(42.52, 0, .47, right=(-.45, 0, -.89), up=UP):
        desk.chair()
    ceiling_lamp(43.42, .12, 14)


def hook(x):
    with out(x, 0, .016):
        lathe([(.015, 0), (.015, .003), (.007, .006), (0, .006)], B, seg=18, light='fine')
    c.tube(c.curve([(x, 0, .018), (x, .004, .045), (x, .026, .066), (x, .040, .070)], 5), .0045, B, seg=10, light='fine')
    c.tube(c.curve([(x, -.004, .020), (x, -.022, .032), (x, -.026, .046), (x, -.012, .054)], 5), .004, B, seg=10, light='fine')
    for y, z, r in ((.043, .0705, .0075), (-.009, .055, .006)):
        with c.frame((x, y, z)):
            lathe([(0, -r), (r * .8, -r * .6), (r, 0), (r * .8, r * .6), (0, r)], B, seg=14, light='fine')


def switch():
    """A round porcelain and brass tumbler switch."""
    c.box((-.040, .040), (-.040, .040), (0, .012), T, bevel=.003, drop='z-', light='fine')
    with out(0, 0, .012):
        lathe([(.032, 0), (.032, .006), (.028, .014), (.018, .020), (.010, .022), (0, .022)], B, seg=32, light='fine')
    c.tube([(0, 0, .030), (0, -.010, .046)], [.0035, .0045], B, seg=10, light='fine')
    with c.frame((0, -.012, .048)):
        lathe([(0, -.006), (.005, -.003), (.005, .003), (0, .006)], B, seg=12, light='fine')


def silent():
    """The transmitter, placed after the wreck survey and Stephenson's reconstruction."""
    x0, x1, z0, z1 = SX[0], SX[1], SZ[0], SZ[1]
    # --- starboard wall: machines below, switchboard above. Local x runs aft from the motor's end
    with on(43.00, 0, z1 - .002, **TO_STBD):
        with c.frame((0, .0, .135)):
            s = hv.motor_generator()
        c.lamp((s[0], s[1] + .02, s[2] + .135), 26, color='#9fbcff', radius=.03, second=True)
        with c.frame((.70, 1.30, 0)):
            hv.main_board()
        for x, arm in ((.48, 35), (.94, -20)):
            with c.frame((x, 1.10, 0)):
                hv.regulator(arm)
        for x in (.20, 1.26):
            with c.frame((x, 1.10, 0)):
                hv.fuse_board()
        # cables down to the machines, in porcelain cleats
        for x, a, b in ((.45, .975, .60), (.51, .975, .60), (.91, .975, .60), (.97, .975, .60), (.18, .985, .06), (.22, .985, .06), (1.24, .985, .06), (1.28, .985, .06)):
            k.run([(x, a, 0), (x, b, 0)], .0055, 'cable_black', every=.17)
        for x, b in ((.655, .06), (.695, .60), (.735, .60)):
            k.run([(x, 1.32, 0), (x, b, 0)], .0055, 'cable_black', every=.17)
        for xa, xb, r in ((.45, .33, .2), (.51, .41, .2), (.695, .85, .185), (.735, .89, .185), (.91, .95, .185), (.97, .99, .185)):
            k.wire([(xa, .60, .006), (xa, .55, .022), (xb, .50 + r - .2, .13), (xb, .325 + r * .72, .385 - r * .68)], .0055, 'cable_black', seg=8)
        for x in (.36, .42, 1.0, 1.06):
            k.run([(x, 1.94, 0), (x, 2.42, 0)], .0065, every=.2)
    # --- after wall. Local x runs to port
    with on(x0 + .002, 0, z1, **AFTER):
        with c.frame((.66, 0, .02)):
            top = hv.condensers()
        with c.frame((.90, top + .10, .10)):
            hv.commutator()
        for x in (.68, 1.12):                                                   # the board that carries it stands over the tanks
            for z in (.13, .41):
                with c.frame((x, top, z)):
                    lathe([(.022, 0), (.022, .006), (.014, .010), (.014, .092), (.020, .096), (.020, .102), (0, .102)], 'paint_china', seg=22, light='fine')
        with c.frame((.44, 1.26, .30)):
            hv.spiral()
            for x in (-.17, .17):                                               # two sloping arms bound with copper
                with c.frame((x, -.42, -.30), right=(1, 0, 0), up=(0, .27, .34)):
                    c.box((-.022, .022), (0, .50), (-.028, .028), T, bevel=.004, light='map')
                    for y in (.06, .25, .44):
                        c.box((-.0235, .0235), (y - .012, y + .012), (-.0295, .0295), 'metal_copper', bevel=.001, light='fine')
                c.box((x - .022, x + .022), (-.21, -.165), (-.30, .10), T, bevel=.004, drop='z-', light='fine')
        with c.frame((1.38, 1.62, 0)):
            zf = hv.jigger()
            for q, path in (((-.105, .10), [(-.12, .09, zf + .20), (-.30, .02, zf + .17), (-.58, -.15, .31), (-.827, -.18, .30)]),
                            ((.105, .02), [(.12, .0, zf + .19), (.25, -.05, zf + .17), (.44, .02, zf + .16), (.545, .09, .345)]),
                            ((-.045, -.115), [(-.05, -.135, zf + .19), (-.10, -.28, zf + .17), (-.20, -.55, .30), (-.24, -.744, .185)])):
                hv.plug(*q, zf, path)
        s8 = [(-.095, .13), (-.095, .05), (-.095, -.03), (-.055, -.11), (.055, -.11), (.095, -.03), (.095, .05), (.095, .13)]
        with c.frame((2.02, 1.66, 0)):
            za = hv.slab_case(.40, .46, .17, s8)
            hv.plug(-.095, .05, za, [(-.095, .045, .345)])
            hv.plug(.095, .05, za, [(.095, .046, .345)])
            hv.plug(.055, -.11, za, [(.06, -.13, za + .18), (.10, -.20, .50), (.115, -.10, .64), (.109, .03, .685)])
            k.picture('plate', (-.045, .045), (.18, .21), za + .0005)
        k.wire([(1.14, .874, .242), (1.17, 1.00, .27), (1.27, 1.12, .36), (1.30, 1.27, .33), (1.30, 1.29, .268)], .008, 'rubber_ebonite', seg=10)
        k.wire([(1.14, .874, .355), (1.20, .96, .42), (1.42, 1.08, .43), (1.46, 1.26, .34), (1.46, 1.29, .268)], .008, 'rubber_ebonite', seg=10)
    # --- port wall. Local x runs forward
    with on(x0, 0, z0 + .002, **TO_PORT):
        with c.frame((.78, 1.64, 0)):
            zb = hv.slab_case(.40, .46, .17, s8)
            hv.plug(.095, .05, zb, [(.11, .04, zb + .18), (.24, -.02, zb + .12), (.36, .02, .14), (.404, .055, .056)])
            hv.plug(-.095, .05, zb, [(-.095, .046, .346)])
        with c.frame((1.24, 1.67, 0)):
            hv.tuning_lamp()
        with c.frame((1.24, 1.41, 0)):
            hv.earth_arrester()
        with c.frame((1.52, 1.41, 0)):
            hv.earth_arrester()
        k.wire([(1.185, 1.615, .036), (1.17, 1.56, .07), (1.20, 1.50, .06), (1.235, 1.46, .05)], .005, 'cable_black', seg=8)
        k.wire([(1.29, 1.41, .045), (1.36, 1.38, .06), (1.42, 1.38, .06), (1.47, 1.41, .045)], .005, 'cable_black', seg=8)
        k.run([(1.24, 1.30, 0), (1.24, .16, 0)], .008, 'metal_copper', every=.22)                 # down to earth
        with c.frame((1.98, 0, .02)):
            hv.transformer()
        # a shelf over the transformer for the two chokes
        with c.frame((1.92, 1.06, 0)):
            desk.shelf(1.16, .25)
            for x in (-.28, .28):
                with c.frame((x, 0, .01)):
                    hv.choke()
        for a, b in ((1.81, 1.64), (2.15, 2.20)):
            k.wire([(a, .73, .17), (a + (b - a) * .3, .86, .24), (b + (.05 if b > 2 else -.05), 1.00, .30), (b + (.215 if b > 2 else -.225) , 1.15, .26), (b + (.262 if b > 2 else -.262), 1.205, .125)], .0085, 'rubber_ebonite', seg=10)
        # from the chokes' inner ends down to the last condenser
        for x, z, up in ((1.892, .427, 1.30), (1.948, .243, 1.34)):
            k.wire([(x, 1.205, .12), (x - .03, up, .10), (x - .22, up + .02, .06), (1.24, 1.20, .05), (.80, .94, .09), (.36, .80, z - .04), (.216, .704, z)], .0085, 'rubber_ebonite', seg=10)
        with c.frame((.80, .50, 0)):                                            # low shelf with the two iron-cored inductances
            desk.shelf(.62, .24)
            for z, y in ((.07, 0),):
                with c.frame((0, y, z)):
                    hv.iron_inductance()
        with c.frame((1.92, 1.72, 0)):
            desk.picture_frame('notice', .26, .35)
    # --- forward wall. Local x runs to starboard
    with on(x1 - .002, 0, z0, **FORE):
        with c.frame((1.32, 1.12, 0)):
            hv.starter()
        for x in (1.22, 1.30, 1.38):
            k.run([(x, 1.68, 0), (x, 2.42, 0)], .0065, every=.28)
        k.run([(1.30, 1.12, 0), (1.30, .10, 0)], .0065, every=.28)
        with c.frame((.78, 0, .01)):
            hv.tool_chest()
    # --- overhead and underfoot
    with on(41.98, H, -3.30):
        hv.bradfield(.60)
    with on(0, 0, 0):
        end = (41.98, H - .625, -3.30)
        k.wire([end, (41.96, 1.78, -3.31), (41.80, 1.68, -3.40), (41.62, 1.70, -3.47), (41.526, 1.71, -3.49)], .0085, 'rubber_ebonite', seg=10)
        for z in (-1.40,):                                                      # aerial leads come through from the operating table
            for y in (1.415, 1.345):
                with c.frame((41.185 + .16, y, z), **dict(right=(-1, 0, 0), up=UP)):
                    with out(0, 0, 0):
                        lathe([(.034, 0), (.034, .006), (.024, .010), (.017, .012), (.017, .040), (.010, .044), (0, .044)], E, seg=24, light='fine')
    for (x, z) in ((42.55, -2.62),):
        with on(x, 0, z):
            hv.grating(1.30, .92)
    with on(42.42, H, -2.62, **DOWN):
        hv.cage_lamp()
        c.lamp((0, .15, 0), 20, radius=.035)


def bedroom():
    with on(42.965, 0, BZ[1], **TO_STBD):
        cabin.berths()
    with on(FWD, 0, BZ[1], **TO_STBD):
        cabin.wardrobe()
    with on(AFT, 0, BZ[0], **TO_PORT):
        cabin.sofa()
    with on(FWD - .001, 0, 2.25, **FORE):
        cabin.washstand()
    with on(AFT, 0, 2.02, **AFTER):
        cabin.dresser()
        with c.frame((-.16, .80, .20)):
            cabin.carafe()
        with c.frame((.16, .80, .25), right=(.8, 0, -.6)):
            cabin.candle()
        with c.frame((.02, .80, .27), right=(1, 0, .2)):
            desk.book(.13, .19, .028, 'leather_brown')
        with c.frame((0, 1.42, 0)):
            cabin.looking_glass()
    with on(AFT, 1.16, 2.78, **AFTER):
        cabin.berth_lamp()
        c.lamp((0, .07, .09), 1.6, radius=.03)
    ceiling_lamp(42.46, 1.98, 13)
    with on(FWD - .001, 1.36, 1.84, **FORE):
        switch()
        k.run([(0, .05, 0), (0, 1.12, 0)], .005, every=.3)


def shut(z, way, x, w=.74, right=True, mat=M):
    """A closed door in the passage, with its architrave. x: its middle along the wall."""
    with c.frame((x - w / 2, 0, .013)):
        k.shut_door(w, DOOR, mat, right)
    with c.frame((0, 0, 0)):
        k.frame_round(x - w / 2 + .003, x + w / 2 - .003, DOOR - .003, W, t=.030)


def passage():
    """The cross passage, with a short piece of the port passage that leads to the bridge and of the starboard one that leads aft."""
    xa, xf, port, stbd, end_f, end_a = CX[0], CX[1], CZ[0], CZ[1], 47.10, 41.00
    inner_p, inner_s = -3.97, 3.04

    def side(x, z, way, L, doors=(), holes=(), every=.96):
        w = .74
        at = [q * L / max(1, round(L / every)) for q in range(1, max(1, round(L / every)))]
        at = [q for q in at if all(abs(q - d) > w / 2 + .11 for d, *_ in doors) and all(not a - .1 < q < b + .1 for a, b, _ in holes)]
        gaps = [(d - w / 2, d + w / 2, 0) for d, *_ in doors]
        with on(x, 0, z, **way):
            with c.frame((-.01, -.01, 0)):
                k.flat_wall(L + .02, H + .02, W, holes=[(a + .01, b + .01, 0, h + .01) for a, b, h in holes])
            k.trim(L, 0, k.SKIRT, W, [(a - .07, b + .07) for a, b, _ in [*gaps, *holes]])
            k.trim(L, H, k.CORNICE, W)
            for q in at:
                k.batten(q, .13, H - .075, W)
            for a, b, h in holes:
                k.frame_round(a, b, h, W)
            for d, right in doors:
                shut(0, way, d, w, right)
    side(xa, inner_s, AFTER, inner_s - port, holes=[(inner_s - OUTER[1], inner_s - OUTER[0], DOOR)])
    side(xf, inner_p, FORE, stbd - inner_p, doors=[(1.10, True), (4.30, False), (6.60, True)])
    side(xa, port, TO_PORT, end_f - xa, doors=[])
    side(end_f, inner_p, TO_STBD, end_f - xf, doors=[(1.10, False)])
    side(end_f, port, FORE, inner_p - port, doors=[(.45, True)])
    side(end_a, inner_s, TO_PORT, xa - end_a)
    side(xf, stbd, TO_STBD, xf - end_a, doors=[(1.35, True), (2.85, False)])
    side(end_a, stbd, AFTER, stbd - inner_s, doors=[(.45, True)])
    ceiling(CX, CZ)
    ceiling((xf, end_f), (port, inner_p))
    ceiling((end_a, xa), (inner_s, stbd))
    for x, z in ((xf, inner_p), (xa, inner_s)):                              # rounded posts at the two outer corners
        with on(x, 0, z):
            c.box((-.012, .030) if x == xf else (-.030, .012), (-.01, H + .01), (-.030, .012) if x == xf else (-.012, .030), W, bevel=.010, drop='y- y+', light='map')
    # a varnished handrail on brass brackets along the after side
    with on(xa, 0, inner_s, **AFTER):
        for a, b in ((.25, 2.86), (4.66, 7.60)):
            c.tube([(a, .98, .062), (b, .98, .062)], .021, M, seg=14, light='map')
            for s, q in ((-1, a), (1, b)):
                with k.along(q, .98, .062) if s > 0 else c.frame((q, .98, .062), (0, 1, 0), (-1, 0, 0)):
                    lathe([(.023, -.012), (.025, 0), (.020, .010), (0, .016)], B, seg=20, light='fine')
            n = max(2, round((b - a) / .85) + 1)
            for i in range(n):
                q = a + .12 + (b - a - .24) * i / (n - 1)
                with out(q, .945, 0):
                    lathe([(.024, 0), (.024, .003), (.010, .008), (0, .008)], B, seg=20, light='fine')
                c.tube(c.curve([(q, .945, .006), (q, .938, .040), (q, .958, .062)], 4), .0065, B, seg=8, light='fine')
    for x, z in ((44.41, .95), (44.41, -2.35), (45.6, -4.42), (42.6, 3.49)):
        ceiling_lamp(x, z, 13, seg=28)


VIEWS = {
    'bed': ((43.45, 1.65, 1.35), (41.7, .95, 2.45), 66),
    'bed_fwd': ((41.85, 1.65, 1.95), (43.9, 1.15, 2.35), 66),
    'bed_sofa': ((42.85, 1.65, 2.20), (41.7, .85, 1.10), 66),
    'hall_port': ((44.42, 1.65, .20), (44.42, 1.35, -4.0), 62),
    'hall_stbd': ((44.42, 1.65, -.60), (44.30, 1.35, 3.9), 62),
    'hall_door': ((44.55, 1.65, .55), (43.4, 1.30, -.60), 62),
    'start': ((43.30, 1.65, -.10), (41.2, 1.30, -.05), 62),
    'desk_l': ((42.15, 1.60, .30), (41.25, 1.02, .52), 55),
    'desk_m': ((42.10, 1.60, -.02), (41.25, 1.10, .02), 55),
    'desk_r': ((42.15, 1.60, -.55), (41.25, 1.05, -.62), 58),
    'key': ((42.02, 1.40, -.10), (41.62, .80, -.12), 42),
    'wall_up': ((42.30, 1.65, -.10), (41.10, 1.85, -.20), 62),
    'forward': ((42.05, 1.65, -.45), (43.9, 1.35, .25), 66),
    'silent_way': ((42.20, 1.65, .30), (43.45, 1.15, -1.40), 60),
    'starboard': ((42.60, 1.65, -.75), (42.0, 1.30, 1.0), 66),
    'mg': ((42.45, 1.65, -2.95), (42.30, .75, -1.5), 62),
    'spark': ((42.05, 1.35, -2.45), (41.50, .55, -1.62), 48),
    'board': ((42.40, 1.65, -2.35), (42.30, 1.45, -1.375), 58),
    'aft_silent': ((43.10, 1.65, -2.55), (41.2, 1.05, -2.75), 62),
    'port_silent': ((42.40, 1.65, -2.15), (42.45, 1.05, -3.84), 66),
    'from_door': ((43.42, 1.65, -1.05), (42.35, .95, -2.9), 66),
    'up': ((42.90, 1.65, -.60), (42.35, 2.75, .10), 60),
}


def build():
    global FY
    c.reset()
    k.materials()
    k.parts()
    FY = c.deck('boat', 42.5)
    shell()
    operating_room()
    silent()
    bedroom()
    passage()
    plain_uv()


PLAIN = ('metal_', 'rubber_', 'glass_', 'glow_', 'glowb_', 'pane_', 'paint_', 'lino_')


def plain_uv():
    """Small parts whose grain never shows drop their surface coordinates, which halves the model file."""
    for i, (mat, V, F, uv, light, node, angle) in enumerate(c.PARTS):
        small = node != 'static' or light == 'fine' or mat.startswith(c.CLEAR) or (light == 'auto' and not c._is_long(V, F))
        if small and mat.startswith(PLAIN):
            c.PARTS[i] = (mat, V, F, np.zeros((sum(map(len, F)), 2)), light, node, angle)


def data():
    """Where one can walk, what stands in the way, and what there is to look at."""
    r = lambda v: round(float(v), 3)
    rect = lambda x0, x1, z0, z1: [[x0, z0], [x1, z0], [x1, z1], [x0, z1]]
    floor = lambda n, *q: {'id': n, 'poly': rect(*q), 'y': [r(FY)] * 4}
    block = lambda poly, y0, y1: {'poly': [[r(a), r(b)] for a, b in poly], 'y0': r(FY + y0), 'y1': r(FY + y1)}
    ring = lambda x, z, q: [(x + q * math.cos(math.pi * i / 4 + .39), z + q * math.sin(math.pi * i / 4 + .39)) for i in range(8)]

    def look(i, at, rad, x, z):
        dx, dy, dz = at[0] - x, at[1] - 1.65, at[2] - z
        return {'id': i, 'at': [r(at[0]), r(FY + at[1]), r(at[2])], 'r': rad,
                'stand': {'x': x, 'y': r(FY), 'z': z, 'yaw': r(math.degrees(math.atan2(-dz, dx))), 'pitch': r(math.degrees(math.atan2(dy, math.hypot(dx, dz))))}}
    y0, y1 = r(FY - .02), r(FY + H + .05)
    return {
        'eye': 1.65,
        'start': {'x': 44.36, 'y': r(FY), 'z': -.30, 'yaw': 181, 'pitch': -3.5},
        'bounds': [[[AFT, FWD], [y0, r(FY + H + .6)], [PORT, STBD]], [[AFT, FWD], [y0, y1], [STBD, BZ[1]]], [[SX[0], SX[1]], [y0, y1], [SZ[0], PORT]],
                   [[FWD, CX[1]], [y0, y1], [CZ[0], CZ[1]]], [[CX[1], 47.1], [y0, y1], [CZ[0], -3.97]], [[41.0, FWD], [y0, y1], [3.04, CZ[1]]]],
        'floors': [
            floor('operating', AFT + .73, FWD, PORT, STBD), floor('outer_door', FWD - .30, CX[0] + .30, OUTER[0], OUTER[1]),
            floor('silent_door', SILENT[0], SILENT[1], SZ[1] - .30, PORT + .30), floor('silent', 41.72, SX[1], SZ[0], SZ[1]),
            floor('bed_door', BED[0], BED[1], STBD - .30, BZ[0] + .30), floor('bedroom', AFT, FWD, BZ[0], BZ[1]),
            floor('cross_passage', CX[0], CX[1], CZ[0], CZ[1]), floor('port_passage', CX[1] - .20, 47.1, CZ[0], -3.97), floor('starboard_passage', 41.0, CX[0] + .20, 3.04, CZ[1]),
        ],
        'blocks': [
            block(ring(42.52, .47, .23), 0, .82), block(rect(CX[0], CX[0] + .13, OUTER[0] - .72, OUTER[0]), 0, 2.0), block(rect(FWD - .15, FWD, .24, .80), 0, .55),
            block(rect(SILENT[0] - .74, SILENT[0], PORT, PORT + .10), 0, 2.0),
            block(rect(41.29, 43.02, -2.03, SZ[1]), 0, 1.0), block(rect(42.86, 43.50, SZ[0], -3.36), 0, 1.4), block(rect(41.70, 42.30, SZ[0], -3.58), 0, .75),
            block(rect(43.50, SX[1], -3.34, -2.78), 0, .32), block(rect(43.70, SX[1], -2.78, -2.28), 1.1, 1.7),
            block(rect(AFT, 42.81, BZ[0], 1.66), 0, .9), block(rect(AFT, 41.56, 1.66, 2.36), 0, .85), block(rect(AFT, 42.96, 2.39, BZ[1]), 0, 2.2), block(rect(42.95, FWD, 2.50, BZ[1]), 0, 2.2),
            block(rect(43.43, FWD, 2.01, 2.49), 0, 1.5), block(rect(BED[1] - .06, FWD, BZ[0], 1.81), 0, 2.0),
        ],
        'things': [
            look('key', (41.62, .85, -.10), .18, 42.14, -.22), look('detector', (41.24, 1.22, .06), .28, 42.16, -.06), look('clocks', (41.13, 2.12, -.20), .34, 42.60, -.22),
            look('coil', (41.32, .98, -.60), .30, 42.14, -.58), look('tubes', (41.42, 1.35, -1.02), .26, 42.20, -.72), look('forms', (41.68, .80, -.33), .16, 42.13, -.40),
            look('transmitter', (42.25, .42, -1.72), .50, 42.40, -2.60), look('switchboard', (42.30, 1.55, -1.42), .42, 42.34, -2.42),
            look('condensers', (41.45, .75, -2.85), .45, 42.50, -2.80), look('berths', (42.00, .80, 2.70), .55, 42.75, 2.02),
        ],
        'exits': [{'id': 'to_bridge', 'to': 'bridge', 'at': [47.06, r(FY + 1.2), -4.42], 'r': .6}, {'id': 'to_staircase', 'to': 'staircase', 'at': [41.04, r(FY + 1.2), 3.49], 'r': .6}],
    }


def unshaded_grooves():
    """The dark lines in the joints of the boards are drawn, not solid: they may not keep the light off the wall behind them."""
    c._nodes['grooves'] = np.eye(4)
    c.PARTS[:] = [(*p[:5], 'grooves', p[6]) if p[0] == 'paint_shade' else p for p in c.PARTS]
    kit = c._assemble

    def assemble():
        objs = kit()
        for (node, _, _), ob in objs.items():
            if node == 'grooves':
                ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        return objs
    c._assemble = assemble


def unwrap(ob, size, margin):
    """Takes the place of the kit's unwrap: the light map goes by what is looked at from close by, most to the walls of the
    two wireless rooms and least to the passage. Returns the texels to the metre on those walls."""
    me = ob.data
    me.uv_layers.active = me.uv_layers.new(name='light')
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

    def edit():
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')

    def read(what, name, n, kind):
        q = np.empty(n, kind)
        what.foreach_get(name, q)
        return q
    edit()
    bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0, scale_to_bounds=False, correct_aspect=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    n, m = len(me.vertices), len(me.loops)
    P, vi = read(me.vertices, 'co', n * 3, np.float32).reshape(-1, 3), read(me.loops, 'vertex_index', m, np.int32)
    start, total = read(me.polygons, 'loop_start', len(me.polygons), np.int32), read(me.polygons, 'loop_total', len(me.polygons), np.int32)
    first = np.repeat(vi[start], total)
    part = np.arange(n)                                                  # each piece of joinery keeps one scale throughout
    while True:
        old = part.copy()
        low = np.minimum(part[vi], part[first])
        np.minimum.at(part, vi, low)
        np.minimum.at(part, first, low)
        if (part == old).all():
            break
    count = np.maximum(np.bincount(part, minlength=n), 1)
    x, z = np.bincount(part, P[:, 0], minlength=n) / count, -np.bincount(part, P[:, 1], minlength=n) / count
    reach = np.zeros(n)
    np.maximum.at(reach, part, np.abs(P - P[part]).max(1))
    w = np.where((x > FWD + .03) | (x < AFT - .05) | (z < SZ[0] - .06) | (z > BZ[1] + .02), .5, np.where(z > STBD + .02, .8, 1.0))
    w *= np.where(reach > 1.6, np.where(z < PORT - .05, 1.5, 1.3), .85)
    uv = read(me.uv_layers['light'].data, 'uv', m * 2, np.float32).reshape(-1, 2) * w[part[vi]][:, None]
    me.uv_layers['light'].data.foreach_set('uv', uv.astype(np.float32).ravel())
    edit()
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=margin / size, shape_method='AABB')
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = read(me.uv_layers['light'].data, 'uv', m * 2, np.float32).reshape(-1, 2)
    q = np.arange(m - 1)
    d3, d2 = np.linalg.norm(P[vi[q]] - P[vi[q + 1]], axis=1), np.linalg.norm(uv[q] - uv[q + 1], axis=1)
    for name, ok in (('silent', (z < PORT - .05) & (z > SZ[0] - .06) & (reach > 1.6)), ('operating', (z < STBD) & (z > PORT - .05) & (reach > 1.6)), ('small', reach < .5)):
        k_ = ok[part[vi[q]]] & (d3 > .1) & (d2 > 0)
        print(f'[wireless] {name}: {np.median(d2[k_] / d3[k_]) * size:.0f} texels to the metre', flush=True)
    return float(np.median(d2[k_] / d3[k_]) * size)


def pack(work, out):
    """Packs the model once more with the stronger filters: the many small parts would not fit the budget otherwise."""
    src = work / 'wireless.pic.glb'
    subprocess.run(['npx', '--no-install', 'gltf-transform', 'meshopt', str(src), str(work / 'wireless.glb'), '--level', 'high', '--quantize-position', '16',
                    '--quantize-texcoord', '16', '--quantize-normal', '10', '--quantize-color', '8'], cwd=c.ROOT, check=True, capture_output=True)
    print(f'[wireless] packed to {(work / "wireless.glb").stat().st_size / 1e6:.2f} MB', flush=True)
    if out:
        for f in ('wireless.glb', *(f'wireless-{n}{h}.webp' for n in ('light', 'mask') for h in ('', '-half'))):
            (c.ROOT / 'public/assets/rooms' / f).write_bytes((work / f).read_bytes())
        d = json.loads((work / 'wireless.json').read_text())
        (c.ROOT / 'src/data/rooms/wireless.json').write_text(json.dumps(d, separators=(',', ':')))


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    build()
    c._unwrap = unwrap
    unshaded_grooves()
    tris = sum(len(f) - 2 for p in c.PARTS for f in p[2])
    print(f'[wireless] {tris} triangles before the bake, floor at {FY:.3f}', flush=True)
    views = {n: ((e[0], FY + e[1], e[2]), (t[0], FY + t[1], t[2]), f) for n, (e, t, f) in VIEWS.items()}
    if a[:1] == ['--look']:
        pick = views if a[2] == 'all' else {n: views[n] for n in a[2].split(',')}
        c.preview('wireless', pick, a[1], width=int(a[3]) if len(a) > 3 else 1280)
    elif a[:1] == ['--draft']:
        c.finish('wireless', data(), size=1024, samples=48, publish=False, work=a[1])
        pack(Path(a[1]), False)
        if len(a) > 2:
            c.preview('wireless', views if a[2] == 'all' else {n: views[n] for n in a[2].split(',')}, a[1], mode='baked', work=a[1])
    else:
        work = c.ROOT / 'tools/blender/out/rooms'
        c.finish('wireless', data(), size=2048, samples=SAMPLES, work=work, publish=False)
        pack(work, True)


if __name__ == '__main__':
    main()
