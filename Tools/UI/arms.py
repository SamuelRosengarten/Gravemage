"""The weapons of Warrior, Guardian and Assassin, in the coordinates of wands.py: x across, y from the butt at 0 to the tip at 40.

They go through everything that wands go through, so each one has a core too: the part that glows in the colour of its attack.
One painter for each kind of head, and a few numbers for each weapon. Simple on purpose, until somebody paints them by hand.
"""

import numpy as np

from pixel import box, circle, curve, ellipse, noise, polygon, segment


def grip(w, top, ramp="leather", pommel="iron", r=1.5):
    w.solid(w.rod([(0, 1.6), (0, top)], r), ramp, 1.5, 0.5)
    for y in np.arange(3.4, top - 1, 2.2):
        w.mark(segment(w.x, w.y, (-r, y - 0.5), (r, y + 0.5), 0.3), ramp, 0.16)
    w.solid(circle(w.x, w.y, 0, 1.6, r + 0.9), pommel, 1.8, 0.6, 0.8)


def guard(w, y, half, ramp="iron", thick=1.2):
    w.solid(box(w.x, w.y, -half, y - thick, half, y + thick, 0.8), ramp, 1.2, 0.58, 0.85)


def blade(w, y0, y1, half, ramp="steel", point=6.0, seed=3, wear=0.16):
    d = polygon(w.x, w.y, [(-half, y0), (half, y0), (half * 0.92, y1 - point), (0, y1), (-half * 0.92, y1 - point)])
    w.put(d, ramp, np.where(w.x < 0, 0.74, 0.5) + wear * (noise(w.x * 2, w.y * 0.8, seed, 3) - 0.5))
    return d


def stained(w, d, y, seed=4, ramp="blood"):
    """Blood that ran down from the tip."""
    w.mark(np.maximum(d, y - w.y + 2.6 * noise(w.x * 1.4, w.y * 0.2, seed, 1.5)), ramp, 0.55)


# --- greatswords ----------------------------------------------------------------------------------------------------

def doorstop(w):
    grip(w, 10)
    guard(w, 10.6, 6.4, "iron", 1.3)
    d = blade(w, 12, 40.6, 3.7, "steel", 5, 31, 0.3)
    for x, y in ((-3.7, 19), (3.6, 26), (-3.5, 31)):  # what three hundred years of door do to an edge
        w.mark(np.maximum(circle(w.x, w.y, x, y, 1.1), d), "dark", 0.2)
    stained(w, d, 33.5, 32)
    w.core(segment(w.x, w.y, (0, 14), (0, 30), 0.7), 0.8)


def headstone(w):
    w.solid(w.rod([(0, 1), (0, 24)], 1.7), "wood", 1.6, 0.5, extra=w.grain(33))
    w.solid(w.band(5, 2.6, 1), "iron", 1, 0.55)
    w.solid(w.band(20.6, 3, 1.4), "iron", 1.2, 0.55)
    stone = np.minimum(box(w.x, w.y, -7.4, 22, 7.4, 34, 0.6), np.maximum(ellipse(w.x, w.y, 0, 33.6, 7.4, 6.6), 33 - w.y))
    w.solid(stone, "rock", 2.2, 0.62, 0.8, extra=0.24 * (noise(w.x, w.y, 34, 2.4) - 0.5))
    w.mark(np.maximum(stone + 0.4, w.y - 25 - 2 * noise(w.x, w.y, 35, 2)), "nature", 0.45)
    w.core(np.minimum(segment(w.x, w.y, (0, 27), (0, 37), 0.8), segment(w.x, w.y, (-3, 33.6), (3, 33.6), 0.8)), 0.85)


def weathervane(w):
    grip(w, 10, "leather", "copper")
    w.solid(w.rod([(0, 10), (0, 38)], 1.3, 0.9), "iron", 1.3, 0.5)
    w.solid(segment(w.x, w.y, (-9, 26), (8, 26), 0.9), "copper", 1, 0.6)
    w.solid(polygon(w.x, w.y, [(7, 29.6), (13, 26), (7, 22.4)]), "copper", 1.2, 0.64)
    w.solid(polygon(w.x, w.y, [(-7, 26), (-12.4, 30.4), (-11, 26), (-12.4, 21.6)]), "copper", 1.2, 0.56)
    w.solid(circle(w.x, w.y, 0, 18.6, 2.1), "copper", 1.8, 0.62, 0.8)
    w.core(polygon(w.x, w.y, [(0, 42), (-2.2, 34), (0.4, 34.6), (-0.8, 29), (2.4, 36), (0.4, 35.6)]), 0.9)
    w.core(circle(w.x, w.y, 0, 26, 1.5), 0.95)


def plough(w):
    w.solid(w.rod([(0, 1), (0, 25)], 1.6), "wood", 1.5, 0.52, extra=w.grain(36))
    w.solid(segment(w.x, w.y, (-4.6, 5), (4.6, 5), 1.2), "wood", 1.2, 0.6)
    w.solid(w.band(21.4, 3, 1.5), "iron", 1.2, 0.56)
    share = polygon(w.x, w.y, [(-9.4, 24), (9, 23), (6.4, 32), (0, 41.6), (-5, 33)])
    w.put(share, "steel", np.where(w.x < 0.8 - (w.y - 24) * 0.04, 0.72, 0.46) + 0.16 * (noise(w.x, w.y, 37, 3) - 0.5))
    w.mark(np.maximum(share, w.y - 27 - 2.2 * noise(w.x, w.y * 0.4, 38, 2)), "leather", 0.35)
    stained(w, share, 35, 39)
    w.core(segment(w.x, w.y, (0, 27), (0, 35), 0.8), 0.8)


def heirloom(w):
    grip(w, 10, "cloth3", "gold")
    w.solid(w.rod(curve([(-7, 8.6), (0, 12), (7, 8.6)], 10), 1.2), "gold", 1.2, 0.62, 0.9)
    d = blade(w, 12, 40.8, 3, "iron", 8, 40)
    w.core(np.maximum(d + 1.5, 15 - w.y), np.clip(0.55 + 0.03 * (w.y - 14) + 0.2 * np.sin(w.y * 0.9 + w.x), 0.3, 1))


def headsman(w):
    grip(w, 11, "leather", "iron")
    guard(w, 11.4, 5, "iron")
    d = box(w.x, w.y, -5, 13, 5, 39.4, 0.5)
    w.put(d, "steel", np.where(w.x < 0, 0.76, 0.52) + 0.14 * (noise(w.x * 2, w.y * 0.7, 41, 3) - 0.5))
    stained(w, d, 32, 42)
    w.mark(circle(w.x, w.y, 0, 36.4, 0.9), "dark", 0.1)
    for y in (18, 20.6, 23.2):  # sorry for the wait
        w.mark(segment(w.x, w.y, (-2.8, y), (2.6 - 0.4 * (y - 18), y), 0.32), "dark", 0.25)
    w.core(np.maximum(d + 0.1, np.abs(w.x - 4.3) - 0.7), 0.85)


def poker(w):
    grip(w, 11, "leather", "gold")
    w.solid(w.band(12, 2.8, 0.9), "gold", 1, 0.6)
    w.solid(w.rod([(0, 12), (0, 27)], 1.5), "iron", 1.4, 0.45)
    w.solid(w.rod(curve([(0, 26), (5.4, 27), (4.4, 32)], 10), 1.1, 0.5), "iron", 1.1, 0.5)
    hot = np.minimum(w.rod([(0, 25), (0, 36)], 1.7), polygon(w.x, w.y, [(-2.6, 35), (2.6, 35), (0, 42)]))
    w.core(hot, np.clip(0.4 + 0.045 * (w.y - 25), 0.3, 1))


def verdict(w):
    grip(w, 10, "blood", "gold")
    w.solid(polygon(w.x, w.y, [(-9, 13.4), (-7.4, 9.4), (0, 11), (7.4, 9.4), (9, 13.4), (0, 14)]), "gold", 1.4, 0.6, 0.9)
    d = blade(w, 13, 41.4, 4.4, "iron", 7, 43)
    for s in (-1, 1):
        w.solid(polygon(w.x, w.y, [(s * 4, 17), (s * 7.4, 21.4), (s * 4, 22)]), "iron", 1, 0.6, 0.9)
    w.core(np.maximum(d + 2.4, 15 - w.y), np.clip(0.75 - 0.02 * (w.y - 20), 0.4, 1))
    w.core(circle(w.x, w.y, 0, 11.6, 1.7), 0.95)


def good_arm(w):
    line = curve([(0, 1), (-3, 11), (2.4, 20), (0, 28)], 20)
    w.solid(w.rod(line, 2.6, 2.2), "wood", 2.2, 0.42, extra=w.grain(44))
    for x, y, u, v in ((0, 27, -7, 36), (0, 27, -2.4, 40.4), (0, 27, 2.6, 40.8), (0, 27, 7, 36.6), (0, 24, 8, 27)):  # five long fingers
        w.solid(w.rod(curve([(x, y), ((x + u) / 2 - 1.4, (y + v) / 2), (u, v)], 8), 1.7, 0.5), "wood", 1.4, 0.45)
    w.solid(ellipse(w.x, w.y, -3.4, 17, 1.2, 2.6, 0.6), "nature", 1.3, 0.55)
    w.core(ellipse(w.x, w.y, 0, 28, 2.3, 2.7), 0.9)
    w.core(w.rod([(-1.4, 10), (0.8, 16), (0.6, 21)], 0.5), 0.6)


# --- sword and shield: the blade behind, the shield in front ----------------------------------------------------------

def behind(w, ramp="steel", half=2.0, tip=41.0):
    """The sword leans out from behind the shield."""
    w.solid(w.rod([(0, 0.6), (0, 8)], 1.3), "leather", 1.2, 0.5)
    w.solid(circle(w.x, w.y, 0, 0.8, 1.8), "gold", 1.4, 0.6)
    return blade(w, 8, tip, half, ramp, 5, 45)


def round_shield(w, rim, face, r=9.4, y=20.0):
    d = circle(w.x, w.y, 0, y, r)
    w.solid(d, rim, 2, 0.58, 0.9)
    w.put(d + 1.9, rim, 0.12)
    w.solid(d + 2.4, face, 4.4, 0.56, 0.6)
    return d + 2.4


def tall_shield(w, rim, face, half=8.0, y0=9.0, y1=31.0):
    d = polygon(w.x, w.y, [(-half, y1), (half, y1), (half, y0 + 7), (0, y0), (-half, y0 + 7)])
    w.solid(d, rim, 1.8, 0.58, 0.9)
    w.put(d + 1.7, rim, 0.12)
    w.put(d + 2.1, face, np.where(w.x < 0, 0.62, 0.46) + 0.2 * (noise(w.x, w.y * 0.6, 46, 2.6) - 0.5))
    return d + 2.1


def potlid(w):
    behind(w, "steel", 2.4)
    d = round_shield(w, "iron", "copper")
    w.mark(np.abs(circle(w.x, w.y, 0, 20, 4.6)) - 0.35, "copper", 0.2)
    w.solid(box(w.x, w.y, -2.6, 18.8, 2.6, 21.2, 1), "wood", 1.2, 0.6)
    w.core(np.maximum(circle(w.x, w.y, -3.4, 24.6, 1.1), d), 0.9)
    w.core(circle(w.x, w.y, 0, 34.5, 0.9), 0.8)


def tombdoor(w):
    behind(w, "iron")
    d = tall_shield(w, "iron", "rock", 8.6)
    w.mark(np.maximum(d, np.abs(w.x) - 0.35), "dark", 0.1)
    w.solid(np.abs(circle(w.x, w.y, 3.2, 20, 1.9)) - 0.6, "iron", 0.7, 0.66)
    w.core(np.minimum(segment(w.x, w.y, (0, 22), (0, 29), 0.7), segment(w.x, w.y, (-2.4, 26.6), (2.4, 26.6), 0.7)), 0.85)


def doorman(w):
    behind(w, "wood", 1.6, 37)
    d = tall_shield(w, "gold", "wood", 8.2)
    for x in (-3.6, 3.6):
        w.mark(np.maximum(d, np.abs(np.abs(w.x - x) - 1.7) - 0.3), "wood", 0.15)
    w.solid(circle(w.x, w.y, 0, 18, 2.0), "gold", 1.8, 0.66, 0.9)
    for s in (-1, 1):  # it has always been watching
        w.core(ellipse(w.x, w.y, s * 2.8, 25.6, 1.6, 1.0, s * 0.3), 0.95)


def hearse(w):
    behind(w, "iron", 1.6)
    d = tall_shield(w, "iron", "dark", 8.6)
    w.mark(np.maximum(d, np.abs(w.y - 21) - 0.5), "iron", 0.5)
    flames = polygon(w.x, w.y, [(-6, 13), (6, 13), (6.4, 20), (4, 18.6), (3.4, 26), (0.6, 21), (-1.6, 29.6), (-3.4, 20.6), (-6, 23)])
    w.core(np.maximum(flames, d), np.clip(1.05 - 0.035 * (w.y - 12), 0.4, 1))


def platter(w):
    behind(w, "bone", 1.4)
    d = round_shield(w, "steel", "steel", 10)
    w.mark(np.abs(circle(w.x, w.y, 0, 20, 5.4)) - 0.4, "steel", 0.3)
    w.mark(np.maximum(ellipse(w.x, w.y, 0.6, 19.6, 4.4, 3.6, 0.3) + noise(w.x, w.y, 47, 2), d), "blood", 0.5)
    w.core(np.maximum(np.abs(circle(w.x, w.y, 0, 20, 8.4)) - 0.55, w.x + w.y - 20), 0.9)


def flag(w):
    w.solid(w.rod([(0, 0.6), (0, 38)], 1.2), "wood", 1.2, 0.52)
    w.solid(polygon(w.x, w.y, [(-1.8, 37), (1.8, 37), (0, 42)]), "gold", 1.2, 0.66)
    cloth = polygon(w.x, w.y, [(0, 35), (11, 33.6), (8.6, 28.6), (11.4, 23), (7, 20.6), (6, 17), (3.4, 20.4), (0, 19)])
    w.put(cloth, "cloth3", 0.56 + 0.2 * np.sin(w.x * 0.9 + w.y * 0.25) + 0.1 * (noise(w.x, w.y, 48, 2) - 0.5))
    w.mark(np.maximum(cloth, circle(w.x, w.y, 7.4, 31.2, 1.1)), "dark", 0.1)
    d = circle(w.x, w.y, -2.2, 11, 6.4)
    w.solid(d, "gold", 1.8, 0.58, 0.9)
    w.solid(d + 2, "cloth3", 3, 0.5)
    w.core(np.minimum(circle(w.x, w.y, 4.6, 28, 2.1), box(w.x, w.y, 3.6, 24.4, 5.6, 27, 0.4)), 0.92)  # a skull, more or less
    w.core(circle(w.x, w.y, -2.2, 11, 1.6), 0.8)


def cellar_lid(w):
    behind(w, "steel", 2.8)
    d = round_shield(w, "iron", "wood", 9.8)
    for x in (-4, 0, 4):
        w.mark(np.maximum(d, np.abs(w.x - x) - 0.3), "wood", 0.14)
    ice = np.maximum(d - 1.6, w.y - 19 - 3.4 * np.abs(np.sin(w.x * 0.9)))
    w.core(ice, np.clip(0.5 + 0.06 * (22 - w.y) + 0.2 * (noise(w.x, w.y, 49, 2) - 0.5), 0.35, 1))


def refusal(w):
    behind(w, "iron", 2.4)
    d = tall_shield(w, "gold", "blood", 9)
    for s in (-1, 1):
        w.solid(polygon(w.x, w.y, [(s * 8, 31), (s * 12, 36), (s * 9, 26)]), "gold", 1.2, 0.6, 0.9)
    heart = np.minimum.reduce([circle(w.x, w.y, -2, 24, 2.9), circle(w.x, w.y, 2, 24, 2.9), polygon(w.x, w.y, [(-4.7, 23.4), (4.7, 23.4), (0, 15.6)])])
    w.mark(np.maximum(heart - 0.9, d), "dark", 0.1)
    w.core(heart, np.where(w.x < 0, 0.9, 0.66))


def bark(w):
    behind(w, "wood", 1.8, 38)
    d = polygon(w.x, w.y, [(-7, 31.6), (-2, 33.4), (4, 31.4), (8.4, 32.6), (8, 17), (4.6, 11), (0, 8.4), (-6, 12.4), (-8.6, 21)])
    w.solid(d, "wood", 2.4, 0.42, 0.8, extra=0.34 * (noise(w.x * 1.8, w.y * 0.35, 50, 2) - 0.5))
    w.solid(ellipse(w.x, w.y, 6.6, 13.4, 2.6, 1.3, 0.7), "nature", 1.3, 0.6)
    for s in (-1, 1):
        w.core(ellipse(w.x, w.y, s * 3, 24.6, 1.5, 2.0, s * 0.4), 0.9)
    w.core(np.maximum(ellipse(w.x, w.y, 0, 17.4, 3.8, 1.8), -0.6 - 1.2 * np.sin(w.x * 2.4) + 0.2), 0.7)


# --- pairs of daggers: two of them, crossed ---------------------------------------------------------------------------

class Tilted:
    """The same painter for something that leans to one side of the axis and is a little smaller."""

    def __init__(self, w, side, k=0.92):
        t = np.radians(22) * side
        x, y = w.x - side * 1.6, w.y - 19
        self.w = w
        self.x, self.y = (x * np.cos(t) - y * np.sin(t)) / k, (x * np.sin(t) + y * np.cos(t)) / k + 19

    def __getattr__(self, name):
        found = getattr(type(self.w), name)
        return lambda *a, **b: found(self, *a, **b)

    @property
    def a(self):
        return self.w.a

    @property
    def k(self):
        return self.w.k

    @property
    def core_only(self):
        return self.w.core_only


def pair(paint):
    def both(w):
        for side in (1, -1):
            paint(Tilted(w, side))
    return both


def handle(w, ramp="leather", metal="iron", half=4.0):
    w.solid(w.rod([(0, 4), (0, 13)], 1.5), ramp, 1.4, 0.5)
    w.solid(circle(w.x, w.y, 0, 3.8, 2.0), metal, 1.6, 0.6)
    if half:
        w.solid(box(w.x, w.y, -half, 12.8, half, 14.8, 0.8), metal, 1.1, 0.58, 0.85)


def spoon(w):
    w.solid(w.rod([(0, 4), (0, 25)], 1.3, 1.0), "steel", 1.2, 0.54, 0.9)
    bowl = ellipse(w.x, w.y, 0, 31, 3.6, 6.2)
    w.solid(bowl, "steel", 2.4, 0.6, 0.9)
    w.mark(bowl + 1.6, "steel", 0.36)
    w.core(np.maximum(bowl + 0.2, 34.4 - w.y), 0.8)


def letter_opener(w):
    handle(w, "bone", "gold", 3.4)
    d = blade(w, 14.6, 38, 1.9, "gold", 9, 51)
    w.core(np.maximum(d + 0.9, 17 - w.y), 0.8)


def needle(w):
    w.solid(w.rod([(0, 4), (0, 12)], 1.7), "bone", 1.6, 0.62)
    w.solid(np.abs(circle(w.x, w.y, 0, 4.4, 1.8)) - 0.6, "bone", 0.7, 0.66)
    w.solid(w.rod([(0, 12), (0, 40)], 1.0, 0.3), "steel", 0.9, 0.66, 0.9)
    w.core(w.rod([(0, 30), (0, 39)], 0.8, 0.4), 0.9)


def censer(w):
    w.solid(np.abs(circle(w.x, w.y, 0, 5, 1.9)) - 0.6, "gold", 0.8, 0.64)
    for i in range(6):
        w.mark(circle(w.x, w.y, 0, 8.4 + i * 2.7, 1.1), "gold", 0.85 if i % 2 else 0.5)
    w.solid(circle(w.x, w.y, 0, 30, 5.6), "gold", 4, 0.56, 0.95)
    w.solid(polygon(w.x, w.y, [(-1.6, 35), (1.6, 35), (0, 39)]), "gold", 1, 0.66)
    w.core(np.maximum(np.abs(w.y - 30) - 1.5, np.abs(w.x) - 4.4), 0.94)


def dose(w):
    handle(w, "leather", "iron")
    d = polygon(w.x, w.y, curve([(-2.8, 14.6), (-3.6, 28), (2.6, 39)], 12) + curve([(2.6, 39), (2.8, 26), (2.6, 14.6)], 10))
    w.put(d, "iron", np.where(w.x < 0, 0.66, 0.44))
    w.core(np.maximum(d + 0.7, 23 - w.y - 2.4 * np.sin(w.x * 1.7)), np.clip(0.6 + 0.02 * (w.y - 24), 0.3, 1))
    w.core(ellipse(w.x, w.y, 3.6, 27, 0.9, 1.5), 0.85)


def obituary(w):
    handle(w, "dark", "bone", 3.6)
    d = box(w.x, w.y, -2.8, 14.6, 2.8, 35.6, 0.4)
    w.put(d, "iron", np.where(w.x < 0, 0.6, 0.4))
    paper = polygon(w.x, w.y, [(-4.6, 19), (4.2, 18.2), (5, 29.6), (-3.8, 30.6)])
    w.solid(paper, "bone", 1, 0.68, 0.6)
    for y in (21, 23, 25):
        w.mark(segment(w.x, w.y, (-2.8, y), (3, y - 0.2), 0.32), "dark", 0.3)
    w.core(circle(w.x, w.y, 2.2, 28, 1.7), 0.85)
    w.core(np.maximum(d + 0.6, 32 - w.y), 0.7)


def icicle(w):
    w.solid(w.rod([(0, 4), (0, 13)], 1.7), "cloth", 1.6, 0.56)
    for y in (6, 8.4, 10.8):
        w.mark(segment(w.x, w.y, (-1.7, y - 0.4), (1.7, y + 0.4), 0.3), "cloth", 0.2)
    d = polygon(w.x, w.y, [(-2.9, 13), (2.9, 13), (2.2, 24), (0.9, 32), (0, 40), (-1.5, 30), (-2.1, 22)])
    w.core(d, np.where(w.x < -0.4, 0.95, 0.6) + 0.14 * (noise(w.x, w.y * 0.5, 52, 2) - 0.5))


def both_sides(w):
    handle(w, "blood", "gold", 4.8)
    d = polygon(w.x, w.y, [(-0.6, 14.6), (3.4, 14.6), (4, 28), (-0.4, 39.6)])  # half of a sword, and the pair makes it whole
    w.put(d, "iron", 0.62 - 0.06 * w.x)
    w.core(np.maximum(d, w.x - 0.9), 0.85)


def splinter(w):
    line = curve([(1.4, 3.4), (-2.4, 14), (1.6, 24), (0, 39)], 18)
    w.solid(w.rod(line, 2.5, 0.4), "wood", 2, 0.44, extra=w.grain(53))
    w.solid(polygon(w.x, w.y, [(0, 20), (4.6, 25.4), (1, 24)]), "wood", 1, 0.5)
    w.solid(ellipse(w.x, w.y, -3, 16, 1.1, 2.3, 0.7), "nature", 1.2, 0.58)
    w.core(w.rod(line[7:], 1.0, 0.3), 0.75)


# --- the Broodmother's and the Gatekeeper's ---------------------------------------------------------------------------

def foreleg(w):
    """A leg of three joints, black and bristled, that ends in a hook."""
    line = curve([(0, 1), (-2.6, 9), (-3.6, 16), (1.4, 24), (4.2, 30)], 24)
    w.solid(w.rod(line, 2.0, 1.7), "dark", 1.8, 0.62, 0.9)
    claw = curve([(4.2, 30), (4.0, 36.5), (-0.6, 39.6), (-5.2, 37.4)], 14)
    w.solid(w.rod(claw, 1.9, 0.3), "iron", 1.6, 0.55, 0.9)
    for x, y, s in ((-2.6, 9, -1), (-3.6, 16, -1), (1.4, 24, 1), (4.4, 29.6, 1)):
        w.solid(circle(w.x, w.y, x, y, 2.4), "dark", 2, 0.7, 0.9)
        for k in (-1.6, 0.4, 2.2):
            w.solid(segment(w.x, w.y, (x + s * 1.6, y + k), (x + s * 4.4, y + k + 1.8), 0.3), "bone", 0.5, 0.6)
    for y in (4.4, 6.2, 8.0, 12.4):  # silk where the hands go
        w.mark(segment(w.x, w.y, (-4.6, y - 0.6), (0.6, y + 0.9), 0.45), "bone", 0.92)
    w.core(w.rod(claw[5:], 0.7, 0.3), 0.85)


def egg_sac(w):
    """A pale sac of silk in front of a short fang. Something inside looks out."""
    behind(w, "bone", 1.5, 38)
    d = np.minimum(ellipse(w.x, w.y, 0, 19, 9.4, 11.4), ellipse(w.x, w.y, -4.6, 27, 4.4, 4.6))
    w.solid(d, "bone", 5, 0.52, 0.85, extra=0.2 * (noise(w.x, w.y, 60, 2.2) - 0.5))
    for a, b in (((-9, 14), (8, 27)), ((-8, 25), (9, 13)), ((-6, 9), (3, 31)), ((-9.4, 20), (9.4, 21))):
        w.mark(np.maximum(d, segment(w.x, w.y, a, b, 0.32)), "bone", 0.95)
    for x, y, r in ((-1.6, 16.6, 2.3), (3.6, 21.6, 1.7), (-3.6, 22.6, 1.4)):
        w.core(circle(w.x, w.y, x, y, r), 0.9)


def widow_fang(w):
    handle(w, "dark", "iron", 2.6)
    d = polygon(w.x, w.y, curve([(-3, 14.6), (-4.6, 27), (-1.6, 35), (4.4, 39.6)], 14) + curve([(4.4, 39.6), (1.4, 31), (0.6, 23), (2.8, 14.6)], 12))
    w.put(d, "dark", np.where(w.x < -1.2, 0.82, 0.56))
    w.mark(np.maximum(d, np.abs(circle(w.x, w.y, -0.4, 19, 2.4)) - 0.4), "bone", 0.6)
    w.core(w.rod(curve([(-1.4, 24), (-1.6, 31), (2.2, 37)], 10), 0.9, 0.3), 0.9)


def toll_axe(w):
    """A bearded axe that is too big, with the toll cut into it."""
    w.solid(w.rod([(0, 1), (0, 37)], 1.6), "wood", 1.5, 0.48, extra=w.grain(62))
    for y in (3, 5.6, 8.2):
        w.mark(segment(w.x, w.y, (-1.6, y - 0.5), (1.6, y + 0.5), 0.35), "leather", 0.5)
    head = polygon(w.x, w.y, curve([(-1.4, 37), (4, 38), (12.4, 41.4)], 8) + curve([(12.4, 41.4), (14.6, 31), (10.6, 19.6)], 12)
                   + curve([(10.6, 19.6), (7.4, 27), (1.4, 28.4)], 8) + [(-1.4, 28.4)])
    w.put(head, "iron", np.where(w.x < 8.6, 0.48, 0.74) + 0.16 * (noise(w.x * 1.4, w.y, 63, 2.6) - 0.5))
    w.solid(polygon(w.x, w.y, [(-1.4, 30), (-7.6, 33), (-1.4, 36)]), "iron", 1.2, 0.55, 0.9)
    w.solid(w.band(28.6, 2.4, 1), "copper", 1, 0.6)
    w.solid(w.band(36.6, 2.4, 1), "copper", 1, 0.6)
    stained(w, head, 36.4, 64)
    w.core(np.maximum(head + 0.2, -np.abs(circle(w.x, w.y, 1.4, 30.6, 12.4)) + 0.0 + (np.abs(circle(w.x, w.y, 1.4, 30.6, 11.2)) - 0.55) * 2), 0.9)


def gallows_trap(w):
    """A hatch of the scaffold, planks and iron, with the noose hung on it."""
    behind(w, "iron", 2.0)
    d = box(w.x, w.y, -9, 9, 9, 31, 0.8)
    w.solid(d, "wood", 2.4, 0.46, 0.8, extra=0.2 * (noise(w.x * 2, w.y * 0.3, 65, 2) - 0.5))
    for x in (-4.5, 0, 4.5):
        w.mark(np.maximum(d, np.abs(w.x - x) - 0.3), "wood", 0.12)
    for y in (12, 28):
        w.solid(np.maximum(d, np.abs(w.y - y) - 1.5), "iron", 1, 0.6)
    w.core(segment(w.x, w.y, (0, 31), (0, 23.4), 0.9), 0.85)
    for y in (23, 21.4):
        w.core(segment(w.x, w.y, (-1.6, y), (1.6, y), 0.7), 0.9)
    w.core(np.abs(ellipse(w.x, w.y, 0, 16.6, 4.0, 4.4)) - 0.85, 0.9)


def hangnail(w):
    """A long square nail out of the gallows, its head bent over, rope around the grip."""
    w.solid(w.rod([(0, 4), (0, 13)], 1.6), "leather", 1.4, 0.62)
    for y in range(5, 13, 2):
        w.mark(segment(w.x, w.y, (-1.6, y - 0.4), (1.6, y + 0.6), 0.4), "copper", 0.6)
    w.solid(box(w.x, w.y, -4.4, 12.6, 3.4, 15, 0.4), "iron", 1.1, 0.52)
    d = polygon(w.x, w.y, [(-2.2, 14.8), (2.2, 14.8), (1.5, 30), (0.4, 40.4), (-1.2, 31)])
    w.put(d, "iron", np.where(w.x < 0, 0.7, 0.42) + 0.2 * (noise(w.x * 2, w.y, 66, 2) - 0.5))
    stained(w, d, 33, 67)
    w.core(np.maximum(d + 0.9, 20 - w.y), 0.75)


DESIGNS = {
    "SwordDoorstop": (doorstop, "Physical"), "SwordHeadstone": (headstone, "Physical"), "SwordWeathervane": (weathervane, "Lightning"),
    "SwordPlough": (plough, "Physical"), "SwordHeirloom": (heirloom, "Void"), "SwordPoker": (poker, "Fire"), "SwordHeadsman": (headsman, "Physical"),
    "SwordVerdict": (verdict, "Physical"), "SwordGrandfather": (good_arm, "Nature"),
    "SwordForeleg": (foreleg, "Physical"), "SwordToll": (toll_axe, "Physical"), "ShieldEggSac": (egg_sac, "Physical"), "ShieldGallows": (gallows_trap, "Physical"),
    "DaggerWidow": (pair(widow_fang), "Nature"), "DaggerTrapdoor": (pair(hangnail), "Physical"),
    "ShieldPotlid": (potlid, "Physical"), "ShieldTombdoor": (tombdoor, "Physical"), "ShieldDoorman": (doorman, "Arcane"), "ShieldPlatter": (platter, "Physical"),
    "ShieldCellar": (cellar_lid, "Frost"), "ShieldRam": (hearse, "Fire"), "ShieldBanner": (flag, "Arcane"), "ShieldRefusal": (refusal, "Physical"), "ShieldBark": (bark, "Nature"),
    "DaggerSpoons": (pair(spoon), "Physical"), "DaggerLetters": (pair(letter_opener), "Physical"), "DaggerNeedles": (pair(needle), "Physical"),
    "DaggerCenser": (pair(censer), "Void"), "DaggerIcicles": (pair(icicle), "Frost"), "DaggerRegret": (pair(dose), "Nature"), "DaggerObituary": (pair(obituary), "Arcane"),
    "DaggerBothSides": (pair(both_sides), "Physical"), "DaggerSplinters": (pair(splinter), "Nature"),
}


def read_names(items):
    """NameFront and NameBack of the rows of Items.json, by id."""
    return {row["Id"]: (row["Wand"]["NameFront"], row["Wand"]["NameBack"]) for row in items if row["Id"] in DESIGNS}
