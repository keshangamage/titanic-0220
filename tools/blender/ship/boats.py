"""Template boats at the origin: keel at y = 0, bow to +x."""
import numpy as np

from . import geo as g


def lines(L, B, D, rise, full):
    """Return f(t, v) -> (x, y, z) for a double-ended hull; t -1..1 along, v 0..1 from keel to gunwale."""
    def f(t, v):
        t, v = np.asarray(t, float), np.asarray(v, float)
        b = B / 2 * np.maximum(1 - np.abs(t) ** 2.5, 0) ** .72
        q = np.pi / 2 * v
        z = b * np.sin(q) ** (full + .5 * t * t)
        h = D + rise * np.abs(t) ** 2.4
        yy = h * (1 - np.cos(q)) ** (.78 - .15 * t * t) + .16 * np.abs(t) ** 6 * (1 - v)
        x = L / 2 * t * (1 - .075 * (1 - v) ** 2 * np.abs(t) ** 3)
        return np.stack([x, yy, z], -1)
    return f


def hull(node, L, B, D, rise, strakes, mat="white", inner="canvas", full=.62, n=25):
    f = lines(L, B, D, rise, full)
    s = np.linspace(-1, 1, n)
    t = np.sign(s) * (1 - (1 - np.abs(s)) ** 1.35)
    v = np.linspace(0, 1, strakes + 1) ** .92
    for sg in (1, -1):
        m = np.array([1, 1, sg])
        for a, b in zip(v, v[1:]):                       # clinker: the lower edge of each plank stands proud
            lo, hi = f(t, np.full(n, max(a - .012, 0))), f(t, np.full(n, b))
            out = np.zeros_like(lo); out[:, 2] = 1; out[:, 1] = -.6
            lo = lo + out * .024 * (1 - np.abs(t) ** 8)[:, None]
            under = f(t, np.full(n, max(a - .012, 0)))
            g.grid(node, mat, np.stack([lo, hi], 1) * m, (0, -.3, sg))
            if a > 0:
                g.grid(node, mat, np.stack([under, lo], 1) * m, (0, -1, .1 * sg))
        vi = np.linspace(.1, 1, 6)
        P = np.stack([f(t * .985, np.full(n, q)) * [1, 1, .955] + [0, .03, 0] for q in vi], 1)
        g.grid(node, inner, P * m, (0, .5, -sg))
        gun = f(t, np.ones(n))
        P = np.stack([gun + [0, -.05, .035], gun + [0, .05, .035], gun * [1, 1, 1] + [0, .05, -.06], gun + [0, -.05, -.06]], 0)
        P[:, :, 2] = np.maximum(P[:, :, 2], .012)
        g.grid(node, "wood", P * m, lambda c: np.stack([0 * c[:, 0], c[:, 1] - np.interp(c[:, 0], gun[:, 0], gun[:, 1]), (np.abs(c[:, 2]) - np.interp(c[:, 0], gun[:, 0], gun[:, 2])) * sg], 1), close=True)
    # keel, stem and sternpost
    k = f(np.linspace(-1, 1, 19), np.zeros(19))
    g.tube(node, "white", k + [0, .0, 0], .055, 4)
    for e in (1, -1):
        g.tube(node, "white", f(np.full(8, float(e)), np.linspace(0, 1, 8)) + [.02 * e, 0, 0] + np.array([[0, .09 * q, 0] for q in np.linspace(0, 1, 8)]), .05, 5)
    return f


def fit(node, f, L, D, thwarts, oars, seat=.62):
    for x in thwarts:
        t = 2 * x / L
        w = f(t + np.sign(t) * .25 / L, seat - .05)[2] * .95          # square ends, so measure at the narrower edge
        yy = f(t, seat)[1]
        g.box(node, "wood", (x, yy, 0), (.24, .045, 2 * w))
    ts = np.linspace(-.72, .72, 13)
    P = f(ts, np.full(13, seat - .03))
    for s in (1, -1):                                    # side benches
        Q = np.stack([P * [1, 1, .97 * s], P * [1, 1, .97 * s] - np.array([0, 0, .32 * s])], 1)
        g.grid(node, "wood", Q, (0, 1, 0)); g.grid(node, "wood", Q - [0, .04, 0], (0, -1, 0))
    P = f(np.linspace(-.6, .6, 13), np.full(13, .3))
    g.grid(node, "wood", np.stack([P * [1, 1, .8], P * [1, 1, -.8]], 1) + [0, .03, 0], (0, 1, 0))      # bottom boards
    rng = np.random.default_rng(3)
    top = f(0, seat)[1] + .07
    for i in range(oars):
        z = (-.42 + .84 * i / max(oars - 1, 1)) * f(0, seat)[2]
        dx, w = rng.uniform(-.3, .3), .2
        yy = top + .05 * (i % 2)
        a, b = np.array([-L * .33 + dx, yy, z * .8]), np.array([L * .2 + dx, yy + .02, z * .7])
        g.tube(node, "wood", [a, b], .028, 5)
        g.box(node, "wood", b + [.32, 0, 0], (.68, .02, .11))
    # rudder and tiller
    s = f(-1.0, np.array([.05, .95]))
    g.box(node, "white", (-L / 2 - .17, (s[0][1] + s[1][1]) / 2 + .06, 0), (.36, s[1][1] - s[0][1], .035))
    g.tube(node, "wood", [(-L / 2 - .1, s[1][1] + .14, 0), (-L / 2 + .85, s[1][1] + .2, 0)], .02, 4)


def grab_line(node, f, n_loops):
    """Looped lifeline along the sides."""
    for s in (1, -1):
        ts = np.linspace(-.86, .86, n_loops * 6 + 1)
        v = .87 - .07 * np.abs(np.sin(np.linspace(0, n_loops * np.pi, len(ts))))
        P = f(ts, v) * [1, 1, s] + [0, 0, .035 * s]
        g.tube(node, "wood", P, .012, 3, caps=False)


def build():
    f = hull("boat_30", 9.14, 2.77, 1.22, .42, 9)
    fit("boat_30", f, 9.14, 1.22, (-3.0, -1.8, -.6, .6, 1.8, 3.0), 8)
    grab_line("boat_30", f, 9)
    f = hull("boat_cutter", 7.67, 2.18, .91, .36, 8, full=.7)
    fit("boat_cutter", f, 7.67, .91, (-2.4, -1.2, 0, 1.2, 2.4), 6)
    grab_line("boat_cutter", f, 7)
    # Engelhardt: shallow wooden float with canvas sides raised on stanchions
    n = "boat_collapsible"
    f = hull(n, 8.36, 2.44, .52, .16, 3, full=.42)
    ts = np.linspace(-1, 1, 25)
    lo = f(ts, np.ones(25)) * [.985, 1, .95]
    hi = lo * [.99, 1, .97] + np.stack([0 * ts, .42 + .05 * ts ** 4, 0 * ts], 1)
    for s in (1, -1):
        P = np.stack([lo, (lo + hi) / 2 - [0, 0, .015], hi], 1) * [1, 1, s]
        g.grid(n, "canvas", P, (0, 0, s)); g.grid(n, "canvas", P - [0, 0, .015 * s], (0, 0, -s))
        g.tube(n, "wood", hi * [1, 1, s], .035, 5)
    deck = f(ts * .98, np.full(25, .8)) * [1, 1, .97]
    g.grid(n, "wood", np.stack([deck, deck * [1, 1, -1]], 1), (0, 1, 0))
    for x in (-2.6, -1.3, 0, 1.3, 2.6):
        w = float(np.interp(x, hi[:, 0], hi[:, 2]))
        g.box(n, "wood", (x, .74, 0), (.22, .04, 2 * w - .04))
    for z in (-.4, .4):
        g.tube(n, "wood", [(-2.9, .8, z), (2.4, .8, z * .8)], .028, 5)
        g.box(n, "wood", (2.7, .8, z * .8), (.7, .02, .13))
