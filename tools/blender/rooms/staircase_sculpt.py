"""Sculpture in the round for the staircase: solids blended in a block of voxels, then turned into a light mesh.

Clay works like modelling clay: add() presses a shape on, k says how softly it runs into what is there, cut() takes away.
Needs Blender's Python (openvdb for the skin, the decimate modifier for the thinning).
"""
import math

import numpy as np

from rooms.staircase_relief import smooth_path, thin


class Clay:
    def __init__(self, lo, hi, res):
        self.lo, self.res = np.asarray(lo, float), res
        self.n = np.ceil((np.asarray(hi, float) - self.lo) / res).astype(int) + 1
        self.d = np.full(self.n, 1.0, np.float32)

    def _win(self, lo, hi, pad):
        a = np.clip(np.floor((np.asarray(lo) - pad - self.lo) / self.res).astype(int), 0, self.n - 1)
        b = np.clip(np.ceil((np.asarray(hi) + pad - self.lo) / self.res).astype(int) + 1, 1, self.n)
        s = tuple(np.s_[a[i]:b[i]] for i in range(3))
        ax = [(np.arange(a[i], b[i]) * self.res + self.lo[i]).astype(np.float32) for i in range(3)]
        return s, np.meshgrid(*ax, indexing='ij')

    def _put(self, s, d, k):
        old = self.d[s]
        if k > 0:
            h = np.clip(.5 + .5 * (old - d) / k, 0, 1)
            self.d[s] = old * (1 - h) + d * h - k * h * (1 - h)
        else:
            self.d[s] = np.minimum(old, d)

    def egg(self, c, r, k=.0, turn=None, cut=False):
        """Ellipsoid. turn: 3 x 3 matrix whose columns are its own axes."""
        c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), 3)
        R = r.max()
        s, (X, Y, Z) = self._win(c - R, c + R, max(k, self.res * 3) * 1.5)
        P = np.stack([X - c[0], Y - c[1], Z - c[2]], -1)
        if turn is not None:
            P = P @ np.asarray(turn, np.float32)
        a, b = np.linalg.norm(P / r, axis=-1), np.linalg.norm(P / (r * r), axis=-1)
        d = np.where(b > 1e-6, a * (a - 1) / np.maximum(b, 1e-6), -r.min())
        if cut:
            old = self.d[s]
            h = np.clip(.5 - .5 * (old + d) / max(k, 1e-6), 0, 1)
            self.d[s] = np.maximum(old, -d) if k == 0 else old * (1 - h) - d * h + k * h * (1 - h)
        else:
            self._put(s, d, k)

    def limb(self, pts, r, k=.0, flat=None, n=6, join=.0):
        """A tapering round bar through points. flat: (axis, factor) squashes it across an axis. join: blend between its own pieces."""
        P = smooth_path(pts, n) if len(pts) > 2 and n > 1 else np.asarray(pts, float)
        R = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, np.size(r)), np.atleast_1d(r)) if np.size(r) > 1 else np.full(len(P), float(r))
        s, G = self._win(P.min(0) - R.max(), P.max(0) + R.max(), max(k, self.res * 3) * 1.5)
        q = np.ones(3)
        if flat:
            q['xyz'.index(flat[0])] = 1 / flat[1]
        best = None
        for a, b, ra, rb in zip(P[:-1], P[1:], R[:-1], R[1:]):
            ba = b - a
            L = float((ba * q * q) @ ba)
            if L < 1e-14:
                continue
            W = [G[i] - a[i] for i in range(3)]
            t = np.clip(sum(W[i] * ba[i] * q[i] ** 2 for i in range(3)) / L, 0, 1)
            d = np.sqrt(sum(((W[i] - t * ba[i]) * q[i]) ** 2 for i in range(3))) - (ra + (rb - ra) * t)
            best = d if best is None else np.minimum(best, d)
        self._put(s, best / q.max(), k)

    def shape(self, lo, hi, fn, k=.0, cut=False):
        """Any distance function of (x, y, z)."""
        s, G = self._win(lo, hi, max(k, self.res * 3) * 1.5)
        d = fn(*G)
        if cut:
            self.d[s] = np.maximum(self.d[s], -d)
        else:
            self._put(s, d.astype(np.float32), k)

    def swell(self, lo, hi, fn):
        """Adds fn(x, y, z) to the surface height within a box, for folds and roughness."""
        s, G = self._win(lo, hi, 0)
        self.d[s] -= fn(*G).astype(np.float32)

    def mesh(self, tris):
        import openvdb
        g = openvdb.FloatGrid(self.res * 4)
        g.copyFromArray(np.clip(self.d, -self.res * 4, self.res * 4))
        P, T, Q = g.convertToPolygons(0.0, 0.0)
        F = np.concatenate([np.asarray(T, int).reshape(-1, 3), np.asarray(Q, int)[:, [0, 1, 2]], np.asarray(Q, int)[:, [0, 2, 3]]])
        V = np.asarray(P, float) * self.res + self.lo
        # openvdb winds clockwise as seen from outside; make sure of ours by the volume
        a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:
            F = F[:, ::-1]
        return thin(V, F, tris)


def _turn(yaw, pitch=0.0, roll=0.0):
    """Columns are the turned axes. yaw to +x, pitch down, roll towards +x, degrees; z is forward."""
    a, b, c = (math.radians(q) for q in (yaw, pitch, roll))
    Y = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    X = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Z = np.array([[math.cos(c), math.sin(c), 0], [-math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Y @ X @ Z


def cherub(res=.0032):
    """The bronze boy with the torch. Stands on y = 0, faces +z, about 1.0 m to the crown and 1.17 m to the rim of the torch.
    His left arm (on +x) is raised, as on the forward staircase. Joints placed from three photographs of Olympic's figures."""
    s = Clay((-.34, -.05, -.24), (.30, 1.19, .36), res)
    # legs
    s.limb([(.050, .40, .02), (.074, .325, .045), (.080, .245, .048)], [.078, .072, .047], n=5)
    s.egg((.080, .245, .062), (.040, .042, .036), k=.03)
    s.limb([(.080, .235, .046), (.072, .165, .030), (.064, .085, .036), (.063, .05, .036)], [.046, .048, .031, .031], k=.02)
    s.limb([(.064, .034, .022), (.064, .032, .075), (.066, .022, .120)], [.031, .028, .018], k=.02, flat=('y', .85))
    s.egg((.064, .036, .012), (.028, .030, .028), k=.012)
    for i in range(5):
        s.egg((.043 + i * .0112, .015 - abs(i - 1) * .0004, .137 - i * i * .0018), (.0066 if i else .0085, .0075, .012), k=.004)
    s.limb([(-.030, .40, .015), (-.056, .315, .035), (-.070, .245, .014)], [.074, .066, .044], k=.02, n=5)
    s.egg((-.072, .245, .026), (.036, .038, .034), k=.03)
    s.limb([(-.070, .24, .010), (-.088, .17, -.030), (-.102, .115, -.062)], [.042, .044, .028], k=.02)
    s.limb([(-.103, .100, -.078), (-.108, .068, -.045), (-.114, .046, -.008)], [.027, .026, .017], k=.018)
    for i in range(5):
        s.egg((-.094 - i * .010, .040, .010 - i * i * .0016), (.0062 if i else .008, .007, .011), k=.004)
    # trunk: a plump child, weight on one leg, leaning back from the torch
    s.egg((.024, .410, .012), (.094, .080, .082), k=.03)
    s.egg((.030, .515, .036), (.090, .088, .086), k=.05)
    s.limb([(.026, .47, .012), (.018, .60, .012), (-.002, .705, .008)], [.080, .080, .078], k=.05, flat=('z', .95))
    s.egg((-.048, .685, .050), (.052, .048, .040), k=.04)
    s.egg((.046, .700, .046), (.052, .048, .040), k=.04)
    s.egg((-.012, .690, -.030), (.080, .085, .050), k=.04)
    s.egg((-.028, .430, -.058), (.056, .056, .048), k=.03)
    s.egg((.070, .430, -.056), (.056, .056, .048), k=.03)
    s.egg((.032, .505, .1235), (.0065, .008, .008), k=.004, cut=True)
    s.limb([(-.02, .745, .010), (-.045, .800, .022)], [.050, .044], k=.03)
    # his right arm, folded across to the tail of the horn
    s.egg((-.105, .728, .018), (.050, .046, .048), k=.03)
    s.limb([(-.112, .722, .020), (-.122, .680, .034), (-.104, .640, .062)], [.044, .042, .036], k=.022)
    s.limb([(-.104, .640, .062), (-.040, .640, .140), (.030, .652, .196)], [.036, .034, .021], k=.018)
    s.egg((.052, .655, .212), (.024, .017, .021), k=.012, turn=_turn(40))
    for i in range(4):
        x, y = .058 + i * .008, .672 - i * .010
        s.limb([(x - .006, y - .006, .222), (x + .012, y + .006, .238), (x + .024, y - .004, .230)], [.0078, .0074, .006], k=.003, n=4)
    s.limb([(.040, .668, .206), (.052, .682, .222), (.066, .684, .232)], [.009, .008, .006], k=.004, n=4)
    # his left arm, raised to the torch
    s.egg((.092, .770, .006), (.050, .052, .046), k=.035)
    s.limb([(.092, .770, .006), (.145, .838, .008), (.186, .900, .020)], [.046, .043, .035], k=.025)
    s.limb([(.186, .902, .020), (.182, .965, .058), (.156, 1.022, .096)], [.036, .034, .022], k=.02)
    s.egg((.147, 1.046, .110), (.020, .027, .022), k=.012)
    for i in range(4):
        y = 1.030 + i * .0135
        s.limb([(.158, y, .092), (.150, y + .004, .150), (.118, y + .006, .156)], [.0082, .0080, .0065], k=.003, n=4)
    # torch: a horn of plenty, its tail curling through his other hand
    horn = [(.121, 1.105, .124), (.127, 1.03, .130), (.139, .93, .134), (.147, .82, .136), (.142, .740, .150), (.112, .690, .186), (.068, .665, .226), (.034, .646, .262),
            (.020, .622, .290), (.036, .600, .302), (.056, .608, .296)]
    s.limb(horn, [.043, .034, .030, .027, .023, .019, .0165, .0150, .0130, .0115, .0080], k=.002, n=7)
    H = smooth_path(horn, 9)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))])
    for turn in range(6):                                                              # it is ribbed in a slow twist
        d = np.linspace(.03, run[-1] * .94, 70)
        c0 = np.column_stack([np.interp(d, run, H[:, i]) for i in range(3)])
        tn = np.gradient(c0, axis=0)
        tn /= np.linalg.norm(tn, axis=1, keepdims=True)
        e = np.cross(tn, [.3, .1, 1.0])
        e /= np.linalg.norm(e, axis=1, keepdims=True)
        f = np.cross(tn, e)
        w = turn * math.pi / 3 + d * 14
        rr = np.interp(d / run[-1], np.linspace(0, 1, 11), [.043, .034, .030, .027, .023, .019, .0165, .0150, .0130, .0115, .0080])
        s.limb(c0 + (e * np.cos(w)[:, None] + f * np.sin(w)[:, None]) * rr[:, None] * .93, np.interp(d / run[-1], [0, 1], [.0072, .0030]), k=.003, n=1)
    for y, r in ((.965, .035), (.795, .031)):
        s.shape((.06, y - .01, .06), (.22, y + .01, .21), lambda X, Y, Z, y=y, r=r: np.hypot(np.hypot(X - np.interp(y, [.82, .93], [.147, .139]), Z - .135) - r, (Y - y)) - .0065, k=.002)
    # the leafy cup that holds the glass
    cx, cz = .119, .123
    s.shape((cx - .10, 1.085, cz - .10), (cx + .10, 1.18, cz + .10),
            lambda X, Y, Z: np.maximum(np.hypot(X - cx, Z - cz) - (.040 + np.clip((Y - 1.09) / .05, 0, 1) ** 1.6 * .036), np.abs(Y - 1.118) - .030) * .8, k=.006)
    for i in range(14):
        w = 2 * math.pi * i / 14
        o = np.array([cx, 0, cz])
        u = np.array([math.cos(w), 0, math.sin(w)])
        s.limb([o + u * .044 + [0, 1.094, 0], o + u * .066 + [0, 1.128, 0], o + u * .084 + [0, 1.142, 0], o + u * .088 + [0, 1.126, 0]], [.011, .014, .012, .007], k=.003, n=4)
    s.shape((cx - .07, 1.14, cz - .07), (cx + .07, 1.185, cz + .07), lambda X, Y, Z: np.maximum(np.hypot(X - cx, Z - cz) - .058, np.abs(Y - 1.157) - .017))
    # wings, small and half open
    for sx, root, tip in ((-1, (-.070, .725, -.055), (-.290, .775, -.125)), (1, (.045, .745, -.060), (.215, .800, -.165))):
        root, tip = np.array(root), np.array(tip)
        d = tip - root
        s.limb([root, root + d * .35 + [0, .050, -.02], root + d * .75 + [0, .055, -.01], tip + [0, .02, 0]], [.030, .026, .021, .010], k=.012, flat=('z', .62))
        for i in range(8):
            t = .16 + .11 * i
            a = root + d * t + [0, .040, -.012]
            L = .085 + .050 * math.sin(math.pi * min(t * .75 + .2, 1))
            e = a + np.array([sx * L * (.30 + .75 * t), -L * (1.12 - .72 * t), -.012])
            s.limb([a, (a + e) / 2 + [0, .008, -.008], e], [.019, .0215, .0125], k=.001, flat=('z', .36), n=4)
        for i in range(6):
            t = .12 + .13 * i
            a = root + d * t + [0, .042, .004]
            s.limb([a, a + np.array([sx * .024, -.044, .004])], [.014, .009], k=.0015, flat=('z', .5))
    # cloth: tied low round the hips, one end thrown back over the shoulder
    s.shape((-.13, .27, -.13), (.19, .47, .15), lambda X, Y, Z: np.maximum(np.sqrt(((X - .022) / 1.10) ** 2 + ((Z - .012) / .98) ** 2) - (.092 + .10 * np.clip(.42 - Y, 0, .2)),
            np.abs(Y - .372 - .22 * (X - .02)) - .062 + .018 * np.sin(9 * np.arctan2(Z, X) + 1)), k=.010)
    s.swell((-.16, .25, -.15), (.20, .47, .17), lambda X, Y, Z: .0058 * np.sin(150 * (Y - .30 * X + .085 * np.sin(1.4 * np.arctan2(Z - .01, X - .02) + 1.2)) + 1.6 * np.sin(3.1 * np.arctan2(Z, X)))
            * np.clip((Y - .27) / .05, 0, 1) * np.clip((.455 + .2 * X - Y) / .02, 0, 1))
    for dy, r in ((0, .017), (.020, .014), (-.022, .015), (-.042, .012)):
        ring = []
        for w in np.linspace(0, 2 * math.pi, 19):
            ring.append((.024 + .108 * math.cos(w), .418 + dy + .24 * .108 * math.cos(w) + .008 * math.sin(3 * w), .012 + .100 * math.sin(w)))
        s.limb(ring, r, k=.005, n=2)
    for i in range(5):                                                                 # falling folds in front, gathered at his left hip
        s.limb([(.118, .440 - i * .008, .040), (.074 - i * .012, .400 - i * .018, .110), (.000 - i * .024, .352 - i * .016, .108 - i * .006), (-.066 - i * .006, .318 - i * .010, .062)],
               [.010, .0125, .011, .006], k=.004, n=5)
    for i in range(5):                                                                 # the bunch behind his hip
        w = i * 1.25
        s.limb([(.118, .425, -.020), (.150 + .014 * math.cos(w), .402 + .018 * math.sin(w), -.048), (.158 + .020 * math.cos(w), .345 + .012 * math.sin(w), -.070), (.142 + .03 * math.cos(w), .315, -.056)],
               [.016, .017, .016, .010], k=.003, n=4)
    for i in range(3):
        s.limb([(-.064 + i * .014, .788 - i * .012, .040), (-.020 + i * .010, .795 - i * .010, -.046), (.060, .660 - i * .01, -.085 - i * .004), (.112 + i * .006, .520, -.062), (.122, .440, -.014)],
               [.012, .015, .016, .014, .012], k=.003, n=5)
    # the rock, with shells and leaves
    rng = np.random.default_rng(7)
    s.shape((-.19, -.03, -.19), (.19, .03, .19), lambda X, Y, Z: np.maximum(np.hypot(X, Z) - .176, np.abs(Y + .020) - .016))
    for q in range(26):
        w, r = rng.uniform(0, 6.283), .150 * math.sqrt(rng.uniform(.05, 1))
        e = (rng.uniform(.026, .05), rng.uniform(.012, .026), rng.uniform(.022, .04))
        s.egg((r * math.cos(w), -.006, r * math.sin(w)), e, k=.006, turn=_turn(rng.uniform(0, 180), rng.uniform(-15, 15)))
    s.egg((-.105, .020, -.045), (.050, .034, .046), k=.012)
    s.egg((.064, -.010, .055), (.060, .018, .085), k=.012)
    for q in range(15):
        w = 2 * math.pi * q / 15 + .2
        u = np.array([math.cos(w), 0, math.sin(w)])
        v = np.array([-u[2], 0, u[0]]) * (.03 if q % 2 else -.03)
        s.limb([u * .112 + [0, .012, 0], u * .146 + v * .5 + [0, .022, 0], u * .172 + v + [0, -.004, 0]], [.010, .014, .006], k=.002, flat=('y', .55), n=4)
    return s


def cherub_head(res=.0017):
    """The boy's head, finer than the rest of him: bent down and a little to his right."""
    s = Clay((-.185, .735, -.075), (.055, 1.005, .175), res)
    s.limb([(-.030, .765, .014), (-.047, .806, .024)], [.047, .043])
    c, T = np.array([-.062, .880, .052]), _turn(-10, 20, -5)
    at = lambda x, y, z: c + T @ np.array([x, y, z])
    s.egg(at(0, .012, -.012), (.076, .079, .083), turn=T, k=.02)
    s.egg(at(0, -.026, .020), (.060, .056, .056), turn=T, k=.03)
    for x in (-1, 1):
        s.egg(at(x * .034, -.030, .046), (.028, .026, .025), turn=T, k=.022)
    s.egg(at(0, .032, .048), (.054, .034, .026), turn=T, k=.02)
    for x in (-1, 1):
        s.egg(at(x * .0275, .000, .084), (.0170, .0115, .0140), turn=T, k=.012, cut=True)
        s.egg(at(x * .0275, -.003, .0625), (.0145, .0115, .0115), turn=T, k=.0012)
        s.limb([at(x * .0140, -.0015, .0705), at(x * .0275, .0050, .0755), at(x * .0425, -.0030, .0640)], [.0022, .0032, .0022], k=.0012, n=5)
        s.limb([at(x * .0150, -.0065, .0700), at(x * .0275, -.0115, .0715), at(x * .0410, -.0065, .0635)], [.0016, .0022, .0016], k=.002, n=5)
        s.limb([at(x * .0125, .0195, .0735), at(x * .027, .0245, .0710), at(x * .044, .0170, .0580)], [.0035, .0045, .0030], k=.010, n=4)
        s.egg(at(x * .074, -.012, -.006), (.010, .022, .015), turn=T, k=.004)
    s.limb([at(0, .010, .0715), at(0, -.008, .0800), at(0, -.0155, .0855)], [.0060, .0062, .0074], k=.009, n=3)
    for x in (-1, 1):
        s.egg(at(x * .0080, -.0190, .0790), (.0056, .0048, .0060), turn=T, k=.003)
    s.egg(at(0, -.0410, .0655), (.026, .016, .0135), turn=T, k=.014)
    s.limb([at(-.0190, -.0360, .0735), at(-.0065, -.0338, .0805), at(0, -.0350, .0810), at(.0065, -.0338, .0805), at(.0190, -.0360, .0735)], [.0012, .0036, .0034, .0036, .0012], k=.0012, n=4)
    s.limb([at(-.0165, -.0383, .0735), at(0, -.0432, .0800), at(.0165, -.0383, .0735)], [.0012, .0046, .0012], k=.0012, n=5)
    s.egg(at(0, -.0640, .058), (.019, .015, .016), turn=T, k=.014)
    # hair: a cap, then curls all over it
    s.egg(at(0, .024, -.020), (.0835, .0800, .0860), turn=T, k=.004)
    rng = np.random.default_rng(12)
    done = []
    for q in range(14000):
        v = rng.normal(size=3)
        v /= np.linalg.norm(v)
        if v[1] < -.40 or (v[2] > .40 and v[1] < .50) or (v[2] > .05 and v[1] < .0):
            continue
        if any(v @ w > .955 for w in done):
            continue
        done.append(v)
        p = np.array([0, .020, -.016]) + v * np.array([.086, .088, .091])
        a = np.cross(v, [0, 1, 0]) if abs(v[1]) < .9 else np.cross(v, [1, 0, 0])
        a /= np.linalg.norm(a)
        b = np.cross(v, a)
        r, w, sp = rng.uniform(.0125, .0175), rng.uniform(0, 6.28), rng.choice((-1, 1))
        lock = [at(*(p + a * r * math.cos(w + sp * u) * (1.25 - u / 8) + b * r * math.sin(w + sp * u) * (1.25 - u / 8) + v * (-.004 + .0030 * u))) for u in np.linspace(0, 7.0, 10)]
        s.limb(lock, [.0065, .0080, .0074, .0052], k=.0012, n=2)
    return s


def urn(res=.0021):
    """Newel finial: a leafy cup with a pineapple in it, on a scrolled foot. 0.31 m high, on y = 0."""
    s = Clay((-.115, -.004, -.115), (.115, .335, .115), res)
    rad = lambda X, Z: np.hypot(X, Z)
    s.shape((-.09, 0, -.09), (.09, .022, .09), lambda X, Y, Z: np.maximum(np.maximum(np.abs(X), np.abs(Z)) - .078, np.abs(Y - .009) - .009))
    ys, rs = [0, .018, .030, .050, .075, .095, .112, .130, .160, .195, .215, .230], [.070, .068, .062, .046, .032, .030, .034, .048, .062, .068, .066, .060]
    s.shape((-.09, .01, -.09), (.09, .24, .09), lambda X, Y, Z: np.maximum(rad(X, Z) - np.interp(Y, ys, rs), np.abs(Y - .118) - .112) * .75, k=.003)
    s.shape((-.05, .09, -.05), (.05, .11, .05), lambda X, Y, Z: np.hypot(rad(X, Z) - .031, Y - .100) - .0062)
    for i in range(4):
        w = math.pi / 4 + i * math.pi / 2
        u = np.array([math.cos(w), 0, math.sin(w)])
        Q = [u * r + [0, y, 0] for r, y in ((.034, .078), (.050, .066), (.068, .046), (.083, .030), (.087, .018), (.078, .012), (.070, .020), (.075, .026))]
        s.limb(Q, [.0085, .011, .012, .011, .010, .0085, .007, .005], k=.002, n=3)
    for i in range(12):                                                                # leaves up the cup
        w = i * math.pi / 6
        u = np.array([math.cos(w), 0, math.sin(w)])
        big = i % 3 == 0
        if big:                                                                        # four of them curl out like handles
            Q, r = [u * a + [0, y, 0] for a, y in ((.036, .112), (.056, .140), (.068, .175), (.082, .205), (.100, .208), (.105, .192), (.097, .184))], [.010, .0135, .014, .013, .011, .009, .006]
        else:
            Q, r = [u * a + [0, y, 0] for a, y in ((.034, .110), (.054, .140), (.068, .180), (.076, .214), (.084, .224), (.087, .214))], [.009, .0125, .0135, .012, .009, .005]
        s.limb(Q, r, k=.0016, n=3)
        t = np.array([-u[2], 0, u[0]])
        for sd in (-1, 1):
            for (a, y), (b, z) in zip(((.052, .138), (.064, .165), (.072, .192)), ((.064, .160), (.074, .190), (.084, .214))):
                s.limb([u * a + [0, y, 0], u * b + t * sd * .015 + [0, z, 0]], [.006, .0042], k=.0014)
    return s


def pineapple(m=12, rows=9):
    """The fruit in the urn: a net of diamonds, each raised to a point. (V, F), sitting where the urn's cup leaves off."""
    V, F = [], []
    ring = lambda i: (math.radians(-18 + (86 + 18) * i / rows))
    at = lambda i, j, out=0.0: ((.0555 + out) * math.cos(ring(i)) ** .85 * math.cos(2 * math.pi * j / m), .238 + (.076 + out) * math.sin(ring(i)), (.0555 + out) * math.cos(ring(i)) ** .85 * math.sin(2 * math.pi * j / m))
    for i in range(-1, rows):
        for j in range(m):
            o = j + .5 * (i % 2)
            quad = [at(max(i, 0), o), at(i + 1, o + .5), at(min(i + 2, rows), o), at(i + 1, o - .5)]
            n = len(V)
            V += quad + [at(i + 1, o, .0085 * (1 - .5 * max(i, 0) / rows))]
            F += [[n + b, n + a, n + 4] for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))]
    n = len(V)
    V += [at(rows, j, .001) for j in range(6)] + [(0, .331, 0)]
    V[n:n + 6] = [(.013 * math.cos(k * math.pi / 3), .310, .013 * math.sin(k * math.pi / 3)) for k in range(6)]
    F += [[n + (k + 1) % 6, n + k, n + 6] for k in range(6)]
    V = np.array(V)
    F = [f for f in F if len({tuple(np.round(V[q], 5)) for q in f}) == 3]
    return V, np.array(F)


def flame(res=.004):
    """The glass of the torch: a twisted flame, 0.28 m high, on y = 0."""
    s = Clay((-.10, -.01, -.10), (.10, .30, .10), res)
    ys, rs = [0, .02, .06, .10, .15, .20, .24, .27, .285], [.052, .066, .079, .078, .064, .044, .027, .012, .002]

    def f(X, Y, Z):
        a = np.arctan2(Z, X)
        r = np.interp(Y, ys, rs)
        r = r * (1 + .085 * np.sin(5 * a + 26 * Y) * np.clip(Y / .05, 0, 1) + .05 * np.sin(9 * a - 38 * Y + 1) * np.clip(Y / .05, 0, 1))
        return np.maximum(np.hypot(X, Z) - r, np.maximum(-Y, Y - .285)) * .7
    s.shape((-.09, 0, -.09), (.09, .29, .09), f)
    for i in range(16):
        w, y = i * 2.4, .03 + i * .0135
        r = float(np.interp(y, ys, rs))
        u = np.array([math.cos(w), 0, math.sin(w)])
        v = np.array([-u[2], 0, u[0]])
        s.limb([u * r * .82 + [0, y, 0], u * r * .98 + v * .012 + [0, y + .03, 0], u * float(np.interp(y + .065, ys, rs)) * .95 + v * .03 + [0, y + .062, 0]], [.018 * r / .078 + .004, .014 * r / .078 + .003, .004], k=.006, n=4)
    return s
