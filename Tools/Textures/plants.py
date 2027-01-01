"""Draws every small plant of the game into one sheet of 8 x 8 pictures, texel by texel, and notes where each of them is.

    python Tools/Textures/plants.py [--show view.png]

Writes out/T_plants_D.png and out/plants.json: name -> [left, top, right, bottom of the picture in texels, how it is placed].
"stand" grows from its lower edge, "hang" from its upper edge and "lie" is seen from above. One texel is one pixel of the
screen, so blades are one or two texels wide. They are dark at the root and bright at the tip: the tips catch the moon.
Tools/Blender/kit_ground.py puts the pictures on cards.
"""

import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent / "out"
CELL, ROWS = 128, 8
FOOT = CELL - 3

ASH = ((25, 22, 31), (50, 46, 54), (86, 80, 82), (131, 123, 114), (184, 174, 150), (232, 222, 190))
WINE = ((19, 6, 17), (40, 9, 25), (68, 14, 33), (102, 24, 40), (146, 46, 50), (212, 112, 88))
MURK = ((8, 12, 19), (15, 26, 32), (27, 44, 44), (46, 69, 56), (84, 108, 74), (156, 170, 112))
RUST = ((26, 13, 18), (52, 27, 28), (84, 45, 36), (120, 70, 46), (164, 108, 66), (216, 168, 108))
BONE = ((70, 58, 68), (118, 104, 106), (168, 154, 144), (210, 198, 178), (240, 232, 210), (255, 251, 236))
BLOOD = ((40, 4, 14), (84, 8, 20), (136, 14, 26), (190, 26, 32), (232, 58, 44), (255, 128, 96))
VIOLET = ((30, 14, 46), (60, 30, 86), (98, 52, 130), (146, 86, 174), (196, 136, 212), (238, 200, 244))
GHOST = ((16, 46, 58), (28, 88, 100), (52, 148, 152), (112, 214, 204), (190, 250, 236), (240, 255, 250))
BARK = ((16, 11, 17), (34, 24, 30), (58, 42, 44), (88, 66, 60), (124, 98, 84), (164, 138, 114))


class Picture:
    def __init__(self, seed):
        self.rgb, self.solid = np.zeros((CELL, CELL, 3), np.uint8), np.zeros((CELL, CELL), bool)
        self.rng = random.Random(seed)

    def dot(self, x, y, colour):
        x, y = int(math.floor(x)), int(math.floor(y))
        if 1 <= x < CELL - 1 and 1 <= y < CELL - 1:
            self.rgb[y, x], self.solid[y, x] = colour, True

    def tone(self, x, y, ramp, value):
        """value from 0 to 1 along the ramp."""
        self.dot(x, y, ramp[max(0, min(len(ramp) - 1, int(value * len(ramp))))])

    def line(self, a, b, ramp, low, high, width=1):
        steps = max(1, int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 1.3))
        for i in range(steps + 1):
            t = i / steps
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            for k in range(width):
                self.tone(x + k, y, ramp, low + (high - low) * t - 0.16 * k)

    def blade(self, x, y, height, lean, ramp, shade=0.0, width=2, bend=0.55, top=1.0):
        """Rises and tips over. Returns the points it went through."""
        points = []
        steps = int(height * 1.6) + 2
        for i in range(steps + 1):
            t = i / steps
            px = x + lean * (0.35 * t + 0.65 * t * t)
            py = y - height * (t - bend * abs(lean) / max(height, 1) * t ** 3 * 0.6)
            points.append((px, py))
            value = 0.04 + shade + (top - 0.04) * t ** 1.25
            wide = width if t < 0.5 else max(1, width - 1) if t < 0.8 else 1
            for k in range(wide):
                self.tone(px + k, py, ramp, value - 0.17 * k)
        return points

    def disc(self, x, y, rx, ry, ramp, low, high):
        """A ball lit from the upper left."""
        for j in range(int(-ry) - 1, int(ry) + 2):
            for i in range(int(-rx) - 1, int(rx) + 2):
                far = (i / max(rx, 0.5)) ** 2 + (j / max(ry, 0.5)) ** 2
                if far <= 1:
                    light = 0.5 - 0.5 * (0.62 * i / max(rx, 0.5) + 0.78 * j / max(ry, 0.5))
                    self.tone(x + i, y + j, ramp, low + (high - low) * light)

    def leaf(self, x, y, angle, length, ramp, light, fat=0.34):
        """A pointed leaf in two halves with a dark rib."""
        c, s = math.cos(angle), math.sin(angle)
        for i in range(int(length * 1.6) + 1):
            t = i / (length * 1.6)
            half = length * fat * math.sin(math.pi * min(1, t * 0.92 + 0.08)) ** 0.8
            for k in np.arange(-half, half + 0.1, 0.6):
                up = (k * c < 0) if abs(c) > 0.2 else k < 0
                self.tone(x + c * t * length - s * k, y + s * t * length + c * k, ramp, light + (0.16 if up else -0.1) + 0.12 * t)
            self.tone(x + c * t * length, y + s * t * length, ramp, light - 0.24)


# Grass. Every tuft is a few dozen single blades in three layers: a dark one behind, and bright tips in front.

def tuft(p, ramp, height, count, spread, wild=1.0, ears=None):
    r = p.rng
    for layer, (share, shade, tall) in enumerate(((0.4, -0.2, 1.0), (0.34, -0.06, 0.88), (0.26, 0.1, 0.66))):
        for _ in range(int(count * share)):
            u = r.uniform(-1, 1)
            lean = max(-60 + abs(u) * spread, min(60 - abs(u) * spread, (u * 0.75 + r.uniform(-0.5, 0.5) * wild) * height * 0.62))
            tall_one = height * tall * r.uniform(0.62, 1.0) * (1 - 0.22 * abs(u))
            points = p.blade(CELL / 2 + u * spread, FOOT - r.uniform(0, 3), tall_one, lean, ramp, shade + r.uniform(-0.08, 0.08), 2 if r.random() < 0.7 else 1, top=1.0 + shade * 0.7)
            if ears and layer and r.random() < 0.34:
                x, y = points[-1]
                before = points[-8] if len(points) > 8 else points[0]
                dx, dy = x - before[0], y - before[1]
                size = math.hypot(dx, dy) or 1
                for k in range(9):
                    q = (x + dx / size * k * 0.9, y + dy / size * k * 0.9)
                    p.tone(q[0], q[1], ears, 0.95 - 0.05 * k)
                    p.tone(q[0] + (1 if k % 2 else -1), q[1] + 0.5, ears, 0.66)


def carpet(p, ramp, accent=None):
    """Low growth between stones: a round patch seen from above, drawn from its far side to its near one."""
    r = p.rng
    spots = [(r.gauss(0, 0.5), r.gauss(0, 0.5)) for _ in range(150)]
    for u, v in sorted((q for q in spots if q[0] ** 2 + q[1] ** 2 < 1), key=lambda q: q[1]):
        p.blade(CELL / 2 + u * 36, FOOT - 12 + v * 12, r.uniform(6, 15) * (1.1 - 0.5 * math.hypot(u, v)), r.uniform(-8, 8), ramp, r.uniform(-0.18, 0.1), 1, top=r.uniform(0.76, 1.0))
    if accent:
        for _ in range(8):
            x, y = CELL / 2 + r.gauss(0, 15), FOOT - 10 - r.uniform(2, 20)
            p.line((x, y + 8), (x, y), ramp, 0.2, 0.6)
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                p.tone(x + dx, y + dy, accent, 0.95 if dx + dy == 0 else 0.72)


def fern(p, ramp, height, fronds, lit=0.0):
    r = p.rng
    order = sorted(range(fronds), key=lambda i: -abs(i - (fronds - 1) / 2))
    for i in order:
        u = (i - (fronds - 1) / 2) / max(1, (fronds - 1) / 2)
        lean, tall = u * height * 0.86 + r.uniform(-5, 5), height * (1 - 0.42 * abs(u)) * r.uniform(0.88, 1.0)
        shade = -0.12 * abs(u) + lit
        points = p.blade(CELL / 2 + u * 3, FOOT, tall, lean, ramp, shade, 1, 1.15, 0.6)
        for k in range(5, len(points) - 1, 3):
            t = k / len(points)
            (x, y), (bx, by) = points[k], points[k - 2]
            dx, dy = x - bx, y - by
            size = math.hypot(dx, dy) or 1
            dx, dy = dx / size, dy / size
            reach = 15 * math.sin(math.pi * min(1, t * 0.8 + 0.2)) ** 0.8 * height / 70
            for side in (-1, 1):
                nx, ny = -dy * side, dx * side
                tip = (x + (nx * 0.85 + dx * 0.5) * reach, y + (ny * 0.85 + dy * 0.5) * reach + reach * 0.16)
                value = 0.3 + shade + 0.44 * t + (0.16 if ny < 0 else -0.06)
                p.line((x, y), tip, ramp, value, value + 0.24)
                p.line((x + dx, y + dy), ((x + tip[0]) / 2 + dx, (y + tip[1]) / 2 + dy), ramp, value - 0.1, value + 0.06)


def reeds(p, height, heads):
    tuft(p, MURK, height * 0.82, 26, 15, 0.5)
    r = p.rng
    for i in range(heads):
        points = p.blade(CELL / 2 + (i - (heads - 1) / 2) * 11 + r.uniform(-3, 3), FOOT, height * r.uniform(0.82, 1.0), r.uniform(-14, 14), ASH, -0.1, 1, top=0.8)
        x, y = points[-6]
        for k in range(15):
            for j in range(-2, 3):
                p.tone(x + j * (0.8 if 1 < k < 13 else 0.5), y + k - 3, RUST, 0.62 - 0.14 * j - 0.012 * k)


def thistle(p, height, heads, flower=VIOLET):
    r = p.rng
    for i in range(heads):
        u = (i - (heads - 1) / 2) / max(1, heads - 1)
        points = p.blade(CELL / 2 + u * 10, FOOT, height * r.uniform(0.7, 1.0) * (1 - 0.3 * abs(u)), u * 40, MURK, 0.02, 2, top=0.68)
        for k in range(6, len(points) - 8, 7):
            x, y = points[k]
            for side in (-1, 1):
                length = 15 * (1 - k / len(points)) + 5
                a = (-0.35 if side > 0 else math.pi + 0.35) + r.uniform(-0.3, 0.3)
                end = (x + math.cos(a) * length, y + math.sin(a) * length)
                p.line((x, y), end, MURK, 0.3, 0.92)
                for q in (0.35, 0.6, 0.82):
                    m = (x + math.cos(a) * length * q, y + math.sin(a) * length * q)
                    p.line(m, (m[0] + side * 1.5, m[1] - 4 * (1.1 - q) - 1), MURK, 0.5, 0.95)
                    p.line(m, (m[0] + side * 1.5, m[1] + 3 * (1.1 - q) + 1), MURK, 0.3, 0.6)
        x, y = points[-1]
        p.disc(x, y + 2, 5, 5, MURK, 0.15, 0.85)
        for k in range(13):
            a = -math.pi / 2 + (k - 6) * 0.17
            p.line((x + math.cos(a) * 3, y - 1), (x + math.cos(a) * 11, y + math.sin(a) * 11), flower, 0.3, 1.0 - abs(k - 5) * 0.05)


def blood_lily(p, height, heads):
    """Thin petals that roll back, and long threads: it grows where somebody lies."""
    r = p.rng
    for _ in range(9):
        p.blade(CELL / 2 + r.uniform(-9, 9), FOOT, r.uniform(20, 38), r.uniform(-24, 24), MURK, -0.05, 2, top=0.8)
    for i in range(heads):
        u = (i - (heads - 1) / 2) / max(1, (heads - 1) / 2) if heads > 1 else 0
        points = p.blade(CELL / 2 + u * 6, FOOT, height * (1 - 0.24 * abs(u)) * r.uniform(0.9, 1.0), u * 34 + r.uniform(-4, 4), MURK, 0.05, 1, top=0.62)
        x, y = points[-1]
        for k in range(11):
            a = -math.pi * (k + 0.5) / 11
            c, s = math.cos(a), math.sin(a)
            last = (x, y)
            for q in range(1, 9):
                t = q / 8
                now = (x + c * 15 * t, y + s * 13 * t + 13 * t ** 3 * (0.35 + abs(c)))
                p.line(last, now, BLOOD, 0.28 + 0.6 * t, 0.36 + 0.62 * t, 2 if t < 0.6 else 1)
                last = now
        for k in range(8):
            a = -math.pi * (k + 0.5) / 8
            end = (x + math.cos(a) * 21, y + math.sin(a) * 19)
            p.line((x, y), end, BLOOD, 0.5, 0.95)
            p.dot(*end, BONE[5])


def nightshade(p, height, flowers=True):
    """A dark bush with hanging violet stars and black berries."""
    r = p.rng
    spots = []
    for i in range(9):
        points = p.blade(CELL / 2 + r.uniform(-6, 6), FOOT, height * r.uniform(0.55, 0.95), (i - 4) * height * 0.17, BARK, 0.05, 1, top=0.6)
        spots += [(points[k], k / len(points)) for k in range(6, len(points), 6)]
    spots.sort(key=lambda q: -q[0][1] * 0 + r.random())
    for layer in (-0.16, 0.02, 0.16):
        for (x, y), t in spots[::2] if layer else spots:
            a = r.choice((-0.5, 0.3, math.pi + 0.5, math.pi - 0.3)) + r.uniform(-0.5, 0.5)
            p.leaf(x + r.uniform(-3, 3), y + r.uniform(-3, 3), a, r.uniform(9, 14), MURK, 0.3 + 0.3 * t + layer)
    for (x, y), t in r.sample(spots, min(11, len(spots))):
        x, y = x + r.uniform(-5, 5), y + r.uniform(-4, 5)
        if flowers and r.random() < 0.6:
            for k in range(5):
                a = k * math.tau / 5 - 0.3
                p.line((x, y), (x + math.cos(a) * 4.5, y + math.sin(a) * 4), VIOLET, 0.55, 0.98, 2)
            p.disc(x, y, 1, 1, RUST, 0.8, 1.0)
        else:
            p.disc(x, y, 2.6, 2.6, BARK, 0.0, 0.3)
            p.dot(x - 1, y - 1, BONE[4])


def ghost_flower(p, height, stems):
    """Pale and leafless, with a bowed head. It keeps a little light of its own."""
    r = p.rng
    for i in range(stems):
        u = (i - (stems - 1) / 2) / max(1, (stems - 1) / 2) if stems > 1 else 0.0
        side = 1 if u >= 0 else -1
        tall, foot = height * (1 - 0.35 * abs(u)) * r.uniform(0.86, 1.0), CELL / 2 + u * 14
        last = (foot, FOOT)
        for k in range(1, 31):
            t = k / 30
            bow = max(0.0, t - 0.68) / 0.32
            now = (foot + u * 18 * t + side * 11 * bow ** 1.4, FOOT - tall * (t - 0.24 * bow ** 2.2))
            p.line(last, now, GHOST, 0.12 + 0.42 * t, 0.14 + 0.44 * t, 2)
            if k % 6 == 0 and t < 0.7:
                p.line(now, (now[0] - side * 4, now[1] - 5), GHOST, 0.3, 0.72)
            last = now
        x, y = last
        for row in range(13):
            half = 2.2 + 3.8 * math.sin(min(1, row / 9) * math.pi / 2) + (1.4 if row > 10 else 0)
            for k in range(int(-half), int(half) + 1):
                if row == 12 and k % 3 == 0:
                    continue
                p.tone(x + k + side * row * 0.16, y + row, GHOST, 0.98 - 0.045 * row - 0.05 * (k + half))
        p.line((x, y + 9), (x, y + 14), RUST, 0.7, 0.95)


def moss(p, ramp, width, height, sprouts=True):
    """A cushion. Its surface is made of single lit points."""
    r = p.rng
    bumps = [(r.uniform(-0.72, 0.72), r.uniform(0.55, 1.0), r.uniform(0.3, 0.5)) for _ in range(5)]
    for x in range(int(-width), int(width) + 1):
        u = x / width
        top = max([math.sqrt(max(0, 1 - ((u - c) / w) ** 2)) * h for c, h, w in bumps]) * math.sqrt(max(0, 1 - u * u)) ** 0.5
        tall = height * top + r.uniform(-1, 1.6)
        front = int(height * 0.34 * math.sqrt(max(0, 1 - u * u)))
        for y in range(-front, int(tall)):
            t = (y + front) / max(tall + front, 1)
            p.tone(CELL / 2 + x, FOOT - height * 0.34 - y, ramp, 0.08 + 0.62 * t - 0.14 * u + r.choice((-0.14, -0.05, 0.0, 0.06, 0.2)))
    if sprouts:
        for _ in range(18):
            u = r.uniform(-0.8, 0.8)
            p.blade(CELL / 2 + u * width, FOOT - height * 0.55 * (1 - u * u), r.uniform(7, 14), r.uniform(-4, 4), ramp, 0.2, 1, top=1.0)


def toadstools(p, count, cap, size):
    r = p.rng
    for i in sorted(range(count), key=lambda _: r.random()):
        u = (i - (count - 1) / 2) / max(1, (count - 1) / 2) if count > 1 else 0
        s = size * r.uniform(0.55, 1.0) * (1 - 0.3 * abs(u))
        x, tall = CELL / 2 + u * size * 2.1, s * r.uniform(1.5, 2.4)
        lean = u * 7 + r.uniform(-3, 3)
        for k in range(int(tall)):
            t = k / tall
            half = s * (0.24 - 0.08 * t)
            for j in range(int(-half), int(half) + 1):
                p.tone(x + lean * t * t + j, FOOT - k, BONE, 0.3 + 0.36 * t - 0.09 * j)
        cx, cy = x + lean, FOOT - tall
        for j in range(int(-s), int(s) + 1):
            v = j / s
            up = s * 0.86 * math.sqrt(max(0, 1 - v * v))
            for k in range(-2, int(up) + 1):
                edge = k < 0
                p.tone(cx + j, cy - k, BARK if edge else cap, 0.2 if edge else 0.3 + 0.62 * k / (s * 0.86) - 0.28 * v)
        for _ in range(int(s * 0.6)):
            a, q = r.uniform(math.pi * 1.1, math.pi * 1.9), r.uniform(0.2, 0.8)
            sx, sy = cx + math.cos(a) * s * q, cy + math.sin(a) * s * 0.8 * q
            p.dot(sx, sy, BONE[5])
            p.dot(sx + 1, sy, BONE[4])


def bramble(p, height, berries):
    r = p.rng
    for i in range(7):
        side = 1 if i % 2 else -1
        reach, tall = r.uniform(30, 56), height * r.uniform(0.6, 1.0)
        x0, last = CELL / 2 - side * r.uniform(2, 26), None
        for k in range(41):
            t = k / 40
            now = (x0 + side * reach * t, FOOT - tall * math.sin(math.pi * min(1, t * 0.9 + 0.02)) ** 0.9)
            if last:
                p.line(last, now, WINE if i % 3 == 0 else BARK, 0.36 + 0.42 * math.sin(math.pi * t), 0.4 + 0.44 * math.sin(math.pi * t), 2)
            if k % 5 == 2:
                p.line(now, (now[0] + side, now[1] - 4), BONE, 0.35, 0.85)
                p.line(now, (now[0] - side, now[1] + 3), BONE, 0.2, 0.5)
            if k % 13 == 4:
                p.leaf(now[0], now[1], r.uniform(-1.2, 0.6) if side > 0 else math.pi + r.uniform(-0.6, 1.2), r.uniform(7, 10), r.choice((WINE, MURK)), 0.32 + 0.26 * r.random())
            if berries and k % 13 == 7:
                p.disc(now[0], now[1] + 4, 2.6, 2.6, BLOOD, 0.3, 1.0)
            last = now


def spire(p, height, flower):
    """A tall spike of bells."""
    r = p.rng
    for _ in range(8):
        a = r.choice((-0.5, math.pi + 0.5)) + r.uniform(-0.4, 0.4)
        p.leaf(CELL / 2, FOOT - r.uniform(2, 12), a, r.uniform(14, 22), MURK, 0.36 + 0.2 * r.random(), 0.24)
    for u, share in ((-9, 0.66), (10, 0.78), (0, 1.0)):
        points = p.blade(CELL / 2 + u * 0.4, FOOT, height * share, u, MURK, 0.0, 2, top=0.7)
        start = int(len(points) * 0.38)
        for k in range(start, len(points), 4):
            t = (k - start) / (len(points) - start)
            x, y = points[k]
            size = 6.6 * (1 - t) + 1.2
            for side in (-1, 1) if k % 8 else (-1, 0, 1):
                for q in range(int(size) + 1):
                    half = size * 0.2 + q * 0.34
                    for j in np.arange(-half, half + 0.1, 1):
                        p.tone(x + side * (2 + q * 0.6) + j, y + q * 0.8, flower, 0.4 + 0.42 * t + 0.32 * q / (size + 1) - 0.1 * j - 0.1 * (side > 0))


def umbel(p, height, stems):
    """The dry skeleton of a hogweed: rays that end in clusters of seeds."""
    r = p.rng
    for i in range(stems):
        u = (i - (stems - 1) / 2) / max(1, (stems - 1) / 2) if stems > 1 else 0
        points = p.blade(CELL / 2 + u * 7, FOOT, height * (1 - 0.3 * abs(u)) * r.uniform(0.9, 1.0), u * 32, ASH, -0.1, 2, top=0.66)
        x, y = points[-1]
        for k in range(11):
            a = -math.pi / 2 + (k - 5) * 0.25
            end = (x + math.cos(a) * 19, y + math.sin(a) * 12 - 3)
            p.line((x, y), end, ASH, 0.36, 0.7)
            for q in range(7):
                p.tone(end[0] + r.uniform(-3, 3), end[1] + r.uniform(-2, 2), BONE, r.uniform(0.4, 0.95))


def asters(p, ramp, height, count):
    r = p.rng
    heads = []
    for _ in range(count):
        u = r.uniform(-1, 1)
        points = p.blade(CELL / 2 + u * 14, FOOT, height * r.uniform(0.5, 1.0), u * 26, MURK, -0.02, 1, top=0.7)
        heads.append(points[-1])
        p.leaf(*points[len(points) // 2], r.choice((-0.6, math.pi + 0.6)), 8, MURK, 0.45, 0.22)
    for x, y in sorted(heads, key=lambda q: q[1]):
        for k in range(9):
            a = k * math.tau / 9
            p.line((x, y), (x + math.cos(a) * 6, y + math.sin(a) * 4.2), ramp, 0.6, 0.98 - 0.28 * (math.sin(a) > 0.3))
        p.disc(x, y, 1.6, 1.4, RUST, 0.55, 0.95)


def hanging_leaves(p, ramp, length, strands, second=None):
    r = p.rng
    for i in range(strands):
        x = CELL / 2 + (i - (strands - 1) / 2) * 104 / strands + r.uniform(-3, 3)
        middle = 1 - abs(x - CELL / 2) / 70
        reach, sway = length * r.uniform(0.35, 1.0) * (0.4 + 0.6 * middle), r.uniform(0, 6)
        colours = second if second and r.random() < 0.3 else ramp
        for y in range(int(4 + 3.5 * math.sin(i * 1.9 + length)), int(reach), 2):
            px = x + math.sin(y * 0.08 + sway) * 3
            p.tone(px, 2 + y, BARK, 0.3)
            if y % 4 == 0:
                for side in (-1, 1):
                    light = 0.74 - 0.4 * y / max(reach, 1) + r.uniform(-0.14, 0.14)
                    p.leaf(px + side, 3 + y, math.pi / 2 + side * r.uniform(-1.3, -0.5), r.uniform(5, 9), colours, light, 0.42)


def hanging_moss(p, ramp, length):
    """The lip of a stone: moss on its edge, and threads that hang from it."""
    r = p.rng
    for x in range(8, CELL - 8):
        middle = math.sqrt(max(0.0, 1 - ((x - CELL / 2) / 58) ** 2))
        thick = (6 + 5 * math.sin(x * 0.21) + 4 * math.sin(x * 0.083 + 2)) * middle + r.uniform(0, 3)
        lip = 5 + 3 * math.sin(x * 0.13 + length) + 2 * math.sin(x * 0.31) + (1 - middle) * 8
        for y in range(int(max(0, thick))):
            p.tone(x, lip + y, ramp, 0.86 - 0.62 * y / max(thick, 1) + r.choice((-0.12, 0, 0.1)))
        if r.random() < 0.5 * middle:
            reach = length * r.uniform(0.2, 1.0) * middle
            for y in range(int(reach)):
                t = y / reach
                p.tone(x + math.sin(y * 0.13 + x) * 1.4, lip + 2 + y, ramp, 0.62 - 0.4 * t + (0.3 if t > 0.9 else 0))


def hanging_roots(p, length):
    r = p.rng
    for i in range(11):
        x, reach = CELL / 2 + (i - 5) * 9 + r.uniform(-4, 4), length * r.uniform(0.4, 1.0)
        last, drift = (x, 1), r.uniform(-0.25, 0.25)
        for k in range(1, int(reach / 4) + 1):
            now = (last[0] + drift * 4 + r.uniform(-1.6, 1.6), 1 + k * 4)
            t = k * 4 / reach
            p.line(last, now, BARK, 0.82 - 0.4 * t, 0.8 - 0.4 * t, 3 if t < 0.25 else 2 if t < 0.6 else 1)
            if r.random() < 0.25:
                p.line(now, (now[0] + r.choice((-1, 1)) * r.uniform(5, 11), now[1] + r.uniform(4, 10)), BARK, 0.6, 0.4)
            last = now


def litter(p, ramps, count, twigs):
    """Fallen leaves, seen from above, each with its shadow."""
    r = p.rng
    for _ in range(twigs):
        x, y, a, length = r.uniform(24, 104), r.uniform(24, 104), r.uniform(0, math.pi), r.uniform(10, 22)
        b = (x + math.cos(a) * length, y + math.sin(a) * length)
        p.line((x, y + 1), (b[0], b[1] + 1), BARK, 0.0, 0.1)
        p.line((x, y), b, BARK, 0.6, 0.85)
    for _ in range(count):
        a, far = r.uniform(0, math.tau), 54 * r.random() ** 0.7
        x, y, turn, size = CELL / 2 + math.cos(a) * far, CELL / 2 + math.sin(a) * far, r.uniform(0, math.tau), r.uniform(6, 10)
        p.leaf(x + 1, y + 1, turn, size, BARK, 0.0, 0.36)
        p.leaf(x, y, turn, size, r.choice(ramps), r.uniform(0.34, 0.72), 0.36)


# name: (how it is placed, what draws it). The order is the order in the sheet.
PLANTS = {
    # Grass in three colours and three heights
    "ash_tall1": ("stand", lambda p: tuft(p, ASH, 84, 60, 22, 1.0, RUST)), "ash_tall2": ("stand", lambda p: tuft(p, ASH, 72, 66, 27, 1.2)), "ash_mid1": ("stand", lambda p: tuft(p, ASH, 48, 60, 25)), "ash_mid2": ("stand", lambda p: tuft(p, ASH, 40, 54, 29, 1.3)),
    "wine_tall1": ("stand", lambda p: tuft(p, WINE, 78, 62, 23)), "wine_tall2": ("stand", lambda p: tuft(p, WINE, 66, 66, 28, 1.3)), "wine_mid1": ("stand", lambda p: tuft(p, WINE, 46, 60, 26)), "wine_mid2": ("stand", lambda p: tuft(p, WINE, 38, 54, 30, 1.3)),
    "murk_tall1": ("stand", lambda p: tuft(p, MURK, 80, 62, 23, 1.0, ASH)), "murk_tall2": ("stand", lambda p: tuft(p, MURK, 68, 66, 28, 1.2)), "murk_mid1": ("stand", lambda p: tuft(p, MURK, 48, 60, 26)), "murk_mid2": ("stand", lambda p: tuft(p, MURK, 38, 56, 30, 1.3)),
    "ash_low": ("stand", lambda p: carpet(p, ASH)), "wine_low": ("stand", lambda p: carpet(p, WINE)), "murk_low1": ("stand", lambda p: carpet(p, MURK)), "murk_low2": ("stand", lambda p: carpet(p, MURK, BONE)),
    # Ferns, reeds, thistles
    "fern1": ("stand", lambda p: fern(p, MURK, 66, 7)), "fern2": ("stand", lambda p: fern(p, MURK, 50, 6)), "fern3": ("stand", lambda p: fern(p, RUST, 58, 7, -0.05)), "fern4": ("stand", lambda p: fern(p, WINE, 52, 6)),
    "reeds1": ("stand", lambda p: reeds(p, 116, 4)), "reeds2": ("stand", lambda p: reeds(p, 98, 3)), "thistle1": ("stand", lambda p: thistle(p, 92, 3)), "thistle2": ("stand", lambda p: thistle(p, 70, 2, BLOOD)),
    # Flowers
    "lily1": ("stand", lambda p: blood_lily(p, 82, 3)), "lily2": ("stand", lambda p: blood_lily(p, 66, 2)), "lily3": ("stand", lambda p: blood_lily(p, 54, 1)), "nightshade1": ("stand", lambda p: nightshade(p, 62)), "nightshade2": ("stand", lambda p: nightshade(p, 48)),
    "ghost1": ("stand", lambda p: ghost_flower(p, 66, 5)), "ghost2": ("stand", lambda p: ghost_flower(p, 50, 3)), "ghost3": ("stand", lambda p: ghost_flower(p, 40, 1)),
    "spire1": ("stand", lambda p: spire(p, 108, VIOLET)), "spire2": ("stand", lambda p: spire(p, 84, VIOLET)), "spire3": ("stand", lambda p: spire(p, 90, BONE)), "umbel1": ("stand", lambda p: umbel(p, 104, 3)), "umbel2": ("stand", lambda p: umbel(p, 78, 2)),
    "aster1": ("stand", lambda p: asters(p, BONE, 46, 12)), "aster2": ("stand", lambda p: asters(p, BONE, 32, 8)), "aster3": ("stand", lambda p: asters(p, BLOOD, 40, 11)),
    # Close to the ground
    "moss1": ("stand", lambda p: moss(p, MURK, 46, 24)), "moss2": ("stand", lambda p: moss(p, MURK, 32, 17)), "moss3": ("stand", lambda p: moss(p, WINE, 38, 19)), "moss4": ("stand", lambda p: moss(p, ASH, 36, 16, False)),
    "toad1": ("stand", lambda p: toadstools(p, 5, BLOOD, 15)), "toad2": ("stand", lambda p: toadstools(p, 3, RUST, 12)), "toad3": ("stand", lambda p: toadstools(p, 6, GHOST, 10)),
    "bramble1": ("stand", lambda p: bramble(p, 60, True)), "bramble2": ("stand", lambda p: bramble(p, 42, False)), "berries1": ("stand", lambda p: bramble(p, 50, True)),
    # Over edges
    "ivy1": ("hang", lambda p: hanging_leaves(p, MURK, 112, 13, WINE)), "ivy2": ("hang", lambda p: hanging_leaves(p, MURK, 74, 13)), "ivy3": ("hang", lambda p: hanging_leaves(p, WINE, 92, 12, RUST)), "ivy4": ("hang", lambda p: hanging_leaves(p, WINE, 56, 13)),
    "drape1": ("hang", lambda p: hanging_moss(p, MURK, 62)), "drape2": ("hang", lambda p: hanging_moss(p, MURK, 34)), "drape3": ("hang", lambda p: hanging_moss(p, ASH, 48)), "roots1": ("hang", lambda p: hanging_roots(p, 100)), "roots2": ("hang", lambda p: hanging_roots(p, 62)),
    # On the ground
    "litter1": ("lie", lambda p: litter(p, (WINE, WINE, RUST), 52, 4)), "litter2": ("lie", lambda p: litter(p, (WINE, BLOOD, RUST), 34, 6)), "litter3": ("lie", lambda p: litter(p, (RUST, BARK, ASH), 46, 8)), "litter4": ("lie", lambda p: litter(p, (WINE,), 20, 2)),
}


def main():
    assert len(PLANTS) <= ROWS * ROWS, len(PLANTS)
    sheet, alpha, places = np.zeros((CELL * ROWS, CELL * ROWS, 3), np.float32), np.zeros((CELL * ROWS, CELL * ROWS), bool), {}
    for i, (name, (kind, draw)) in enumerate(PLANTS.items()):
        p = Picture(i + 3)
        draw(p)
        top, left = i // ROWS * CELL, i % ROWS * CELL
        sheet[top:top + CELL, left:left + CELL], alpha[top:top + CELL, left:left + CELL] = p.rgb, p.solid
        ys, xs = np.nonzero(p.solid)
        places[name] = [int(left + xs.min()), int(top + ys.min()), int(left + xs.max() + 1), int(top + ys.max() + 1), kind]
    # The colours grow into the empty texels, so that smaller mipmaps get no dark rim.
    known = alpha.copy()
    for _ in range(24):
        total, weight = np.zeros_like(sheet), np.zeros(known.shape, np.float32)
        for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            near = np.roll(known, shift, axis)
            total += np.roll(sheet, shift, axis) * near[..., None]
            weight += near
        fresh = ~known & (weight > 0)
        sheet[fresh] = total[fresh] / weight[fresh][:, None]
        known |= fresh
    image = Image.fromarray(np.dstack([sheet.astype(np.uint8), np.uint8(alpha) * 255]), "RGBA")
    image.save(OUT / "T_plants_D.png")
    (OUT / "plants.json").write_text(json.dumps(places, separators=(",", ":")) + "\n")
    print(f"{len(places)} plants, {alpha.mean() * 100:.0f}% of the sheet covered")
    if "--show" in sys.argv:
        back = Image.new("RGBA", image.size, (46, 42, 58, 255))
        Image.alpha_composite(back, image).convert("RGB").save(sys.argv[sys.argv.index("--show") + 1])


if __name__ == "__main__":
    main()
