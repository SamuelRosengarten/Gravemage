"""The wands. Each one is painted along its own axis, so that it can lie in a slot, or be bound to a second one.

x is across the wand and y runs from the butt at 0 to the tip at 40, in units of which 32 fit across a picture.
The glowing part, the core, is a sprite of its own in the colours of every element. The game draws a glow behind it, lets it
die down while the wand cools and flares it when the wand is ready.
"""

import json
from pathlib import Path

import numpy as np

import arms
import pixel as px
from pixel import Art, box, circle, curve, ellipse, noise, polygon, polyline, segment

ELEMENT_RAMP = {"Arcane": "arcane", "Fire": "fire", "Frost": "frost", "Lightning": "lightning", "Nature": "poison", "Void": "void", "Physical": "blood"}
SIZES = (16, 32, 40, 56, 80)
# Angle, scale, and the point (picture) where a point of the axis lies: alone, or as the first and second of a merged wand.
POSES = {"wand": (45, 0.9, (15.8, 16.2), 20.6), "wandA": (75, 0.72, (8.5, 23.5), 10), "wandB": (15, 0.72, (8.5, 23.5), 10)}


class Wand:
    """Painter in the coordinates of the wand. Without an element it paints the body, with one only the core."""

    def __init__(self, size, pose, core=False):
        angle, self.k, (cx, cy), at = POSES[pose]
        self.a = Art(size, units=32)
        t = np.radians(angle)
        dx, dy = self.a.X - cx, self.a.Y - cy
        self.y = (dx * np.cos(t) - dy * np.sin(t)) / self.k + at
        self.x = (dx * np.sin(t) + dy * np.cos(t)) / self.k
        self.core_only = core

    def put(self, d, ramp, value, line=0.75):
        if line:
            self._write(d * self.k - line, ramp, 0.0)
        self._write(d * self.k, ramp, value)

    def _write(self, d, ramp, value):
        if self.core_only:
            self.a.mat[d < 0] = -1
        else:
            self.a.put(d, ramp, value)

    def solid(self, d, ramp, bevel=1.6, base=0.56, gain=0.75, line=0.75, extra=0.0):
        self.put(d, ramp, self.a.lit(d * self.k, bevel * self.k, base, gain) + extra, line)

    def mark(self, d, ramp, value):
        """Detail without an outline."""
        self._write(d * self.k, ramp, value)

    def core(self, d, value=None, line=0.6):
        value = np.clip(1.02 + 0.13 * d, 0.45, 1.0) if value is None else value
        if self.core_only:
            self.a.put(d * self.k, "fire", value)
        else:
            self.a.put(d * self.k - line, "dark", 0.0)
            self.a.put(d * self.k, "dark", 0.35)

    # Handy shapes.
    def rod(self, points, r0, r1=None):
        return polyline(self.x, self.y, points, r0, r0 if r1 is None else r1)

    def band(self, y, width, half=0.8):
        return box(self.x, self.y, -width, y - half, width, y + half, 0.4)

    def grain(self, seed, scale=3.0):
        return 0.16 * (noise(self.x * 1.6 + 40, self.y * 0.5, seed, scale) - 0.5)


def twig(w):
    w.solid(w.rod(curve([(2.4, 1), (-3.4, 12), (2.6, 20), (0.4, 32)]), 2.0, 1.5), "wood", 2, extra=w.grain(1))
    w.solid(w.rod(curve([(0, 17), (5, 20), (6.4, 26)]), 1.2, 0.6), "wood", 1.2)
    w.solid(w.rod(curve([(-0.6, 23), (-5.4, 26), (-5, 31.6)]), 1.1, 0.5), "wood", 1.2)
    for x, y, q in ((7.6, 28, 0.6), (5.0, 24, -0.5)):
        w.solid(ellipse(w.x, w.y, x, y, 1.3, 2.6, q), "nature", 1.4, 0.62)
    w.mark(circle(w.x, w.y, -0.8, 9.6, 0.9), "wood", 0.08)
    for x, q in ((-2.8, 0.45), (2.8, -0.45)):
        w.solid(ellipse(w.x, w.y, x, 33.6, 1.3, 3.2, q), "nature", 1.4, 0.55)
    w.core(ellipse(w.x, w.y, 0.4, 35, 2.5, 3.6))


def broom(w):
    w.solid(w.rod([(0, 0.6), (0.6, 14), (0, 25)], 1.5), "wood", 1.6, extra=w.grain(2))
    head = polygon(w.x, w.y, [(-2.2, 21.6), (2.2, 21.6), (6.6, 32), (7.6, 38.4), (3, 37), (0.4, 39.6), (-3, 37.2), (-7.6, 38), (-6.4, 31)])
    straw = 0.2 * np.sin(w.x / np.maximum(w.y - 17, 2) * 62) + 0.12 * (noise(w.x * 2, w.y * 0.4, 5, 2) - 0.5)
    w.put(head, "gold", 0.55 + straw - 0.035 * w.x)
    w.core(np.maximum(head + 0.9, 33.2 + 1.6 * np.sin(w.x * 1.9) - w.y), 0.5 + 0.09 * (w.y - 33) + straw)
    w.solid(w.band(24, 3.4, 1.1), "blood", 1.2, 0.6)
    w.solid(w.band(27, 4.2, 0.8), "leather", 1, 0.6)
    w.mark(circle(w.x, w.y, 2.8, 30.4, 1.2), "gore", 0.6)


def candle(w):
    w.solid(w.rod([(0, 0.8), (0, 16)], 1.4), "iron", 1.4, 0.5)
    for y in (3, 8, 13):
        w.solid(w.band(y, 2.5, 0.8), "iron", 0.9, 0.6)
    w.solid(polygon(w.x, w.y, [(-6.6, 18.4), (-4.4, 15), (4.4, 15), (6.6, 18.4)]), "iron", 1.6, 0.55)
    w.solid(box(w.x, w.y, -3.6, 17.6, 3.6, 30, 1.2), "bone", 3, 0.66)
    for x, y in ((-3.2, 21), (0.6, 24), (3.2, 19.6)):  # wax that ran down
        w.solid(segment(w.x, w.y, (x, 29.4), (x, y), 1.0, 1.4), "bone", 1.4, 0.74, 0.6, line=0.3)
    w.mark(segment(w.x, w.y, (0, 29), (0, 32), 0.55), "dark", 0.1)
    flame = polygon(w.x, w.y, [(0, 41), (-1.4, 37), (-3.4, 34), (-2.4, 30.8), (0, 30), (2.6, 31), (3.2, 34.6), (1.4, 37)])
    w.core(flame, np.clip(0.62 - 0.3 * flame - 0.03 * (w.y - 33), 0.5, 1))


def nail(w):
    spike = polygon(w.x, w.y, [(0, 0), (1.3, 8), (2.7, 33), (-2.7, 33), (-1.4, 8)])
    w.put(spike, "iron", np.where(w.x < -0.4, 0.74, 0.4) + 0.2 * (noise(w.x * 2, w.y, 3, 3) - 0.5))
    w.mark(np.maximum(spike, 9 - w.y - 3 * noise(w.x, w.y, 4, 2)) + 99 * (w.y > 11), "blood", 0.5)
    for y in (13, 16.4):  # splinters of the lid
        w.solid(polygon(w.x, w.y, [(-4.6, y - 1.6), (4.4, y - 0.4), (4.8, y + 1), (-4.2, y + 1.4)]), "wood", 1, 0.55, extra=w.grain(6))
    w.solid(polygon(w.x, w.y, [(-6.4, 33), (6.4, 32.4), (5.2, 37), (-1, 38), (-5.4, 36.6)]), "iron", 2, 0.56)
    w.core(np.abs(w.x) + np.abs(w.y - 27) * 0.24 - 1.5)
    w.core(segment(w.x, w.y, (-3.4, 35.2), (3.4, 34.8), 0.8))
    for y in (20.6, 31):
        w.core(np.abs(w.x) + np.abs(w.y - y) - 1.1)


def crook(w):
    w.solid(w.rod([(0, 0.8), (0, 26)], 1.6), "wood", 1.6, extra=w.grain(7))
    for y in range(4, 14, 2):
        w.solid(segment(w.x, w.y, (-1.8, y - 0.6), (1.8, y + 0.6), 0.8), "leather", 0.8, 0.6, line=0.3)
    w.solid(w.band(22, 2.6, 1.3), "copper", 1.2, 0.62)
    hook = w.rod(curve([(0, 24), (-1, 41), (13.6, 41), (9, 27), (4.6, 28.6)], 26), 2.0, 0.8)
    w.solid(hook, "iron", 2, 0.58, 0.9)
    w.mark(w.rod(curve([(9.6, 34), (9.2, 29.4), (5, 28.4)]), 1.0, 0.5), "blood", 0.62)
    w.solid(segment(w.x, w.y, (4.6, 37), (4.6, 34.6), 0.45), "iron", 0.5, 0.6, line=0.3)
    w.core(circle(w.x, w.y, 4.4, 32.6, 2.7))


def drumstick(w):
    w.solid(np.minimum.reduce([segment(w.x, w.y, (0, 4), (0, 22), 1.8), circle(w.x, w.y, -1.7, 2.4, 2.2), circle(w.x, w.y, 1.9, 2.8, 2.1)]), "bone", 2, 0.66)
    meat = polygon(w.x, w.y, curve([(-1.8, 14), (-9.4, 24), (-5, 32), (0, 32)], 12) + curve([(0, 32), (6, 32), (8.8, 23), (1.8, 14)], 12))
    w.solid(meat, "flesh", 4, 0.46, extra=0.2 * (noise(w.x, w.y, 9, 3) - 0.5))
    w.mark(np.abs(w.rod(curve([(-4, 20), (0, 23), (5, 20.6)]), 0.0)) - 0.4, "flesh", 0.2)
    for x, y, r in ((-5.4, 24, 1.8), (5.6, 21, 1.5), (4.6, 28, 1.9), (-3, 17.4, 1.2)):  # rime
        w.solid(circle(w.x, w.y, x, y, r), "frost", 1.4, 0.7, line=0.2)
    for bx, tx, ty, r in ((-3, -6.4, 37, 2.3), (3.4, 6.6, 36, 2.1), (0, 0.4, 41, 3.1)):
        d = polygon(w.x, w.y, [(bx - r, 28.6), (bx + r, 28.6), (tx + r * 0.62, 33.6), (tx, ty), (tx - r * 0.7, 33)])
        w.core(d, np.where(w.x < bx + (tx - bx) * 0.5, 0.9, 0.6) + 0.02 * (w.y - 33))


def spine(w):
    for i in range(9):
        y, bend = 2 + i * 2.75, 1.5 * np.sin(i * 0.8)
        w.solid(ellipse(w.x, w.y, bend, y, 2.5 + i * 0.1, 1.3), "bone", 1.4, 0.64)
        for s in (-1, 1):
            w.solid(segment(w.x, w.y, (bend + s * 2, y), (bend + s * (3.6 + i * 0.16), y + 1.2), 0.75, 0.3), "bone", 0.8, 0.56, line=0.5)
    for s in (-1, 1):  # ribs that hold the eye
        w.solid(w.rod(curve([(s * 1.4, 26), (s * 9.4, 28.6), (s * 7.2, 37), (s * 2.6, 40)], 16), 1.4, 0.4), "bone", 1.4, 0.66)
    eye = circle(w.x, w.y, 0, 32.4, 4.3)
    w.core(eye)
    pupil = ellipse(w.x, w.y, 0, 32.4, 0.9, 3.1)
    (w.a.put(pupil * w.k, "fire", 0.0) if w.core_only else None)


def lantern(w):
    w.solid(w.rod([(-2.6, 0.8), (-2.6, 26)], 1.4), "iron", 1.4, 0.5)
    for y in (4, 12, 20):
        w.solid(box(w.x, w.y, -4.9, y - 0.8, -0.3, y + 0.8, 0.4), "gold", 0.9, 0.62)
    w.solid(w.rod(curve([(-2.6, 25), (-3, 41), (5, 42), (3.6, 36)], 16), 1.3, 0.8), "iron", 1.3, 0.56)
    w.solid(polygon(w.x, w.y, [(-0.6, 34), (7.4, 34), (5, 37.2), (1.8, 37.2)]), "gold", 1.2, 0.62)
    w.core(box(w.x, w.y, 0, 24.6, 6.8, 34, 0.8), np.clip(0.98 - 0.12 * np.hypot((w.x - 3.4), (w.y - 28.6) * 0.75), 0.4, 1))
    for x in (0, 3.4, 6.8):
        w.solid(segment(w.x, w.y, (x, 24.6), (x, 34), 0.45), "gold", 0.6, 0.55, line=0.0)
    w.solid(polygon(w.x, w.y, [(-1.2, 24.8), (8, 24.8), (6, 22.4), (0.8, 22.4)]), "gold", 1.2, 0.6)
    w.solid(circle(w.x, w.y, 3.4, 21.2, 1.0), "gold", 1, 0.6)


def meathook(w):
    w.solid(segment(w.x, w.y, (0, 0.8), (0, 11), 2.0), "wood", 2, extra=w.grain(11))
    w.solid(w.band(11.4, 2.7, 1.1), "steel", 1, 0.6)
    for i in range(4):  # chain
        y = 14.4 + i * 2.7
        d = np.abs(ellipse(w.x, w.y, 0, y, 1.9 if i % 2 else 1.0, 2.0)) - 0.6
        w.solid(d, "iron", 0.7, 0.64, line=0.6)
    w.solid(w.rod(curve([(0, 24), (0, 31), (-9.4, 30), (-8.4, 40), (-3, 38.4)], 24), 1.9, 0.5), "steel", 1.9, 0.56, 0.9)
    w.solid(w.rod(curve([(0, 24), (0, 31), (9.4, 30), (8.4, 40), (3, 38.4)], 24), 1.9, 0.5), "steel", 1.9, 0.56, 0.9)
    w.mark(w.rod(curve([(6.6, 37.8), (5, 39), (3, 38.4)]), 0.9, 0.5), "blood", 0.6)
    w.mark(w.rod(curve([(-6.6, 37.8), (-5, 39), (-3, 38.4)]), 0.9, 0.5), "blood", 0.6)
    w.core(polygon(w.x, w.y, [(0, 37.4), (-2.6, 32.6), (-1.8, 29.4), (0, 28.6), (1.8, 29.4), (2.6, 32.6)]))


def rotroot(w):
    for points, r in (([(3.4, 0.6), (-4, 10), (4, 18), (-1.4, 28)], 1.7), ([(-3.6, 1.4), (4.4, 11), (-4.6, 19), (1.8, 28)], 1.5)):
        w.solid(w.rod(curve(points, 22), r, r * 0.9), "wood", 1.7, 0.52, extra=w.grain(12))
    for p, r in (([(-1, 24), (-9.6, 27), (-8, 37), (-3.4, 40.6)], 1.5), ([(1, 24), (9.4, 28), (7.8, 36), (4.4, 39.6)], 1.5), ([(-4.6, 29), (-9.8, 31), (-10.6, 35)], 0.9), ([(4.8, 28), (10, 29.6), (11, 33)], 0.9)):
        w.solid(w.rod(curve(p, 18), r, 0.4), "wood", 1.4, 0.54, extra=w.grain(13))
    for x, y in ((-6.8, 26), (6.6, 25.4), (-3.4, 12), (4, 7)):
        w.solid(circle(w.x, w.y, x, y, 1.2), "poison", 1.1, 0.6, line=0.4)
    heart = np.minimum.reduce([circle(w.x, w.y, -1.9, 33.6, 2.6), circle(w.x, w.y, 1.9, 33.8, 2.5), polygon(w.x, w.y, [(-4.2, 32.8), (4.2, 33), (0, 27)])])
    w.core(heart)
    for x, y in ((-0.6, 23.4), (1.4, 20)):
        w.core(ellipse(w.x, w.y, x, y, 0.8, 1.4), 0.8)


def femur(w):
    bone = np.minimum.reduce([segment(w.x, w.y, (0, 5), (0, 31), 2.7), circle(w.x, w.y, -2.4, 3.2, 3.0), circle(w.x, w.y, 2.4, 3.6, 2.9), circle(w.x, w.y, -3.7, 33.6, 4.2), circle(w.x, w.y, 3.7, 34, 4.0)])
    w.solid(bone, "bone", 3.2, 0.6, 0.85, extra=w.grain(14))
    for y in (10.4, 24.6):
        w.solid(w.band(y, 3.7, 1.4), "iron", 1.2, 0.55)
        for x in (-2.2, 2.2):
            w.mark(circle(w.x, w.y, x, y, 0.55), "gold", 0.85)
    w.core(np.minimum(w.rod([(-0.8, 13.4), (0.9, 16), (-0.9, 18.6), (0.6, 21.6)], 0.75), w.rod([(-3.8, 31), (-2, 33.4), (-3.4, 36)], 0.7)))
    w.core(polygon(w.x, w.y, [(0, 42), (-1.8, 38.6), (-2.8, 35.4), (-1, 32.4), (1.2, 32.4), (2.6, 35.6), (1.4, 38)]))


def spade(w):
    w.solid(w.rod([(0, 2), (0, 26)], 1.5), "wood", 1.5, extra=w.grain(15))
    w.solid(segment(w.x, w.y, (-4, 1.6), (4, 1.6), 1.5), "wood", 1.4, 0.6)
    w.solid(w.band(23.4, 2.4, 1.5), "iron", 1.2, 0.58)
    blade = polygon(w.x, w.y, [(-6.6, 25.6), (6.6, 25.6), (7, 33), (4.4, 38), (0, 41), (-4.4, 38), (-7, 33)])
    w.put(blade, "iron", np.where(np.abs(w.x) < 0.6, 0.84, 0.62 - 0.035 * w.x) + 0.2 * (noise(w.x, w.y, 16, 3) - 0.5))
    w.mark(np.maximum(blade, 37 - w.y + 1.8 * np.sin(w.x * 1.7)), "leather", 0.3 + 0.2 * noise(w.x, w.y, 17, 1.6))
    w.mark(circle(w.x, w.y, 4.6, 31.4, 1.1), "blood", 0.5)
    rune = np.minimum(np.abs(circle(w.x, w.y, 0, 31, 2.9)) - 0.65, segment(w.x, w.y, (0, 27.4), (0, 35), 0.65))
    w.core(rune, 0.92)


def thurible(w):
    w.solid(w.rod([(0, 0.8), (0, 15)], 1.4), "gold", 1.4, 0.54)
    for y in (2, 8, 14.6):
        w.solid(circle(w.x, w.y, 0, y, 2.1), "gold", 1.8, 0.62)
    for s in (-1, 0, 1):
        for i in range(4):
            w.mark(circle(w.x, w.y, s * (0.6 + i * 1.3), 17.4 + i * 2.2, 0.72), "gold", 0.8 if i % 2 else 0.5)
    ball = circle(w.x, w.y, 0, 31.4, 7.0)
    w.solid(ball, "gold", 5, 0.5, 0.95)
    w.solid(box(w.x, w.y, -7.6, 30.4, 7.6, 32.6, 0.6), "gold", 1, 0.6)
    for x, y in ((-3.8, 27.8), (0, 26.8), (3.8, 27.8), (-3.8, 35.2), (0, 36.2), (3.8, 35.2)):
        w.core(np.abs(w.x - x) * 1.1 + np.abs(w.y - y) - 1.75, 0.94)
    w.solid(polygon(w.x, w.y, [(-1.6, 38), (1.6, 38), (0, 41.6)]), "gold", 1, 0.62)


def red_vow(w):
    """The boss's own: black steel sworn in blood, a ruby heart between four blades, a sealed oath on a ribbon."""
    w.solid(w.rod([(0, 2.4), (0, 25)], 1.6), "iron", 1.6, 0.36, 0.9)
    w.mark(segment(w.x, w.y, (-0.2, 5), (-0.2, 21), 0.4), "blood", 0.72)
    w.solid(np.abs(w.x) * 1.1 + np.abs(w.y - 2.2) - 2.6, "blood", 1.4, 0.6)
    w.solid(polygon(w.x, w.y, [(1, 14.6), (6.8, 12.4), (8.8, 5.6), (5.6, 6.6), (4.6, 3.6), (3, 9.6)]), "bone", 1.4, 0.68)
    for i in range(3):
        w.mark(segment(w.x, w.y, (4.6 + i * 0.3, 10.8 - i * 1.6), (6.8 + i * 0.3, 10 - i * 1.6), 0.3), "leather", 0.2)
    w.solid(circle(w.x, w.y, 1.6, 14.4, 1.9), "blood", 1.4, 0.62)
    w.solid(w.band(23.6, 3.2, 1.2), "gold", 1.1, 0.64)
    for s in (-1, 1):
        w.solid(polygon(w.x, w.y, [(s * 0.6, 24.6), (s * 6.6, 25.4), (s * 11, 22.6), (s * 8.4, 28), (s * 3, 28.4)]), "iron", 1.6, 0.42, 0.95)
        w.solid(polygon(w.x, w.y, curve([(s * 2, 27), (s * 9.8, 30), (s * 6, 41)], 12) + curve([(s * 6, 41), (s * 6.4, 34), (s * 2.4, 31)], 10)), "iron", 1.6, 0.44, 0.95)
        w.mark(w.rod(curve([(s * 3.6, 28.6), (s * 8, 31), (s * 6, 39)]), 0.35), "blood", 0.7)
    heart = np.minimum.reduce([circle(w.x, w.y, -1.7, 34, 2.5), circle(w.x, w.y, 1.7, 34, 2.5), polygon(w.x, w.y, [(-4, 33.4), (4, 33.4), (0, 27.6)])])
    w.core(heart, np.where(w.x < 0, 0.86, 0.64) + 0.2 * (np.hypot(w.x + 1.6, w.y - 34.8) < 0.9))


def sceptre(w):
    w.solid(w.rod([(0, 1.6), (0, 24)], 1.4), "gold", 1.4, 0.56, 0.9)
    for i in range(5):
        w.mark(segment(w.x, w.y, (-1.3, 7 + i * 2.6), (1.3, 8.4 + i * 2.6), 0.4), "gold", 0.14)
    for y, r in ((1.8, 2.3), (21.6, 2.5)):
        w.solid(circle(w.x, w.y, 0, y, r), "gold", 2, 0.62, 0.8)
    crystal = [(-3.6, 30), (-2.2, 25.6), (2.2, 25.6), (3.6, 30), (2.2, 37), (0, 42), (-2.2, 37)]
    d = polygon(w.x, w.y, crystal)
    w.core(d, np.where(w.x < -1.2, 0.72, np.where(w.x < 1.0, 0.95, 0.52)))
    for x0, y0, x1, y1 in ((-5.6, 27.6, -4.4, 34), (5.6, 27.6, 4.6, 33)):
        w.core(polygon(w.x, w.y, [(x0 - 1, y0), (x0 + 1, y0), (x1 + 0.6, y1 - 2), (x1, y1), (x1 - 0.9, y1 - 2)]), 0.7)
    for s in (-1, 1):
        w.solid(w.rod(curve([(0, 23), (s * 8.6, 23), (s * 6.4, 31)]), 1.3, 0.4), "gold", 1.2, 0.62, 0.8)


def thorn(w):
    line = curve([(2, 0.8), (-3.6, 13), (3.4, 21), (0, 30)], 24)
    w.solid(w.rod(line, 1.8, 1.4), "leather", 1.8, 0.5, extra=w.grain(19))
    for i, s in ((3, 1), (6, -1), (9, 1), (12, -1), (15, 1), (18, -1), (21, 1)):
        x, y = line[i]
        w.solid(polygon(w.x, w.y, [(x, y - 1.3), (x + s * 5.2, y + 2.2), (x, y + 1.5)]), "bone", 1, 0.62)
        w.mark(circle(w.x, w.y, x + s * 4.6, y + 1.8, 0.6), "blood", 0.6)
    for s in (-1, 1):
        w.solid(ellipse(w.x, w.y, s * 5.2, 29, 3.4, 1.6, s * 0.6), "nature", 1.4, 0.5)
    q = np.arctan2(w.y - 34.4, w.x)
    r = np.hypot(w.x, w.y - 34.4)
    rose = r - 5.4 - 0.5 * np.sin(q * 5)
    w.core(rose, np.clip(0.62 + 0.26 * np.sin(r * 2.3 + q * 1.0) - 0.03 * r + 0.1 * (w.y - 34.4 > w.x), 0.3, 1))


def jar(w):
    """Late Visitors: a preserving jar on a rib, and what lives in it."""
    w.solid(w.rod(curve([(2, 0.8), (-2.8, 7), (0, 17)]), 1.5, 1.8), "bone", 1.6, 0.62)
    for y in (12.6, 14.6, 16.6):
        w.solid(segment(w.x, w.y, (-2.8, y - 0.5), (2.8, y + 0.5), 0.8), "leather", 0.8, 0.62, line=0.4)
    glass = np.minimum(box(w.x, w.y, -6.6, 18.4, 6.6, 33.6, 3.2), box(w.x, w.y, -4.4, 32, 4.4, 36.4, 0.8))
    w.solid(glass, "glass", 2.4, 0.4, 0.8)
    buzz = 0.62 + 0.5 * (noise(w.x + 9, w.y, 23, 3.4) - 0.5) - 0.045 * np.hypot(w.x, w.y - 26)
    w.core(np.maximum(box(w.x, w.y, -4.9, 20, 4.9, 32, 2.2), glass + 1.2), buzz)
    for x, y, q in ((-2.2, 23.4, 0.5), (2.4, 25.8, -0.7), (-1.6, 29, -0.3), (2.0, 21.4, 0.2)):  # flies
        for s in (-1, 1):
            w.mark(ellipse(w.x, w.y, x + s * 1.1, y + 0.8, 1.2, 0.5, s * 0.6 + q), "bone", 0.9) if not w.core_only else None
        d = ellipse(w.x, w.y, x, y, 0.9, 1.3, q)
        w.a.put(d * w.k, "dark", 0.1) if not w.core_only else w.mark(d, "dark", 0.0)
    w.mark(segment(w.x, w.y, (-5.4, 22), (-5.4, 30), 0.45), "glass", 0.98)
    w.solid(box(w.x, w.y, -5.4, 35.4, 5.4, 38, 0.6), "iron", 1.1, 0.6)
    w.solid(box(w.x, w.y, -3.4, 38, 3.4, 40.6, 0.8), "cork", 1.2, 0.62)
    w.solid(polyline(w.x, w.y, curve([(-5, 34.6), (0, 33.4), (5, 34.8)]), 0.6), "leather", 0.7, 0.7, line=0.4)
    w.solid(polygon(w.x, w.y, [(4.6, 34.6), (9.4, 31.4), (10.6, 26.8), (7.4, 25.8), (5.6, 30.6)]), "bone", 1, 0.62)  # the label
    w.mark(segment(w.x, w.y, (7.6, 29.8), (8.8, 27.4), 0.4), "blood", 0.5)


def fork(w):
    """A choirboy's tuning fork. It is still ringing."""
    w.solid(w.rod([(0, 1), (0, 12)], 2.1), "cloth4", 2, 0.56)
    for y in range(3, 12, 3):
        w.mark(segment(w.x, w.y, (-2, y - 0.6), (2, y + 0.8), 0.5), "gold", 0.72)
    w.solid(circle(w.x, w.y, 0, 1.4, 2.4), "gold", 2, 0.62, 0.8)
    w.solid(w.band(12.8, 3, 1.1), "gold", 1.1, 0.64)
    w.solid(w.rod([(0, 13), (0, 20)], 1.4), "steel", 1.4, 0.56, 0.9)
    w.solid(w.rod(curve([(0, 19.6), (-6.4, 20), (-5.2, 27)], 12) + [(-5.2, 37)], 1.7), "steel", 1.7, 0.56, 0.9)
    w.solid(w.rod(curve([(0, 19.6), (6.4, 20), (5.2, 27)], 12) + [(5.2, 35.8)], 1.7), "steel", 1.7, 0.56, 0.9)
    w.mark(np.maximum(segment(w.x, w.y, (5.2, 31), (5.2, 35.8), 1.7), 32.4 - w.y + 1.4 * np.sin(w.x * 2)), "blood", 0.62)
    w.mark(segment(w.x, w.y, (4.2, 32), (4.2, 28.4), 0.45), "blood", 0.55)
    r = np.hypot(w.x, w.y - 28.6)
    w.core(circle(w.x, w.y, 0, 28.6, 1.9), 0.98)
    ring = np.maximum(np.abs(r - 9.4) - 0.65, np.abs(np.abs(w.x) - 9.4) - 1.6)
    for d in (np.maximum(np.abs(w.x) - 2.6, np.abs(np.abs(w.y - 28.6) - 4.6 + 0.09 * w.x ** 2) - 0.6), ring):
        w.core(d, 0.74, 0.35)
    w.core(np.maximum(np.abs(w.x) - 2.4, np.abs(np.abs(w.y - 28.6) - 7.8 + 0.09 * w.x ** 2) - 0.5), 0.6, 0.35)


def straw(w):
    """A striped straw with a bend and a sharpened end, and a bulb that is never empty."""
    line = curve([(0, 0.6), (0, 12), (0, 20)], 12)
    d = w.rod(line, 1.9)
    w.solid(d, "bone", 1.9, 0.68, 0.7)
    w.mark(np.maximum(d + 0.1, np.sin(w.y * 1.35 + w.x * 0.9) * -1 + 0.15), "blood", 0.6 - 0.09 * w.x)
    bulb = ellipse(w.x, w.y, 0, 24.6, 5.6, 5.8)
    w.solid(bulb, "glass", 2.4, 0.46, 0.8)
    level = np.maximum(bulb + 1.3, w.y - 27.4 - 0.5 * np.sin(w.x * 1.3))
    w.core(level, np.clip(0.46 + 0.05 * (w.y - 22) - 0.03 * w.x + 0.3 * (np.hypot(w.x - 1.4, w.y - 24) < 1.0), 0.3, 0.95), 0.3)
    w.mark(ellipse(w.x, w.y, -2.9, 26.8, 0.8, 1.8, -0.4), "glass", 1.0)
    w.solid(w.band(18.8, 2.9, 1.0), "iron", 1, 0.6)
    neck = w.rod(curve([(0, 30), (-0.6, 37), (4.6, 36.8)], 14), 1.8, 1.6)
    w.solid(neck, "bone", 1.8, 0.7, 0.7)
    for x, y, u, v in ((-2, 32, 1.8, 32), (-1.8, 34, 2, 33.2), (-0.6, 36.2, 2.2, 34.2)):  # the folds of the bend
        w.mark(segment(w.x, w.y, (x, y), (u, v), 0.35), "bone", 0.25)
    w.solid(w.band(30.2, 2.7, 0.9), "iron", 1, 0.6)
    tip = polygon(w.x, w.y, [(3.8, 38.2), (9.6, 36.4), (4.4, 34.6)])
    w.solid(tip, "bone", 1.2, 0.74)
    w.mark(np.maximum(tip + 0.2, 6.8 - w.x), "blood", 0.55)
    w.core(np.minimum(circle(w.x, w.y, 8.4, 30.2, 1.6), polygon(w.x, w.y, [(7.1, 30.8), (9.7, 30.8), (8.4, 34.2)])), 0.8)


def distaff(w):
    """The Broodmother's: a black leg of a spider, wound full of her silk."""
    w.solid(w.rod(curve([(1.4, 0.8), (-2.2, 10), (1, 20), (0, 27)], 20), 1.6, 1.3), "dark", 1.6, 0.7, 0.9)
    for x, y in ((-2.2, 10), (1, 20)):
        w.solid(circle(w.x, w.y, x, y, 2.1), "dark", 1.8, 0.75, 0.9)
    wool = ellipse(w.x, w.y, 0, 29, 5.4, 8.6)
    w.solid(wool, "bone", 4, 0.56, 0.85, extra=0.24 * (noise(w.x * 2, w.y * 0.6, 70, 1.6) - 0.5))
    for y in (23, 26.4, 29.8, 33.2):
        w.mark(np.maximum(wool, segment(w.x, w.y, (-6, y - 1.6), (6, y + 2.2), 0.35)), "bone", 0.97)
    for s, y in ((-1, 25), (1, 31)):  # the claws that hold it
        w.solid(w.rod(curve([(0, 20), (s * 7.4, y - 3), (s * 5, y + 5)], 10), 1.0, 0.3), "dark", 1, 0.7)
    w.mark(polyline(w.x, w.y, curve([(-4, 24), (-9, 18), (-7.4, 11), (-10, 6)]), 0.3), "bone", 0.9)
    w.core(circle(w.x, w.y, 0, 30, 2.4), 0.94)
    w.core(circle(w.x, w.y, -10, 6, 1.1), 0.7)


def spare_rope(w):
    """The Gatekeeper's: a stub of gallows timber and a noose that stands up out of it."""
    w.solid(w.rod([(0, 0.8), (0, 14)], 2.2), "wood", 2, 0.48, extra=w.grain(71))
    w.solid(w.band(13.4, 3.4, 1.3), "iron", 1.1, 0.58)
    for y in np.arange(15.6, 24.2, 1.7):
        w.solid(segment(w.x, w.y, (-2.2, y - 0.5), (2.2, y + 0.5), 1.0), "leather", 1, 0.78, line=0.45)
    loop = np.abs(ellipse(w.x, w.y, 0, 31.6, 5.6, 7.4)) - 1.2
    w.solid(loop, "leather", 1.2, 0.74)
    for q in np.linspace(0, 6.2, 11):
        w.mark(np.maximum(loop, circle(w.x, w.y, 5.6 * np.cos(q), 31.6 + 7.4 * np.sin(q), 0.55)), "leather", 0.3)
    w.solid(w.rod(curve([(2, 17), (6.4, 15), (5.6, 9), (8, 5)], 10), 0.9, 0.6), "leather", 0.9, 0.72)
    w.core(ellipse(w.x, w.y, 0, 31.6, 2.4, 3.6), 0.8)


DESIGNS = {"StaffTwig": (twig, "Arcane"), "StaffBroom": (broom, "Arcane"), "WandCandle": (candle, "Fire"), "WandNail": (nail, "Physical"), "StaffButcher": (crook, "Physical"),
           "StaffIcicle": (drumstick, "Frost"), "WandSpade": (spade, "Void"), "StaffSpine": (spine, "Lightning"), "StaffLantern": (lantern, "Arcane"), "WandThurible": (thurible, "Fire"),
           "WandSceptre": (sceptre, "Lightning"), "WandThorn": (thorn, "Nature"), "StaffMeatHook": (meathook, "Physical"), "WandRedVow": (red_vow, "Physical"),
           "StaffRotroot": (rotroot, "Nature"), "StaffTyrantFemur": (femur, "Fire"),
 "StaffCradle": (distaff, "Physical"), "StaffNoose": (spare_rope, "Physical"),
           "WandFlies": (jar, "Nature"), "WandFork": (fork, "Arcane"), "WandStraw": (straw, "Physical")}

# NameFront and NameBack of the rows. A merged wand keeps one half of each parent, which tells what it was made of.
NAMES = {"StaffTwig": ("Mildly Menacing", "Twig"), "StaffBroom": ("Sweeping", "Broom"), "StaffButcher": ("Butcher's", "Crook"), "StaffIcicle": ("Everfrozen", "Drumstick"),
         "StaffSpine": ("Borrowed", "Spine"), "StaffLantern": ("Overdue", "Lantern"), "StaffMeatHook": ("Smiling", "Hook"), "StaffRotroot": ("Weeping", "Bough"),
         "StaffTyrantFemur": ("Tyrant's", "Femur"), "StaffCradle": ("Mother's", "Distaff"), "StaffNoose": ("Hanging", "Rope"), "WandCandle": ("Guttering", "Candle"), "WandNail": ("Unburied", "Nail"), "WandSpade": ("Gravedigger's", "Spade"),
         "WandThurible": ("Smouldering", "Thurible"), "WandRedVow": ("Red-Sworn", "Vow"), "WandSceptre": ("Crystalline", "Sceptre"), "WandThorn": ("Thorned", "Branch"),
         "WandFlies": ("Buzzing", "Jar"), "WandFork": ("Choirboy's", "Fork"), "WandStraw": ("Sexton's", "Straw")}


# The weapons of the other classes lie in the same slots.
DESIGNS.update(arms.DESIGNS)
NAMES.update(arms.read_names(json.loads((Path(__file__).resolve().parents[2] / "Content/Data/Items.json").read_text(encoding="utf-8-sig"))))


def trimmed(sprite):
    """Cuts empty borders. Returns the sprite and where it was."""
    solid = sprite[..., 3] > 0
    if not solid.any():
        return sprite[:1, :1], 0, 0
    rows, columns = np.flatnonzero(solid.any(1)), np.flatnonzero(solid.any(0))
    y0, y1, x0, x1 = rows[0], rows[-1] + 1, columns[0], columns[-1] + 1
    return sprite[y0:y1, x0:x1], int(x0), int(y0)


def render(name, size):
    """All sprites of one wand at one size: {sprite name: (pixels, offset x, offset y)}."""
    px.SS = {80: 3, 56: 4, 40: 5}.get(size, 6)  # large sprites need fewer samples
    paint = DESIGNS[name][0]
    out = {}
    for pose in POSES:
        body = Wand(size, pose)
        paint(body)
        out[f"{pose}_{name}_{size}"] = trimmed(px.add_outline(body.a.resolve(0.35)) if size > 16 else body.a.resolve(0.2))
        core = Wand(size, pose, core=True)
        paint(core)
        lit = core.a.mat >= 0
        for element, ramp in ELEMENT_RAMP.items():
            core.a.mat[lit] = px.NAMES.index(ramp)
            out[f"{pose.replace('wand', 'core')}_{name}_{element}_{size}"] = trimmed(core.a.resolve(0.3, coverage=0.42))
    px.SS = 6
    return out


def wire(size):
    """What holds two wands together: a tight coil around the crossing, and loose strands up to both heads."""
    a = Art(size, units=32)
    cx, cy = 9.6, 22.4
    for p in ([(cx, cy - 1), (12.6, 18), (10.4, 14.4), (12.6, 11.6)], [(cx + 1, cy), (14, 19.6), (17.4, 21.6), (20.4, 19.6)]):
        d = polyline(a.X, a.Y, curve(p), 0.42)
        a.put(d - 0.5, "copper", 0.0)
        a.put(d, "copper", 0.78)
    for i in range(3):
        x, y = cx - 1.3 + i * 1.4, cy + 1.3 - i * 1.4
        d = segment(a.X, a.Y, (x - 2.1, y - 1.9), (x + 1.9, y + 2.1), 0.6)
        a.put(d - 0.5, "copper", 0.0)
        a.solid(d, "copper", 0.7, 0.68, 0.85)
    a.put(polyline(a.X, a.Y, curve([(cx - 3.4, cy + 1.6), (cx - 6.4, cy - 0.6), (cx - 6.8, cy + 3)]), 0.4), "copper", 0.7)
    return px.add_outline(a.resolve(0.2)) if size > 32 else a.resolve(0.2)


GLOW = {16: 0, 32: 26, 40: 34, 56: 47, 80: 66}


def glow(element, size):
    """Dithered light around the head."""
    n = GLOW[size]
    y, x = np.mgrid[0:n, 0:n] + 0.5
    r = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    alpha = np.clip(1 - r, 0, 1) ** 1.3 * 0.85
    colours = px.RAMPS[ELEMENT_RAMP[element]]
    level = np.clip(np.floor(alpha * 7 + px.BAYER[(y.astype(int)) % 4, x.astype(int) % 4] + 0.5), 0, 7) / 7
    out = px.blank(n, n)
    pick = np.clip(2 + (level * (len(colours) - 3)).astype(int), 0, len(colours) - 2)
    out[..., :3] = colours[pick]
    out[..., 3] = np.uint8(level * 205)
    return out


def flare(size, step):
    """Sparkle over the head when a wand is ready again, three steps. White, tinted in the game."""
    a = Art(size, units=32)
    dx, dy = np.abs(a.X - 16), np.abs(a.Y - 16)
    long_, short, core = ((8, 4, 2.6), (15, 7, 2.2), (11, 5, 0.9))[step]
    star = np.minimum(dx * 1.0 + dy * 6, dy + dx * 6) - long_
    u, v = np.abs(a.X - a.Y) * 0.707, np.abs(a.X + a.Y - 32) * 0.707
    star = np.minimum.reduce([star, u + v * 6 - short, v + u * 6 - short, np.hypot(dx, dy) - core])
    a.put(star, "bone", 1.0)
    out = a.resolve(0)
    out[out[..., 3] > 0, :3] = 255
    out[..., 3] = np.uint8(out[..., 3] * (0.95, 0.9, 0.55)[step])
    return out


def ghost(size):
    """Outline of a wand, for an empty slot."""
    a = Art(size, units=32)
    t = np.pi / 4
    dx, dy = a.X - 16, a.Y - 16
    along, across = dx * np.cos(t) - dy * np.sin(t), dx * np.sin(t) + dy * np.cos(t)
    d = np.minimum(segment(across, along, (0, -15), (0, 8), 1.6), circle(across, along, 0, 11, 4.6))
    a.put((np.abs(d) < 0.7) & (np.floor((along + across) / 2.6) % 2 == 0), "dark", 0.95)
    return a.resolve(0.1)
