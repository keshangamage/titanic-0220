"""Four raked elliptical funnels, each in its own node with its pivot at the base centre."""
import numpy as np

from . import geo as g
from .dims import *                                                       # noqa: F403

D = np.array([-RAKE, 1, 0]) / np.hypot(RAKE, 1)            # axis
A = np.array([D[1], -D[0], 0])                             # forward, square to the axis
LEN = (FUNNEL_TOP - FUNNEL_BASE) / D[1]
RX, RZ = FUNNEL_LEN / 2, FUNNEL_WID / 2


def base(k):
    return np.array([FUNNEL_X[k], FUNNEL_BASE, 0.0])


def at(k, fwd, stbd, h):
    """Point beside funnel k: metres forward / to starboard of the axis, h along it."""
    return base(k) + A * fwd + np.array([0, 0, stbd]) + D * h


def skin(ang, off=0.0):
    """Offset from the axis at a given angle (0 = forward, 90 = starboard)."""
    a = np.radians(ang)
    return (RX + off) * np.cos(a), (RZ + off) * np.sin(a)


def build():
    n = 56
    for k in range(4):
        N = f"funnel_{k + 1}"
        g.ORIGINS[N] = base(k)
        o = base(k)
        cut = LEN - FUNNEL_BLACK
        turn = lambda mat, prof, **kw: g.lathe(N, mat, o, [(r, h) for r, h in prof], D, n, (RX, RZ), cap1=False, **kw)
        lap = .02 / 3.2                                   # overlap of each ring of plates
        rings = [-1.6, 1.2, 3.7, 6.2, 8.7, 11.2, 13.2, cut]
        for a, b in zip(rings, rings[1:]):
            turn("funnel_buff", [(1.0, a), (1.0, (a + b) / 2), (1.0, b)], light=.5)
            if b < cut:
                turn("funnel_buff", [(1.0, b - .1), (1 + lap, b - .09), (1 + lap, b + .05), (1.0, b + .06)], light=.5)
        turn("funnel_black", [(1.0, cut), (1.0, cut + 2.4), (1.0, LEN - .1)], light=.5)
        for h in (cut + 2.4, cut + 4.4):
            turn("funnel_black", [(1.0, h - .06), (1 + lap, h - .05), (1 + lap, h + .05), (1.0, h + .06)], light=.5)
        turn("funnel_black", [(1.0, cut - .07), (1.012, cut - .05), (1.012, cut + .1), (1.0, cut + .12)], light=.5)
        turn("funnel_black", [(1.0, LEN - .16), (1.02, LEN - .13), (1.026, LEN - .05), (1.012, LEN + .02), (.985, LEN), (.978, LEN - .12)])
        # inside, dark and open
        P = np.stack([[o + r * (np.cos(t) * RX * A + np.sin(t) * RZ * np.array([0, 0, 1.0])) + h * D for r, h in ((.978, LEN - .1), (.97, LEN - 5.5))]
                      for t in np.linspace(0, 2 * np.pi, n, endpoint=False)])
        g.grid(N, "funnel_black", P, lambda c: o + D * (LEN - 3) - c, close=True)
        t = np.linspace(0, 2 * np.pi, n, endpoint=False)
        ring = np.stack([o + .97 * (np.cos(a) * RX * A + np.sin(a) * RZ * np.array([0, 0, 1.0])) + D * (LEN - 5.5) for a in t])
        g._fan(N, "funnel_black", ring, D)
        # steam pipes on the fore and after faces
        for ang, off, r, top in ((0, .42, .23, LEN - 2.6), (180, .4, .2, LEN - 3.9)):
            f, s = skin(ang, off)
            g.tube(N, "funnel_buff", [at(k, f, s, -1.2), at(k, f, s, cut)], r, 10, caps=False)
            g.tube(N, "funnel_black", [at(k, f, s, cut), at(k, f, s, top)], r, 10)
            for h in np.linspace(1.5, top - 1, 7):
                f0, _ = skin(ang)
                g.beam(N, "funnel_black" if h > cut else "funnel_buff", at(k, f0, 0, h), at(k, f, 0, h), .5, .08)
        # smaller pipe, ladder and the whistle platform beside the forward pipe
        f, s = skin(9, .3)
        g.tube(N, "funnel_buff", [at(k, f, s, -1), at(k, f, s, cut + .2)], .09, 6, caps=False)
        f1, s1 = skin(-9, .28)
        for e in (-.2, .2):
            g.tube(N, "funnel_buff", [at(k, f1, s1 + e, 0), at(k, f1, s1 + e, LEN - 1.2)], .025, 3, caps=False)
        for h in np.arange(.3, LEN - 1.3, .42):
            g.tube(N, "funnel_buff", [at(k, f1, s1 - .2, h), at(k, f1, s1 + .2, h)], .016, 3, caps=False)
        hp = cut + .35
        f0, _ = skin(0, .55)
        g.beam(N, "funnel_black", at(k, f0, -.95, hp - .45), at(k, f0, .95, hp - .45), 1.0, .06, D)
        for z in (-.95, 0, .95):
            g.tube(N, "funnel_black", [at(k, f0 + .5, z, hp - .45), at(k, f0 + .5, z, hp + .55)], .025, 3, caps=False)
        g.tube(N, "funnel_black", [at(k, f0 + .5, -.95, hp + .55), at(k, f0 + .5, .95, hp + .55)], .025, 3, caps=False)
        for z, r, h in ((-.42, .13, .9), (0, .19, 1.25), (.42, .16, 1.05)):      # three-chime whistles, domes 9, 15 and 12 in
            g.lathe(N, "brass" if k < 2 else "funnel_buff", at(k, f0 + .12, z, hp), [(r * .5, 0), (r * .5, .28), (r, .3), (r, h - .12), (r * .75, h - .03), (.01, h)], D, 10, cap1=False)
        # hairpin drain pipes seen low on the starboard side of the first and third funnels
        if k in (0, 2):
            a0 = 52 if k == 0 else 128
            pts = []
            for da, h in ((0, 0), (0, 7.2), (1.5, 7.7), (5, 7.95), (8.5, 7.7), (10, 7.2), (10, 0)):
                f, s = skin(a0 + da, .12)
                pts.append(at(k, f, s, h))
            g.tube(N, "funnel_buff", pts, .075, 6, caps=False)


def stay_ring(k, ang):
    f, s = skin(ang, .06)
    return at(k, f, s, LEN - FUNNEL_BLACK - .25)
