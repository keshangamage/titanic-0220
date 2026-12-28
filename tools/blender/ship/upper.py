"""White upperworks: decks, side plating with its openings, bridge, deckhouses, skylights."""
import numpy as np

from . import geo as g
from .dims import *                                                       # noqa: F403
from .hull import band, cap, fillet

N = "superstructure"
F = "fittings"

# Boat-deck houses (x aft, x fore, z port, z starboard)
HOUSE_H = 3.0
OFFICERS = (35.1, 63.9, -7.0, 7.0)
ENTRANCE = (25.3, 35.1, -8.7, 8.7)
GYM = (10.4, 25.3, 3.1, 8.7)
CASING2 = (10.4, 25.3, -3.1, 3.1)
CASING3 = (-24.0, -11.0, -3.1, 3.1)
MESS = (-22.5, -14.6, 3.1, 7.1)
STORE3 = (-19.0, -14.6, -6.0, -3.1)
TANKS = (-37.0, -28.0, -6.9, 6.9)
AFT_DOME = (-42.6, -37.0, -3.0, 3.0)
CASING4 = (-59.3, -43.6, -3.1, 3.1)
SECOND = (-75.0, -66.8, -3.4, 3.4)
LIFT = (-73.0, -69.0, -2.0, 2.0)
A_HOUSE_Z = 9.3
B_HOUSE_Z = 9.2
B1, A0, A1 = 1.3, -.18, 1.22                 # B-deck sill above B, underside of the A-deck belt, top of the A bulwark


def deck(mat, x0, x1, level, dy=0.0, up=True, light=1.0, inset=0.05, front_=None, camber=0.0, nx=None, nz=7, zmax=None, hole=None):
    """Deck plate between two stations. front_(z) bends its fore edge. hole: half-width left open under a house."""
    if hole:
        for sgn in (1, -1):
            xs = np.linspace(x0, x1, nx or max(3, int(abs(x1 - x0) / 3) + 1))
            w = plate(xs, BASE[level] + SHEER(xs) + .3) - inset
            h = BASE[level] + dy + SHEER(xs)
            g.grid(N, mat, np.stack([np.stack([xs, h, (hole + (w - hole) * t) * sgn], 1) for t in (0, .5, 1)], 1), (0, 1 if up else -1, 0), light)
        return
    nx = nx or max(3, int(abs(x1 - x0) / 3) + 1)
    s = np.linspace(0, 1, nx)
    P = np.zeros((nx, nz, 3))
    for j, u in enumerate(np.linspace(-1, 1, nz)):
        x = x0 + s * (x1 - x0)
        for _ in range(8):
            w = np.maximum(plate(x, BASE[level] + SHEER(x) + .3) - inset, 0)
            if zmax:
                w = np.minimum(w, zmax)
            z = u * w
            if front_ is not None:
                x = x0 + s * (float(front_(z[-1])) - x0)
        P[:, j] = np.stack([x, BASE[level] + dy + SHEER(x) + camber * (1 - u * u), z], 1)
    g.grid(N, mat, P, (0, 1 if up else -1, 0), light)


def across(mat, xf, y0, y1, zlim, out=1, light=1.0, n=33, inset=0.0, node=N):
    """Wall across the ship on the plan curve xf(z)."""
    cols = []
    for t in (0, .33, .67, 1) if callable(zlim) else (0, 1):
        z = 1.0
        for _ in range(4 if callable(zlim) else 1):                # half-width depends on height, and height on x
            lim = zlim if not callable(zlim) else float(zlim(float(np.max(xf(np.array([z])))), h)) if _ else 13.0
            zs = np.linspace(-lim, lim, n)
            xs = np.asarray(xf(zs), float) + 0 * zs - inset
            hs = g.height(y0, xs, zs) * (1 - t) + g.height(y1, xs, zs) * t
            h, z = float(hs[-1]), lim
        cols.append(np.stack([xs, hs, zs], 1))
    g.grid(node, mat, np.stack(cols, 1), (out, 0, 0), light)


def rail_across(mat, xf, h, zlim, r=.1, z0=None):
    zs = np.linspace(-zlim if z0 is None else z0, zlim, 40)
    xs = np.asarray(xf(zs), float) + 0 * zs
    g.tube(F if mat == "wood" else N, mat, np.stack([xs, g.height(h, xs, zs), zs], 1), r, 6)


def posts(x0, x1, step, level0, d0, level1, d1, inset=.12):
    n = max(1, round(abs(x1 - x0) / step))
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n
        w = float(plate(x)) - inset
        a, b = y(level0, x, d0), y(level1, x, d1)
        for s in (1, -1):
            g.box(F, "white", (x, (a + b) / 2, w * s), (.13, b - a, .1), drop=(2, 3))


def house(spec, h=HOUSE_H, level="boat", light=1.0, roof="deck_steel", over=.18, base=-.05):
    x0, x1, z0, z1 = spec
    g.prism(N, "white", g.rect(x0, x1, z0, z1), Y(level, base), Y(level, h), light=light, roof=roof, over=over, thick=.1, roof_light=.7)


def side_plating():
    wide = lambda d: (lambda x, yy=0: plate(x) + d)
    # paint line to the B-deck sill, then the B-deck windows between the open ends
    band("white", SIDE[0], SIDE[1], paint, Y("B", B1), .95, node=N, ny=3, width=plate)
    band("white", B_OPEN_AFT, B_OPEN_FWD, Y("B", B1), Y("A", A0), .95, node=N, width=plate)
    fillet(N, "white", (B_OPEN_AFT, y("B", B_OPEN_AFT, B1)), -1, 1, 1.15, .95, plate)
    fillet(N, "white", (B_OPEN_FWD, y("B", B_OPEN_FWD, B1)), 1, 1, 1.15, .95, plate)
    for x0, x1 in ((SIDE[0], B_OPEN_AFT + 2), (B_OPEN_FWD - 2, SIDE[1])):      # inner face of the B bulwark
        band("white", x0, x1, Y("B"), Y("B", B1), .8, inset=.13, out=-1, node=N, width=plate)
    cap(F, "wood", SIDE[0], B_OPEN_AFT, Y("B", B1 + .03), .22, .08, .04, plate)
    cap(F, "wood", B_OPEN_FWD, SIDE[1], Y("B", B1 + .03), .22, .08, .04, plate)
    # A-deck bulwark: a slightly proud, unbroken belt
    band("white", A_BULWARK, FRONT_SIDE, Y("A", A0), Y("A", A1), .95, node=N, width=wide(.05))
    band("white", A_BULWARK, FRONT_SIDE, Y("A"), Y("A", A1), .9, inset=.13, out=-1, node=N, width=plate)
    band("white", AFT_END, A_BULWARK, Y("A", A0 - .1), Y("A", .06), .9, node=N, width=wide(.05))
    cap(N, "white", AFT_END, FRONT_SIDE, Y("A", A0 - .02), .16, .12, .11, plate)   # half-round moulding
    cap(F, "wood", A_BULWARK, A_OPEN_AFT, Y("A", A1 + .03), .22, .08, .08, plate)
    cap(F, "wood", A_OPEN_FWD, FRONT_SIDE, Y("A", A1 + .03), .22, .08, .08, plate)
    # A-deck screen on the forward half only: this is what tells Titanic from Olympic
    for d, o, l in ((0, 1, .95), (.12, -1, .8)):
        band("white", A_OPEN_AFT, A_OPEN_FWD, Y("A", A1), Y("boat", -.24), l, inset=d, out=o, node=N, width=plate)
    fillet(N, "white", (A_OPEN_AFT, y("A", A_OPEN_AFT, A1)), -1, 1, 1.3, .95, plate)
    fillet(N, "white", (A_OPEN_FWD, y("A", A_OPEN_FWD, A1)), 1, 1, 1.25, .95, plate)
    # edge of the boat deck, overhanging a little
    band("white", BOAT_AFT, FRONT_SIDE, Y("boat", -.26), Y("boat", .08), .9, node=N, width=wide(.2))
    cap(N, "white", BOAT_AFT, FRONT_SIDE, Y("boat", .04), .2, .1, .25, plate)
    # solid boat-deck bulwark between the two groups of boats, and at the wings
    for x0, x1, h in ((-33.2, 23.8, 1.12), (64.4, FRONT_SIDE, 1.35)):
        band("white", x0, x1, Y("boat", .05), Y("boat", h), .95, node=N, width=wide(.18))
        band("white", x0, x1, Y("boat", .05), Y("boat", h), .8, inset=-.08, out=-1, node=N, width=plate)
        cap(F, "wood", x0, x1, Y("boat", h + .03), .2, .08, .22, plate)
    posts(-93.9, B_OPEN_AFT - .3, 2.8, "B", 0, "A", -.18)
    posts(B_OPEN_FWD + 2.2, FRONT_SIDE - .2, 2.4, "B", 0, "A", -.18)
    posts(BOAT_AFT + .2, A_OPEN_AFT - 1.4, 2.82, "A", .4, "boat", -.24)
    posts(A_OPEN_FWD + 2.2, FRONT_SIDE - .2, 2.2, "A", .4, "boat", -.24)


def decks():
    fr = front
    deck("deck_wood", FCSTLE, 129.7, "B", .02, camber=.075, nx=26, inset=.14)
    deck("deck_wood", WELL_F[0] - .6, WELL_F[1] + .3, "C", 0, camber=.075, inset=.16)
    deck("deck_wood", WELL_A[0] - .3, WELL_A[1] + .6, "C", 0, camber=.075, inset=.16)
    deck("deck_wood", hl.STERN_END + .4, POOP, "B", .02, camber=.075, nx=18, inset=.14)
    # B deck where it can be seen, and its ceiling
    for x0, x1, h in ((AFT_END, -90.4, None), (-90.4, B_OPEN_AFT + 2, B_HOUSE_Z - .15)):
        deck("deck_wood", x0, x1, "B", 0, inset=.1, hole=h)
        deck("white", x0, x1, "A", -.2, up=False, inset=.1, hole=h)
    deck("white", AFT_END, SIDE[0], "B", -.22, up=False, inset=.1)
    deck("deck_wood", B_OPEN_FWD - 1, SIDE[1], "B", 0, inset=.1)
    deck("white", B_OPEN_FWD - 1, FRONT, "A", -.2, up=False, inset=.1, front_=fr)
    # A deck throughout, with the promenade ceiling above it
    h = A_HOUSE_Z - .15
    deck("deck_wood", AFT_END, -78.8, "A", 0, inset=.1)
    deck("deck_wood", -78.8, 65.6, "A", 0, inset=.1, nx=50, hole=h)
    deck("deck_wood", 65.6, FRONT, "A", 0, inset=.1, front_=fr, nx=5, nz=17)
    deck("white", BOAT_AFT, 65.6, "boat", -.26, up=False, inset=-.1, nx=50, hole=h)
    deck("white", 65.6, FRONT, "boat", -.26, up=False, inset=-.1, front_=fr, nx=5, nz=17)
    deck("white", BOAT_END, BOAT_AFT, "boat", -.26, up=False, zmax=BOAT_END_Z)
    # boat deck
    deck("deck_wood", BOAT_AFT, FRONT, "boat", 0.05, inset=-.17, front_=fr, nx=60, nz=9, camber=.075)
    deck("deck_wood", BOAT_END, BOAT_AFT + .02, "boat", 0.05, zmax=BOAT_END_Z, camber=.04)
    lo, hi = Y("boat", -.26), Y("boat", .1)
    for s in (1, -1):                                            # edges of the after extension
        g.grid(N, "white", [[[x, f(x), BOAT_END_Z * s] for f in (lo, hi)] for x in (BOAT_END, BOAT_AFT)], (0, 0, s), .9)
        w = float(plate(BOAT_AFT)) + .2
        g.grid(N, "white", [[[BOAT_AFT, f(BOAT_AFT), z * s] for f in (lo, hi)] for z in (BOAT_END_Z, w)], (-1, 0, 0), .9)
    g.grid(N, "white", [[[BOAT_END, f(BOAT_END), z] for f in (lo, hi)] for z in (-BOAT_END_Z, BOAT_END_Z)], (-1, 0, 0), .9)
    for lv in ("A", "B"):                                        # after ends of A and B decks
        across("white", lambda z: AFT_END + 0 * z, Y(lv, -.28), Y(lv, .06), float(plate(AFT_END)) + .04, -1, .9, 9)


def fronts():
    w1, w = float(plate(SIDE[1])), float(plate(FRONT_SIDE))
    blk = lambda z: SIDE[1] + 0 * np.asarray(z, float)
    # lower block standing on the well deck; its top edge is a bulwark for B deck
    across("white", blk, Y("C"), Y("B", B1 - .02), lambda x, h: hb(x, h) - .01, 1, 1.0)
    across("white", blk, Y("B"), Y("B", B1 - .02), w1 - .1, -1, .8, inset=.14)
    rail_across("wood", lambda z: blk(z) - .06, Y("B", B1 + .02), w1, .09)
    # B-deck front, recessed at both corners
    zc = w - 3.7
    across("white", front, Y("B"), Y("A", A0), zc, 1, 1.0, inset=.12)
    for s in (1, -1):
        o = [(float(front(zc)) - .12, zc * s), (B_OPEN_FWD - .6, zc * s), (B_OPEN_FWD - .6, (w + .3) * s)]
        P = np.array([[[a, y("B", a), b], [a, y("A", a, A0), b]] for a, b in o])
        g.grid(N, "white", P[:2], (0, 0, s), 1.0)
        g.grid(N, "white", P[1:], (1, 0, 0), 1.0)
    # A-deck bulwark across the front
    across("white", lambda z: front(z) + .05, Y("A", A0), Y("A", A1), w + .05, 1, 1.0)
    across("white", front, Y("A"), Y("A", A1), w - .1, -1, .8, inset=.12)
    rail_across("wood", lambda z: front(z) - .02, Y("A", A1 + .05), w)
    rail_across("white", lambda z: front(z) + .06, Y("A", A0 - .02), w)
    # bridge bulwark: tall and unbroken from wing to wing
    across("white", lambda z: front(z) + .05, Y("boat", -.3), Y("boat", 1.35), w + .2, 1, 1.0)
    across("white", front, Y("boat", .05), Y("boat", 1.35), w + .05, -1, .8, inset=.12)
    for s in (1, -1):
        zs = np.linspace(4.5, w + .15, 18) * s
        g.tube(F, "wood", np.stack([front(zs) - .02, g.height(Y("boat", 1.4), front(zs), zs), zs], 1), .1, 6)
    for z in np.linspace(-w + .3, w - .3, 9):                          # posts holding the bridge deck up
        x = float(front(z)) - .12
        g.box(F, "white", (x, (y("A", x, .1) + y("boat", x, -.25)) / 2, z), (.12, y("boat", x, -.25) - y("A", x, .1), .13), drop=(2, 3))


LOUNGE = None


def houses():
    # A deck: one long house inside the promenade, with rounded forward corners
    r, zc, xb = 2.4, A_HOUSE_Z, 68.4
    a = np.linspace(0, np.pi / 2, 6)
    half = [(xb, z) for z in np.linspace(0, zc - r, 4)] + [(xb - r + r * np.cos(q), zc - r + r * np.sin(q)) for q in a[1:]] + [(-79.0, zc)]
    g.wall(N, "white", g.sym(half), Y("A"), Y("boat", -.25), 1.0, step=6)
    # B deck, the after promenade
    g.wall(N, "white", g.rect(-90.6, B_OPEN_AFT + 1.2, -B_HOUSE_Z, B_HOUSE_Z), Y("B"), Y("A", -.2), 1.0)
    x = B_OPEN_AFT + .9
    for s in (1, -1):                                                 # fore end of that promenade
        g.grid(N, "white", [[[x, y("B", x), z * s], [x, y("A", x, -.2), z * s]] for z in (B_HOUSE_Z - .1, 13.75)], (-1, 0, 0), 1.0)
    # C-deck front of the after well
    across("white", lambda z: SIDE[0] + 0 * z, Y("C"), Y("B", -.2), lambda x, h: hb(x, h) - .02, -1, 1.0, 9)

    house(OFFICERS); house(ENTRANCE); house(GYM); house(CASING2, HOUSE_H + .12, light=.8)
    house(CASING3); house(MESS, 2.7); house(STORE3, 2.7)
    house(TANKS, 2.75); house(AFT_DOME, 1.35, over=.1)
    house(CASING4, 3.05); house(SECOND, 2.95); house(LIFT, HOUSE_H + 2.0, base=2.9, over=.12)
    # low raised roofs over the lounge (with its bays) and the smoking room
    z, b = 8.7, 1.05
    o = [(-14.6, z), (-12.4, z), (-11.4, z + b), (-7.9, z + b), (-6.9, z), (-4.0, z), (-3.0, z + b), (.5, z + b), (1.5, z), (4.2, z), (4.2, 4.9), (10.3, 4.9),
         (10.3, -3.2), (15.0, -3.2), (15.0, -z), (13.2, -z)]
    o += [(9.6 + 3.6 * np.cos(q), -z - 1.1 * np.sin(q)) for q in np.linspace(.35, np.pi - .35, 7)]
    o += [(6.0, -z), (1.5, -z), (.5, -z - b), (-3.0, -z - b), (-4.0, -z), (-6.9, -z), (-7.9, -z - b), (-11.4, -z - b), (-12.4, -z), (-14.6, -z)]
    global LOUNGE
    LOUNGE = o
    g.prism(N, "white", o, Y("boat"), Y("boat", 1.12), light=1.0, roof="deck_wood", over=.14, thick=.08)
    g.prism(N, "white", g.rect(-66.1, -45.7, -z, z), Y("boat"), Y("boat", .92), light=1.0, roof="deck_wood", over=.14, thick=.08)
    g.prism(N, "white", g.rect(-9.2, -4.6, -2.1, 2.1), Y("boat", 1.15), Y("boat", 1.95), light=1.0, roof="deck_steel", over=.1, thick=.08)


def bridge():
    b0, top = 4.2, 2.95
    Yb = lambda d: Y("boat", d)
    # front screen of the navigating bridge: nine real openings, so the bridge camera looks through them
    zs = np.linspace(-b0, b0, 10)
    xs = front(zs)
    P = np.stack([np.stack([xs, g.height(Yb(v), xs, zs), zs], 1) for v in (2.4, top)], 1)
    g.grid(N, "white", P, (1, 0, 0), 1.0)
    g.grid(N, "white", P - [.1, 0, 0], (-1, 0, 0), .7)
    g.grid(N, "white", np.stack([P[:, 0], P[:, 0] - [.1, 0, 0]], 1), (0, -1, 0))
    for x, z in zip(xs, zs):
        g.box(N, "white", (x - .05, y("boat", x, 1.88), z), (.12, 1.1, .16), drop=(2, 3))
    rail_across("wood", lambda z: front(z) - .02, Yb(1.4), b0)
    xa = 67.6                                                    # solid sides below, open above
    for s in (1, -1):
        for d, o in ((0, 1), (.1, -1)):
            for v0, v1, x0, x1 in ((.05, 1.3, xa, 71.8), (2.4, top, xa, 71.85), (1.3, 2.4, xa, 68.6)):
                g.grid(N, "white", [[[x, y("boat", x, v), (b0 - d) * s] for v in (v0, v1)] for x in (x0, x1)], (0, 0, s * o), .9)
        g.box(N, "white", (70.2, y("boat", 70.2, 1.85), (b0 - .05) * s), (.14, 1.1, .12), drop=(2, 3))
    o = [(float(front(z)) + .3, z) for z in np.linspace(b0 + .3, -b0 - .3, 9)] + [(64.1, -b0 - .3), (64.1, b0 + .3)]
    g.wall(N, "white", o, Yb(top), Yb(top + .1))
    g.poly(N, "deck_steel", o, Yb(top + .1), True, .7)
    g.poly(N, "white", o, Yb(top), False, .8)
    # wheelhouse behind it, with a bowed front
    wh = [(63.9, -3.3), (66.6, -3.3)] + [(60.4 + 7.2 * np.cos(q), 7.2 * np.sin(q)) for q in np.linspace(-.45, .45, 7)] + [(66.6, 3.3), (63.9, 3.3)]
    g.wall(N, "white", wh, Y("boat"), Yb(top), 1.0)
    # wing cabs, half a metre outboard of the ship's side
    x0, x1, z0, z1 = 67.0, 69.2, 12.3, 14.6
    for s in (1, -1):
        r = lambda d=0: g.offset(g.rect(x0, x1, *sorted((z0 * s, z1 * s))), d)
        for lo, hi in ((-.28, 1.2), (2.1, 2.62)):
            g.wall(N, "white", r(), Yb(lo), Yb(hi), 1.0)
            g.wall(N, "white", r(-.08), Yb(max(lo, .05)), Yb(hi), .7, out=-1)
        for x, dx in ((x0, .06), ((x0 + x1) / 2, 0), (x1, -.06)):
            for z, dz in ((z0, .06), (z1, -.06)):
                g.box(N, "white", (x + dx, y("boat", x, 1.65), (z + dz) * s), (.16, .95, .13), drop=(2, 3))
        g.poly(N, "white", r(), Yb(-.28), False)
        g.wall(N, "white", r(.22), Yb(2.62), Yb(2.72))
        g.poly(N, "deck_steel", r(.22), Yb(2.72), True, .7)
        g.poly(N, "white", r(.22), Yb(2.62), False, .7)


SKYLIGHTS = []            # glass panes for windows.py: (centre, right, up, width, height)


def gable(x0, x1, z0, z1, base, h, n, wall_h=.35):
    """Pitched skylight along the ship with n panes a side, on a roof `base` above the boat deck."""
    xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
    b = y("boat", xm, base)
    g.wall(N, "white", g.rect(x0, x1, z0, z1), b - .1, b + wall_h)
    for s, z in ((1, z1), (-1, z0)):
        e, r = np.array([0, b + wall_h, z]), np.array([0, b + h, zm])
        L = np.linalg.norm(r - e)
        up = (r - e) / L
        nrm = np.array([0, abs(up[2]), s * up[1]])
        g.grid(N, "metal_grey", [[[x, *q[1:]] for q in (e, r)] for x in (x0, x1)], nrm)
        for k in range(n):
            c = np.array([x0 + (k + .5) * (x1 - x0) / n, (e[1] + r[1]) / 2, (e[2] + r[2]) / 2]) + nrm * .03
            SKYLIGHTS.append((c, np.array([float(s), 0, 0]), up, (x1 - x0) / n * .8, L * .8))
    for x, d in ((x0, -1), (x1, 1)):
        V = np.array([[x, b + wall_h, z0], [x, b + wall_h, z1], [x, b + h, zm]])
        T = np.array([[0, 1, 2]])
        g.raw(N, "white", V, T if g.normals(V, T)[0][0] * d > 0 else T[:, ::-1])


def build():
    side_plating(); decks(); fronts(); houses(); bridge()
    gable(27.4, 34.4, -2.9, 2.9, 3.1, 1.25, 8)                       # over the forward grand staircase
    gable(-42.3, -37.4, -2.7, 2.7, 1.45, 1.15, 6)                    # over the after staircase
    gable(-36.4, -28.8, .5, 3.0, 2.85, 1.3, 6, .5)                   # reciprocating engine room
    gable(-36.4, -28.8, -3.0, -.5, 2.85, 1.3, 6, .5)
    gable(38.6, 41.0, -1.6, 1.6, 3.1, .7, 3)                         # officers' quarters
