"""Draws the map of biome 1, its markers, and a mock-up of the map screen.

    python Tools/UI/make_map.py

Writes Content/UI/map_biome1.png and map_markers.png, which SRPGMapScreen loads at run time, and Tools/UI/preview/map.png.
The picture holds only the land. Areas and roads are drawn by the game from MapX, MapY and OpensAfter of Zones.json, so the
landscape below is painted for the places of SAMPLE. One unit is one art pixel: 2 screen pixels at 1080p, 3 at 1440p, 4 at 4K.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import font  # noqa: E402
import pixel as px  # noqa: E402
from pixel import Art, box, circle, ellipse, noise, polygon, polyline, segment  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "Content" / "UI"
PREVIEW = REPO / "Tools" / "UI" / "preview"

W, H = 832, 468  # fits the 853 by 480 art pixels of 1440p
CELL = 48  # of one marker

INK = (38, 20, 16)
FADED = (84, 54, 36)
BLOOD = (112, 14, 16)
FRESH = (154, 24, 20)
STONE = (128, 112, 100)
SHADE = (88, 72, 68)
WOOD = (98, 62, 36)
BONE = (214, 196, 150)
VELLUM = np.array([[74, 46, 30], [104, 72, 44], [128, 94, 58], [146, 112, 70], [160, 126, 80], [172, 138, 90], [184, 151, 100]], float)

# Where the areas are meant to be, 0 to 1: the landscape is painted around these.
PLACES = {"Blackwood": (0.13, 0.76), "RedFord": (0.34, 0.54), "GallowsGate": (0.53, 0.66), "Courtyard": (0.665, 0.40),
          "BloodAltar": (0.84, 0.22)}


def bayer(h, w):
    return np.tile(px.BAYER + 0.47, (h // 4 + 1, w // 4 + 1))[:h, :w]


class Sheet:
    """Parchment with hard-edged ink on it. Shapes are distance fields of pixel.py, worked out in a window around them."""

    def __init__(self):
        y, x = np.mgrid[0:H, 0:W].astype(float)
        self.X, self.Y = x + 0.5, y + 0.5
        self.dither = bayer(H, W)
        self.rng = np.random.default_rng(13)
        n = 0.6 * noise(self.X, self.Y, 2, 190, 4) + 0.4 * noise(self.X, self.Y, 5, 23, 3)
        index = np.clip(np.floor((n - 0.22) / 0.56 * 4 + 2 + self.dither - 0.5), 1, len(VELLUM) - 1).astype(int)
        self.rgb = VELLUM[index]

    def window(self, x0, y0, x1, y1):
        x0, y0 = max(int(x0), 0), max(int(y0), 0)
        x1, y1 = min(int(x1) + 1, W), min(int(y1) + 1, H)
        where = (slice(y0, max(y1, y0)), slice(x0, max(x1, x0)))
        return self.X[where], self.Y[where], where

    def put(self, where, mask, colour, alpha=1.0):
        part = self.rgb[where]
        part[mask] += (np.array(colour, float) - part[mask]) * alpha

    def line(self, points, colour=INK, r=0.6, alpha=1.0, r2=None, shake=0.0):
        points = [(x + self.rng.uniform(-shake, shake), y + self.rng.uniform(-shake, shake)) for x, y in points]
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        m = max(r, r2 or r) + 2
        X, Y, where = self.window(min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m)
        if X.size:
            self.put(where, polyline(X, Y, points, r, r2) < 0.15, colour, alpha)

    def shape(self, points, fill=None, edge=INK, alpha=1.0, r=0.6):
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        X, Y, where = self.window(min(xs) - 2, min(ys) - 2, max(xs) + 2, max(ys) + 2)
        if fill is not None and X.size:
            self.put(where, polygon(X, Y, points) < 0, fill, alpha)
        if edge is not None:
            self.line(points + points[:1], edge, r)

    def rect(self, x0, y0, x1, y1, fill, edge=INK):
        self.shape([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, edge)

    def disc(self, x, y, r, colour, alpha=1.0, rx=None):
        rx = rx or r
        X, Y, where = self.window(x - rx - 1, y - r - 1, x + rx + 1, y + r + 1)
        if X.size:
            self.put(where, ellipse(X, Y, x, y, rx, r) < 0, colour, alpha)

    def wash(self, x, y, rx, ry, colour, strength, seed):
        """A dithered stain of paint with a ragged rim."""
        d = np.hypot((self.X - x) / rx, (self.Y - y) / ry) + (noise(self.X, self.Y, seed, 34, 4) - 0.5) * 1.3
        cover = np.clip((1.05 - d) * 2.2, 0, 1) * strength
        self.put((slice(None), slice(None)), cover > self.dither * 0.45 + 0.04, colour, 0.34)


def river_points():
    course = [(322, -12), (352, 62), (352, 116), (304, 172), (281, 232), (288, 292), (338, 336), (392, 388), (404, 482)]
    return [tuple(p) for a, b in zip(course, course[1:]) for p in np.linspace(a, b, 7)[:-1]] + [course[-1]]


def river(s):
    points = river_points()
    X, Y = s.X, s.Y
    wobble = (noise(X, Y, 21, 17, 3) - 0.5) * 9
    d = polyline(X, Y, points, 12.0) + wobble
    all_ = (slice(None), slice(None))
    s.put(all_, (d < 9) & (d >= 2.2) & (s.dither < 0.55 - d * 0.05), (108, 38, 26), 0.55)
    s.put(all_, d < 2.2, INK)
    s.put(all_, d < 0.6, BLOOD)
    s.put(all_, (d < -3) & (s.dither < np.clip(-d / 12, 0, 1)), (78, 6, 12))
    s.put(all_, (d < -1.5) & (np.abs(noise(X * 2.2, Y * 0.6, 9, 14, 2) - 0.5) < 0.022), (184, 52, 36))


def pine(s, x, y, size, colour):
    half = size * 0.42
    tiers = [(x, y - size)]
    for i in (1, 2, 3):
        t = i / 3
        tiers += [(x + half * t, y - size * (1 - t * 0.82)), (x + half * t * 0.45, y - size * (1 - t * 0.82))]
    left = [(2 * x - u, v) for u, v in reversed(tiers[1:])]
    s.shape(tiers[:-1] + [(x + 0.6, y - size * 0.18), (x - 0.6, y - size * 0.18)] + left[1:], colour, INK, r=0.55)
    s.line([(x, y - size * 0.18), (x, y + 2)], INK, 0.8)
    s.line([(x + 1, y - size * 0.75), (x + half * 0.55, y - size * 0.25)], INK, 0.3, 0.55)


def red_tree(s, x, y, size, colour):
    r = size * 0.36
    s.line([(x, y), (x, y - size * 0.45)], INK, 1.0)
    blobs = [(x - r * 0.7, y - size * 0.55, r * 0.75), (x + r * 0.7, y - size * 0.58, r * 0.72), (x, y - size * 0.8, r)]
    for k in range(5):  # thorns through the leaves
        a = -np.pi * (k + 0.5) / 5 + s.rng.uniform(-0.25, 0.25)
        s.line([(x, y - size * 0.62), (x + np.cos(a) * r * 2.1, y - size * 0.62 + np.sin(a) * r * 1.9)], INK, 0.4)
    for u, v, k in blobs:
        s.disc(u, v, k + 1.1, INK)
    for u, v, k in blobs:
        s.disc(u, v, k, colour)
    for u, v, k in blobs:
        s.disc(u - k * 0.3, v - k * 0.35, k * 0.34, (176, 52, 34), 0.7)


def dead_tree(s, x, y, size, rng):
    def grow(a, b, angle, length, r, depth):
        e = (a + np.cos(angle) * length, b + np.sin(angle) * length)
        s.line([(a, b), e], INK, r, r2=r * 0.6)
        if depth:
            for turn in (-1, 1):
                grow(*e, angle + turn * rng.uniform(0.3, 0.85), length * rng.uniform(0.62, 0.8), r * 0.6, depth - 1)

    grow(x, y, -np.pi / 2 + rng.uniform(-0.15, 0.15), size * 0.46, size * 0.07, 3)


def clear_of(x, y, spots):
    return all(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 1 for cx, cy, rx, ry in spots)


def node(name):
    u, v = PLACES[name]
    return u * W, v * H


def forest(s):
    rng = np.random.default_rng(4)
    keep = [(*node(n), 34, 26) for n in PLACES] + [(node(n)[0], node(n)[1] + 30, 76, 20) for n in PLACES]
    keep += [(x, y, 24, 24) for x, y in river_points()]
    keep += [(62, 318, 46, 34), (214, 214, 44, 32), (331, 326, 36, 24), (416, 236, 46, 44), (452, 404, 52, 30), (112, 392, 30, 18)]
    woods = []
    for gy in range(0, 30):
        for gx in range(0, 34):
            x, y = 14 + gx * 17 + rng.uniform(-10, 10) + (gy % 2) * 8, 40 + gy * 15 + rng.uniform(-9, 9)
            lower_left = ((x - 120) / 250) ** 2 + ((y - 385) / 165) ** 2
            bank = ((x - 235) / 120) ** 2 + ((y - 120) / 100) ** 2
            strip = ((x - 205) / 120) ** 2 + ((y - 420) / 90) ** 2
            density = max(1.05 - lower_left, 0.8 - bank, 0.85 - strip)
            if x < 488 and y < H - 16 and x > 18 and density > rng.uniform(0.05, 0.7) and clear_of(x, y, keep):
                woods.append((x, y))
    for x, y in sorted(woods, key=lambda p: p[1]):
        size = rng.uniform(10, 23)
        thicket = ((x - 215) / 135) ** 2 + ((y - 268) / 105) ** 2 < 1 or ((x - 250) / 110) ** 2 + ((y - 130) / 90) ** 2 < 1
        roll = rng.random()
        if roll < 0.14:
            dead_tree(s, x, y, size * 1.1, rng)
        elif thicket or roll > 0.9:
            red_tree(s, x, y, size, (126, 30, 24) if rng.random() < 0.6 else (96, 22, 24))
        else:
            pine(s, x, y, size, (72, 62, 40) if rng.random() < 0.5 else (90, 72, 44))


def tent(s, x, y, k, burnt):
    s.shape([(x - 12 * k, y), (x, y - 14 * k), (x + 12 * k, y)], (66, 48, 40) if burnt else (170, 140, 96))
    s.shape([(x - 3 * k, y), (x, y - 8 * k), (x + 3 * k, y)], INK)
    s.line([(x, y - 14 * k), (x + 3 * k, y - 19 * k)], INK)
    for i in range(3):
        u = x - 6 * k + i * 6 * k
        s.line([(u, y - 14 * k), (u + 3, y - 20 * k), (u + 1, y - 25 * k), (u + 4, y - 30 * k)], FADED, 0.3, 0.65, shake=1.2)


def camp(s):
    tent(s, 44, 320, 1.0, True)
    tent(s, 74, 306, 0.8, True)
    tent(s, 80, 332, 0.9, False)
    for dx in (-5, 0, 5):
        s.line([(58 + dx, 338), (58 - dx, 343)], INK, 0.9)
    s.shape([(54, 340), (56, 331), (58, 336), (61, 328), (63, 340)], FRESH)
    for x0, y0 in ((100, 396), (124, 390)):  # carts left on the road
        s.rect(x0, y0, x0 + 14, y0 + 6, WOOD)
        for u in (x0 + 3, x0 + 11):
            s.disc(u, y0 + 8, 3.4, INK)
            s.disc(u, y0 + 8, 1.4, BONE)


def ford(s):
    for i, (x, y) in enumerate([(254, 219), (264, 215), (275, 218), (286, 213), (297, 216), (308, 212)]):
        s.disc(x, y, 4.2, INK, rx=5.4)
        s.disc(x, y - 0.6, 3.0, STONE, rx=4.2)
    for x0, x1 in ((300, 326), (340, 364)):  # the broken bridge
        s.shape([(x0, 320 + (x0 - 300) * 0.18), (x1, 320 + (x1 - 300) * 0.18), (x1, 332 + (x1 - 300) * 0.18), (x0, 332 + (x0 - 300) * 0.18)], WOOD)
        for x in range(x0 + 4, x1, 6):
            s.line([(x, 321 + (x - 300) * 0.18), (x, 331 + (x - 300) * 0.18)], INK, 0.4)
    for a, b in (((328, 327), (335, 338)), ((337, 332), (331, 344)), ((334, 322), (341, 317))):
        s.line([a, b], WOOD, 1.3)
    s.disc(214, 214, 17, (116, 50, 34), 0.5, rx=29)
    for i in range(9):  # the stone circle
        a = i / 9 * 2 * np.pi
        x, y = 214 + np.cos(a) * 30, 214 + np.sin(a) * 18
        s.shape([(x - 3.5, y + 3), (x - 2.5, y - 7), (x + 1, y - 9), (x + 3.5, y - 5), (x + 3, y + 3)], STONE)
        s.line([(x + 1.5, y - 5), (x + 1.5, y + 2)], SHADE, 0.4)
    s.rect(205, 209, 223, 218, SHADE)
    s.line([(208, 210), (210, 217), (217, 211), (219, 221)], FRESH, 0.9)


def gallows(s):
    hill = [(372, 272), (386, 254), (404, 246), (428, 247), (444, 258), (456, 272)]
    s.shape(hill, (146, 108, 66), None)
    s.line(hill, INK)
    for i in range(7):
        s.line([(384 + i * 10, 262 + (i % 2) * 4), (380 + i * 10, 270 + (i % 2) * 4)], FADED, 0.35)
    for x, top in ((396, 214), (424, 224)):
        s.line([(x, 250), (x, top)], INK, 1.3)
        s.line([(x - 1, top), (x + 17, top)], INK, 1.2)
        s.line([(x, top + 9), (x + 8, top)], INK, 0.7)
        s.line([(x + 13, top), (x + 13, top + 10)], INK, 0.3)
        s.disc(x + 13, top + 12, 2.6, INK)
        s.shape([(x + 10, top + 15), (x + 16, top + 15), (x + 15, top + 26), (x + 11, top + 26)], INK)
    for x, y in ((434, 396), (466, 410)):  # siege wagons
        s.shape([(x - 14, y), (x - 10, y - 10), (x + 10, y - 10), (x + 14, y)], WOOD)
        s.line([(x - 8, y - 10), (x + 14, y - 22)], INK, 1.0)
        s.disc(x + 15, y - 23, 3, SHADE)
        for u in (x - 9, x + 9):
            s.disc(u, y + 3, 5, INK)
            s.disc(u, y + 3, 3, WOOD)
            s.line([(u - 3, y + 3), (u + 3, y + 3)], INK, 0.3)
            s.line([(u, y), (u, y + 6)], INK, 0.3)


def stonework(s, a, b, height=11, broken=()):
    """A stretch of wall with battlements, from a to b along its foot."""
    (x0, y0), (x1, y1) = a, b
    s.shape([(x0, y0), (x1, y1), (x1, y1 - height), (x0, y0 - height)], STONE)
    n = max(int(np.hypot(x1 - x0, y1 - y0) / 8), 1)
    for i in range(n):
        t = (i + 0.5) / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        if i in broken:
            s.shape([(x - 5, y - height - 1), (x - 1, y - height + 7), (x + 2, y - height + 2), (x + 5, y - height - 1)], (140, 108, 70), INK)
        else:
            s.rect(x - 2.5, y - height - 4, x + 2, y - height, STONE)
        s.line([(x + 3, y - height + 4), (x + 3, y - height + 7)], SHADE, 0.3)
        s.line([(x - 2, y - 4), (x + 2, y - 4)], SHADE, 0.3)


def tower(s, x, y, w=20, h=30, roof=True, ruin=False):
    s.rect(x - w / 2, y - h, x + w / 2, y, STONE)
    s.shape([(x + w * 0.18, y - h + 1), (x + w / 2 - 1, y - h + 1), (x + w / 2 - 1, y - 1), (x + w * 0.18, y - 1)], SHADE, None)
    s.rect(x - 1.5, y - h * 0.7, x + 1.5, y - h * 0.45, INK)
    if ruin:
        s.shape([(x - w / 2, y - h), (x - w / 2, y - h - 9), (x - w / 5, y - h - 3), (x, y - h - 7), (x + w / 4, y - h + 3), (x + w / 2, y - h - 2), (x + w / 2, y - h)], STONE)
    elif roof:
        s.shape([(x - w / 2 - 3, y - h), (x, y - h - w * 1.05), (x + w / 2 + 3, y - h)], (110, 32, 28))
        s.line([(x, y - h - w * 1.05), (x, y - h - w * 1.05 - 6)], INK, 0.5)
    else:
        for u in (-w / 2, -2, w / 2 - 4):
            s.rect(x + u, y - h - 5, x + u + 4, y - h, STONE)


def castle(s):
    # The crag the castle stands on.
    crag = [(492, 252), (484, 180), (498, 108), (540, 62), (600, 40), (660, 26), (744, 24), (806, 52), (816, 130), (812, 196), (776, 240),
            (700, 268), (610, 270), (540, 268)]
    s.shape(crag, (150, 118, 86), INK, 0.55, 0.9)
    for (x0, y0), (x1, y1) in zip(crag, crag[1:] + crag[:1]):
        for t in np.linspace(0.1, 0.9, 6):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            s.line([(x, y), (x + (x - 650) * 0.075, y + (y - 150) * 0.075 + 5)], FADED, 0.4, 0.8, shake=1.0)

    stonework(s, (506, 140), (550, 82))
    stonework(s, (550, 82), (640, 58))
    stonework(s, (738, 50), (798, 74))
    stonework(s, (798, 74), (800, 176))
    for x, y, kw in ((550, 86, {}), (640, 62, dict(ruin=True)), (738, 54, {}), (798, 80, {}), (508, 144, dict(roof=False))):
        tower(s, x, y, **kw)

    def house(x, y, w, h, roof=(110, 32, 28)):
        s.rect(x, y - h, x + w, y, STONE)
        s.shape([(x - 3, y - h), (x + 5, y - h - 10), (x + w - 5, y - h - 10), (x + w + 3, y - h)], roof)
        s.shape([(x + w * 0.4, y), (x + w * 0.4, y - 7), (x + w * 0.6, y - 7), (x + w * 0.6, y)], INK)

    house(590, 104, 34, 16)
    house(610, 140, 24, 12, (84, 52, 46))
    house(548, 126, 22, 12, (84, 52, 46))
    house(628, 228, 30, 13)
    house(668, 238, 24, 11, (84, 52, 46))
    house(744, 236, 26, 14)
    for x, y in ((634, 92), (646, 96), (640, 106), (653, 110), (606, 202), (618, 208)):  # graves
        s.line([(x, y - 4), (x, y + 4)], INK, 0.6)
        s.line([(x - 2.5, y - 1.5), (x + 2.5, y - 1.5)], INK, 0.6)
    for i in range(70):  # cobbles
        x, y = s.rng.uniform(530, 790), s.rng.uniform(78, 244)
        if clear_of(x, y, [(*node("BloodAltar"), 66, 48), (*node("Courtyard"), 70, 44)]):
            s.line([(x - 2, y), (x + 2, y)], FADED, 0.3, 0.7)
    splatter(s, 676, 196, 5, 29, 2)

    # Keep and chapel.
    s.rect(736, 138, 784, 180, STONE)
    s.shape([(732, 138), (760, 116), (788, 138)], (110, 32, 28))
    for x in (744, 758, 772):
        s.shape([(x, 164), (x, 152), (x + 3, 147), (x + 6, 152), (x + 6, 164)], INK)
    tower(s, 792, 184, 18, 52)

    # The altar: stairs up to it, and circles that the monk could not stop drawing.
    ax, ay = node("BloodAltar")
    s.disc(ax, ay, 34, (150, 34, 24), 0.35, rx=44)
    for i in range(5):
        s.line([(ax - 24 - i * 3, ay + 24 + i * 5), (ax - 4 - i * 3, ay + 28 + i * 5)], INK, 0.8)
    for k in range(4):
        a = np.linspace(k * 1.7, k * 1.7 + 2 * np.pi * 0.93, 34)
        r = 29 + k * 2.4
        s.line([(ax + np.cos(t) * r * 1.3 + s.rng.uniform(-1.4, 1.4), ay + np.sin(t) * r * 0.86 + s.rng.uniform(-1.4, 1.4)) for t in a],
               BLOOD, 0.45, 0.85)
    for i in range(16):
        a = i / 16 * 2 * np.pi + 0.1
        r = 46 + (i % 3) * 6
        s.line([(ax + np.cos(a) * r * 1.15, ay + np.sin(a) * r * 0.75), (ax + np.cos(a) * (r + 9) * 1.15, ay + np.sin(a) * (r + 9) * 0.75)], BLOOD, 0.5, 0.8)

    # The courtyard: a paved square in front of the keep.
    cx, cy = node("Courtyard")
    yard = [(cx - 46, cy - 16), (cx + 40, cy - 24), (cx + 56, cy + 14), (cx - 34, cy + 26)]
    s.shape(yard, (142, 118, 96), INK, 0.8)
    for gy in range(-3, 4):
        for gx in range(-5, 6):
            x, y = cx + gx * 9 + (gy % 2) * 4 + gy, cy + gy * 6 - gx
            if (gx / 5.4) ** 2 + (gy / 3.4) ** 2 < 1:
                s.line([(x - 2, y), (x + 2, y - 0.4)], SHADE, 0.4)
    for x, y in ((cx - 46, cy - 16), (cx + 52, cy + 14)):
        s.line([(x, y), (x, y - 12)], INK, 0.9)
        s.shape([(x - 3, y - 12), (x - 1, y - 19), (x + 1, y - 15), (x + 3, y - 18), (x + 3, y - 12)], FRESH)

    # Front wall with the ruined gatehouse, the outer wall below it.
    stonework(s, (514, 250), (596, 262), 13)
    stonework(s, (640, 264), (722, 252), 13, broken=(5,))
    stonework(s, (722, 252), (790, 212), 13)
    tower(s, 514, 252, 22, 34, ruin=True)
    tower(s, 722, 254)
    tower(s, 790, 214)
    stonework(s, (500, 466), (486, 396), 14, broken=(2,))
    stonework(s, (486, 396), (482, 336), 14, broken=(4,))
    tower(s, 487, 398, 18, 30, roof=False)
    # The gate that the third area is named for.
    tower(s, 490, 316, 18, 40, ruin=True)
    tower(s, 530, 318, 18, 46)
    s.shape([(499, 316), (499, 292), (504, 285), (516, 285), (521, 292), (521, 316)], INK)
    for x in (503, 509, 515):
        s.line([(x, 288), (x, 308)], STONE, 0.5)
    s.line([(500, 297), (520, 297)], STONE, 0.5)


def scribble(s, x, y, length, rng, colour=INK, alpha=0.85):
    """A line of writing that nobody can read any more."""
    u = x
    while u < x + length:
        for _ in range(rng.integers(2, 7)):
            if u > x + length:
                return
            v = y + rng.uniform(-0.6, 0.6)
            pts = [(u + rng.integers(0, 3), v + rng.integers(0, 6)) for _ in range(rng.integers(3, 5))]
            s.line(pts, colour, 0.45, alpha)
            u += 4
        u += 4


def skull(s, x, y, k):
    s.disc(x, y, 5 * k + 1, INK)
    s.rect(x - 3 * k, y + 2 * k, x + 3 * k, y + 8 * k, BONE)
    s.disc(x, y, 5 * k, BONE)
    for dx in (-2.2, 2.2):
        s.disc(x + dx * k, y + 0.6 * k, 1.6 * k, INK)
    for dx in (-1.5, 0, 1.5):
        s.line([(x + dx * k, y + 5.5 * k), (x + dx * k, y + 8 * k)], INK, 0.3)


def splatter(s, x, y, r, seed, drips=3, colour=BLOOD):
    rng = np.random.default_rng(seed)
    X, Y, where = s.window(x - r * 2, y - r * 2, x + r * 2, y + r * 2)
    d = np.hypot(X - x, Y - y) - r * (0.55 + 0.9 * noise(X, Y, seed, r * 0.45, 3))
    s.put(where, d < 0, colour, 0.86)
    s.put(where, (d < 0) & (d > -1.6), (74, 8, 10), 0.8)
    for _ in range(int(r * 1.6)):
        a, far = rng.uniform(0, 2 * np.pi), r * rng.uniform(0.9, 2.6)
        k = rng.uniform(0.6, 2.4) * (1 - far / (r * 3.4))
        s.disc(x + np.cos(a) * far, y + np.sin(a) * far, k, colour, 0.85)
        if k > 1.2:
            s.line([(x + np.cos(a) * far, y + np.sin(a) * far), (x + np.cos(a) * r, y + np.sin(a) * r)], colour, 0.3, 0.7, r2=0.8)
    for i in range(drips):
        u = x + rng.uniform(-r * 0.6, r * 0.6)
        end = y + r + rng.uniform(r * 0.5, r * 2.2)
        s.line([(u, y), (u + rng.uniform(-1, 1), end)], colour, 1.5, 0.85, r2=0.6)
        s.disc(u, end, 1.8, colour, 0.9)


def handprint(s, x, y, angle):
    c, a = np.cos(angle), np.sin(angle)
    turn = lambda u, v: (x + u * c - v * a, y + u * a + v * c)
    X, Y, where = s.window(x - 40, y - 40, x + 40, y + 40)
    d = ellipse(X, Y, *turn(0, 6), 11, 13, angle)
    for u, v, bend in ((-10, -16, -0.25), (-3.5, -21, -0.08), (3.5, -20, 0.08), (10, -14, 0.25)):
        d = np.minimum(d, segment(X, Y, turn(u * 0.7, -2), turn(u, v), 3.2, 2.6))
    d = np.minimum(d, segment(X, Y, turn(-8, 9), turn(-19, -1), 3.6, 2.6))
    worn = noise(X, Y, 31, 4, 3)
    s.put(where, (d < 0) & (worn > 0.36), BLOOD, 0.7)


def madness(s):
    rng = np.random.default_rng(11)
    for x, y, n in ((34, 30, 128), (34, 40, 108), (34, 50, 132), (38, 60, 70), (556, 436, 0), (668, 12 + 4, 96)):
        scribble(s, x, y, n, rng)
    for x, y, n in ((190, 444, 108), (190, 454, 84), (22, 140, 62), (22, 150, 74), (22, 160, 48), (536, 424, 74), (540, 434, 52)):
        scribble(s, x, y, n, rng, BLOOD if y > 440 else INK)
    # An eye that watches the road.
    ex, ey = 108, 128
    for lid in (-1, 1):
        s.line([(ex - 26, ey), (ex - 12, ey + lid * 10), (ex, ey + lid * 12), (ex + 12, ey + lid * 10), (ex + 26, ey)], INK, 0.7, shake=0.8)
    s.disc(ex, ey, 7.5, INK)
    s.disc(ex, ey, 6, FRESH)
    s.disc(ex, ey, 2.6, INK)
    for i in range(11):
        a = np.pi + i / 10 * np.pi
        s.line([(ex + np.cos(a) * 24, ey + np.sin(a) * 15), (ex + np.cos(a) * 33, ey + np.sin(a) * 23)], INK, 0.35, shake=1.0)
    for x, y, k in ((376, 150, 1.0), (392, 160, 0.8), (246, 388, 0.9)):
        skull(s, x, y, k)
    for x, y in ((180, 76), (192, 92), (440, 196), (456, 186), (630, 300), (188, 416)):
        s.line([(x, y - 6), (x, y + 8)], INK, 0.8, shake=0.8)
        s.line([(x - 4, y - 2), (x + 4, y - 2)], INK, 0.8, shake=0.8)
    for x, y in ((398, 84), (586, 322)):  # someone counted something
        for i in range(4):
            s.line([(x + i * 4, y), (x + i * 4 - 1, y + 12)], BLOOD, 0.5, shake=0.6)
        s.line([(x - 3, y + 9), (x + 15, y + 3)], BLOOD, 0.5)
    for x, y, size in ((398, 172, 24), (414, 158, 17), (458, 120, 21), (442, 92, 14), (470, 164, 15), (386, 116, 13)):
        dead_tree(s, x, y, size, rng)
    for x, y, n in ((398, 48, 76), (398, 58, 58), (404, 68, 66)):
        scribble(s, x, y, n, rng)
    for x, y in ((370, 190), (456, 130), (420, 112), (480, 92), (366, 70)):
        for dx in (-4, 0, 4):
            s.line([(x + dx * 0.6, y), (x + dx, y - 4 - (dx == 0) * 2)], FADED, 0.3, 0.8)
    splatter(s, 800, 30, 15, 3, 4)
    splatter(s, 30, 436, 17, 8, 1)
    splatter(s, 372, 420, 6, 12, 1)
    splatter(s, 214, 62, 4, 15, 2)
    splatter(s, 590, 374, 11, 23, 3, (96, 16, 16))
    handprint(s, 56, 206, -0.5)


def age(s):
    """Folds, water stains and the burnt, torn rim. Returns the cover of the sheet."""
    X, Y, all_ = s.X, s.Y, (slice(None), slice(None))
    for x, y, rx, ry, seed in ((150, 90, 110, 74, 41), (660, 370, 140, 96, 43), (420, 20, 90, 60, 47)):
        d = np.hypot((X - x) / rx, (Y - y) / ry) + (noise(X, Y, seed, 30, 4) - 0.5) * 0.7
        s.put(all_, (d < 1) & (s.dither < 0.5), (112, 74, 40), 0.22)
        s.put(all_, np.abs(d - 1) < 0.022, (90, 56, 32), 0.5)
    for axis, at in ((X, W * 0.5), (Y, H * 0.52)):
        s.put(all_, np.abs(axis - at) < 0.6, (86, 56, 34), 0.45)
        s.put(all_, np.abs(axis - at - 1.2) < 0.6, (214, 186, 134), 0.3)
    rim = np.minimum.reduce([X, Y, W - X, H - Y])
    tear = 2 + 11 * np.clip(noise(X, Y, 7, 26, 4) - 0.18, 0, 1) + 3 * noise(X, Y, 9, 5, 2)
    d = rim - tear
    for x, y, r in ((0, 120, 17), (W, 300, 21), (250, H, 14), (560, 0, 11)):  # bites out of the edge
        d = np.minimum(d, circle(X, Y, x, y, r) - 6 * (noise(X, Y, 19, 7, 3) - 0.5))
    burn = np.clip(1 - d / 26, 0, 1)
    s.put(all_, burn * 1.05 > s.dither + 0.04, (58, 32, 20), 0.55)
    s.put(all_, burn * 1.5 - 0.65 > s.dither, (36, 18, 12), 0.6)
    s.put(all_, d < 2.4, (22, 11, 10))
    return d > 0


def picture():
    s = Sheet()
    s.wash(110, 390, 250, 165, (84, 70, 36), 0.85, 1)
    s.wash(222, 258, 140, 104, (122, 38, 26), 0.8, 2)
    s.wash(252, 128, 116, 92, (122, 38, 26), 0.6, 3)
    s.wash(318, 280, 76, 170, (90, 50, 34), 0.7, 4)
    s.wash(440, 330, 110, 110, (104, 80, 54), 0.5, 5)
    s.wash(660, 150, 200, 150, (92, 72, 76), 0.8, 6)
    river(s)
    forest(s)
    camp(s)
    ford(s)
    gallows(s)
    castle(s)
    madness(s)
    cover = age(s)
    flat = Image.fromarray(np.uint8(np.clip(s.rgb, 0, 255) + 0.5)).quantize(64, dither=Image.Dither.NONE).convert("RGB")
    out = np.zeros((H, W, 4), np.uint8)
    out[..., :3] = np.asarray(flat)
    out[..., 3] = 255
    out[~cover] = 0
    return out


# --- markers ----------------------------------------------------------------------------------------------------------

def seal(rim_ramp, face_ramp, face, seed):
    """A blot of wax in a metal ring, 34 across, in the middle of a cell."""
    a = Art(CELL)
    c = CELL / 2
    wax = circle(a.X, a.Y, c, c, 17) - 2.6 * (noise(a.X, a.Y, seed, 7, 2) - 0.5)
    a.put(wax - 1.2, "dark", 0.0)
    a.solid(wax, "blood" if face_ramp == "blood" else "iron", 4, 0.3, 0.5)
    ring = circle(a.X, a.Y, c, c, 13.6)
    a.put(ring - 0.8, "dark", 0.0)
    a.solid(ring, rim_ramp, 2.6, 0.62, 0.9)
    inner = circle(a.X, a.Y, c, c, 10.4)
    a.put(inner - 0.8, "dark", 0.1)
    a.solid(inner, face_ramp, 6, face, 0.4)
    return a


def marker_cleared():
    """Struck out by the monk."""
    a = seal("gold", "bone", 0.62, 4)
    c = CELL / 2
    skull_ = np.minimum(circle(a.X, a.Y, c, c - 1.4, 5.4), box(a.X, a.Y, c - 3, c + 1, c + 3, c + 6.6, 1))
    a.put(skull_ - 1, "bone", 0.12)
    a.put(skull_, "bone", 0.92)
    for dx in (-2.4, 2.4):
        a.put(circle(a.X, a.Y, c + dx, c - 0.8, 1.7), "dark", 0.1)
    for from_, to in (((c - 13, c - 12), (c + 14, c + 13)), ((c + 12, c - 13), (c - 13, c + 12))):
        stroke = segment(a.X, a.Y, from_, to, 2.2, 1.0)
        a.put(stroke - 1, "gore", 0.05)
        a.put(stroke, "gore", 0.8)
    return a.resolve(0.3, outline=True)


def marker_open():
    a = seal("gold", "blood", 0.62, 6)
    c = CELL / 2
    drop = np.minimum(circle(a.X, a.Y, c, c + 2.2, 4.6), polygon(a.X, a.Y, [(c - 4.2, c + 0.4), (c, c - 8), (c + 4.2, c + 0.4)]))
    a.put(drop - 1.1, "blood", 0.05)
    a.put(drop, "ember", 0.72)
    a.put(circle(a.X, a.Y, c - 1.6, c + 1.4, 1.4), "ember", 0.98)
    return a.resolve(0.3, outline=True)


def marker_locked():
    a = seal("iron", "dark", 0.45, 9)
    c = CELL / 2
    shackle = np.maximum(np.abs(ellipse(a.X, a.Y, c, c - 2, 4.4, 5.4)) - 1.1, a.Y - c)
    a.put(shackle - 0.9, "dark", 0.0)
    a.put(shackle, "steel", 0.6)
    body = box(a.X, a.Y, c - 6.5, c - 1, c + 6.5, c + 7.5, 1.6)
    a.put(body - 0.9, "dark", 0.0)
    a.solid(body, "iron", 2, 0.62, 0.7)
    a.put(np.minimum(circle(a.X, a.Y, c, c + 2.4, 1.5), box(a.X, a.Y, c - 0.7, c + 3, c + 0.7, c + 5.8)), "dark", 0.0)
    return a.resolve(0.3, outline=True)


def marker_here():
    """The mage with the staff. The feet stand on row 44."""
    a = Art(CELL)
    X, Y = a.X, a.Y
    staff = segment(X, Y, (32.5, 44), (33.5, 16), 1.1)
    a.put(staff - 1, "dark", 0.0)
    a.put(staff, "wood", 0.7)
    robe = polygon(X, Y, [(15, 44), (17, 34), (19.5, 26), (24, 22), (28.5, 26), (31, 34), (33, 44), (27, 42.6), (24, 44.4), (20, 42.8)])
    a.put(robe - 1.2, "dark", 0.0)
    a.put(robe, "cloth3", 0.62 - 0.028 * (X - 24) + 0.1 * np.sin((X - 24) * 1.1))
    hood = polygon(X, Y, [(18.6, 27), (18.8, 19), (22, 14), (27, 15), (29.4, 20), (29, 27), (24, 29)])
    a.put(hood - 1.1, "dark", 0.0)
    a.put(hood, "cloth3", 0.8 - 0.03 * (X - 24))
    face = ellipse(X, Y, 24.4, 22.5, 3.2, 3.9)
    a.put(face, "dark", 0.0)
    for x in (23.2, 26.2):
        a.put(box(X, Y, x - 0.6, 21.4, x + 0.6, 22.8), "ember", 0.9)
    orb = circle(X, Y, 33.7, 13, 3.6)
    a.put(orb - 1.1, "dark", 0.0)
    a.put(orb, "frost", 0.72)
    a.put(circle(X, Y, 32.8, 12, 1.4), "frost", 0.98)
    return a.resolve(0.25, outline=True)


def marker_chosen():
    """Four gold claws around a seal."""
    out = px.blank(CELL, CELL)
    a = Art(CELL)
    c = CELL / 2
    r = np.hypot(a.X - c, a.Y - c)
    corner = (np.abs(np.abs(a.X - c) - np.abs(a.Y - c)) < 10.5)
    arc = np.abs(r - 21) - 1.4
    a.put((arc < 1.1) & corner, "dark", 0.0)
    a.put((arc < 0) & corner, "gold", 0.9)
    px.paste(out, a.resolve(0.2), 0, 0)
    return out


def marker_glow():
    """White light around a seal, for tinting."""
    out = px.blank(CELL, CELL)
    y, x = np.mgrid[0:CELL, 0:CELL] + 0.5
    r = np.hypot(x - CELL / 2, y - CELL / 2)
    for near, far, alpha in ((17, 19, 170), (19, 21, 100), (21, 23.5, 44)):
        out[(r >= near) & (r < far)] = (255, 255, 255, alpha)
    return out


def markers():
    """Cells of 48 in the order of EMarker in SRPGMapScreen.cpp."""
    return np.concatenate([marker_cleared(), marker_open(), marker_locked(), marker_here(), marker_chosen(), marker_glow()], axis=1)


# --- mock-up ----------------------------------------------------------------------------------------------------------

SAMPLE = [  # id, name, levels, opens after, text
    ("Blackwood", "The Blackwood", (1, 3), [], "The refugees made camp on the forest road. Something came out of the thorns and hung them up to dry."),
    ("RedFord", "The Red Ford", (3, 5), ["Blackwood"], "The river has run red since the bells stopped. Cross on the stones, and do not look at what moves below them."),
    ("GallowsGate", "The Gallows Gate", (5, 7), ["RedFord"], "Those who marched on the castle still hang before it. The gatekeeper counts them every night."),
    ("Courtyard", "The Red Courtyard", (7, 9), ["GallowsGate"], "The oathbroken guard the yard of their dead king. The paving drinks all it is given."),
    ("BloodAltar", "The Blood Altar", (9, 12), ["Courtyard"], "Up the stairs, past the hall that was once holy. She is weaving, and the thread is red."),
]
PANEL_W = 248  # the numbers below are those of SRPGMapScreen.cpp


class Screen:
    """The map screen as SRPGMapScreen.cpp lays it out."""

    def __init__(self, atlas, land, marks, width, height):
        self.a, self.land, self.marks = atlas, land, marks
        self.scale = max(1, min(max(int(height / 500 + 0.5), 2 if height >= 720 else 1), max(1, width // 640)))
        self.w, self.h = width // self.scale, height // self.scale
        self.c = px.blank(self.w, self.h)

    def rect(self, x, y, w, h, rgba):
        px.paste(self.c, np.full((h, w, 4), rgba, np.uint8), x, y)

    def text(self, text, x, y, cut="Bold", colour=(255, 241, 208), align="left"):
        font.write(self.c, self.a.fonts, cut, text, int(x), int(y), colour, align)

    def measure(self, text, cut="Bold"):
        return font.measure(self.a.fonts, cut, text)

    def tile(self, sprite, x, y, w, h):
        sh, sw = sprite.shape[:2]
        if w > 0 and h > 0:
            px.paste(self.c, np.tile(sprite, (h // sh + 1, w // sw + 1, 1))[:h, :w], x, y)

    def nine(self, name, x, y, w, h, b, middle=True):
        s = self.a[name]
        if middle:
            inner = s[b:-b, b:-b]
            rows = np.arange(h - 2 * b) * inner.shape[0] // max(h - 2 * b, 1)
            cols = np.arange(w - 2 * b) * inner.shape[1] // max(w - 2 * b, 1)
            px.paste(self.c, inner[rows][:, cols], x + b, y + b)
        self.tile(s[:b, b:-b], x + b, y, w - 2 * b, b)
        self.tile(s[-b:, b:-b], x + b, y + h - b, w - 2 * b, b)
        self.tile(s[b:-b, :b], x, y + b, b, h - 2 * b)
        self.tile(s[b:-b, -b:], x + w - b, y + b, b, h - 2 * b)
        for part, u, v in ((s[:b, :b], x, y), (s[:b, -b:], x + w - b, y), (s[-b:, :b], x, y + h - b), (s[-b:, -b:], x + w - b, y + h - b)):
            px.paste(self.c, part, u, v)

    def marker(self, index, cx, cy, tint=(255, 255, 255), alpha=1.0):
        px.paste(self.c, px.tint(self.marks[:, index * CELL:(index + 1) * CELL], tint, alpha), cx - CELL // 2, cy - CELL // 2)

    def draw(self, states, current, chosen):
        names = {z[0]: z for z in SAMPLE}
        mx, my = (self.w - W) // 2, (self.h - H) // 2
        at = lambda k: (mx + round(PLACES[k][0] * W), my + round(PLACES[k][1] * H))
        if self.w < W:
            mx = min(max((self.w - PANEL_W) // 2 - round(PLACES[chosen][0] * W), self.w - W), 0)
        if self.h < H:
            my = min(max(self.h // 2 - round(PLACES[chosen][1] * H), self.h - H), 0)
        self.c[:] = (9, 6, 11, 255)
        px.paste(self.c, self.land, mx, my)

        for index, (key, _, _, needs, _) in enumerate(SAMPLE):
            for before in needs:
                self.road(at(before), at(key), states[key] != "locked", index)
        for key, _, _, _, _ in SAMPLE:
            x, y = at(key)
            if states[key] == "open":
                self.marker(5, x, y, (255, 150, 70))
            self.marker({"cleared": 0, "open": 1, "locked": 2}[states[key]], x, y)
            if key == chosen:
                self.marker(4, x, y)
            if key == current:
                self.marker(3, x, y - 34)

        for key, name, levels, _, _ in SAMPLE:
            x, y = at(key)
            w = max(self.measure(name), self.measure(f"Levels {levels[0]} to {levels[1]}", "Text")) + 20
            locked = states[key] == "locked"
            self.nine("tooltip", x - w // 2, y + 20, w, 32, 10)
            self.text(name, x, y + 26, colour=(178, 164, 148) if locked else (255, 205, 92) if key == chosen else (255, 241, 208), align="centre")
            self.text(f"Levels {levels[0]} to {levels[1]}", x, y + 38, "Text", (116, 104, 104) if locked else (178, 164, 148), "centre")

        plate_w = max(96, self.measure("The map") + 56)
        plate, px0, py0 = self.a["title_plate"], self.w // 2 - plate_w // 2, max(my - 4, 2)
        self.tile(plate[:, 26:-26], px0 + 26, py0, plate_w - 52, plate.shape[0])
        px.paste(self.c, plate[:, :26], px0, py0)
        px.paste(self.c, plate[:, -26:], px0 + plate_w - 26, py0)
        self.text("The map", self.w // 2, py0 + 9, align="centre")
        self.panel(names, states, current, chosen, min(mx + W, self.w) - PANEL_W - 14, min(my + H, self.h) - 12)

    def road(self, a, b, open_, index):
        a, b = np.array(a, float), np.array(b, float)
        along = b - a
        side = np.array([-along[1], along[0]]) / max(np.hypot(*along), 1)
        mid = (a + b) / 2 + side * (20 if index % 2 else -20)
        t = np.linspace(0, 1, 240)[:, None]
        points = (1 - t) ** 2 * a + 2 * (1 - t) * t * mid + t ** 2 * b
        travelled, last = 0.0, points[0]
        for p in points[1:]:
            travelled += np.hypot(*(p - last))
            last = p
            if travelled >= 8 and np.hypot(*(p - a)) > 21 and np.hypot(*(p - b)) > 21:
                travelled = 0.0
                x, y = int(round(p[0])), int(round(p[1]))
                self.rect(x - 2, y - 2, 5, 5, (24, 12, 10, 230 if open_ else 130))
                self.rect(x - 1, y - 1, 3, 3, (196, 40, 30, 255) if open_ else (104, 82, 62, 255))

    def panel(self, names, states, current, chosen, x, bottom):
        _, name, levels, needs, description = names[chosen]
        wrap = lambda string: wrapped(self, string, PANEL_W - 24)
        body = wrap(description)[:6]
        state = states[chosen]
        if not needs:
            opens = "Open from the start."
        else:
            list_ = " and ".join(names[n][1] for n in needs)
            opens = f"Clear {list_} to open it." if state == "locked" else f"Opened by clearing {list_}."
        opens = wrap(opens)
        status = "You are here." if chosen == current else ""
        h = 56 + len(body) * 14 + 8 + len(opens) * 14 + (14 if status else 0) + 40
        y = bottom - h
        fill = self.a["panel_fill"]
        self.tile(fill, x + 7, y + 7, PANEL_W - 14, h - 14)
        self.nine("panel", x, y, PANEL_W, h, 16, False)
        self.text(name, x + PANEL_W // 2, y + 14, colour=(255, 205, 92), align="centre")
        self.text(f"Levels {levels[0]} to {levels[1]}", x + 14, y + 30, "Text", (178, 164, 148))
        label, colour = {"cleared": ("Cleared", (150, 226, 96)), "open": ("Open", (255, 205, 92)), "locked": ("Locked", (255, 92, 72))}[state]
        self.text(label, x + PANEL_W - 14, y + 30, "Bold", colour, "right")
        px.paste(self.c, self.a["divider"], x + PANEL_W // 2 - 48, y + 41)
        line = y + 56
        for string in body:
            self.text(string, x + 12, line, "Text")
            line += 14
        line += 8
        for string in opens:
            self.text(string, x + 12, line, "Text", (255, 92, 72) if state == "locked" else (178, 164, 148))
            line += 14
        if status:
            self.text(status, x + 12, line, "Text", (168, 232, 240))
        enabled = state != "locked" and chosen != current
        for i, (label, on, lit) in enumerate((("Travel", enabled, True), ("Close", True, False))):
            bx, by = x + 12 + i * (PANEL_W - 24 - 108), bottom - 32
            self.nine("button_off" if not on else "button_hover" if lit else "button", bx, by, 108, 22, 7)
            self.text(label, bx + 54, by + 7, colour=(116, 104, 104) if not on else (255, 241, 208) if lit else (236, 210, 150), align="centre")
            if on and lit:
                arrow = self.a["arrow"]
                px.paste(self.c, arrow, bx + 13 - arrow.shape[1] // 2, by + 11 - arrow.shape[0] // 2)


def wrapped(screen, string, width):
    lines, line = [], ""
    for word in string.split():
        candidate = f"{line} {word}" if line else word
        if line and screen.measure(candidate, "Text") > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + ([line] if line else [])


def mockup(land, marks, path, width=1920, height=1080, current="GallowsGate", chosen="RedFord"):
    import mockup as hud
    screen = Screen(hud.Atlas(), land, marks, width, height)
    states = {"Blackwood": "cleared", "RedFord": "cleared", "GallowsGate": "open", "Courtyard": "locked", "BloodAltar": "locked"}
    screen.draw(states, current, chosen)
    big = px.enlarge(screen.c, screen.scale)
    Image.fromarray(big).convert("RGB").save(path, optimize=True)


def main():
    land, marks = picture(), markers()
    for name, array in (("map_biome1.png", land), ("map_markers.png", marks)):
        Image.fromarray(array).save(OUT / name, optimize=True)
        print(f"{name}: {array.shape[1]} x {array.shape[0]}, {(OUT / name).stat().st_size // 1024} KB")
    PREVIEW.mkdir(exist_ok=True)
    mockup(land, marks, PREVIEW / "map.png")
    # Other sizes and states, for a look: python Tools/UI/make_map.py <folder>
    if len(sys.argv) > 1:
        other = Path(sys.argv[1])
        mockup(land, marks, other / "map_1440.png", 2560, 1440, chosen="Courtyard")
        mockup(land, marks, other / "map_720.png", 1280, 720, chosen="BloodAltar")


if __name__ == "__main__":
    main()
