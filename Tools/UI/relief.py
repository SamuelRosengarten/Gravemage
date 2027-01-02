"""Carves the altarpiece of the interface: a field of heights with a material for each pixel, drawn with numpy.

What is drawn here is flat light and colour. Tools/Blender/ui_relief.py raises the heights to a surface and lights it, and altar.py calls
both. Everything is measured in units of the interface, one is four pixels at 4K. x goes right, y down, and z comes towards the eye.
"""

import numpy as np

WOOD, SILVER, BONE, WAX, PARCHMENT, LEATHER, BLOOD, GOLD, IRON, GLASS, CLOTH, CANDY = range(12)
NAMES = ("wood", "silver", "bone", "wax", "parchment", "leather", "blood", "gold", "iron", "glass", "cloth", "coloured wax")
NOTHING = -60.0
DETAIL = 4   # pixels for each unit; altar.py halves it for drafts


# --- fields -----------------------------------------------------------------------------------------------------------

def _hash(ix, iy, seed):
    """0 to 1 for each pair of whole numbers."""
    with np.errstate(over="ignore"):
        n = ix.astype(np.int32).astype(np.uint32) * np.uint32(374761393) + iy.astype(np.int32).astype(np.uint32) * np.uint32(668265263) + np.uint32(seed * 974711 & 0xFFFFFFFF)
        n = (n ^ (n >> np.uint32(13))) * np.uint32(1274126177)
    return ((n ^ (n >> np.uint32(16))) & np.uint32(0xFFFFFF)).astype(np.float32) * np.float32(1 / 0xFFFFFF)


def noise(x, y, seed=0, octaves=4, rough=0.5):
    """Smooth, from 0 to 1, about 0.5 in the middle. One wave is one of x."""
    total, weight, sum_ = 0.0, 1.0, 0.0
    for k in range(octaves):
        fx, fy = x * 2 ** k + 17.3 * k, y * 2 ** k - 9.1 * k
        ix, iy = np.floor(fx), np.floor(fy)
        u, v = (fx - ix).astype(np.float32), (fy - iy).astype(np.float32)
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        s = seed + 101 * k
        a, b, c, d = _hash(ix, iy, s), _hash(ix + 1, iy, s), _hash(ix, iy + 1, s), _hash(ix + 1, iy + 1, s)
        total = total + weight * ((a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v)
        sum_ += weight
        weight *= rough
    return total / sum_


def cells(x, y, seed=0):
    """Distance to the nearest border between cells, about 0 to 0.5, and a number for each cell."""
    ix, iy = np.floor(x), np.floor(y)
    first, second = np.full(x.shape, 9.0, np.float32), np.full(x.shape, 9.0, np.float32)
    mark = np.zeros(x.shape, np.float32)
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            cx, cy = ix + i, iy + j
            h = _hash(cx, cy, seed)
            d = np.hypot(cx + 0.15 + 0.7 * h - x, cy + 0.15 + 0.7 * _hash(cx, cy, seed + 7) - y).astype(np.float32)
            near = d < first
            second = np.where(near, first, np.minimum(second, d))
            mark = np.where(near, h, mark)
            first = np.where(near, d, first)
    return (second - first) * 0.5, mark


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def blur(a, r):
    """A box, three times, which is nearly a bell. r in pixels."""
    r = int(round(r))
    if r < 1:
        return a
    for _ in range(3):
        for axis in (0, 1):
            pad = np.pad(a, [(r + 1, r) if k == axis else (0, 0) for k in (0, 1)], mode="edge").cumsum(axis, dtype=np.float64)
            n = a.shape[axis]
            a = ((np.take(pad, range(2 * r + 1, n + 2 * r + 1), axis) - np.take(pad, range(0, n), axis)) / (2 * r + 1)).astype(np.float32)
    return a


def box(x, y, x0, y0, x1, y1, r=0.0):
    """Signed distance, negative inside."""
    qx, qy = np.abs(x - (x0 + x1) / 2) - (x1 - x0) / 2 + r, np.abs(y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def segment(x, y, a, b):
    """Distance, and how far along it, 0 to 1."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
    return np.hypot(x - a[0] - t * dx, y - a[1] - t * dy), t


def polygon(x, y, points):
    d, inside = np.full(x.shape, 1e9, np.float32), np.zeros(x.shape, bool)
    for a, b in zip(points, [*points[1:], points[0]]):
        d = np.minimum(d, segment(x, y, a, b)[0])
        crosses = (a[1] > y) != (b[1] > y)
        if a[1] != b[1]:
            inside ^= crosses & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0])
    return np.where(inside, -d, d)


def pointed(x, y, x0, x1, foot, spring, sharp=1.0):
    """A pointed arch from its foot up to the spring of its two bows. sharp 1 is the equilateral arch, more is steeper."""
    wide = x1 - x0
    r = wide * sharp
    bows = np.maximum(np.hypot(x - (x0 + r), y - spring), np.hypot(x - (x1 - r), y - spring)) - r
    return np.where(y < spring, bows, np.maximum(np.maximum(x0 - x, x - x1), y - foot))


def crown(x0, x1, spring, sharp=1.0):
    """How high the point of such an arch is."""
    r = (x1 - x0) * sharp
    return spring - np.sqrt(max(r * r - (r - (x1 - x0) / 2) ** 2, 0))


def curve(*points, n=24):
    """A smooth line through points (Catmull-Rom)."""
    p = [np.array(q, float) for q in points]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [tuple(q) for q in [*out, p[-2]]]


# --- the carving ------------------------------------------------------------------------------------------------------

class Relief:
    def __init__(self, w, h, detail=None, seed=0):
        detail = detail or DETAIL
        self.w, self.h, self.k, self.seed = w, h, detail, seed
        shape = (round(h * detail), round(w * detail))
        self.z = np.full(shape, NOTHING, np.float32)
        self.mat = np.zeros(shape, np.int8)
        self.tone = np.full(shape, 0.5, np.float32)      # lighter and darker sorts of a material
        self.burn = np.zeros(shape, np.float32)          # how charred wood is
        self.heat = np.zeros(shape, np.float32)          # embers in its cracks
        self.grain = np.zeros(shape, np.float32)         # 0 along x, 1 along y
        self.glow = np.zeros((*shape, 3), np.float32)
        self.tint = np.zeros((*shape, 3), np.float32)    # of coloured wax
        self.spill = np.zeros(shape, np.float32)         # dried blood that ran over things
        self.lights = []                                 # x, y, z, strength, radius, colour

    def area(self, x0, y0, x1, y1, room=2.0):
        k, (rows, cols) = self.k, self.z.shape
        a, b = max(0, int((x0 - room) * k)), min(cols, int((x1 + room) * k) + 1)
        c, d = max(0, int((y0 - room) * k)), min(rows, int((y1 + room) * k) + 1)
        s = (slice(c, max(c, d)), slice(a, max(a, b)))
        x = (np.arange(s[1].start, s[1].stop, dtype=np.float32) + 0.5) / k
        y = (np.arange(s[0].start, s[0].stop, dtype=np.float32) + 0.5) / k
        return s, *np.meshgrid(x, y)

    def lay(self, s, z, mask, mat, tone=0.5, burn=0.0, grain=None, soft=0.0):
        """Puts a surface on what is there, where it is higher. soft melts the two into each other."""
        old = self.z[s]
        wins = mask & (z > old)
        if soft:
            t = np.clip(0.5 + (z - old) / (2 * soft), 0, 1)
            melted = np.where(old > NOTHING / 2, mix(old, z, t) + soft * t * (1 - t), z)
            self.z[s] = np.where(mask & (z > old - soft), melted, old)
        else:
            self.z[s] = np.where(wins, z, old)
        self.mat[s] = np.where(wins, mat, self.mat[s])
        self.tone[s] = np.where(wins, tone, self.tone[s])
        self.burn[s] = np.where(wins, burn, self.burn[s])
        if grain is not None:
            self.grain[s] = np.where(wins, grain, self.grain[s])
        self.spill[s] = np.where(wins, 0, self.spill[s])

    def cut(self, s, depth, where=None):
        """Takes away. depth is positive."""
        there = self.z[s] > NOTHING / 2
        self.z[s] = np.where(there if where is None else there & where, self.z[s] - depth, self.z[s])

    def hole(self, s, mask):
        self.z[s] = np.where(mask, NOTHING, self.z[s])

    # Parts

    def plate(self, sdf, bounds, z0, high, bevel, mat=WOOD, round_=True, **more):
        """A board with the outline of a distance field sdf(x, y). Its edge rises over bevel."""
        s, x, y = self.area(*bounds)
        d = sdf(x, y)
        t = np.clip(-d / bevel, 0, 1)
        rise = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) if round_ else t
        self.lay(s, z0 + high * rise, d < 0, mat, **more)

    def rod(self, points, radii, mat=BONE, z=0.0, flat=1.0, soft=0.0, **more):
        """A round bar through points (x, y) or (x, y, z), thick as radii says, spread over its length."""
        p = [(*q, z) if len(q) == 2 else q for q in points]
        at = np.linspace(0, 1, len(p))
        r = np.interp(at, np.linspace(0, 1, len(radii)), radii)
        big = max(r)
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        s, x, y = self.area(min(xs) - big, min(ys) - big, max(xs) + big, max(ys) + big)
        best = np.full(x.shape, NOTHING, np.float32)
        for a, b, ra, rb in zip(p, p[1:], r, r[1:]):
            # Each link only looks at its own surroundings.
            m = max(ra, rb) + 1 / self.k
            i0, i1 = np.searchsorted(x[0], (min(a[0], b[0]) - m, max(a[0], b[0]) + m))
            j0, j1 = np.searchsorted(y[:, 0], (min(a[1], b[1]) - m, max(a[1], b[1]) + m))
            if i1 <= i0 or j1 <= j0:
                continue
            c = (slice(j0, j1), slice(i0, i1))
            d, t = segment(x[c], y[c], a, b)
            here = ra + (rb - ra) * t
            lift = a[2] + (b[2] - a[2]) * t + flat * np.sqrt(np.clip(here * here - d * d, 0, None))
            best[c] = np.maximum(best[c], np.where(d < here, lift, NOTHING))
        self.lay(s, best, best > NOTHING / 2, mat, soft=soft, **more)

    def ball(self, x0, y0, rx, ry=None, z=0.0, rz=None, mat=BONE, turn=0.0, soft=0.0, **more):
        ry = ry or rx
        rz = rz or min(rx, ry)
        big = max(rx, ry)
        s, x, y = self.area(x0 - big, y0 - big, x0 + big, y0 + big)
        c, n = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        u, v = ((x - x0) * c + (y - y0) * n) / rx, (-(x - x0) * n + (y - y0) * c) / ry
        q = 1 - u * u - v * v
        self.lay(s, z + rz * np.sqrt(np.clip(q, 0, None)), q > 0, mat, soft=soft, **more)

    def dent(self, x0, y0, rx, ry, deep, turn=0.0):
        big = max(rx, ry)
        s, x, y = self.area(x0 - big, y0 - big, x0 + big, y0 + big)
        c, n = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        u, v = ((x - x0) * c + (y - y0) * n) / rx, (-(x - x0) * n + (y - y0) * c) / ry
        self.cut(s, deep * np.sqrt(np.clip(1 - u * u - v * v, 0, None)))

    def groove(self, points, wide, deep, soft=True):
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        s, x, y = self.area(min(xs) - wide, min(ys) - wide, max(xs) + wide, max(ys) + wide)
        d = np.full(x.shape, 1e9, np.float32)
        for a, b in zip(points, points[1:]):
            d = np.minimum(d, segment(x, y, a, b)[0])
        self.cut(s, deep * (smooth(wide, 0, d) if soft else (d < wide)))

    def ring(self, x0, y0, r, thick, mat=SILVER, z=0.0, flat=1.0, **more):
        s, x, y = self.area(x0 - r - thick, y0 - r - thick, x0 + r + thick, y0 + r + thick)
        d = np.abs(np.hypot(x - x0, y - y0) - r)
        self.lay(s, z + flat * np.sqrt(np.clip(thick * thick - d * d, 0, None)), d < thick, mat, **more)

    def line(self, sdf, bounds, thick, mat=SILVER, z=0.0, flat=1.0, **more):
        """A round moulding along the edge of a distance field."""
        s, x, y = self.area(*bounds)
        d = np.abs(sdf(x, y))
        self.lay(s, z + flat * np.sqrt(np.clip(thick * thick - d * d, 0, None)), d < thick, mat, **more)

    def shine(self, x0, y0, r, colour, strength):
        """Paint that is lit from inside, as the wax under a flame."""
        s, x, y = self.area(x0 - r, y0 - r, x0 + r, y0 + r)
        self.glow[s] += (strength * smooth(r, 0, np.hypot(x - x0, y - y0)))[..., None] * np.array(colour, np.float32)

    # Things

    def long_bone(self, a, b, r, z=0.0, tone=0.5, knob=1.55, seed=0):
        """A thigh: thin in the middle, with two knuckles at each end."""
        a, b = np.array(a, float), np.array(b, float)
        way = (b - a) / np.hypot(*(b - a))
        side = np.array((-way[1], way[0]))
        rng = np.random.default_rng(seed)
        bend = side * rng.uniform(-0.5, 0.5) * r
        mid = (a + b) / 2 + bend
        self.rod(curve(a + way * r, mid, b - way * r, n=14), [r * 1.15, r * 0.82, r * 0.74, r * 0.82, r * 1.15], BONE, z=z, tone=tone)
        for end, out in ((a, way), (b, -way)):
            for s in (-1, 1):
                c = end + out * r * 0.9 + side * s * r * 0.72
                self.ball(c[0], c[1], r * knob * 0.66, r * knob * 0.58, z + r * 0.2, r * 0.95, BONE, np.degrees(np.arctan2(way[1], way[0])), soft=r * 0.35, tone=tone)

    def finger(self, points, r, z=(0, 0, 0, 0), tone=0.5, nail=False):
        """A finger of bone through its joints: knuckles thick, links thin."""
        p = [(*q, h) for q, h in zip(points, z)]
        for i, (a, b) in enumerate(zip(p, p[1:])):
            s = r * (1 - 0.13 * i)
            a3, b3 = np.array(a), np.array(b)
            last = i == len(p) - 2
            line = [tuple(a3 + (b3 - a3) * t) for t in np.linspace(0.06, 0.96, 9)]
            self.rod(line, [s * 1.05, s * 0.66, s * 0.6, s * 0.72, s * (0.5 if last else 0.98)] if not last else [s * 1.05, s * 0.72, s * 0.62, s * 0.5, s * 0.16], BONE, tone=tone)
            self.ball(a[0], a[1], s * 1.12, s * 1.06, a[2], s * 1.12, BONE, soft=s * 0.25, tone=tone)

    def wrap(self, a, b, r, turns, thick=0.45, z=0.0, mat=SILVER, slant=0.8):
        """Wire around a bar that runs from a to b."""
        a, b = np.array(a, float), np.array(b, float)
        way = (b - a) / np.hypot(*(b - a))
        side = np.array((-way[1], way[0]))
        for i in range(turns):
            c = a + (b - a) * ((i + 0.5) / turns)
            line = []
            for t in np.linspace(-1, 1, 11):
                q = c + side * t * r + way * t * slant * thick
                line.append((q[0], q[1], z + r * 1.0 * np.sqrt(max(0, 1 - t * t))))
            self.rod(line, [thick], mat)

    def skull(self, x, y, size, z=0.0, turn=0.0, tone=0.5, jaw=True):
        """From the front. size is half its width."""
        c, n = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        at = lambda u, v: (x + (u * c - v * n) * size, y + (u * n + v * c) * size)
        put = lambda u, v, rx, ry, rz, dz=0.0, soft=0.14, tilt=0.0: self.ball(*at(u, v), rx * size, ry * size, z + dz * size, rz * size, BONE, turn + tilt, soft=soft * size, tone=tone)
        put(0, -0.32, 1.0, 0.95, 0.95)                          # the vault
        put(0, 0.12, 0.72, 0.62, 0.86)
        for s in (-1, 1):
            put(s * 0.60, 0.36, 0.34, 0.20, 0.34, 0.42, 0.12, s * 24)   # cheeks
            put(s * 0.38, -0.20, 0.42, 0.13, 0.30, 0.66, 0.12, s * -10)  # brows
        put(0, 0.66, 0.43, 0.36, 0.52, 0.30)                    # where the teeth stand
        if jaw:
            put(0, 1.16, 0.44, 0.30, 0.46, 0.18)
            for s in (-1, 1):
                put(s * 0.52, 0.86, 0.14, 0.44, 0.26, 0.10, 0.1, s * 14)
        for s in (-1, 1):
            self.dent(*at(s * 0.37, 0.06), 0.29 * size, 0.26 * size, 1.25 * size, turn + s * 14)
        self.dent(*at(-0.07, 0.42), 0.08 * size, 0.17 * size, 0.8 * size, turn + 16)
        self.dent(*at(0.07, 0.42), 0.08 * size, 0.17 * size, 0.8 * size, turn - 16)
        for row, count, wide in ((0.86, 6, 0.33), (1.02, 6, 0.30)) if jaw else ((0.90, 6, 0.33),):
            for i in range(count):
                u = (i - (count - 1) / 2) / (count / 2) * wide
                put(u, row, 0.055, 0.10, 0.20, 0.60 - abs(u) * 0.5, 0.01)
        if jaw:
            self.groove([at(-0.4, 0.95), at(0, 0.97), at(0.4, 0.95)], 0.05 * size, 0.25 * size)
        return at

    def candle(self, x, foot, high, r, z=0.0, seed=0, lit=True):
        """A candle with wax that has run down. Returns the place of its flame."""
        rng = np.random.default_rng(seed)
        top = foot - high
        self.rod([(x, foot, z), (x + rng.uniform(-0.3, 0.3), top + r * 0.3, z)], [r * 1.05, r], WAX, tone=0.55)
        # The rim is higher at one side, and wax runs from the lower one.
        for i in range(7):
            u = (i / 6 * 2 - 1) * 0.92
            long = high * rng.uniform(0.12, 0.85) if rng.random() < 0.75 else r
            px = x + u * r
            pz = z + r * np.sqrt(max(0, 1 - u * u)) * 0.96
            self.rod([(px, top + rng.uniform(-0.1, 0.35) * r, pz), (px + rng.uniform(-0.1, 0.1) * r, top + long * 0.6, pz), (px, top + long, pz)], [r * 0.20, r * 0.15, r * rng.uniform(0.22, 0.34)], WAX, soft=r * 0.12, tone=0.6)
        self.dent(x, top + r * 0.1, r * 0.72, r * 0.3, r * 0.9)
        self.rod([(x, top + r * 0.2, z + r * 0.8), (x + r * 0.12, top - r * 0.55, z + r * 0.8)], [r * 0.10, r * 0.07], IRON, tone=0.1)
        if lit:
            self.shine(x, top + r * 0.5, min(high * 0.5, 14) + r * 1.5, (1.0, 0.42, 0.12), 0.42)
            self.lights.append((x, top - r * 1.9, z + r * 2.6, r, (1.0, 0.56, 0.22)))
        return x + r * 0.12, top - r * 0.55

    def puddle(self, x, y, rx, ry, z=0.0, high=1.2, seed=0, mat=WAX, drips=4, long=10):
        """Wax or blood that has gathered and runs over an edge."""
        rng = np.random.default_rng(seed)
        self.ball(x, y, rx, ry, z, high, mat, soft=high * 0.5, tone=0.55)
        for i in range(drips):
            px = x + rng.uniform(-0.85, 0.85) * rx
            n = long * rng.uniform(0.3, 1)
            r = rng.uniform(0.7, 1.3) * high * 0.7
            self.rod([(px, y, z + high * 0.3), (px + rng.uniform(-0.4, 0.4), y + n * 0.6, z), (px, y + n, z)], [r, r * 0.62, r * 1.05], mat, soft=high * 0.35, tone=0.55)

    def staple(self, x, y, turn, long=6.0, thick=0.55, z=0.0, mat=SILVER):
        """What holds a crack together."""
        c, n = np.cos(np.radians(turn)) * long / 2, np.sin(np.radians(turn)) * long / 2
        self.rod([(x - c, y - n, z - 1), (x - c * 0.9, y - n * 0.9, z + thick), (x + c * 0.9, y + n * 0.9, z + thick), (x + c, y + n, z - 1)], [thick * 0.8, thick, thick, thick * 0.8], mat)
        for s in (-1, 1):
            self.ball(x + s * c, y + s * n, thick * 1.3, thick * 1.3, z, thick * 0.9, mat)

    def thorns(self, points, r, z=0.0, seed=0, mat=WOOD, every=5.0, long=3.2, twist=True, **more):
        """A vine with thorns, or two that wind around each other."""
        rng = np.random.default_rng(seed)
        line = curve(*points, n=18)
        steps = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(line), axis=0).T))])
        arr = np.array(line)
        for side in ((-1, 1) if twist else (0,)):
            out = []
            for i, p in enumerate(arr):
                way = arr[min(i + 1, len(arr) - 1)] - arr[max(i - 1, 0)]
                way = way / (np.hypot(*way) + 1e-9)
                phase = steps[i] / (r * 3.2)
                off = side * r * 0.95 * np.sin(phase)
                out.append((p[0] - way[1] * off, p[1] + way[0] * off, z + side * r * 0.7 * np.cos(phase)))
            self.rod(out, [r * 0.55, r * 0.8, r * 0.8, r * 0.45], mat, **more)
        at = every * 0.5
        while at < steps[-1] - 1:
            i = int(np.searchsorted(steps, at))
            way = arr[min(i + 1, len(arr) - 1)] - arr[max(i - 1, 0)]
            way = way / (np.hypot(*way) + 1e-9)
            s = rng.choice((-1, 1))
            tip = arr[i] + np.array((-way[1], way[0])) * s * long * rng.uniform(0.7, 1.15) + way * long * 0.5
            self.rod([(*arr[i], z), (*((arr[i] + tip) / 2 + way * 0.2), z + r * 0.5), (*tip, z + r * 0.3)], [r * 0.7, r * 0.34, 0.06], mat, **more)
            at += every * rng.uniform(0.6, 1.3)

    def crack(self, a, b, seed=0, wide=0.5, deep=2.5, wander=2.5):
        rng = np.random.default_rng(seed)
        a, b = np.array(a, float), np.array(b, float)
        n = max(3, int(np.hypot(*(b - a)) / 3))
        side = np.array((-(b - a)[1], (b - a)[0])) / (np.hypot(*(b - a)) + 1e-9)
        walk = np.cumsum(rng.normal(0, 1, n + 1))
        walk = (walk - np.linspace(walk[0], walk[-1], n + 1)) / (np.abs(walk).max() + 1e-6) * wander
        line = [tuple(a + (b - a) * i / n + side * walk[i]) for i in range(n + 1)]
        self.groove(line, wide * 1.6, deep)
        return line

    def bleed(self, x, y, long, r=1.2, seed=0):
        """Old blood that ran down over whatever is there."""
        rng = np.random.default_rng(seed)
        s, u, v = self.area(x - r * 4, y - r * 2, x + r * 4, y + long + r * 2)
        wob = (noise(u * 0.1, v * 0.25, seed, 2) - 0.5) * r * 1.6
        d = np.abs(u - x - wob) - r * (0.55 + 0.45 * smooth(y + long, y, v)) * (0.8 + 0.5 * noise(u * 0.5, v * 0.2, seed + 3, 2))
        d = np.where(v > y + long, np.hypot(u - x - wob, v - y - long) - r * 0.9, d)
        d = np.where(v < y, 9, d)
        m = smooth(0.35, -0.25, d)
        self.spill[s] = np.maximum(self.spill[s], m)

    # --- paint ------------------------------------------------------------------------------------------------------------

    def paint(self):
        """Colour, roughness and metal of every pixel, from its material and from where dirt gathers. Adds fine shapes to the heights."""
        k = self.k
        there = self.z > NOTHING / 2
        rows, cols = self.z.shape
        colour = np.zeros((rows, cols, 3), np.float32)
        rough, metal, fine = np.full((rows, cols), 0.6, np.float32), np.zeros((rows, cols), np.float32), np.zeros((rows, cols), np.float32)
        base = np.where(there, self.z, 0)
        wear = {}

        def relief_of(r):
            """Below 0 where it is deeper than around, above on edges."""
            if r not in wear:
                wear[r] = base - blur(base, r * k) / (blur(there.astype(np.float32), r * k) + 1e-3)
            return wear[r]

        # Everything below works on the list of pixels of one material.
        self.m = None

        def paints(mat):
            nonlocal x, y, big, grit
            m = np.nonzero(there & (self.mat == mat) if mat is not None else there)
            if not len(m[0]):
                return None
            self.m = m
            x, y = ((m[1] + 0.5) / k).astype(np.float32), ((m[0] + 0.5) / k).astype(np.float32)
            big, grit = noise(x * 0.03, y * 0.03, self.seed + 5, 4), noise(x * 1.1, y * 1.1, self.seed + 6, 3)
            return m

        x = y = big = grit = None
        hollow = lambda r: relief_of(r)[self.m]

        def put(m, c, r, me=0.0):
            colour[m], rough[m], metal[m] = np.clip(c, 0, 1.2), r, me

        rgb = lambda *c: np.array(c, np.float32) / 255
        lerp = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]

        m = paints(WOOD)
        if m is not None:
            tone = self.tone[m]
            still = 0.25 + 0.75 * smooth(0.02, 0.2, tone)   # the darkest boards are planed smooth, for words
            g = self.grain[m]
            u, v = np.where(g > 0.5, x, y), np.where(g > 0.5, y, x)   # u across the grain, v along it
            lines = noise(u * 0.9 + 1.6 * noise(u * 0.06, v * 0.02, 3, 3), v * 0.035, self.seed + 11, 4, 0.6)
            pores = noise(u * 3.2, v * 0.11, self.seed + 12, 2)
            edge, mark = cells(u * 0.25 + 0.7 * noise(u * 0.16, v * 0.16, 31, 2), v * 0.085 + 0.5 * noise(u * 0.3, v * 0.1, 32, 2), self.seed + 13)
            # Fire went over it unevenly: here coal, there old oak
            patch = noise(x * 0.018, y * 0.018, self.seed + 15, 4, 0.55)
            burnt = np.clip(self.burn[m] * smooth(0.30, 0.62, patch + 0.30 * (self.burn[m] - 0.4)) * 1.1, 0, 1)
            split = smooth(0.060, 0.0, edge) * smooth(0.30, 0.75, burnt)
            pillow = smooth(0.0, 0.22, edge) * smooth(0.3, 0.8, burnt)
            fine[m] += (lines - 0.5) * 1.15 * still + (pores - 0.5) * 0.30 - 1.0 * split + 0.55 * pillow + (mark - 0.5) * 0.5 * smooth(0.3, 0.8, burnt)
            raw = lerp(rgb(30, 18, 16), rgb(92, 54, 36), (lines - 0.25) * 1.3 * (0.4 + 1.2 * tone))
            coal = lerp(rgb(9, 8, 12), rgb(34, 30, 36), 0.10 + 0.9 * (mark - 0.35) * 0.5 + (pores - 0.4) * 0.5)
            c = lerp(raw, coal, smooth(0.15, 0.62, burnt) * 0.96)
            c *= ((0.55 + 0.9 * tone) * (0.42 + 0.58 * still))[..., None]
            low = hollow(1.6)
            c *= np.clip(1 + 0.34 * low, 0.28, 1.5)[..., None]                        # black in the depths
            rub = smooth(0.25, 1.1, hollow(0.7)) * smooth(0.35, 0.62, grit)          # edges that hands have rubbed bare
            c = lerp(c, rgb(128, 92, 66) * (0.5 + 0.5 * tone)[..., None], rub * 0.45)
            live = smooth(0.42, 0.66, noise(x * 0.07, y * 0.07, 77, 3)) * self.heat[m] * smooth(0.035, 0.0, edge) * smooth(0.3, 0.7, self.burn[m])
            self.glow[m] += live[..., None] * np.array((1.0, 0.20, 0.02), np.float32) * 2.2
            self.glow[m] += (smooth(0.20, 0.0, edge) * live ** 0.5 * 0.12 * (self.heat[m] > 0))[..., None] * np.array((1.0, 0.16, 0.02), np.float32)
            put(m, c, np.clip(0.44 + 0.26 * (pores - 0.5) - 0.06 * burnt - 0.10 * rub, 0.26, 1))

        for mat, light, dark, shine in ((SILVER, rgb(196, 194, 202), rgb(40, 37, 46), 0.30), (GOLD, rgb(238, 182, 92), rgb(70, 38, 20), 0.28), (IRON, rgb(104, 102, 112), rgb(30, 24, 26), 0.46)):
            m = paints(mat)
            if m is None:
                continue
            low = hollow(0.9)
            tarnish = np.clip(0.50 - 0.62 * low + 1.25 * (noise(x * 0.22, y * 0.22, self.seed + 21, 4) - 0.5) + (0.5 - self.tone[m]) * 1.2, 0, 1)
            c = lerp(light, dark, tarnish)
            if mat == IRON:
                rust = smooth(0.50, 0.66, noise(x * 0.35, y * 0.35, self.seed + 23, 4)) * (1 - 0.5 * self.tone[m])
                c = lerp(c, rgb(112, 52, 28), rust * 0.75)
            scratch = noise(x * 0.25 + y * 2.4, y * 0.25 - x * 2.4, self.seed + 22, 2)
            fine[m] += (noise(x * 0.5, y * 0.5, 25, 3) - 0.5) * 0.42 + (scratch - 0.5) * 0.06
            put(m, c, np.clip(shine + 0.34 * tarnish + 0.14 * (scratch - 0.5), 0.14, 0.9), 0.96 - 0.35 * tarnish)

        m = paints(BONE)
        if m is not None:
            low = hollow(1.2)
            stain = np.clip(0.34 - 0.55 * low + 1.1 * (noise(x * 0.12, y * 0.12, self.seed + 41, 4) - 0.5) + (0.5 - self.tone[m]), 0, 1)
            c = lerp(lerp(rgb(228, 212, 178), rgb(164, 130, 92), stain * 1.3), rgb(58, 36, 30), (stain - 0.5) * 1.7)
            pits = smooth(0.66, 0.78, noise(x * 1.7, y * 1.7, self.seed + 42, 2))
            crazed, _ = cells(x * 0.16 + noise(x * 0.3, y * 0.3, 8, 2), y * 0.16, self.seed + 43)
            hair = smooth(0.022, 0.0, crazed) * smooth(0.45, 0.6, big)
            c *= (1 - 0.30 * pits - 0.5 * hair)[..., None]
            fine[m] += -0.16 * pits - 0.25 * hair + (noise(x * 0.8, y * 0.8, 44, 3) - 0.5) * 0.22
            put(m, c, 0.46 + 0.22 * stain)

        m = paints(WAX)
        if m is not None:
            c = lerp(rgb(232, 210, 170), rgb(150, 112, 84), 0.25 - 0.5 * hollow(1.2) + 0.7 * (big - 0.5))
            fine[m] += (noise(x * 0.35, y * 0.35, 51, 3) - 0.5) * 0.35
            put(m, c, 0.34)

        m = paints(PARCHMENT)
        if m is not None:
            fibre = noise(x * 0.5, y * 0.5, self.seed + 61, 5, 0.6)
            spots = smooth(0.58, 0.74, noise(x * 0.05, y * 0.05, self.seed + 62, 4))
            c = lerp(rgb(188, 156, 112), rgb(104, 72, 48), (fibre - 0.4) * 0.7 + spots * 0.55 + (0.5 - self.tone[m]) * 1.4 - 0.25 * hollow(2.5))
            fine[m] += (fibre - 0.5) * 0.35 + (big - 0.5) * 2.0
            put(m, c, 0.82)

        m = paints(LEATHER)
        if m is not None:
            pore, mark = cells(x * 0.75, y * 0.75, self.seed + 71)
            c = lerp(rgb(30, 22, 26), rgb(70, 44, 42), self.tone[m] - 0.3 + (big - 0.5) + 0.35 * hollow(1.0))
            c *= (0.7 + 0.6 * smooth(0, 0.2, pore))[..., None]
            fine[m] += 0.26 * smooth(0, 0.16, pore) + (noise(x * 0.2, y * 0.2, 72, 3) - 0.5) * 0.7
            put(m, c, 0.52 + 0.2 * (1 - smooth(0, 0.2, pore)))

        m = paints(CLOTH)
        if m is not None:
            weave = np.sin(x * 9) * np.sin(y * 9)
            c = lerp(rgb(44, 8, 14), rgb(112, 20, 26), self.tone[m] - 0.2 + (big - 0.5) * 0.8 + 0.10 * hollow(2.0))
            fine[m] += 0.07 * weave + (noise(x * 0.3, y * 0.3, 73, 3) - 0.5) * 0.5
            put(m, c, 0.86)

        m = paints(BLOOD)
        if m is not None:
            put(m, lerp(rgb(96, 6, 10), rgb(40, 2, 8), (big - 0.3) * 1.2 - 0.3 * hollow(1.2)), 0.16)

        m = paints(CANDY)
        if m is not None:
            c = self.tint[m] ** (1 / 2.2) * np.clip(0.9 + 0.22 * hollow(1.0) + 0.5 * (big - 0.5), 0.35, 1.3)[..., None]
            fine[m] += (noise(x * 0.35, y * 0.35, 51, 3) - 0.5) * 0.5
            put(m, c, 0.30)

        m = paints(GLASS)
        if m is not None:
            put(m, lerp(rgb(24, 20, 30), rgb(60, 52, 70), self.tone[m]), 0.08)

        wet = np.clip(self.spill, 0, 1) * there
        colour = lerp(colour, rgb(58, 5, 8), wet * 0.9)
        rough, metal = mix(rough, 0.24, wet * 0.8), metal * (1 - wet)
        fine += wet * 0.35
        # Nothing is clean: soot over everything.
        m = paints(None)
        colour[m] *= (np.clip(0.80 + 0.55 * (big - 0.2), 0.6, 1.1) * np.clip(0.86 + 0.4 * (grit - 0.3), 0.7, 1.1))[:, None]
        height = np.where(there, self.z + fine * np.where(self.mat == GLASS, 0, 1), NOTHING)
        return dict(height=height.astype(np.float32), colour=np.clip(colour, 0, 1).astype(np.float32), rough=np.clip(rough, 0.05, 1).astype(np.float32), metal=metal.astype(np.float32),
                    glow=self.glow.astype(np.float32), lights=np.array([(a, b, c, d, *e) for a, b, c, d, e in self.lights], np.float32).reshape(-1, 7), detail=np.array(k))
