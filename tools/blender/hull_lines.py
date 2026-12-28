"""
Hull lines for the reconstruction. One definition, used three ways:
  * Blender lofts the shell plating from it (build_ship.py, build_interior.py)
  * the browser reads the exported table to keep the sea and the flood water
    inside or outside the plating (public/assets/hull.bin, src/data/hull.json)
  * tests compare its particulars with the published ones

Ship frame, metres: x forward of midships, y above the keel, z to starboard.

The shape comes from half-breadths measured off a published 1911 body plan
(hull_offsets.json) with stem and stern profiles measured off the 1911 side plan
and checked against photographs. It displaces what the ship displaced.
Needs only numpy, so it runs inside Blender's own Python.
"""
import json
from pathlib import Path

import numpy as np

HALF_BEAM = 14.1          # 92 ft 6 in extreme breadth
DRAUGHT = 10.54           # 34 ft 7 in, load draught
LBP = 259.08              # 850 ft between perpendiculars
FP, AP = LBP / 2, -LBP / 2
STEM_TOP = 130.6          # foremost point, top of the stem
STERN_END = -138.46       # aftermost point of the counter (LOA 269.06 m)
C_DECK = 19.74            # shelter deck at side amidships (64 ft 9 in)
B_DECK = 22.6             # bridge deck at side amidships
TOP = 28.0                # the table runs up to here; plating stops at a deck
FT = 0.3048

# Rise of the deck edge above its midship height, read off the 1911 side plan.
SHEER_FWD = 3.05          # about 10 ft at the stem
SHEER_AFT = 0.92          # about 3 ft at the stern


def smooth(a, b, x):
    u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def sheer(x):
    """Rise of the deck edge above its midship height."""
    x = np.asarray(x, float)
    f = np.clip(x / FP, 0, 1.02)
    a = np.clip(x / AP, 0, 1.08)
    return SHEER_FWD * f ** 2.1 + SHEER_AFT * a ** 2.0


# ---------------------------------------------------------------- profiles
def _pchip(xk, yk, x):
    """Monotone cubic interpolation (Fritsch-Carlson), numpy only."""
    xk, yk = np.asarray(xk, float), np.asarray(yk, float)
    h, d = np.diff(xk), np.diff(yk, axis=0)
    hh = h.reshape(-1, *([1] * (yk.ndim - 1)))
    s = d / hh
    m = np.zeros_like(yk)
    w1, w2 = 2 * hh[1:] + hh[:-1], hh[1:] + 2 * hh[:-1]
    same = s[:-1] * s[1:] > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        inner = (w1 + w2) / (w1 / s[:-1] + w2 / s[1:])
    m[1:-1] = np.where(same, inner, 0)
    m[0], m[-1] = s[0], s[-1]
    x = np.clip(np.asarray(x, float), xk[0], xk[-1])
    i = np.clip(np.searchsorted(xk, x, side="right") - 1, 0, len(xk) - 2)
    ex = x.shape + (1,) * (yk.ndim - 1)
    t, hi = ((x - xk[i]) / h[i]).reshape(ex), h[i].reshape(ex)
    return ((2 * t**3 - 3 * t**2 + 1) * yk[i] + (t**3 - 2 * t**2 + t) * hi * m[i]
            + (-2 * t**3 + 3 * t**2) * yk[i + 1] + (t**3 - t**2) * hi * m[i + 1])


_STEM = np.array([(0, 103.6), (.1, 104.7), (.4, 108.5), (1.0, 112.3), (1.7, 116.2), (2.5, 120.0), (3.2, 123.0),
                  (4.1, 125.5), (5.5, 127.3), (7.2, 128.3), (9.2, 129.0), (10.5, 129.5), (16, 129.95), (22, 130.3),
                  (26, 130.6), (30, 130.75)])
_STERN = np.array([(0, -129.3), (.4, -129.5), (17.6, -129.5), (18.4, -130.2), (19.1, -131.2), (19.75, -132.7),
                   (20.5, -135.0), (21.1, -136.5), (21.8, -137.5), (22.5, -138.2), (23.1, -138.46), (30, -138.46)])


def stem_x(y):
    """Profile of the stem: almost plumb, with a long cut-away forefoot."""
    return _pchip(_STEM[:, 0], _STEM[:, 1], y)


def stern_x(y):
    """Profile of the stern: a straight sternpost, then the counter above water."""
    return _pchip(_STERN[:, 0], _STERN[:, 1], y)


# ----------------------------------------------------------------- surface
_NS, _NY = 900, 281
_YS = np.linspace(0, TOP, _NY)
_KEEL = 0.18


def _build():
    """Half-breadths on a grid fitted to the profile: rows are heights, columns
    run from the stern profile (0) to the stem profile (1)."""
    raw = json.loads((Path(__file__).parent / "hull_offsets.json").read_text())
    hs = np.array(raw["heights_ft"]) * FT
    ids = sorted(raw["x_ft"], key=lambda k: raw["x_ft"][k])
    xs = np.array([raw["x_ft"][k] for k in ids]) * FT
    tab = np.array([raw["half_breadth_ft"][k] for k in ids]) * FT     # station, height
    # Above the plan the topsides keep their flare, easing out.
    top_slope = (tab[:, -1] - tab[:, -3]) / (hs[-1] - hs[-3])
    ext = [tab[:, -1] + top_slope * d * .8 for d in (2.0, 4.3)]
    hs = np.concatenate([hs, [hs[-1] + 2.0, TOP + .1]])
    tab = np.concatenate([tab, np.stack(ext, 1)], 1)
    tab = np.minimum(tab, HALF_BEAM)
    at_y = _pchip(hs, tab.T, _YS)                                     # height, station
    grid = np.zeros((_NY, _NS))
    s = (1 - np.cos(np.linspace(0, np.pi, _NS))) / 2                  # dense at the ends
    for j, y in enumerate(_YS):
        a, f = float(stern_x(y)), float(stem_x(y))
        k = (xs > a + 1.2) & (xs < f - 1.2)
        b = at_y[j, k]
        xk, bk = np.concatenate([[a], xs[k], [f]]), np.concatenate([[0], b, [0]])
        x = a + s * (f - a)
        line = _pchip(xk, bk, x)
        # The counter is round in plan. Interpolating against the square root of
        # the distance from its end gives the line a blunt, elliptical nose.
        r = smooth(18.2, 20.8, y)
        if r > 0:
            line = line * (1 - r) + r * _pchip(np.sqrt(xk - a), bk, np.sqrt(x - a))
        grid[j] = np.maximum(line, 0)
    # Fair the lines: heavier smoothing on the open sides, where the measured
    # points wander a little, and almost none at the bilge or under the counter.
    Y = _YS[1:-1, None]
    w = smooth(2.2, 5.5, Y) * (1 - smooth(16.6, 17.8, Y) * (1 - smooth(.06, .16, s[None, :])))
    for _ in range(170):
        avg = .25 * grid[:-2] + .5 * grid[1:-1] + .25 * grid[2:]
        grid[1:-1] += (avg - grid[1:-1]) * w
    for _ in range(260):
        grid[:, 1:-1] = .25 * grid[:, :-2] + .5 * grid[:, 1:-1] + .25 * grid[:, 2:]
    grid[:, 0] = grid[:, -1] = 0
    return grid


_GRID = _build()


def half_breadth(x, y):
    """Moulded half-breadth at (x, y). Zero outside the hull."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    a, f = stern_x(y), stem_x(y)
    s = np.clip((x - a) / (f - a), 0, 1)
    u = np.arccos(np.clip(1 - 2 * s, -1, 1)) / np.pi * (_NS - 1)
    v = np.clip(y / TOP, 0, 1) * (_NY - 1)
    i, j = np.minimum(u.astype(int), _NS - 2), np.minimum(v.astype(int), _NY - 2)
    p, q = u - i, v - j
    b = ((_GRID[j, i] * (1 - p) + _GRID[j, i + 1] * p) * (1 - q)
         + (_GRID[j + 1, i] * (1 - p) + _GRID[j + 1, i + 1] * p) * q)
    inside = (x <= f) & (x >= a) & (y >= 0) & (y <= TOP)
    return np.where(inside, np.maximum(b, _KEEL), 0.0)


def particulars(draught=DRAUGHT, n=1600, m=260):
    """Displacement and form coefficients at a level draught."""
    xs = np.linspace(STERN_END, STEM_TOP, n)
    ys = np.linspace(0, draught, m)
    X, Y = np.meshgrid(xs, ys)
    B = 2 * half_breadth(X, Y)
    area = np.trapezoid(B, ys, axis=0)
    vol = np.trapezoid(area, xs)
    wl = np.trapezoid(2 * half_breadth(xs, np.full_like(xs, draught)), xs)
    return {
        "volume_m3": float(vol),
        "displacement_long_tons": float(vol * 1.025 / 1.01605),
        "block": float(vol / (LBP * 2 * HALF_BEAM * draught)),
        "midship": float(area.max() / (2 * HALF_BEAM * draught)),
        "waterplane": float(wl / (LBP * 2 * HALF_BEAM)),
    }


TABLE = {"x0": -140.0, "x1": 132.0, "y0": 0.0, "y1": 28.0, "nx": 512, "ny": 128}


def export(root: Path):
    t = TABLE
    # Texel centres, so the shader can sample with plain linear filtering.
    xs = t["x0"] + (np.arange(t["nx"]) + 0.5) / t["nx"] * (t["x1"] - t["x0"])
    ys = t["y0"] + (np.arange(t["ny"]) + 0.5) / t["ny"] * (t["y1"] - t["y0"])
    X, Y = np.meshgrid(xs, ys)
    B = half_breadth(X, Y)
    (root / "public/assets").mkdir(parents=True, exist_ok=True)
    (root / "public/assets/hull.bin").write_bytes(np.round(B * 1000).astype("<u2").tobytes())
    json.dump({"table": t, "scale": 0.001, "draught": DRAUGHT, "particulars": particulars()},
              open(root / "src/data/hull.json", "w"), indent=2)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    export(root)
    for k, v in particulars().items():
        print(f"{k:24s}{v:12.3f}")
