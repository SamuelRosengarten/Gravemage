"""Seraphine, the Blood Weaver, who ends the Blood Altar. In centimetres of the game. Her puppets and her needles are in weaver_folk.py."""

import math
import random

import numpy as np

import boss_acting
from acting import unit
from bossworks import giant
from brood import both, by_path, frame_at, hand, moved, on_body, put, strands
from courtiers import human_bones
from figures import along, edge_blade, loft, share, sheet, smooth_step
from oathbound import rim
from rpg_mesh import ball
from sculpted import path_points

# As eyes are painted: no stain takes their colour, and they give a little light
THREAD = dict(color=(1.0, 0.06, 0.06), glow=0.28)


# Cloth with faces in it

def relief(u, v):
    """A screaming face under a cloth: how far it stands out, over a plane in which it is about 17 wide. Arrays."""
    side = np.abs(u)
    dome = np.clip(1 - (u / 8.8) ** 2 - ((v + 1.5) / 12.8) ** 2, 0, 1) ** 0.62 * 6.8
    gone = lambda x, y, wide, high: np.exp(-(((side if x else u) - x) / wide) ** 2 - ((v - y) / high) ** 2)
    nose = np.exp(-(u / 1.25) ** 2) * np.where((v > -3.6) & (v < 3.0), 0.3 + 0.7 * (3.0 - v) / 6.6, 0) * 3.0
    mouth = np.exp(-((u / 2.9) ** 2 + ((v + 8.2) / 3.9) ** 2) ** 1.6)
    lips = np.exp(-((np.sqrt((u / 3.6) ** 2 + ((v + 8.2) / 4.8) ** 2) - 1) / 0.22) ** 2)
    return dome + nose + 1.5 * gone(3.0, 3.3, 2.8, 1.1) + 1.3 * gone(4.9, -2.6, 1.6, 1.8) + 0.9 * lips - 4.4 * gone(3.5, 0.5, 1.9, 1.7) - 5.4 * mouth


def covered(u, v):
    """1 where the face is, 0 beside it."""
    r = np.sqrt((u / 8.8) ** 2 + ((v + 1.5) / 12.8) ** 2)
    t = np.clip((1.12 - r) / 0.26, 0, 1)
    return t * t * (3 - 2 * t)


class Bell:
    """The gown: a surface of revolution in folds. faces are (angle in degrees, height, size, tilt in degrees)."""

    def __init__(self, profile, folds, seed, faces):
        rng = random.Random(seed)
        self.z, self.rx, self.ry, self.deep = (np.array([row[k] for row in profile], float) for k in range(4))
        # Length of the way down along the cloth
        self.run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(self.z), np.diff((self.rx + self.ry) / 2)))])
        self.folds, self.seed = folds, [rng.uniform(0, math.tau) for _ in range(4)]
        self.faces = [(math.radians(a), self.along(z), size, math.radians(tilt)) for a, z, size, tilt in faces]

    def along(self, z):
        return np.interp(z, self.z[::-1], self.run[::-1])

    def spots(self, angle, run):
        """Per face: the place in its own plane, in its own size."""
        for a0, s0, size, tilt in self.faces:
            away = (angle - a0 + math.pi) % math.tau - math.pi
            u, v = away * np.interp(s0, self.run, (self.rx + self.ry) / 2) / size, (s0 - run) / size
            yield u * math.cos(tilt) + v * math.sin(tilt), v * math.cos(tilt) - u * math.sin(tilt), size

    def mask(self, points):
        angle, run = np.arctan2(points[:, 1], points[:, 0]), self.along(points[:, 2])
        result = np.zeros(len(points), np.float32)
        for u, v, _ in self.spots(angle, run):
            result = np.maximum(result, covered(u, v))
        return result

    def surface(self, angle, run, bare=False):
        """Points and how they look outwards. bare leaves out the faces."""
        rx, ry, z, deep = (np.interp(run, self.run, k) for k in (self.rx, self.ry, self.z, self.deep))
        slope = np.interp(run, self.run, np.gradient((self.rx + self.ry) / 2, self.run))
        out = np.zeros_like(rx)
        calm = np.ones_like(rx)
        if not bare:
            for u, v, size in self.spots(angle, run):
                out = np.maximum(out, relief(u, v) * size * 1.15 * covered(u, v))
                calm = np.minimum(calm, 1 - 0.85 * covered(u, v))
        a, b, c, d = self.seed
        wave = np.sin(angle * self.folds + a + 0.5 * np.sin(angle * 3 + b) + run * 0.006) + 0.45 * np.sin(angle * (self.folds * 2 + 1) + c) + 0.4 * np.sin(angle * 5 + d)
        # Sharp ridges and wide valleys, as cloth hangs
        wave = np.where(wave > 0, wave, 0.6 * wave)
        side = rx * 0 + np.sqrt(np.clip(1 - slope ** 2, 0.02, 1))
        high = out * slope
        reach = wave * deep * calm + out * side
        return np.stack([(rx + reach) * np.cos(angle), (ry + reach) * np.sin(angle), np.maximum(z + high, 0.8)], axis=-1), side, slope

    def shape(self, columns, rows):
        angle = np.linspace(0, math.tau, columns, endpoint=False)
        run = np.linspace(0, self.run[-1], rows)
        points, _, _ = self.surface(*np.meshgrid(angle, run))
        faces = [(i * columns + j, (i + 1) * columns + j, (i + 1) * columns + (j + 1) % columns, i * columns + (j + 1) % columns) for i in range(rows - 1) for j in range(columns)]
        return points.reshape(-1, 3).tolist(), faces

    def places(self):
        """Frames in which the faces of the gown look along +X, for what belongs into their mouths."""
        for a0, s0, size, tilt in self.faces:
            (p,), (side,), (slope,) = self.surface(np.array([a0]), np.array([s0]), True)
            out = (side * math.cos(a0), side * math.sin(a0), slope)
            up = np.array([-slope * math.cos(a0), -slope * math.sin(a0), side])
            across = np.array([-math.sin(a0), math.cos(a0), 0.0])
            yield frame_at(p, out, up * math.cos(tilt) + across * math.sin(tilt), size * 1.15)


def mouths(m, place, bone, **options):
    """The dark of an open mouth and of two sockets."""
    for y, z, x, wide, high in ((0, -8.2, 1.0, 2.2, 3.0), (3.5, 0.4, 2.2, 1.3, 1.1), (-3.5, 0.4, 2.2, 1.3, 1.1)):
        verts, faces = ball(0.9, wide, high, 10, 6)
        m.add(moved(place, ([(a + x, b + y, c + z) for a, b, c in verts], faces)), "gore", bone=bone, sub=0, tint=(0.16, 0.12, 0.16), share=0.5, **options)


# Seraphine

HEMS = 8
WAIST = 196


def hem_of(p):
    a = (math.atan2(p[1], p[0]) % math.tau) / math.tau * HEMS
    k = int(a) % HEMS
    return ((f"hem_{k}", 1 - (a - int(a))), (f"hem_{(k + 1) % HEMS}", a - int(a)))


def gown_weight(p):
    """The waist goes with her, the hem stays on the floor, and the cloth between them gives way evenly. So she can kneel in it."""
    if p[2] > WAIST:
        t = smooth_step(WAIST, WAIST + 24, p[2])
        return share(("waist", 1 - t), ("body", t))
    up = min(1.0, max(0.0, (p[2] - 7) / (WAIST - 20)))
    return share(("waist", up), *((bone, (1 - up) * w) for bone, w in hem_of(p)))


def her_face(m, place, bone):
    """She was beautiful. What has come loose since was sewn on again, always by the same hand."""
    s = place.size
    look = dict(fuse="head", colors="PORCELAIN")
    line = lambda points, radii, paint="hide", **options: put(m, [place(p) for p in points], [r * s for r in radii], paint, bone, **{**dict(count=9, sides=7), **(look if paint == "hide" else {}), **options})
    m.add(moved(place, loft([(6.6, 0, -13.4, 0, 0), (6.4, 0, -12.8, 1.9, 1.7), (5.4, 0, -11.2, 3.4, 3.3), (4.0, 0, -8.6, 5.0, 4.8), (2.7, 0, -5.0, 6.5, 6.1), (1.7, 0, -1, 7.5, 6.9), (0.9, 0, 3, 8.0, 7.3), (0.2, 0, 7, 7.5, 6.8), (-0.4, 0, 10.2, 4.9, 4.5), (-0.6, 0, 11.6, 0, 0)], 18)), "hide", bone=bone, sub=2, detail=0.5, **look)
    m.add(moved(place, ([(x - 3.5, y, z + 3) for x, y, z in ball(8.2, 7.4, 8.4, 14, 10)[0]], ball(8.2, 7.4, 8.4, 14, 10)[1])), "hide", bone=bone, sub=2, detail=0.5, **look)
    line([(8.6, 0, 2.2), (9.9, 0, -1.0), (11.0, 0, -3.4), (9.9, 0, -4.4)], [0.75, 0.75, 0.95, 0.5], detail=0.3)
    for side in (1, -1):
        f = lambda x, y, z: (x, y * side, z)
        line([f(8.9, 1.2, 2.5), f(8.6, 3.5, 3.4), f(6.4, 5.9, 2.3)], [0.5, 0.75, 0.5], detail=0.3)
        line([f(7.5, 3.2, -3.5), f(6.2, 5.3, -2.5), f(3.0, 6.7, -0.8)], [0.9, 1.35, 0.9], detail=0.3)
        m.press(place(f(9.4, 3.4, 0.5)), 2.9 * s, 2.2 * s, tuple(-place.axes[:, 0]), "head")
        m.press(place(f(5.6, 6.4, -7.0)), 3.2 * s, 1.0 * s, tuple(-side * place.axes[:, 1]), "head")
        m.add(moved(place, ([(x + 6.9, y + side * 3.3, z + 0.4) for x, y, z in ball(1.4, 2.0, 1.15, 10, 8)[0]], ball(1.4, 2.0, 1.15, 10, 8)[1])), "eye", bone=bone, sub=1, share=0.7, color=(1.0, 0.10, 0.06), glow=0.95)
        # Lids, dark as if painted
        line([f(8.3, 1.3, 0.7), f(8.7, 3.3, 1.7), f(7.0, 5.4, 1.0)], [0.25, 0.42, 0.2], "hair", sub=0)
        # What she cries has run down for a hundred years
        line([f(8.2, 3.2, -0.6), f(8.1, 3.6, -4.0), f(6.8, 4.0, -8.0), f(5.9, 3.8, -11.4)], [0.28, 0.42, 0.36, 0.1], "gore", sub=0)
    line([(8.3, 2.5, -7.3), (9.5, 0.9, -6.7), (9.5, 0, -6.9), (9.5, -0.9, -6.7), (8.3, -2.5, -7.3)], [0.2, 0.62, 0.52, 0.62, 0.2], "gore", count=11)
    line([(8.3, 2.3, -7.6), (9.4, 0, -8.3), (8.3, -2.3, -7.6)], [0.2, 0.85, 0.2], "gore")
    for points, width, every in (([(8.6, -1.0, 9.0), (9.6, -2.2, 4.4), (8.9, -4.4, 0.0), (7.2, -5.4, -4.6), (5.6, -4.6, -9.0)], 0.46, 1.5), ([(9.3, 2.6, -7.3), (7.6, 4.8, -6.6), (4.8, 6.4, -5.0)], 0.5, 1.3), ([(7.9, 4.0, 5.4), (5.4, 6.6, 3.0), (2.0, 7.4, 1.6)], 0.4, 1.4)):
        m.gash([place(p) for p in points], width * s, 0.5 * s, stitches=every * s, only="head")


def halo(m, place, bone):
    """The needles of her trade stand around her head like the rays of a saint, in a gilded ring."""
    s = place.size
    ring = [place((-7 - 0.06 * 17 * math.sin(a), 17 * math.cos(a), 3 + 17 * math.sin(a))) for a in (math.tau * k / 24 for k in range(25))]
    put(m, ring, [1.25 * s] * 3, "metal", bone, count=40, sides=8, colors="GILDED", rust=0.15, sub=0, share=1.3)
    for k in range(19):
        a = math.radians(-42 + 264 * k / 18)
        c, d = math.cos(a), math.sin(a)
        far = (39 if k % 2 else 30) + 5 * d
        at = lambda r: place((-7 - 0.10 * r * max(0, d), r * c, 3 + r * d))
        put(m, [at(13.5), at(17), at(far * 0.7), at(far)], [1.0 * s, 1.35 * s, 0.95 * s, 0.05], "bone", bone, count=8, sides=7, sub=0, share=1.5, tint=(1.12, 1.08, 1.0))
        if k % 3 == 0:
            put(m, [at(15), at(17.5), at(20)], [1.7 * s, 2.1 * s, 1.5 * s], "gore", bone, count=5, sides=7, sub=0)


def wing(m, side, seed):
    """Half of the gown that she never finished. She tears it off the loom in the end and wears it as it is."""
    s = "l" if side > 0 else "r"
    faces = ((0.30, 0.34, 2.9, -8), (0.66, 0.28, 3.3, 10), (0.50, 0.66, 2.7, 6), (0.85, 0.64, 2.5, -12), (0.17, 0.72, 2.2, 10))
    wide, tall = 268.0, 300.0
    rng = random.Random(seed)
    turns = [rng.uniform(0, math.tau) for _ in range(3)]
    columns, rows = 96, 100
    t, v = np.meshgrid(np.linspace(0, 1, columns), np.linspace(0, 1, rows))
    ragged = lambda t: 1 - 0.16 * np.abs(np.sin(t * 17 + turns[0])) ** 3 - 0.10 * np.abs(np.sin(t * 41 + turns[1])) ** 2
    out, calm = np.zeros_like(t), np.ones_like(t)
    for a, b, size, tilt in faces:
        x, y, c, d = (t - a) * wide / size, (b - v) * 0.88 * tall / size, math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        x, y = x * c + y * d, y * c - x * d
        out = np.maximum(out, relief(x, y) * size * 1.2 * covered(x, y))
        calm = np.minimum(calm, 1 - 0.9 * covered(x, y))
    top = 306 + 62 * np.sin(t * math.pi * 0.62) ** 1.2 - 34 * t ** 3
    low = 46 - 40 * t
    down = v * ragged(t)
    # Where the faces are the cloth is stretched, not torn: they keep their shape
    down = down * calm + v * 0.88 * (1 - calm)
    fold = (np.sin(t * 24 + turns[2] + 1.2 * down) + 0.5 * np.sin(t * 47 + turns[0])) * (2.5 + 8.0 * down) * calm
    grid = np.stack([-20 - 52 * t ** 1.4 - 46 * down ** 1.5 + fold + out, side * (16 + wide * t + 16 * down * t), top + (low - top) * down], axis=-1)

    def weigh(p):
        t = min(1.0, max(0.0, (abs(p[1]) - 16) / wide))
        far = smooth_step(0.30, 0.72, t)
        fall = smooth_step(290, 120, p[2])
        return share((f"shroud_{s}", (1 - far) * (1 - 0.35 * fall)), (f"span_{s}", far * (1 - fall) + (1 - far) * 0.35 * fall), (f"trail_{s}1", far * fall * (1 - smooth_step(150, 50, p[2]))), (f"trail_{s}2", far * fall * smooth_step(150, 50, p[2])))

    def mask(q):
        # The same places again, found by where a point lies
        t, result = np.clip((np.abs(q[:, 1]) - 16) / wide, 0, 1), np.zeros(len(q), np.float32)
        top = 306 + 62 * np.sin(t * math.pi * 0.62) ** 1.2 - 34 * t ** 3
        v = (top - q[:, 2]) / (top - 46 + 40 * t) / 0.88
        for a, b, size, tilt in faces:
            x, y, c, d = (t - a) * wide / size, (b - v) * 0.88 * tall / size, math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
            result = np.maximum(result, covered(x * c + y * d, y * c - x * d))
        return result * (q[:, 1] * side > 0)
    cloth = sheet([[tuple(p) for p in row] for row in grid.tolist()], 3.0)
    m.add(cloth, "robe", bone=weigh, sub=0, share=0.72, colors="CRIMSONS", tint=(0.96, 0.86, 0.92), second="PORCELAIN", pattern=mask, path=[(-40, side * 120, 340), (-60, side * 140, 20)])
    for a, b, size, tilt in faces:
        i, j = round(b * (rows - 1)), round(a * (columns - 1))
        p = grid[i, j] - (out[i, j], 0, 0)
        mouths(m, frame_at(p, (1, 0, 0.12), (0, side * math.sin(math.radians(tilt)), 1), size * 1.2), weigh(tuple(p)) and (lambda w: lambda q: w)(weigh(tuple(p))))
    # Warp threads that came off the loom with it
    for k in range(15):
        j = round((0.06 + 0.92 * k / 14) * (columns - 1))
        p, high = grid[0, j], rng.uniform(8, 34)
        put(m, [tuple(p), (p[0] - 9, p[1] + side * rng.uniform(-8, 12), p[2] + high), (p[0] - 26, p[1] + side * rng.uniform(-14, 26), p[2] + high * rng.uniform(0.2, 1.1)), (p[0] - 34, p[1] + side * rng.uniform(-20, 34), p[2] - high * rng.uniform(0.2, 1.6))], [1.5, 1.3, 1.2, 0.5], "eye", (lambda w: lambda q: w)(weigh(tuple(p))), count=6, sides=5, sub=0, share=0.6, **THREAD)


# Shoulder, elbow and hand of the arms that are not hers, on her left
MORE_ARMS = {2: ((-16, 30, 296), (-44, 96, 322), (-4, 124, 372)), 3: ((-12, 30, 270), (-26, 98, 250), (34, 132, 238))}


def borrowed(m):
    """Two hands were not enough for so much work. She asked four guests for one each, and each of them is still holding on to the
    thing that was put into it: two needles, the shears, and the spool."""
    tones = {(2, 1): "SWOLLEN", (2, -1): "LIVID", (3, 1): "STRANGLED", (3, -1): "SKINS"}
    for (pair, side), tone in tones.items():
        s = "l" if side > 0 else "r"
        a, b, c = (np.array((x, y * side, z), float) for x, y, z in MORE_ARMS[pair])
        look = dict(fuse=f"arm{pair}{s}", colors=tone, detail=0.5)
        line = [tuple(a + (b - a) * -0.18), tuple(a), tuple(a + (b - a) * 0.45 + (0, 0, 2)), tuple(b), tuple(b + (c - b) * 0.35 + (-2, 2 * side, 0)), tuple(b + (c - b) * 0.75), tuple(c)]
        weights = by_path(path_points(line, 24), [f"arm{pair}_{s}", f"fore{pair}_{s}"], [0.52])
        put(m, line, [7, 10.5, 9.0, 7.0, 8.0, 5.8, 4.8], "hide", weights, count=24, sides=11, sub=2, **look)
        # Sewn on with the big needle
        way = unit(b - a)
        u = unit(np.cross(way, (0.1, 0.2, 1.0)))
        v = np.cross(way, u)
        at = a + (b - a) * 0.30
        ring = [tuple(at + (u * math.cos(t) + v * math.sin(t)) * 9.6) for t in (math.tau * k / 12 for k in range(13))]
        put(m, ring, [1.7] * 3, "gore", f"arm{pair}_{s}", count=20, sides=6, sub=0)
        for k in range(9):
            t = math.tau * k / 9
            out = (u * math.cos(t) + v * math.sin(t)) * 10.2
            put(m, [tuple(at + out - way * 5), tuple(at + out * 1.14), tuple(at + out + way * 5)], [0.9, 1.3, 0.9], "eye", f"arm{pair}_{s}", count=5, sides=5, sub=0, share=0.6, **THREAD)
        palm = f"palm{pair}_{s}"
        reach = (0.80, 0.16 * side, 0.30) if pair == 2 else (0.96, 0.1 * side, -0.1)
        hand(m, side, tuple(c), reach, paint="hide", size=2.3, spread_out=0.7, claws="horn", curl=1.15, seed=10 * pair + side, bone=palm, **look)
        m.blood(tuple(at), 15, 0.8)
        grip = c + np.array((19.0, 2.0 * side, 2.0 if pair == 2 else -6.0))
        if pair == 2:
            # A needle as long as a man, held like a spear. The thread is still in it
            way = unit(np.array((0.62, -0.14 * side, -0.77)))
            p = lambda d, out=0.0: tuple(grip + way * d + np.array((0.0, out, 0.0)))
            put(m, [p(-78), p(-60), p(0), p(70), p(112)], [3.4, 4.4, 4.0, 3.0, 0.1], "bone", palm, count=16, sides=8, sub=0, share=1.8, colors="IVORIES", tint=(1.08, 1.06, 1.0))
            for out in (1, -1):
                put(m, [p(-76, 0), p(-86, 4.4 * out), p(-100, 4.6 * out), p(-112, 0)], [3.0, 2.6, 2.6, 2.2], "bone", palm, count=9, sides=7, sub=0, share=1.5, colors="IVORIES")
            put(m, [p(-98, -6), p(-98, 6), tuple(np.array(p(-90, 12)) - (4, 0, 18)), tuple(np.array(p(-70, 16)) - (6, 0, 52)), tuple(np.array(p(-52, 12)) - (2, 0, 84))], [1.5, 1.7, 1.6, 1.5, 0.5], "eye", palm, count=18, sides=5, sub=0, **THREAD)
            m.blood(p(106), 26, 1.0)
        elif side > 0:
            # The shears, open
            for turn in (0.26, -0.26):
                way = np.array((math.cos(turn), 0.0, math.sin(turn) - 0.12))
                blade = frame_at(tuple(grip + (4, 0, 0)), way, np.array((-way[2], 0.0, way[0])) * (1 if turn > 0 else -1), 1.0)
                m.add(moved(blade, edge_blade([(6, -3, 5), (26, -5.5, 6), (62, -4.6, 4.0), (88, -1, 0.6), (94, 0, 0)], 2.6)), "honed", bone=palm, sub=0, share=1.8)
                put(m, [blade((8, 0, 0)), blade((-4, 0, -2)), blade((-20, 0, -12)), blade((-34, 0, -10)), blade((-36, 0, 2)), blade((-24, 0, 6)), blade((-12, 0, 0))], [3.2, 3.0, 2.8, 2.8, 2.8, 2.6, 2.4], "metal", palm, count=20, sides=7, sub=0, share=1.2, colors="GILDED", rust=0.1)
            m.add(ball(4.6, 4.0, 4.6, 9, 7), "metal", tuple(grip + (10, 0, -1)), bone=palm, sub=1, colors="GILDED", rust=0.1)
            m.blood(tuple(grip + (80, 0, 0)), 34, 0.9)
        else:
            # The spool. It was a thigh once
            way = np.array((0.16, 0.0, 1.0))
            p = lambda d: tuple(grip + way * d)
            put(m, [p(-30), p(-24), p(0), p(24), p(30)], [6.5, 4.6, 3.8, 4.6, 6.5], "bone", palm, count=12, sides=9, sub=1, colors="IVORIES")
            m.add(loft([(*p(-19), 0, 0), (*p(-18), 12, 12), (*p(-8), 15.5, 15.5), (*p(8), 15.5, 15.5), (*p(18), 12, 12), (*p(19), 0, 0)], 14), "gore", bone=palm, sub=1)
            for k in range(7):
                z = -15 + 5 * k
                r = 15.6 - 0.012 * z * z
                put(m, [tuple(np.array(p(z)) + (r * math.cos(t), r * math.sin(t), 1.5 * math.sin(t + k))) for t in (math.tau * i / 10 for i in range(11))], [1.9] * 3, "eye", palm, count=14, sides=5, sub=0, share=0.9, **THREAD)
            put(m, [tuple(np.array(p(-8)) + (14, -6, 0)), tuple(np.array(p(-30)) + (18, -12, 0)), tuple(np.array(p(-46)) + (16, -10, 0)), tuple(np.array(p(-62)) + (20, -14, 0))], [1.7, 1.6, 1.5, 0.5], "eye", palm, count=14, sides=5, sub=0, **THREAD)


def blood_weaver(m):
    """Seraphine sewed for a court that no longer had any cloth. So she spun what there was. The gown is hers: she is sewn into it."""
    human_bones(m, hip=(0, 20, WAIST), knee=(6, 22, 104), ankle=(0, 22, 12), shoulder=(-2, 37, 301), elbow=(-12, 66, 246), hand=(24, 84, 194), neck=320, weapon=False)
    m.bone("waist", (0, 0, WAIST), "hips")
    for k in range(HEMS):
        a = math.tau * k / HEMS
        m.bone(f"hem_{k}", (150 * math.cos(a), 145 * math.sin(a), 6), "root")
    m.bone("halo", (-12, 0, 356), "head")
    for name, x, y in (("lock_l", 4, 15), ("lock_r", 4, -15)):
        m.bone(f"{name}1", (x, y, 352), "head")
        m.bone(f"{name}2", (x - 2, y * 1.25, 312), f"{name}1")
        m.chain([f"{name}1", f"{name}2"], (x - 2, y * 1.4, 262), 0.16, 0.8)
    for k, (x, z) in enumerate(((-14, 366), (-30, 318), (-38, 262)), 1):
        m.bone(f"veil{k}", (x, 0, z), f"veil{k - 1}" if k > 1 else "head")
    m.chain(["veil1", "veil2", "veil3"], (-46, 0, 196), 0.24, 1.2)
    for side, s in ((1, "l"), (-1, "r")):
        m.bone(f"sleeve_{s}1", (-4, 70 * side, 232), f"fore_{s}")
        m.bone(f"sleeve_{s}2", (-4, 74 * side, 186), f"sleeve_{s}1")
        m.chain([f"sleeve_{s}1", f"sleeve_{s}2"], (-4, 78 * side, 120), 0.03, 1.1)
        m.bone(f"thread_{s}1", (36, 88 * side, 158), f"palm_{s}")
        m.bone(f"thread_{s}2", (38, 90 * side, 108), f"thread_{s}1")
        m.chain([f"thread_{s}1", f"thread_{s}2"], (40, 92 * side, 46), 0.015, 1.3)
    # Hidden by the game until the last third of the fight
    m.bone("shroud", (-18, 0, 300), "body")
    for side, s in ((1, "l"), (-1, "r")):
        m.bone(f"shroud_{s}", (-20, 20 * side, 306), "shroud")
        m.bone(f"span_{s}", (-46, 150 * side, 350), f"shroud_{s}")
        m.bone(f"trail_{s}1", (-90, 230 * side, 210), f"span_{s}")
        m.bone(f"trail_{s}2", (-104, 236 * side, 120), f"trail_{s}1")
        m.chain([f"trail_{s}1", f"trail_{s}2"], (-116, 242 * side, 20), 0.22, 1.2)
    for s, side in (("l", 1), ("r", -1)):
        for pair, joints in MORE_ARMS.items():
            for part, at, parent in zip(("arm", "fore", "palm"), joints, ("body", f"arm{pair}_{s}", f"fore{pair}_{s}")):
                m.bone(f"{part}{pair}_{s}", (at[0], at[1] * side, at[2]), parent)
    m.extra = boss_acting.six_arms

    shade = dict(colors="PORCELAIN", bloodied=(262, 222))
    flesh = dict(fuse="skin", detail=0.55, **shade)
    pale = dict(fuse="skin", detail=0.55, colors="PORCELAIN")

    # The trunk, too thin for its height
    trunk = [(0, 0, 184, 24, 30), (0, 0, 200, 23, 29), (1, 0, 220, 17, 21), (2, 0, 238, 18, 23), (3, 0, 258, 21.5, 28), (3, 0, 276, 22, 31), (0.5, 0, 292, 18, 34), (-1, 0, 303, 13.5, 27), (-1, 0, 310, 8, 11), (0, 0, 314, 0, 0)]
    m.add(loft(trunk, 18), "hide", bone=along(["hips", "body"], [WAIST, WAIST + 24]), path=[(0, 0, 184), (0, 0, 314)], sub=2, **pale)
    both(m, [(14, 5, 300), (11, 20, 305), (-1, 37, 304)], [2.0, 2.5, 3.0], "hide", "body", sides=7, **pale)
    both(m, [(15, 6, 288), (17, 16, 284), (11, 28, 280)], [1.0, 1.9, 1.0], "hide", "body", sides=6, **pale)
    both(m, [(-16, 8, 300), (-20, 17, 288), (-16, 15, 268)], [2.4, 4.6, 2.0], "hide", "body", sides=8, **pale)
    put(m, [(-1, 0, 302), (0, 0, 314), (3, 0, 326), (6, 0, 338)], [11.5, 7.6, 7.0, 7.6], "hide", along(["body", "head"], [308, 324]), count=12, sides=12, sub=2, **pale)
    both(m, [(9, 3, 306), (8, 5, 320), (4, 9, 334)], [1.2, 1.7, 1.2], "hide", lambda s: along(["body", "head"], [308, 324]), sides=6, **pale)
    # Where the head was put back on
    ring = [(1 + 7.6 * math.cos(a), 7.8 * math.sin(a), 317 - 1.6 * math.cos(a)) for a in (math.tau * k / 14 for k in range(15))]
    m.gash(ring, 1.7, 1.3, stitches=3.4, only="skin")
    head = frame_at((10, 0, 355), (1, 0, 0.02), (-0.02, 0, 1), 2.12)
    her_face(m, head, "head")
    halo(m, head, "halo")

    # Hair, pinned up black, two locks that came down, and the veil
    line = lambda points, radii, bone="head", paint="hair", **options: put(m, [head(p) for p in points], [r * 2.12 for r in radii], paint, bone, **options)
    m.add(moved(head, ([(x - 3.6, y, z + 5.2) for x, y, z in ball(9.4, 8.6, 8.4, 16, 11)[0]], ball(9.4, 8.6, 8.4, 16, 11)[1])), "hair", bone="head", sub=1, path=[head((7, 0, 9)), head((-3, 0, 14)), head((-13, 0, 4))], share=1.3)
    for side in (1, -1):
        line([(6.4, 0.8 * side, 9.6), (5.4, 5.0 * side, 8.2), (1.0, 7.8 * side, 3.6), (-3.6, 7.6 * side, -2.4), (-8.0, 4.4 * side, -3.6)], [1.1, 1.9, 2.4, 2.3, 1.4], count=14, sides=8, sub=1)
        for k in range(3):
            line([(-4, 2.0 * side, 13 - k * 3.4), (-9 - k, 5.2 * side, 10.6 - k * 3.6), (-12.2, 1.0 * side, 8 - k * 3.6)], [1.9, 2.5, 1.9], count=9, sides=8, sub=1)
        s = "l" if side > 0 else "r"
        strands(m, [(head((3.4 - 1.6 * k, 7.6 * side, 2.0 - 0.7 * k)), (0.25, side, 0.1)) for k in range(3)], 12 + side, along(["head", f"lock_{s}1", f"lock_{s}2"], [362, 346, 304]), 96, width=3.6, wild=1.1)
    rows = [(-13, 378, 13), (-27, 366, 21), (-35, 340, 27), (-39, 306, 33), (-43, 268, 40), (-47, 232, 46), (-51, 196, 52)]
    veil = [[(x + 13 * (2 * j / 24 - 1) ** 2 * (1 - 0.45 * i / 6) - (0.8 + 0.7 * i) * math.sin(j * 1.35 + 0.4), wide * (2 * j / 24 - 1), z - 5 * (2 * j / 24 - 1) ** 2 - (11 * ((j * 7) % 3) if i == 6 else 0)) for j in range(25)] for i, (x, z, wide) in enumerate(rows)]
    m.add(sheet(veil, 1.7), "robe", bone=along(["head", "veil1", "veil2", "veil3"], [384, 362, 300, 236]), sub=1, colors="IVORIES", tint=(1.02, 0.94, 0.95), share=0.75, detail=0.5)
    m.blood((-50, 0, 200), 40, 1.0)

    # Arms, bare down to what they have been dipped into
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda x, y, z: (x, y * side, z)
        arm = along([f"arm_{s}", f"fore_{s}"], [254, 238])
        put(m, [f(-1, 24, 303), f(-2, 37, 302), f(-5, 47, 285), f(-9, 57, 265), f(-12, 66, 246), f(-4, 71, 232), f(11, 78, 212), f(24, 84, 194)], [8.5, 10.6, 8.4, 7.4, 6.4, 7.2, 5.7, 4.2], "hide", arm, count=24, sides=12, sub=2, **flesh)
        before = len(m.parts)
        hand(m, side, f(24, 84, 194), (0.42, 0.06 * side, -1), paint="hide", size=2.35, spread_out=1.25, claws="bone", curl=0.22, seed=4 + side, **flesh)
        # A thread from every finger
        hang = along([f"palm_{s}", f"thread_{s}1", f"thread_{s}2"], [156, 142, 86])
        tips = [part["path"][-1] for part in m.parts[before:] if part["paint"] == "bone"]
        for k, (x, y, z) in enumerate(tips):
            low = 46 + 9 * ((k * 2) % 5)
            put(m, [(x, y, z + 5), (x + 1, y, z - 16), (x * 0.6 + 16, y * 0.7 + 27 * side, (z + low) / 2), (x * 0.3 + 28 + 2 * k, y * 0.4 + 54 * side, low)], [1.5, 1.35, 1.3, 0.9], "eye", hang, count=12, sides=5, sub=0, share=0.9, **THREAD)
        # Doll's joints
        for at, r, way in ((f(-5, 47, 285), 9.0, (-3, 10 * side, -17)), (f(-12, 66, 246), 7.2, (6, 9 * side, -17))):
            way = np.array(way, float) / np.linalg.norm(way)
            a = np.cross(way, (0, 0, 1.0))
            a /= np.linalg.norm(a)
            b = np.cross(way, a)
            m.gash([tuple(np.array(at) + a * r * math.cos(c) + b * r * math.sin(c)) for c in (math.tau * k / 12 for k in range(13))], 1.5, 1.2, stitches=3.2, only="skin")
        # Sleeves that hang open from the elbow
        drop = along([f"fore_{s}", f"sleeve_{s}1", f"sleeve_{s}2"], [242, 214, 160])
        grid = []
        for i in range(9):
            q, r = i / 8, []
            for j in range(13):
                t = j / 12
                # Around the forearm at the top, a wide sheet below
                a = math.radians(-60 + 300 * t)
                x0, y0, z0 = -8 + 12 * math.cos(a), 69 + 12 * math.sin(a), 242 - 6 * math.cos(a)
                x1, y1, z1 = -4 + 40 * math.cos(a), 79 + 15 * math.sin(a), 100 + 24 * math.cos(a) + 9 * (j % 3)
                ease = q ** 0.8
                r.append(f(x0 + (x1 - x0) * ease + 2.6 * q * math.sin(j * 2.1), y0 + (y1 - y0) * ease, z0 + (z1 - z0) * q))
            grid.append(r)
        m.add(sheet(grid, 2.0), "robe", bone=drop, sub=2, colors="CRIMSONS", tint=(1.0, 0.9, 0.94), share=0.5, detail=0.6)

    borrowed(m)

    # The bodice: black, boned with what its name says, laced to her skin
    rows = []
    for i in range(9):
        r = []
        for j in range(37):
            a = -180 + 10 * j
            high = 268 + 13 * abs(math.sin(math.radians(a))) ** 0.7 - 6 * math.exp(-(a / 16) ** 2) + (8 if abs(a) > 110 else 0)
            z = 196 + (high - 196) * i / 8
            bust = 6.5 * math.exp(-((abs(a) - 30) / 21) ** 2 - ((z - 266) / 11) ** 2)
            r.append(on_body(trunk, a, z, 1.9 + bust))
        r[-1] = r[0]
        rows.append(r)
    m.add(sheet(rows, 2.0), "robe", bone=along(["hips", "body"], [WAIST, WAIST + 24]), sub=2, colors="SOOTS", tint=(0.95, 0.72, 0.82), share=1.1, detail=0.4)
    for a in (-150, -118, -86, -54, -22, 22, 54, 86, 118, 150):
        top = 264 + 13 * abs(math.sin(math.radians(a))) ** 0.7
        bust = lambda z: 6.5 * math.exp(-((abs(a) - 30) / 21) ** 2 - ((z - 266) / 11) ** 2)
        put(m, [on_body(trunk, a * (1 - 0.18 * math.sin((z - 200) / 70 * math.pi)), z, 3.6 + bust(z)) for z in (202, 220, 240, top - 10, top)], [1.6, 1.9, 1.9, 1.8, 0.9], "bone", along(["hips", "body"], [WAIST, WAIST + 24]), count=10, sides=7, sub=0, tint=(1.1, 1.04, 0.98))
    for k in range(18):
        a = -170 + 20 * k
        top = 268 + 13 * abs(math.sin(math.radians(a))) ** 0.7 + (8 if abs(a) > 110 else 0)
        put(m, [on_body(trunk, a - 3, top - 4, 3.4), on_body(trunk, a, top + 2, 2.6), on_body(trunk, a + 3, top + 7, 0.2)], [1.0, 1.1, 0.8], "eye", "body", count=5, sides=5, sub=0, share=0.6, **THREAD)
    for k in range(6):
        z = 208 + 9 * k
        for way in (1, -1):
            put(m, [on_body(trunk, -9 * way, z, 3.6), on_body(trunk, 0, z + 4.5, 4.4), on_body(trunk, 9 * way, z + 9, 3.6)], [0.9, 1.0, 0.9], "eye", along(["hips", "body"], [WAIST, WAIST + 24]), count=5, sides=5, sub=0, share=0.6, **THREAD)
    belt = [on_body(trunk, a, 203 - 7 * math.cos(math.radians(a)), 5.5) for a in range(0, 360, 20)]
    rim(m, belt, 3.1, "hips", closed=True, colors="GILDED", rust=0.15)
    # Shears and spools hang from it
    for a, long, paint in ((62, 40, "metal"), (75, 30, "bone"), (-60, 34, "eye"), (-74, 44, "bone"), (-88, 28, "eye")):
        x, y, z = on_body(trunk, a, 196, 9)
        out = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]) * 0.42
        p = [(x + out[0] * d, y + out[1] * d, z - d * 0.9) for d in (0, long * 0.4, long * 0.62, long)]
        put(m, p, [0.9, 0.9, 3.4, 2.6] if paint != "metal" else [1.1, 3.2, 2.2, 0.3], paint, "waist", count=8, sides=7, sub=0, **(THREAD if paint == "eye" else dict(colors="STEELS", rust=0.3) if paint == "metal" else {}))

    # The gown
    profile = [(222, 20, 24, 0.3), (212, 23, 27, 1.0), (198, 31, 35, 2.6), (180, 42, 46, 5.0), (150, 62, 65, 8.0), (115, 86, 88, 10.5), (80, 111, 111, 12.0), (48, 136, 133, 13.0), (24, 157, 152, 13.5), (9, 174, 167, 13), (2, 188, 180, 11)]
    bell = Bell(profile, 13, 5, [(3, 84, 3.5, 6), (47, 58, 2.9, -14), (-42, 62, 3.0, 12), (24, 142, 1.9, -8), (-25, 138, 2.0, 12), (90, 84, 3.1, 8), (-87, 78, 3.2, -10), (131, 60, 2.9, -8), (-130, 66, 2.9, 14), (174, 82, 3.2, -6),
                            (-64, 128, 1.9, 8), (66, 126, 1.9, -6), (152, 128, 1.9, 4), (-152, 126, 1.9, -8)])
    m.add(bell.shape(300, 88), "robe", bone=gown_weight, sub=0, share=0.78, colors="CRIMSONS", tint=(1.04, 0.92, 0.96), second="PORCELAIN", pattern=bell.mask, lift=(20, 190, -0.06), path=[(0, 0, 222), (0, 0, 2)], detail=0.55)
    for place in bell.places():
        held = gown_weight(place((0, 0, 0)))
        mouths(m, place, (lambda w: lambda p: w)(held))
        a = place((6, 0, -12))
        m.blood(a, 12 * place.size, 0.8)
    # Somebody else's gold along the hem, and over the whole a robe of mourning that stands open in front
    edge, _, _ = bell.surface(np.linspace(0, math.tau, 97), np.full(97, bell.run[-1] - 3.0))
    put(m, [(px, py, max(pz, 3.2)) for px, py, pz in edge.tolist()], [3.6] * 3, "robe", gown_weight, count=150, sides=6, sub=0, share=1.2, colors="GILDED", detail=0.3)
    for turn, size in ((0.0, 1.0), (2.1, 0.7)):
        ring, _, _ = bell.surface(np.linspace(0, math.tau, 73), np.full(73, bell.run[-1] - 15.0 - 5 * turn))
        put(m, [tuple(q) for q in ring.tolist()], [1.7 * size] * 3, "robe", gown_weight, count=110, sides=5, sub=0, colors="GILDED", detail=0.3)
    over = Bell([(z + 4, rx + 6 + 3.5 * k ** 0.5, ry + 7 + 3.5 * k ** 0.5, deep + 1.5) for k, (z, rx, ry, deep) in enumerate(profile[1:8])], 13, 5, [])
    grid, chance = [], random.Random(77)
    teeth = [chance.uniform(0.80, 1.0) if k % 2 else chance.uniform(0.92, 1.0) for k in range(61)]
    for i in range(18):
        spots = np.linspace(math.radians(48), math.radians(312), 61)
        open_ = np.array([1 - 0.55 * max(0.0, 1 - min(k, 60 - k) / 11) ** 1.5 for k in range(61)])
        run = over.run[-1] * (i / 17) * open_ * np.array(teeth)
        points, _, _ = over.surface(spots, run)
        grid.append([tuple(q) for q in points.tolist()])
    m.add(sheet(grid, 2.4), "robe", bone=gown_weight, sub=1, share=1.0, colors="SOOTS", tint=(0.92, 0.76, 0.90), detail=0.6, path=[(0, 0, 222), (0, 0, 2)])
    for line_ in (grid[-1], [row[0] for row in grid], [row[-1] for row in grid]):
        put(m, line_, [1.8] * 3, "robe", gown_weight, count=len(line_) * 2, sides=5, sub=0, colors="GILDED", detail=0.3)
    # It was never hemmed: the threads lie around her on the floor
    rng = random.Random(9)
    for k in range(30):
        a = math.tau * (k + rng.uniform(-0.3, 0.3)) / 30
        r, bend, long = 176 + rng.uniform(-4, 6), rng.choice((-1, 1)) * rng.uniform(0.12, 0.42), rng.uniform(22, 84)
        turn = rng.choice((-1, 1))
        line = [(r - 3 + long * s, a + bend * s + turn * 0.10 * math.sin(s * 5.2 + k)) for s in (0, 0.2, 0.4, 0.6, 0.8, 1.0)]
        # They lie where they fell, so they wind about and never point away from her
        put(m, [(d * math.cos(b), d * 0.96 * math.sin(b), 3.4 if i == 0 else 1.3) for i, (d, b) in enumerate(line)], [2.0, 1.9, 1.8, 1.6, 1.4, 0.6], "eye", gown_weight, count=12, sides=4, sub=0, share=0.6, **THREAD)
    for side in (1, -1):
        wing(m, side, 30 + side)

    m.blood((22, 0, 268), 15, 0.75)
    m.blood((30, 88, 176), 26, 0.9)
    m.blood((30, -88, 176), 26, 0.9)
    giant(m, 120)
    m.grain = 1.9
