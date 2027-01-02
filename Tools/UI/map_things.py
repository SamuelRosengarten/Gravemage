"""What stands on the painted map: trees, tents, gallows, towers. Small carvings of relief.py with their own colours and light.

pictures(k) gives for each kind some variants: red, green, blue (multiplied with the next), alpha, and the strength of the line for the drawing.
"""

import math
from functools import lru_cache

import numpy as np
from PIL import Image

import relief as rl
from relief import CANDY, Relief, curve, polygon

FOOT = 0.86   # how far down a picture its foot is
# Height of a kind on the map, in units
SIZES = {"pine": 15, "red": 13, "bare": 14, "burnt": 13, "juniper": 7, "willow": 14, "mushroom": 11, "tent": 9, "hut": 13, "gallows": 15, "wheel": 14, "stone": 7, "menhir": 9, "pillar": 11,
         "banner": 11, "boat": 7, "heap": 5, "stakes": 7, "cart": 8, "cross": 8, "saint": 11, "web": 12, "tower": 24, "gate": 40, "keep": 62, "altar": 52}
# Name of a model at its beginning, the kind, its size, and how many of them are painted
RULES = [(r"Pine", "pine", 13, 1), (r"RedTree", "red", 12, 1), (r"(BareTree|DeadTree|SilkTree)", "bare", 12, 1), (r"HangingTree", "gallows", 14, 1), (r"BurntTree", "burnt", 11, 1), (r"Willow", "willow", 13, 1),
         (r"Juniper", "juniper", 6.5, 0.45), (r"Bush|Thorn|Brambles", "juniper", 5.5, 0.6), (r"GreatMushroom", "mushroom", 11, 1), (r"Tent|Wagon|Stall", "tent", 9, 1), (r"Hut", "hut", 13, 1),
         (r"Gallows|Gibbet", "gallows", 14, 1), (r"Wheel", "wheel", 13, 0.8), (r"(Menhir|Trilithon|GreatArch|Milestone)", "menhir", 10, 1), (r"(BrokenPillar|Pillar)", "pillar", 10, 0.8), (r"Boulder|Cairn|FallenStone", "stone", 6, 0.35),
         (r"Standard|Banner", "banner", 11, 0.7), (r"Boat", "boat", 7, 1), (r"(SkullHeap|BodyHeap)", "heap", 5, 0.5), (r"(Palisade|Stakes|Barricade|Mantlet)", "stakes", 7, 0.5), (r"Cart", "cart", 8, 1),
         (r"(GraveSword|Impaled|Reaching)", "cross", 7, 0.5), (r"(Saint|Kneeling)", "saint", 11, 1), (r"WebWall", "web", 12, 1),
         # The round land
         (r"(BentTree|BogOak|UpOak|WindThorn)", "bare", 10, 0.7), (r"(StoneMan|RockRib|FaceScree)", "stone", 7, 0.6), (r"Barrow", "stone", 9, 1), (r"(SplitPost|Spike|PicketLine)", "stakes", 7, 0.7),
         (r"(MountainSaint|GreatHart)", "saint", 17, 1), (r"(BoneMill|SunkRoof)", "hut", 13, 1), (r"(ManKite|StandardCame)", "banner", 11, 1), (r"(Haystack|HayRaft)", "tent", 6, 0.5)]
# How open the deep wood of a place is, and what grows in it
WOODS = {None: (0.24, [("pine", 0.6), ("bare", 0.4)]), "Blackwood": (0.22, [("pine", 0.80), ("bare", 0.13), ("red", 0.07)]), "WildsFord": (0.34, [("bare", 0.35), ("willow", 0.25), ("pine", 0.4)]),
         "RedFord": (0.26, [("red", 0.34), ("bare", 0.28), ("pine", 0.38)]), "WildsRoad": (0.34, [("pine", 0.45), ("bare", 0.35), ("red", 0.2)]), "WildsHill": (0.50, [("bare", 0.6), ("burnt", 0.3), ("pine", 0.1)]),
         "GallowsGate": (0.52, [("burnt", 0.6), ("bare", 0.4)]), "WildsWall": (0.50, [("burnt", 0.5), ("bare", 0.5)]), "WildsCastle": (0.56, [("bare", 0.6), ("burnt", 0.4)]),
         "Courtyard": (0.46, [("bare", 0.5), ("red", 0.1), ("pine", 0.4)]), "BloodAltar": (0.44, [("red", 0.2), ("bare", 0.4), ("pine", 0.4)]),
         "WildsMoor": (0.50, [("bare", 0.75), ("pine", 0.25)]), "WildsRidge": (0.52, [("pine", 0.6), ("bare", 0.4)]), "WildsHeath": (0.52, [("bare", 0.7), ("red", 0.3)]),
         "WildsFoot": (0.34, [("pine", 0.75), ("bare", 0.25)]), "WildsMeadow": (0.30, [("willow", 0.5), ("red", 0.3), ("pine", 0.2)])}


class Thing(Relief):
    """A field 1.5 times as high as the thing, its foot in the middle at FOOT."""

    def __init__(self, size, k, seed):
        side = size * 1.5
        super().__init__(side, side, k * 2, seed)
        self.n, self.cx, self.cy = size, side / 2, side * FOOT
        self.rng = np.random.default_rng(seed)

    def at(self, u, v):
        """u to the right and v up, in parts of the height."""
        return self.cx + u * self.n, self.cy - v * self.n

    def dye(self, before, colour):
        new = self.z > before + 1e-4
        self.tint[new] = np.array(colour, np.float32) / 255

    def coloured(self, paint, colour):
        before = self.z.copy()
        paint()
        self.dye(before, colour)

    def bar(self, a, b, r0, r1, colour, z=0.0):
        self.coloured(lambda: self.rod([(*self.at(*a), z), (*self.at(*b), z)], [r0 * self.n, r1 * self.n], CANDY), colour)

    def board(self, points, colour, z=0.0, high=0.08, bevel=0.04):
        q = [self.at(*p) for p in points]
        xs, ys = [p[0] for p in q], [p[1] for p in q]
        self.coloured(lambda: self.plate(lambda x, y: polygon(x, y, q), (min(xs), min(ys), max(xs), max(ys)), z, high * self.n, bevel * self.n, CANDY), colour)

    def blob(self, u, v, r, colour, z=0.0, ry=None):
        x, y = self.at(u, v)
        self.coloured(lambda: self.ball(x, y, r * self.n, (ry or r) * self.n, z * self.n, r * self.n, CANDY), colour)


def shaded(c, a, rng):
    return tuple(np.array(c) * rng.uniform(1 - a, 1 + a))


def pine(t):
    dark, light = (26, 50, 50), (58, 92, 82)
    t.bar((0, 0), (0, 0.3), 0.035, 0.03, (44, 32, 30))
    for i in range(6):
        q = i / 5
        y, wide = 0.10 + 0.74 * q, 0.30 * (1 - q) ** 0.85 + 0.035
        points = [(0, y + 0.24)]
        teeth = 7
        side = [(wide * (1 - j / teeth) * (1.0 if j % 2 == 0 else 0.72) * t.rng.uniform(0.85, 1.15), y + 0.24 * (j / teeth) ** 0.8 - (0.05 if j % 2 == 0 else 0)) for j in range(teeth)]
        points = [(-u, v) for u, v in side] + [(0, y + 0.26)] + side[::-1]
        t.board(points, shaded(np.array(dark) * (1 - q) + np.array(light) * q, 0.10, t.rng), z=i * 0.05 * t.n, high=0.16, bevel=0.14)


def crown(t, colours, wide=0.36, low=0.34, n=26, size=0.13):
    t.bar((0, 0), (t.rng.uniform(-0.03, 0.03), 0.45), 0.045, 0.03, (46, 32, 30))
    for s in (-1, 1):
        t.bar((0, 0.26), (s * 0.17, 0.5), 0.024, 0.014, (46, 32, 30))
    for i in range(n):
        a, r = t.rng.uniform(0, math.tau), math.sqrt(t.rng.random())
        u, v = math.cos(a) * r * wide, low + 0.28 + math.sin(a) * r * 0.27
        up = (v - low) / 0.55 - u * 0.5
        c = np.array(colours[0]) * (1 - np.clip(up, 0, 1)) + np.array(colours[1]) * np.clip(up, 0, 1)
        t.blob(u, v, size * t.rng.uniform(0.6, 1.1), shaded(c, 0.18, t.rng), z=0.1 * (1 - r) + 0.06 * t.rng.random())


def red(t):
    crown(t, ((44, 14, 22), (122, 42, 36)))


def branches(t, colour, a, angle, long, r, deep):
    b = (a[0] + math.cos(angle) * long, a[1] + math.sin(angle) * long)
    t.bar(a, b, r, r * 0.6, shaded(colour, 0.12, t.rng), z=-deep * 0.2)
    if deep < 4:
        for s in (-1, 1):
            if deep < 2 or t.rng.random() < 0.8:
                branches(t, colour, (a[0] + (b[0] - a[0]) * t.rng.uniform(0.6, 1), a[1] + (b[1] - a[1]) * t.rng.uniform(0.6, 1)), angle + s * t.rng.uniform(0.25, 0.75), long * t.rng.uniform(0.58, 0.78), r * 0.58, deep + 1)


def bare(t, colour=(112, 100, 98)):
    branches(t, colour, (0, 0), math.pi / 2 + t.rng.uniform(-0.12, 0.12), 0.36, 0.045, 0)
    for s in (-1, 1):
        t.bar((0, 0.03), (s * 0.11, -0.02), 0.03, 0.008, colour)


def burnt(t):
    t.bar((0, 0), (t.rng.uniform(-0.05, 0.05), 0.72), 0.05, 0.012, (40, 34, 38))
    for i in range(6):
        v, s = 0.22 + i * 0.08, 1 if i % 2 else -1
        t.bar((0, v), (s * t.rng.uniform(0.08, 0.2) * (1 - v), v + t.rng.uniform(0.04, 0.12)), 0.018, 0.005, (40, 34, 38))
    t.blob(0.01, 0.06, 0.03, (190, 80, 28))


def juniper(t):
    for i in range(9):
        u = t.rng.uniform(-0.22, 0.22)
        t.blob(u, 0.2 + t.rng.random() * (0.6 - abs(u) * 1.6), t.rng.uniform(0.11, 0.17), shaded((52, 76, 62), 0.28, t.rng), z=t.rng.random() * 0.1, ry=0.2)


def willow(t):
    bare(t, (84, 76, 70))
    for i in range(20):
        u = t.rng.uniform(-0.36, 0.36)
        top = 0.86 - u * u * 1.6
        t.bar((u, top), (u * 1.12, top - t.rng.uniform(0.3, 0.55)), 0.016, 0.006, shaded((98, 112, 78), 0.2, t.rng), z=0.3)


def mushroom(t):
    t.bar((0, 0), (0.02, 0.6), 0.09, 0.055, (150, 176, 168))
    x, y = t.at(0.02, 0.56)
    t.coloured(lambda: t.plate(lambda a, b: np.maximum(np.hypot((a - x) / 1.5, b - y) - t.n * 0.27, b - y - t.n * 0.03), (x - t.n * 0.45, y - t.n * 0.3, x + t.n * 0.45, y + t.n * 0.05), 1, t.n * 0.25, t.n * 0.25, CANDY), (54, 186, 164))
    for u, v in ((-0.16, 0.66), (0.08, 0.74), (0.2, 0.62)):
        t.blob(u, v, 0.03, (190, 255, 236), z=0.3)


def tent(t):
    t.board([(-0.55, 0), (-0.1, 0.78), (0.16, 0.66), (0.58, 0.02)], (150, 126, 96), high=0.2, bevel=0.3)
    t.board([(-0.30, 0), (-0.08, 0.60), (0.12, 0)], (36, 22, 24), z=0.22 * t.n, high=0.02)
    t.bar((-0.14, 0.72), (-0.06, 0.94), 0.02, 0.012, (70, 52, 42), z=0.2)


def hut(t):
    t.board([(-0.36, 0), (-0.36, 0.34), (0.36, 0.34), (0.36, 0)], (92, 74, 62), high=0.08)
    t.board([(-0.48, 0.28), (-0.22, 0.82), (0.26, 0.82), (0.48, 0.28)], (122, 58, 42), z=0.1 * t.n, high=0.12, bevel=0.1)
    t.board([(-0.06, 0), (-0.06, 0.22), (0.10, 0.22), (0.10, 0)], (28, 18, 20), z=0.1 * t.n, high=0.01)
    t.board([(0.2, 0.1), (0.2, 0.2), (0.29, 0.2), (0.29, 0.1)], (255, 176, 82), z=0.1 * t.n, high=0.01)


def gallows(t):
    c = (112, 84, 64)
    t.bar((-0.22, 0), (-0.22, 0.92), 0.04, 0.035, c), t.bar((-0.28, 0.9), (0.34, 0.9), 0.035, 0.035, c, 0.2), t.bar((-0.2, 0.66), (0.02, 0.88), 0.022, 0.022, c)
    t.bar((0.2, 0.88), (0.2, 0.62), 0.008, 0.008, (170, 150, 120)), t.blob(0.2, 0.58, 0.05, (190, 168, 140), 0.1)
    t.board([(0.14, 0.53), (0.26, 0.53), (0.24, 0.22), (0.16, 0.22)], (104, 40, 38), high=0.05, bevel=0.06)


def wheel(t):
    t.bar((0, 0), (0, 0.72), 0.035, 0.03, (104, 80, 62))
    x, y = t.at(0, 0.8)
    t.coloured(lambda: t.line(lambda a, b: np.hypot((a - x) / 1.7, b - y) - t.n * 0.13, (x - t.n * 0.4, y - t.n * 0.3, x + t.n * 0.4, y + t.n * 0.3), t.n * 0.03, CANDY, 1), (132, 104, 78))
    for a in range(0, 180, 45):
        u, v = math.cos(math.radians(a)) * 0.22, math.sin(math.radians(a)) * 0.13
        t.bar((-u, 0.8 - v), (u, 0.8 + v), 0.015, 0.015, (132, 104, 78))


def stone(t):
    for i in range(4):
        t.blob(t.rng.uniform(-0.3, 0.3), t.rng.uniform(0.12, 0.3), t.rng.uniform(0.2, 0.34), shaded((112, 112, 122), 0.15, t.rng), ry=t.rng.uniform(0.16, 0.26))


def menhir(t):
    lean = t.rng.uniform(-0.08, 0.08)
    t.board([(-0.18, 0), (-0.2 + lean, 0.6), (-0.06 + lean, 0.94), (0.13 + lean, 0.8), (0.2, 0)], (118, 120, 130), high=0.2, bevel=0.12)
    t.bar((-0.05 + lean, 0.66), (0.04 + lean, 0.36), 0.016, 0.016, (120, 30, 30), z=0.22 * t.n)


def pillar(t):
    t.board([(-0.16, 0), (-0.16, 0.08), (0.16, 0.08), (0.16, 0)], (128, 122, 126)), t.board([(-0.11, 0.06), (-0.11, 0.84), (0.0, 0.74), (0.11, 0.9), (0.11, 0.06)], (134, 128, 132), high=0.14, bevel=0.11)


def banner(t):
    t.bar((-0.12, 0), (-0.12, 0.98), 0.022, 0.018, (110, 86, 66))
    t.board([(-0.1, 0.94), (0.3, 0.9), (0.24, 0.66), (0.32, 0.46), (-0.1, 0.5)], (150, 30, 32), high=0.05, bevel=0.08)


def boat(t):
    t.board([(-0.62, 0.34), (-0.4, 0.04), (0.4, 0.04), (0.66, 0.38), (0.4, 0.24), (-0.4, 0.24)], (104, 78, 58), high=0.16, bevel=0.1), t.bar((-0.05, 0.2), (0.02, 0.9), 0.025, 0.015, (104, 78, 58))


def heap(t):
    for i in range(9):
        t.blob(t.rng.uniform(-0.45, 0.45), t.rng.uniform(0.1, 0.45), 0.15, shaded((190, 168, 138), 0.2, t.rng))


def stakes(t):
    for i in range(5):
        t.bar((-0.5 + i * 0.22, 0), (-0.36 + i * 0.24, 0.72), 0.045, 0.006, shaded((118, 90, 68), 0.15, t.rng), z=i * 0.1)
    t.bar((-0.5, 0.25), (0.55, 0.3), 0.035, 0.035, (98, 74, 58), z=0.6)


def cart(t):
    t.board([(-0.5, 0.26), (-0.56, 0.52), (0.5, 0.52), (0.42, 0.26)], (116, 86, 62), high=0.12), t.bar((0.45, 0.35), (0.8, 0.08), 0.025, 0.02, (116, 86, 62))
    for u in (-0.25, 0.22):
        x, y = t.at(u, 0.18)
        t.coloured(lambda: t.ring(x, y, t.n * 0.15, t.n * 0.035, CANDY, 2), (80, 60, 48))


def cross(t):
    t.bar((0, 0), (0.04, 0.9), 0.045, 0.035, (150, 146, 156)), t.bar((-0.2, 0.62), (0.26, 0.66), 0.035, 0.035, (150, 146, 156), 0.2)


def saint(t):
    t.board([(-0.2, 0), (-0.2, 0.14), (0.2, 0.14), (0.2, 0)], (120, 116, 122)), t.board([(-0.16, 0.12), (-0.1, 0.66), (0.1, 0.66), (0.16, 0.12)], (146, 142, 148), high=0.14, bevel=0.12), t.blob(0, 0.74, 0.1, (150, 146, 152), 0.06)
    for s in (-1, 1):
        t.bar((s * 0.1, 0.56), (s * 0.02, 0.42), 0.035, 0.03, (146, 142, 148), z=0.18 * t.n)


def web(t):
    for s in (-1, 1):
        t.bar((s * 0.4, 0), (s * 0.34, 0.95), 0.035, 0.015, (92, 82, 84))
    for i in range(7):
        t.bar((-0.37, 0.1 + i * 0.13), (0.37, 0.9 - i * 0.12), 0.009, 0.009, (206, 204, 214), z=0.2)
    for r in (0.12, 0.22, 0.32):
        x, y = t.at(0, 0.5)
        t.coloured(lambda: t.ring(x, y, t.n * r, t.n * 0.008, CANDY, 0.3), (206, 204, 214))


WALL, ROOF, LAMP = (122, 112, 116), (74, 46, 58), (255, 168, 74)


def turret(t, u, foot, wide, high, roof=0.5, z=0.0, windows=2, top="point"):
    """A tower of stone: u its middle, all in parts of the height."""
    w = wide / 2
    t.board([(u - w, foot), (u - w, foot + high), (u + w, foot + high), (u + w, foot)], shaded(WALL, 0.08, t.rng), z=z * t.n, high=wide * 0.55, bevel=w)
    for i in range(3):
        t.bar((u - w, foot + high * (0.25 + 0.25 * i)), (u + w, foot + high * (0.25 + 0.25 * i)), 0.004, 0.004, shaded((92, 84, 90), 0.1, t.rng), z=(z + wide * 0.56) * t.n)
    if top == "point":
        t.board([(u - w * 1.3, foot + high - 0.01), (u, foot + high + roof), (u + w * 1.3, foot + high - 0.01)], ROOF, z=(z + 0.03) * t.n, high=wide * 0.6, bevel=w)
        t.bar((u, foot + high + roof - 0.01), (u, foot + high + roof + 0.04), 0.005, 0.003, (190, 180, 190), z=(z + 0.1) * t.n)
    else:
        for i in range(4):
            a = u - w * 1.15 + i * w * 0.66
            t.board([(a, foot + high - 0.005), (a, foot + high + wide * 0.22), (a + w * 0.36, foot + high + wide * 0.22), (a + w * 0.36, foot + high - 0.005)], WALL, z=(z + 0.02) * t.n, high=wide * 0.5, bevel=0.01)
    for i in range(windows):
        v = foot + high * (0.9 - 0.34 * i)
        t.board([(u - wide * 0.09, v - wide * 0.28), (u - wide * 0.09, v - wide * 0.05), (u, v + wide * 0.07), (u + wide * 0.09, v - wide * 0.05), (u + wide * 0.09, v - wide * 0.28)], LAMP, z=(z + wide * 0.6) * t.n, high=0.01)


def tower(t):
    turret(t, 0, 0, 0.34, 0.56, 0.36, windows=1, top="point" if t.seed % 200 else "flat")


def gate(t):
    """Two towers, the gate between them, and somebody hanging over it."""
    t.board([(-0.28, 0), (-0.28, 0.46), (0.28, 0.46), (0.28, 0)], (104, 94, 98), high=0.06)
    t.board([(-0.15, 0), (-0.15, 0.2), (0, 0.33), (0.15, 0.2), (0.15, 0)], (20, 14, 20), z=0.07 * t.n, high=0.01)
    for i in range(4):
        t.bar((-0.11 + i * 0.073, 0.02), (-0.11 + i * 0.073, 0.26), 0.006, 0.006, (120, 104, 96), z=0.1 * t.n)
    for s in (-1, 1):
        turret(t, s * 0.34, 0, 0.24, 0.56, 0.3, 0.06, 2, "flat" if s > 0 else "point")
    t.bar((0, 0.46), (0, 0.38), 0.006, 0.006, (160, 140, 110), z=0.2 * t.n), t.blob(0, 0.36, 0.024, (190, 170, 140), 0.1)


def keep(t):
    """The castle: towers behind towers, and light in the highest window."""
    for u, foot, wide, high, roof, z in ((-0.26, 0.14, 0.13, 0.40, 0.17, 0), (0.28, 0.12, 0.15, 0.36, 0.18, 0), (0.06, 0.2, 0.17, 0.46, 0.24, 0.02), (-0.10, 0.1, 0.15, 0.38, 0.17, 0.06)):
        turret(t, u, foot, wide, high, roof, z, 2)
    t.board([(-0.40, 0), (-0.40, 0.2), (0.42, 0.2), (0.42, 0)], (108, 98, 102), z=0.12 * t.n, high=0.07, bevel=0.03)
    for i in range(11):
        t.board([(-0.40 + i * 0.077, 0.19), (-0.40 + i * 0.077, 0.225), (-0.365 + i * 0.077, 0.225), (-0.365 + i * 0.077, 0.19)], (120, 110, 114), z=0.13 * t.n, high=0.06, bevel=0.01)
    for u, wide, high in ((-0.42, 0.15, 0.27), (0.43, 0.15, 0.25), (0.17, 0.14, 0.24), (-0.15, 0.13, 0.25)):
        turret(t, u, 0, wide, high, 0.15, 0.16, 1)
    t.board([(-0.05, 0), (-0.05, 0.08), (0.01, 0.14), (0.07, 0.08), (0.07, 0)], (24, 14, 20), z=0.2 * t.n, high=0.01)


def altar(t):
    """A nave with a red window, and the thorns that grow out of its roof."""
    for s in (-1, 1):
        turret(t, s * 0.30, 0, 0.14, 0.44, 0.2, 0.05, 1)
    t.board([(-0.24, 0), (-0.24, 0.4), (0, 0.72), (0.24, 0.4), (0.24, 0)], (114, 96, 102), z=0.03 * t.n, high=0.12, bevel=0.05)
    x, y = t.at(0, 0.38)
    t.coloured(lambda: t.ball(x, y, t.n * 0.115, z=t.n * 0.14, rz=t.n * 0.02, mat=CANDY), (226, 36, 40))
    t.coloured(lambda: t.ring(x, y, t.n * 0.12, t.n * 0.014, CANDY, t.n * 0.15), (150, 138, 146))
    for a in range(0, 180, 30):
        c, s = math.cos(math.radians(a)) * 0.11, math.sin(math.radians(a)) * 0.11
        t.bar((-c, 0.38 - s), (c, 0.38 + s), 0.006, 0.006, (60, 30, 40), z=0.17 * t.n)
    t.board([(-0.06, 0), (-0.06, 0.12), (0, 0.19), (0.06, 0.12), (0.06, 0)], (24, 10, 16), z=0.16 * t.n, high=0.01)
    for s in (-1, 1):
        t.bar((s * 0.03, 0.68), (s * 0.20, 0.92), 0.018, 0.004, (70, 34, 44), z=0.1 * t.n), t.bar((s * 0.11, 0.8), (s * 0.08, 0.97), 0.01, 0.003, (70, 34, 44), z=0.1 * t.n)


@lru_cache(None)
def pictures(k):
    out = {}
    for kind, size in SIZES.items():
        draw = globals().get(kind)
        if not draw:
            continue
        few = 9 if kind in ("pine", "red", "bare") else 5 if kind in ("burnt", "juniper", "willow") else 3
        out[kind] = [finish(draw, size, k, 100 * i + len(kind)) for i in range(few)]
    return out


def finish(draw, size, k, seed):
    """Light from the upper left, a dark line around it, and a shadow on the ground to the lower right."""
    t = Thing(size, k, seed)
    draw(t)
    there = t.z > rl.NOTHING / 2
    h = np.where(there, t.z, 0)
    gy, gx = np.gradient(h * t.k)
    n = np.sqrt(1 + gx * gx + gy * gy)
    light = np.clip((0.55 * gx + 0.62 * gy + 0.5) / n, 0, 1.2)
    side = np.clip((-0.6 * gx - 0.2 * gy) / n, 0, 1)
    colour = t.tint * 255 * (0.34 + 1.20 * light)[..., None] + side[..., None] * np.array((26, 16, 40), np.float32)
    solid = there.astype(np.float32)
    ink = np.clip(rl.blur(solid, 0.16 * t.k) * 2.4, 0, 1)
    x, y = (np.arange(s, dtype=np.float32) for s in t.z.shape[::-1])
    x, y = np.meshgrid((x / t.k - t.cx) / size, (y / t.k - t.cy) / size)
    shadow = 0.62 * rl.smooth(1, 0.25, np.hypot((x - 0.16) / 0.48, (y + 0.02) / 0.15))
    alpha = np.maximum(ink, shadow * (1 - ink))
    rgb = colour * solid[..., None] + np.array((9, 9, 14), np.float32) * (alpha - solid * ink)[..., None].clip(0)
    edge = np.clip(ink - rl.blur(solid, 0.2 * t.k) * solid, 0, 1)
    full = np.dstack([rgb, alpha, edge])
    a, b = (s // 2 * 2 for s in full.shape[:2])
    return full[:a, :b].reshape(a // 2, 2, b // 2, 2, 5).mean((1, 3)).astype(np.float32)


def scaled(picture, by):
    h, w = (max(4, round(s * by)) for s in picture.shape[:2])
    return np.dstack([np.asarray(Image.fromarray(picture[..., c], "F").resize((w, h), Image.Resampling.BILINEAR)) for c in range(5)])
