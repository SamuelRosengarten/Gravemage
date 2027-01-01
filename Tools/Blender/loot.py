"""Everything that enemies drop, in plain Python (no bpy). Centimetres, Z up, the camera looks from -X.

On screen one pixel is about 2.3 cm, so a model is 10 to 20 pixels tall. That is why everything here is chunky, leans a
little and is made of a few strong blocks of light and dark: anything thinner than 3 cm disappears.
"""

import math
import random

import kit
import rpg_mesh as shapes

# Flat colours made for loot: (colour, roughness, metal, glow colour, glow strength), as PLAIN in import_courtyard.py.
# Models tint the pale ones through their vertices. The glow cannot be tinted, so every glow has a material of its own.
MATERIALS = {
    "loot_matte": ((0.85, 0.85, 0.85), 0.85, 0.0, (0, 0, 0), 0.0),
    "loot_gloss": ((0.9, 0.9, 0.9), 0.16, 0.0, (0, 0, 0), 0.0),
    # Real metal would be black at night, with nothing around it to reflect
    "loot_metal": ((0.8, 0.8, 0.86), 0.3, 0.35, (0, 0, 0), 0.0),
    "loot_gold": ((1.0, 0.64, 0.14), 0.24, 0.2, (1.0, 0.45, 0.04), 0.6),
    "loot_glow_red": ((0.7, 0.01, 0.02), 0.1, 0.0, (1.0, 0.015, 0.03), 1.0),
    "loot_glow_blue": ((0.02, 0.12, 0.8), 0.1, 0.0, (0.02, 0.2, 1.0), 1.2),
    "loot_glow_green": ((0.12, 0.6, 0.05), 0.12, 0.0, (0.2, 1.0, 0.08), 0.8),
    "loot_glow_ice": ((0.35, 0.75, 1.0), 0.1, 0.0, (0.2, 0.7, 1.0), 0.8),
    "loot_glow_violet": ((0.4, 0.08, 0.9), 0.1, 0.0, (0.5, 0.08, 1.0), 1.5),
    "loot_glow_amber": ((1.0, 0.5, 0.12), 0.3, 0.0, (1.0, 0.38, 0.05), 2.4),
    "loot_glow_soul": ((0.4, 1.0, 0.85), 0.2, 0.0, (0.15, 1.0, 0.75), 1.5),
    # Painted highlights
    "loot_shine": ((1.0, 1.0, 1.0), 0.3, 0.0, (1.0, 0.95, 0.9), 0.9),
}
# The ones of the courtyard that loot uses as they are
SHARED = ("flesh", "fat", "guts", "skin", "bone", "wax", "iron")
# Light without substance: additive, coloured and faded by the vertices.
LIGHT = "loot_light"
# Nothing is larger than this in any direction, except a heap of gold. The mage is 140 tall.
LARGEST = 48

WOOD, DARK_WOOD, STRAW = (0.42, 0.2, 0.08), (0.2, 0.1, 0.06), (0.95, 0.66, 0.24)
STEEL, DARK_STEEL, RUST = (0.95, 0.98, 1.0), (0.34, 0.35, 0.42), (0.6, 0.24, 0.1)
BRASS = (1.0, 0.68, 0.24)
BLACK = (0.03, 0.02, 0.04)


class Loot(kit.Part):
    def put(self, shape, material, at=(0, 0, 0), rot=(0, 0, 0), tint=(1, 1, 1), flat=False):
        verts, faces = shape
        if shapes.signed_volume(verts, faces) < 0:
            faces = [f[::-1] for f in faces]
        self.add((verts, faces), material, at, rot, shift=(0, 0), tint=tint, smooth=not flat)

    def turn(self, rot):
        self.verts = [shapes.rotate(v, rot) for v in self.verts]
        return self

    def scale(self, amount):
        self.verts = [tuple(c * amount for c in v) for v in self.verts]
        return self

    def finish(self, tilt=(0, 0, 0)):
        """Leans it, fits its size, puts the origin in the middle, and paints soft shade towards the ground into the colours."""
        self.turn(tilt)
        size = max(max(v[k] for v in self.verts) - min(v[k] for v in self.verts) for k in range(3))
        if size > LARGEST and self.name != "GoldLarge":
            self.scale(LARGEST / size)
        kit._centred(self)
        high = max(v[2] for v in self.verts)
        for i, face in enumerate(self.faces):
            self.colors[i] = [tuple(min(1.0, c * (0.5 + 0.5 * max(0.0, (self.verts[v][2] + high) / (2 * high)) ** 0.7)) for c in color)
                              for v, color in zip(face, self.colors[i])]
        return self


# Shapes that rpg_mesh does not have

def torus(radius, thick, sides=18, around=7, squash=1.0):
    """Lies flat around the origin."""
    verts, faces = [], []
    for i in range(sides):
        a = math.tau * i / sides
        for j in range(around):
            b = math.tau * j / around
            r = radius + thick * math.cos(b)
            verts.append((r * math.cos(a), r * math.sin(a), thick * squash * math.sin(b)))
    for i in range(sides):
        for j in range(around):
            k, m = (i + 1) % sides, (j + 1) % around
            faces.append((i * around + j, k * around + j, k * around + m, i * around + m))
    return verts, faces


def plate(outline, thick):
    """A flat piece cut from a sheet. The outline is in the YZ plane, any simple shape that is seen whole from its middle."""
    count = len(outline)
    cy, cz = sum(p[0] for p in outline) / count, sum(p[1] for p in outline) / count
    verts = [(x, y, z) for x in (-thick / 2, thick / 2) for y, z in outline] + [(-thick / 2, cy, cz), (thick / 2, cy, cz)]
    faces = []
    for i in range(count):
        j = (i + 1) % count
        faces += [(i, i + count, j + count, j), (j, 2 * count, i), (i + count, 2 * count + 1, j + count)]
    return verts, faces


def spiral(radius, bottom, top, turns, steps=26, taper=1.0):
    result = []
    for i in range(steps + 1):
        t = i / steps
        a, r = math.tau * turns * t, radius * (1 + (taper - 1) * t)
        result.append((math.cos(a) * r, math.sin(a) * r, bottom + (top - bottom) * t))
    return result


def lump(rx, ry, rz, seed, rough=0.12, sides=10, rings=7):
    return shapes.rock(rx, ry, rz, seed, rough, sides, rings)


def crystal(p, material, at, radius, height, rot=(0, 0, 0)):
    """Pointed at both ends, centred on `at`."""
    h = height / 2
    p.put(shapes.lathe([(0, -h), (radius, -h * 0.25), (radius * 0.9, h * 0.3), (0, h)], 6), material, at, rot, flat=True)


def eye(p, at, size, yaw=0.0, lean=0.0, iris=(0.12, 0.75, 0.2)):
    """Looks towards -X at yaw 0."""
    p.put(shapes.ball(size, size, size, 14, 9), "loot_gloss", at, tint=(1.0, 0.93, 0.8))
    for depth, wide, thick, color, material in ((0.86, 0.6, 0.2, iris, "loot_gloss"), (0.98, 0.34, 0.12, BLACK, "loot_gloss")):
        out = shapes.rotate((-size * depth, 0, 0), (0, lean, yaw))
        p.put(shapes.ball(size * thick, size * wide, size * wide, 10, 6), material, tuple(a + b for a, b in zip(at, out)), (0, lean, yaw), color)


def drips(p, at, radius, seed, material="flesh", count=4, length=7):
    rng = random.Random(seed)
    for i in range(count):
        a = math.tau * (i + rng.uniform(-0.2, 0.2)) / count
        x, y = at[0] + math.cos(a) * radius, at[1] + math.sin(a) * radius
        drop = length * rng.uniform(0.6, 1.3)
        p.put(shapes.tube([(x, y, at[2] + 2), (x, y, at[2] - drop * 0.5), (x, y, at[2] - drop)], [1.7, 1.4, 2.0], 6), material)


def tooth(p, at, size, rot=(0, 0, 0), tint=(1.0, 0.92, 0.72)):
    """A fang that points up."""
    p.put(shapes.lathe([(0, 0), (size * 0.36, 0), (size * 0.34, size * 0.4), (0, size)], 7), "loot_gloss", at, rot, tint)


# Gold

def coin(p, at, rot=(0, 0, 0), radius=9.0, tint=(1, 1, 1)):
    p.put(shapes.lathe([(0, -1.7), (radius, -1.7), (radius, 1.7), (0, 1.7)], 12), "loot_gold", at, rot, tint, flat=True)
    # A darker face inside a bright rim
    p.put(shapes.lathe([(0, -2.1), (radius * 0.72, -2.1), (radius * 0.72, 2.1), (0, 2.1)], 10), "loot_gold", at, rot, tuple(c * 0.42 for c in tint), flat=True)


def stack(p, x, y, coins, radius, seed):
    """Coins on top of each other, light and dark in turn so that each one is seen."""
    rng = random.Random(seed)
    for i in range(coins):
        shine = 1.0 if i == coins - 1 else (0.5, 0.85)[i % 2]
        coin(p, (x + rng.uniform(-1.4, 1.4), y + rng.uniform(-1.4, 1.4), 2 + i * 3.9), (rng.uniform(-4, 4), rng.uniform(-4, 4), rng.uniform(0, 90)), radius, (shine, shine, shine))


def gold_coin():
    p = Loot("GoldCoin")
    p.put(shapes.lathe([(0, -2.6), (15, -2.6), (15, 2.6), (0, 2.6)], 14), "loot_gold", flat=True)
    p.put(shapes.lathe([(0, -3.0), (11.4, -3.0), (11.4, 3.0), (0, 3.0)], 14), "loot_gold", tint=(0.5, 0.46, 0.5), flat=True)
    # The sign of the circle: an eye that stands upright
    p.put(shapes.lathe([(0, -3.6), (8.2, -3.6), (8.2, 3.6), (0, 3.6)], 4), "loot_gold", flat=True)
    p.put(shapes.lathe([(0, -4.2), (3.4, -4.2), (3.4, 4.2), (0, 4.2)], 8), "loot_matte", tint=(0.3, 0.06, 0.02), flat=True)
    return p.finish((0, 72, 0))


def gold_small():
    p = Loot("GoldSmall")
    stack(p, 2, -8, 4, 9.5, 1)
    stack(p, 5, 11, 2, 9.0, 2)
    coin(p, (-9, 5, 9.4), (0, 62, 14), 9.5)
    coin(p, (-13, -12, 2), (3, 4, 0), 8.6, (0.75, 0.75, 0.75))
    return p.finish()


def gold_large():
    p = Loot("GoldLarge")
    for i, (x, y, coins) in enumerate(((8, -14, 5), (9, 5, 7), (3, 20, 3), (-7, -4, 4), (-9, -20, 2), (-10, 14, 2))):
        stack(p, x, y, coins, 9.2, i + 3)
    coin(p, (-17, 4, 9.4), (0, 64, 10), 9.5)
    coin(p, (-15, -13, 8.8), (0, 56, -24), 9.0, (0.85, 0.85, 0.85))
    coin(p, (-20, 17, 2), (3, 5, 0), 8.6, (0.7, 0.7, 0.7))
    # What else was in the pocket
    crystal(p, "loot_glow_red", (-6, -4, 24), 5.0, 14, (18, 10, 0))
    p.put(shapes.lathe([(0, 0), (4.4, 0), (4.4, 1.6), (2.4, 4), (2.4, 8), (7.4, 12), (8.2, 20), (6.4, 20), (5, 14), (0, 13)], 10), "loot_metal", (8, -14, 21), (10, -8, 0), (1.0, 0.95, 0.9))
    return p.finish()


# Potions

def cork(p, z, radius):
    p.put(shapes.cylinder(radius, 8, radius * 1.18, 9), "loot_matte", (0, 0, z), (3, -4, 0), (0.7, 0.42, 0.2))


def shine(p, at, size, yaw=-28):
    """Painted light on glass. The glass itself is solid, because the pixel look has no use for real transparency."""
    p.put(shapes.ball(size * 0.3, size * 0.42, size, 8, 6), "loot_shine", at, (14, 0, yaw))


def flask_small(name, liquid, glass):
    p = Loot(name)
    p.put(shapes.lathe([(0, 0), (8.6, 0), (9.6, 2.4), (9.6, 15), (7.6, 19), (0, 19)], 12), liquid)
    p.put(torus(8.4, 2.0, 14, 6), "loot_metal", (0, 0, 1.6), tint=BRASS)
    p.put(shapes.lathe([(0, 18), (7.4, 18.4), (4.6, 21), (4.6, 24), (0, 24)], 12), "loot_gloss", tint=glass)
    p.put(torus(5.2, 1.7, 12, 6), "loot_gloss", (0, 0, 24.4), tint=glass)
    cork(p, 24.5, 4.0)
    shine(p, (-8.4, -4.4, 11.5), 4.2)
    return p.finish((7, 0, 0))


def flask_medium(name, liquid, glass):
    p = Loot(name)
    p.put(shapes.ball(14.5, 14.5, 13.5, 16, 10), liquid, (0, 0, 13.5))
    p.put(shapes.lathe([(0, 23), (9, 23.4), (5.4, 27), (4.8, 33), (0, 33)], 12), "loot_gloss", tint=glass)
    p.put(torus(6.0, 2.0, 14, 6), "loot_gloss", (0, 0, 33), tint=glass)
    p.put(torus(6.2, 1.8, 12, 6), "loot_matte", (0, 0, 27), tint=(0.75, 0.5, 0.25))
    p.put(shapes.tube([(-6, 2, 27), (-13, 5, 21), (-15.5, 5, 15)], [1.3, 1.3, 1.3], 5), "loot_matte", tint=(0.75, 0.5, 0.25))
    p.put(plate([(1.2, 7), (9.4, 6), (10, 15), (5.6, 18), (1.4, 15)], 1.4), "loot_matte", (-15.6, 0, 0), tint=(1.0, 0.86, 0.6))
    cork(p, 33, 4.6)
    shine(p, (-11.4, -7.6, 18), 4.8, -32)
    shine(p, (-13.6, -6.0, 9), 2.2, -26)
    return p.finish((6, 0, 0))


def flask_large(name, liquid, glass):
    p = Loot(name)
    p.put(shapes.ball(18.5, 18.5, 15.5, 18, 10), liquid, (0, 0, 16))
    # An iron harness, because this one has been dropped before
    p.put(torus(18.4, 2.1, 20, 6), "loot_metal", (0, 0, 16), tint=DARK_STEEL)
    p.put(torus(11, 2.4, 16, 6), "loot_metal", (0, 0, 2.6), tint=DARK_STEEL)
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        path = [(c * r, s * r, z) for r, z in ((11, 2.5), (17.4, 8), (18.6, 16), (16.6, 24), (9, 31))]
        p.put(shapes.tube(path, [1.7] * 5, 5), "loot_metal", tint=DARK_STEEL)
    p.put(shapes.lathe([(0, 29), (9.6, 29.6), (6.4, 32), (6.0, 36), (0, 36)], 12), "loot_gloss", tint=glass)
    p.put(torus(7.2, 2.2, 14, 6), "loot_metal", (0, 0, 36), tint=BRASS)
    kit.skull(p, (1, 0, 34.5), 0.72)
    shine(p, (-14.6, -9.6, 20.5), 5.0, -33)
    shine(p, (-16.4, 7.0, 10), 2.4, 22)
    return p.finish()


RED_GLASS, BLUE_GLASS = (1.0, 0.72, 0.68), (0.66, 0.82, 1.0)


# Wands. Built upright around Z, then leaned so that they never turn into a line.

LEAN = (27, 0, 0)


def grip(p, bottom, top, radius, tint):
    p.put(shapes.tube(spiral(radius, bottom, top, (top - bottom) / 4.4, 40), [1.5] * 41, 5), "loot_matte", tint=tint)


def wand_twig():
    p = Loot("WandTwig")
    p.put(shapes.tube([(0, 0, 0), (1, 3, 13), (0, -2, 27), (-1, 3, 40), (0, 0, 52)], [3.6, 3.3, 2.9, 2.6, 2.0], 7), "loot_matte", tint=WOOD, flat=True)
    p.put(shapes.tube([(0, -1, 24), (0, -9, 32), (-1, -11, 40)], [2.4, 2.0, 1.2], 6), "loot_matte", tint=WOOD, flat=True)
    p.put(shapes.tube([(0, 2, 35), (0, 9, 41), (0, 11, 47)], [2.2, 1.8, 1.0], 6), "loot_matte", tint=WOOD, flat=True)
    for at, turn in (((0, -14, 41), 40), ((-1, -8, 45), -30), ((0, 15, 48), -40), ((-1, 8, 50), 30), ((-3, 7, 17), -50)):
        p.put(shapes.ball(1.4, 3.2, 6.2, 8, 6), "loot_matte", at, (turn, 0, 0), (0.42, 0.72, 0.14))
    crystal(p, "loot_glow_green", (0, 0, 56), 4.4, 14)
    return p.finish(LEAN)


def wand_broom():
    p = Loot("WandBroom")
    p.put(shapes.cylinder(2.7, 40, 2.4, 8), "loot_matte", (0, 0, 17), tint=WOOD)
    rng = random.Random(4)
    p.put(shapes.lathe([(0, 1), (9, 2), (10, 9), (6, 18), (3.4, 24), (0, 24)], 10), "loot_matte", tint=(0.62, 0.4, 0.14), flat=True)
    for i in range(18):
        a, r = math.tau * i / 18, rng.uniform(9.5, 13)
        x, y = math.cos(a), math.sin(a)
        color = STRAW if i % 3 else (0.7, 0.4, 0.14)
        p.put(shapes.tube([(x * 3, y * 3, 23), (x * 8, y * 8, 12), (x * r, y * r, rng.uniform(-3, 2))], [1.6, 2.2, 1.0], 5), "loot_matte", tint=color, flat=True)
        if i % 2:
            p.put(shapes.ball(2.6, 2.6, 3.6, 6, 5), "flesh", (x * r, y * r, 1))
    for z in (19, 23.5):
        p.put(torus(4.4 + (23.5 - z) * 0.3, 1.7, 12, 6), "loot_matte", (0, 0, z), tint=(0.8, 0.07, 0.06))
    p.put(torus(3.4, 1.4, 10, 5), "loot_metal", (0, 0, 55), tint=BRASS)
    crystal(p, "loot_glow_violet", (0, 0, 60), 4.2, 13)
    return p.finish(LEAN)


def wand_butcher():
    p = Loot("WandButcher")
    p.put(shapes.cylinder(2.9, 40, 2.7, 8), "loot_matte", tint=DARK_WOOD)
    hook = [(0, 9 * math.cos(a) - 9, 40 + 11 * math.sin(a)) for a in (0, 0.6, 1.2, 1.8, 2.4, 3.0, 3.6, 4.1)]
    p.put(shapes.tube(hook, [2.8, 2.8, 2.7, 2.6, 2.5, 2.3, 2.0, 1.2], 7), "loot_matte", tint=DARK_WOOD)
    # A cleaver nailed to a shepherd's crook. The sheep have noticed.
    p.put(plate([(2, 20), (17, 18), (19, 25), (18, 38), (2, 38)], 2.6), "loot_metal", tint=STEEL, flat=True)
    p.put(plate([(15.5, 18), (19.5, 18), (20.5, 25), (19.4, 38), (15.5, 38)], 3.0), "flesh", flat=True)
    p.put(shapes.ball(1.8, 1.8, 1.8, 7, 5), "loot_matte", (-1.0, 13.4, 34.5), tint=BLACK)
    for z in (22, 35):
        p.put(torus(3.6, 1.5, 10, 5), "loot_metal", (0, 0, z), tint=DARK_STEEL)
    grip(p, 3, 15, 3.0, (0.6, 0.1, 0.08))
    p.put(shapes.ball(4.4, 4.4, 4.4, 10, 7), "loot_glow_red", (0, -9, 41))
    return p.finish(LEAN)


def wand_icicle():
    p = Loot("WandIcicle")
    p.put(shapes.cylinder(3.0, 26, 2.8, 8), "bone")
    for y in (-3, 3):
        p.put(shapes.ball(3.9, 3.9, 3.9, 8, 6), "bone", (0, y, 0.5))
    # A leg of something, frozen while it was still running
    p.put(shapes.lathe([(0, 19), (5, 20), (10.5, 29), (11, 37), (7, 45), (0, 47)], 12), "guts", tint=(0.95, 0.75, 0.9))
    p.put(lump(9.6, 9.6, 8, 3), "loot_glow_ice", (0, 0, 40))
    for at, r, h, rot in (((0, 0, 52), 5.0, 24, (0, 0, 0)), ((0, 9, 45), 3.8, 19, (-38, 0, 0)), ((0, -9, 45), 3.8, 18, (40, 0, 0)), ((-8, 0, 42), 3.4, 15, (0, -46, 0)), ((8, 2, 42), 3.4, 15, (0, 44, 0))):
        crystal(p, "loot_glow_ice", at, r, h, rot)
    drips(p, (0, 0, 27), 8.5, 5, "loot_glow_ice", 5, 9)
    return p.finish(LEAN)


def wand_spine():
    p = Loot("WandSpine")
    point = lambda t: (0, 5.5 * math.sin(t * 5.2), t * 45)
    p.put(shapes.tube([point(i / 12) for i in range(13)], [2.2] * 13, 6), "flesh")
    for i in range(8):
        x, y, z = point(i / 7.4)
        s = 0.72 + 0.05 * i
        p.put(shapes.cylinder(5.0 * s, 4.0, 5.0 * s, 9), "bone", (x, y, z - 2), (0, 0, 0))
        for side in (-1, 1):
            p.put(shapes.tube([(x, y + side * 3 * s, z), (x, y + side * 9.4 * s, z + 2.6)], [2.0, 0.9], 5), "bone")
        p.put(shapes.tube([(x + 3 * s, y, z), (x + 9 * s, y, z - 1.6)], [2.0, 0.9], 5), "bone")
    x, y, z = point(1.0)
    for a in (30, 150, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.put(shapes.tube([(x, y, z - 1), (x + c * 7, y + s * 7, z + 4), (x + c * 6.4, y + s * 6.4, z + 11), (x + c * 2, y + s * 2, z + 15)], [2.0, 1.9, 1.6, 0.8], 5), "bone")
    p.put(shapes.ball(5.0, 5.0, 5.4, 10, 7), "loot_glow_violet", (x, y, z + 7))
    return p.finish(LEAN)


def cage(p, at, radius, height, glow, tint, bars=6):
    x, y, z = at
    p.put(shapes.ball(radius * 0.86, radius * 0.86, height * 0.48, 10, 7), glow, (x, y, z + height / 2))
    p.put(shapes.cone(radius * 1.25, height * 0.45, 8), "loot_metal", (x, y, z + height), tint=tint, flat=True)
    p.put(shapes.cylinder(radius * 1.15, 3.2, radius * 1.0, 8), "loot_metal", (x, y, z - 2), tint=tint)
    for i in range(bars):
        a = math.tau * (i + 0.5) / bars
        p.put(shapes.box(1.8, 1.8, height, 0.0), "loot_metal", (x + math.cos(a) * radius, y + math.sin(a) * radius, z + height / 2), (0, 0, math.degrees(a)), tint, flat=True)


def wand_lantern():
    p = Loot("WandLantern")
    p.put(shapes.tube([(0, 6, 0), (0, 5, 20), (0, 7, 40), (0, 3, 50), (0, -6, 53), (0, -12, 48)], [3.0, 2.8, 2.7, 2.6, 2.3, 1.6], 7), "loot_matte", tint=DARK_WOOD)
    for z, y in ((8, 5.6), (34, 6.2)):
        p.put(torus(3.6, 1.5, 10, 5), "loot_metal", (0, y, z), tint=BRASS)
    cage(p, (0, -12, 17), 8.6, 18, "loot_glow_soul", (0.85, 0.6, 0.32))
    p.put(torus(3.0, 1.2, 10, 5), "loot_metal", (0, -12, 45.5), (90, 0, 90), (0.8, 0.6, 0.35))
    # The tenants look out
    for y in (-14.4, -9.6):
        p.put(shapes.ball(1.3, 1.6, 2.2, 7, 5), "loot_matte", (-7.0, y, 28), tint=BLACK)
    return p.finish((14, 0, 0))


def wand_meat_hook():
    p = Loot("WandMeatHook")
    p.put(shapes.cylinder(3.8, 22, 3.4, 9), "loot_matte", tint=DARK_WOOD)
    grip(p, 3, 18, 3.8, (0.75, 0.62, 0.45))
    p.put(torus(4.4, 1.8, 12, 6), "loot_metal", (0, 0, 22), tint=BRASS)
    hook = [(0, 0, 21), (0, 0, 30), (0, 2, 38)] + [(0, -8 + 12.5 * math.cos(a), 43 + 12.5 * math.sin(a)) for a in (0.1, 0.7, 1.3, 1.9, 2.5, 3.1, 3.7)] + [(0, -14, 31)]
    p.put(shapes.tube(hook, [3.2, 3.2, 3.2, 3.2, 3.3, 3.4, 3.3, 3.1, 2.7, 2.2, 0], 7), "loot_metal", tint=STEEL)
    # Today's special
    p.put(lump(6.2, 7.4, 8, 12, 0.18), "flesh", (0, -18, 37), (20, 0, 0))
    p.put(shapes.ball(3, 5, 2.6, 8, 5), "fat", (-4.4, -17, 41), (24, 0, 0))
    drips(p, (0, -18, 32), 3.4, 2, "flesh", 3, 10)
    p.put(shapes.ball(4.6, 4.6, 4.6, 10, 7), "loot_glow_red", (0, 4, 30))
    p.put(torus(5.0, 1.4, 12, 5), "loot_metal", (0, 4, 30), (0, 90, 0), DARK_STEEL)
    return p.finish((16, 0, 0))


def wand_rotroot():
    p = Loot("WandRotroot")
    for i in range(3):
        a = math.tau * i / 3
        path = [(math.cos(a + z * 0.09) * r, math.sin(a + z * 0.09) * r, z) for z, r in ((4, 3.4), (14, 3.0), (24, 3.2), (34, 3.6))]
        root = (math.cos(a - 0.4) * 10, math.sin(a - 0.4) * 10, -3)
        claw = [(math.cos(a + 3.4 + k * 0.3) * r, math.sin(a + 3.4 + k * 0.3) * r, z) for k, (z, r) in enumerate(((41, 8.5), (50, 9.5), (58, 5)))]
        p.put(shapes.tube([root] + path + claw, [1.2, 3.0, 3.2, 3.2, 3.2, 2.8, 2.2, 0.9], 7), "loot_matte", tint=(0.3, 0.2, 0.13), flat=True)
    p.put(shapes.ball(6.6, 6.6, 7.4, 12, 8), "loot_glow_green", (0, 0, 47))
    for at in ((-5, 2, 26), (3, 5, 18), (-4, -4, 12), (4, -4, 31)):
        p.put(shapes.ball(2.4, 2.4, 3.4, 8, 6), "loot_glow_green", at)
    for at, turn in (((-6, 9, 40), -50), ((-4, -11, 37), 50), ((2, 11, 28), -70)):
        p.put(shapes.ball(1.6, 3.6, 6.4, 8, 6), "loot_matte", at, (turn, 0, 0), (0.5, 0.14, 0.1))
    return p.finish(LEAN)


def wand_femur():
    p = Loot("WandFemur")
    p.put(shapes.lathe([(0, 4), (4.8, 5), (3.7, 16), (3.6, 30), (5.4, 42), (0, 45)], 10), "bone")
    for y, r in ((-5, 5.4), (5, 5.8)):
        p.put(shapes.ball(r, r, r * 0.95, 10, 7), "bone", (0, y, 3))
    p.put(shapes.ball(7.4, 7.4, 7.0, 12, 8), "bone", (0, -6, 48))
    p.put(shapes.ball(5.6, 5.8, 6.4, 10, 7), "bone", (0, 6, 45))
    # Still furious: it burns from the inside
    for z, r in ((13, 4.4), (21, 4.1), (29, 4.2)):
        p.put(torus(r, 1.5, 12, 5), "loot_glow_amber", (0, 0, z), (18, 10, 0))
    p.put(shapes.ball(3.4, 3.4, 3.4, 9, 6), "loot_glow_amber", (-6.2, -7, 49.5))
    p.put(torus(5.6, 2.0, 14, 6), "loot_metal", (0, 0, 37.5), tint=DARK_STEEL)
    for a in range(0, 360, 72):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.put(shapes.cone(2.4, 8, 6), "loot_metal", (c * 6, s * 6, 37.5), (0, 90, a), STEEL)
    p.put(lump(5.4, 5.8, 4.4, 8, 0.2), "flesh", (0, 1, 7))
    return p.finish(LEAN)


def wand_cradle():
    """The Broodmother's: one of her legs for a distaff, wound full of silk, and the claws that still hold it."""
    p = Loot("WandCradle")
    chitin, silk = (0.07, 0.05, 0.08), (0.82, 0.8, 0.86)
    p.put(shapes.tube([(0, 0, -2), (2, 0, 12), (-2.4, 0, 25), (0, 0, 38)], [1.2, 2.8, 2.6, 2.2], 7), "loot_matte", tint=chitin, flat=True)
    for at in ((2, 0, 12), (-2.4, 0, 25)):
        p.put(shapes.ball(3.6, 3.6, 3.2, 9, 6), "loot_matte", at, tint=(0.12, 0.08, 0.13), flat=True)
    p.put(shapes.lathe([(0, 33), (4.6, 35), (7.6, 42), (7.2, 49), (4, 55), (0, 57)], 12), "loot_matte", tint=silk)
    for z, r, turn in ((38, 6.4, 16), (43, 7.4, -20), (48, 7.0, 24), (52, 5.4, -14)):
        p.put(torus(r, 0.75, 14, 5), "loot_matte", (0, 0, z), (turn, turn * 0.5, 0), (1.0, 1.0, 1.0))
    for i in range(4):
        a = math.tau * i / 4 + 0.5
        c, s = math.cos(a), math.sin(a)
        p.put(shapes.tube([(c * 2, s * 2, 32), (c * 11, s * 11, 39), (c * 10, s * 10, 50), (c * 5, s * 5, 59)], [1.6, 1.3, 0.9, 0.15], 6), "loot_matte", tint=chitin, flat=True)
    p.put(shapes.ball(3.2, 3.2, 3.2, 10, 7), "loot_glow_red", (-6.4, 0, 45))
    p.put(shapes.tube([(7, 2, 46), (9.5, 4, 32), (7, 7, 20), (9, 8, 8)], [0.45, 0.45, 0.45, 0.3], 4), "loot_matte", tint=silk)
    p.put(shapes.ball(2.2, 2.2, 3.0, 8, 6), "loot_matte", (9, 8, 7), tint=silk)
    return p.finish(LEAN)


def wand_noose():
    """The Gatekeeper's spare: a stub of gallows timber and a noose that stays up, as they all do near him."""
    p = Loot("WandNoose")
    timber, hemp = (0.24, 0.14, 0.08), (0.62, 0.45, 0.24)
    p.put(shapes.lathe([(0, 0), (3.6, 1), (3.0, 6), (2.8, 20), (3.6, 24), (0, 25)], 7), "loot_matte", tint=timber, flat=True)
    p.put(torus(3.6, 1.1, 12, 5), "loot_metal", (0, 0, 21), tint=DARK_STEEL)
    for i in range(6):
        p.put(torus(2.5 - 0.12 * (i % 2), 1.25, 12, 6), "loot_matte", (0, 0, 27 + i * 2.1), (7 if i % 2 else -7, 0, 0), tint=hemp)
    loop = [(0, math.sin(math.tau * k / 16) * 7.4, 49 - math.cos(math.tau * k / 16) * 10) for k in range(17)]
    p.put(shapes.tube(loop, [1.6] * len(loop), 7), "loot_matte", tint=hemp)
    p.put(shapes.tube([(0, 2, 26), (1, 7, 19), (0, 7.5, 10), (0, 10, 4)], [1.0, 1.0, 0.9, 0.5], 5), "loot_matte", tint=hemp)
    p.put(shapes.ball(2.6, 2.6, 2.6, 10, 7), "loot_glow_amber", (0, 0, 49))
    p.put(shapes.cone(1.7, 8, 7), "loot_metal", (0, -2.6, 13), (-90, 0, 0), STEEL)
    return p.finish(LEAN)


def flame(p, at, size, material="loot_glow_amber"):
    p.put(shapes.lathe([(0, 0), (size * 0.34, size * 0.14), (size * 0.4, size * 0.34), (size * 0.2, size * 0.68), (0, size)], 9), material, at)


def wand_candle():
    p = Loot("WandCandle")
    p.put(shapes.lathe([(0, 0), (4, 0), (2.6, 4), (2.6, 11), (4, 14), (11, 16.5), (12.5, 20), (11, 20), (8, 18), (0, 18)], 14), "loot_metal", tint=BRASS)
    p.put(torus(5, 1.6, 12, 6), "loot_metal", (0, 7, 9), (0, 90, 0), BRASS)
    p.put(shapes.lathe([(0, 17), (6.6, 17), (6.2, 30), (5.8, 41), (4.4, 42), (0, 40)], 12), "wax")
    for a, top, end in ((200, 41, 27), (150, 41, 32), (260, 41, 23), (320, 41, 30), (60, 41, 26)):
        c, s = math.cos(math.radians(a)) * 6.2, math.sin(math.radians(a)) * 6.2
        p.put(shapes.tube([(c * 0.9, s * 0.9, top), (c * 1.06, s * 1.06, (top + end) / 2), (c * 1.1, s * 1.1, end)], [1.5, 1.7, 2.3], 6), "wax")
    p.put(shapes.cylinder(0.9, 5, 0.9, 5), "loot_matte", (0, 0, 40), tint=BLACK)
    flame(p, (0, 0, 42), 16)
    return p.finish((12, 0, 0))


def wand_nail():
    p = Loot("WandNail")
    # Bent, square and as long as an arm. Somebody wanted that lid to stay shut.
    p.put(shapes.tube([(0, 0, 50), (0, 0.6, 38), (0, 0, 26), (0, -3, 13), (0, -8.5, 0)], [5.4, 5.0, 4.3, 3.2, 0], 4), "loot_metal", tint=(0.72, 0.7, 0.8), flat=True)
    p.put(shapes.lathe([(0, 49), (12.5, 49.6), (13, 52), (9, 54), (0, 55)], 8), "loot_metal", tint=(0.95, 0.93, 1.0), flat=True)
    for z in (24, 37):
        p.put(shapes.box(11, 3.2, 3.2, 0.1), "loot_glow_violet", (0, 0, z), (45, 0, 0), flat=True)
    p.put(shapes.ball(3.4, 3.4, 4.6, 8, 6), "loot_glow_violet", (0, -7.6, 2))
    for i, (a, z) in enumerate(((0.4, 45), (2.6, 42), (4.2, 46))):
        p.put(lump(3.4, 3.0, 2.6, i, 0.2, 7, 5), "loot_matte", (math.cos(a) * 4, math.sin(a) * 4, z), tint=RUST)
    return p.finish(LEAN)


def wand_spade():
    p = Loot("WandSpade")
    p.put(shapes.cylinder(2.7, 30, 2.7, 8), "loot_matte", (0, 0, 7), tint=WOOD)
    p.put(shapes.tube([(0, -7.5, 7), (0, 7.5, 7)], [2.8, 2.8], 7), "loot_matte", tint=DARK_WOOD)
    p.put(shapes.lathe([(0, 29), (4.0, 29), (3.4, 37), (0, 38)], 8), "loot_metal", tint=DARK_STEEL)
    blade = [(-11.5, 35), (11.5, 35), (12, 50), (8, 59), (0, 66), (-8, 59), (-12, 50)]
    p.put(plate(blade, 3.2), "loot_metal", tint=(0.8, 0.83, 0.92), flat=True)
    # A worn rib down the middle, a sharp edge, and what he was digging in
    p.put(plate([(-2.4, 35), (2.4, 35), (1.4, 58), (-1.4, 58)], 5.4), "loot_metal", tint=(0.42, 0.44, 0.52), flat=True)
    p.put(lump(2.8, 5.4, 3.6, 6, 0.25), "loot_matte", (-0.6, 6, 60), tint=(0.3, 0.16, 0.08))
    p.put(shapes.ball(2.6, 4.2, 4.6, 8, 5), "flesh", (-1.0, -7, 53))
    p.put(shapes.ball(4.6, 4.6, 4.6, 10, 7), "loot_glow_green", (0, 0, 32))
    return p.finish(LEAN)


def wand_thurible():
    p = Loot("WandThurible")
    p.put(shapes.lathe([(0, 0), (5, 0), (4, 2.6), (10, 6.4), (12.4, 13), (11.4, 17), (0, 17)], 12), "loot_metal", tint=BRASS)
    p.put(shapes.cylinder(10.6, 4.4, 10.6, 12), "loot_glow_amber", (0, 0, 16))
    p.put(shapes.lathe([(0, 20), (12.2, 20), (11, 24), (6.4, 29), (3, 31), (3, 34), (0, 36)], 12), "loot_metal", tint=BRASS)
    for i in range(8):
        a = math.tau * i / 8
        p.put(shapes.box(2.4, 2.6, 5.4, 0.0), "loot_metal", (math.cos(a) * 11.2, math.sin(a) * 11.2, 18.4), (0, 0, math.degrees(a)), (0.6, 0.36, 0.12), flat=True)
        if i % 2 == 0:
            p.put(shapes.ball(2.0, 2.0, 2.4, 7, 5), "loot_glow_amber", (math.cos(a) * 11.4, math.sin(a) * 11.4, 11.4))
    for a in (90, 210, 330):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        for k in range(5):
            t = (k + 0.5) / 5
            r = 12.4 * (1 - t) + 1.5 * t
            p.put(torus(2.0, 1.0, 8, 5), "loot_metal", (c * r, s * r, 21 + t * 27), (90, 0, a + 90 * (k % 2)), (0.9, 0.62, 0.3))
    p.put(torus(4.6, 1.8, 12, 6), "loot_metal", (0, 0, 51), (90, 0, 90), BRASS)
    return p.finish((15, 0, 0))


def wand_red_vow():
    p = Loot("WandRedVow")
    p.put(shapes.cylinder(3.0, 38, 2.6, 8), "loot_gloss", tint=(0.09, 0.05, 0.07))
    p.put(shapes.tube(spiral(3.6, 3, 34, 3.2, 34, 0.9), [1.7] * 35, 5), "loot_gloss", tint=(0.85, 0.03, 0.05))
    p.put(shapes.ball(4.2, 4.2, 3.6, 10, 6), "loot_metal", tint=BRASS)
    # Thorns hold the crystal
    for a in (0, 90, 180, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.put(shapes.tube([(0, 0, 35), (c * 8, s * 8, 40), (c * 9.4, s * 9.4, 49), (c * 5.4, s * 5.4, 56)], [2.6, 2.4, 1.9, 0], 6), "loot_metal", tint=(0.95, 0.72, 0.34))
    crystal(p, "loot_glow_red", (0, 0, 49), 6.4, 25)
    # The contract itself, with its seal
    p.put(shapes.cloth([(0, 0, 6), (-1.5, -8, 6.4), (0.6, -16, 6.2), (-0.6, -23, 6)], 3, 4, 0.1, 1.4, 4), "loot_matte", (-4.6, 5, 33), (-14, 0, 0), (1.0, 0.86, 0.6), flat=True)
    p.put(shapes.cylinder(3.8, 2.2, 3.4, 10), "loot_gloss", (-5.4, 7, 29), (0, -90, 0), (0.8, 0.02, 0.03))
    return p.finish((20, 0, 0))


# Hats

def brim(p, radius, tint, z=0.0, wave=2.0, material="loot_matte"):
    verts, faces = shapes.lathe([(0, 0), (radius * 0.94, -0.6), (radius, 1.0), (radius * 0.94, 2.4), (0, 3.4)], 18)
    bend = lambda x, y: wave * math.sin(3 * math.atan2(y, x) + 0.7) * (math.hypot(x, y) / radius) ** 2
    p.put(([(x, y, v + bend(x, y)) for x, y, v in verts], faces), material, (0, 0, z), tint=tint)


def hat_felt():
    p = Loot("HatFelt")
    felt = (0.4, 0.29, 0.2)
    brim(p, 20, felt, 0, 2.6)
    p.put(shapes.tube([(0, 0, 1), (0, 0, 10), (0, 1, 19), (0, 4, 27), (0, 10, 32), (0, 16, 31)], [12, 10.2, 8.0, 5.6, 3.4, 0], 11), "loot_matte", tint=felt)
    p.put(shapes.cylinder(12.2, 5, 11, 12), "loot_matte", (0, 0, 3), tint=(0.75, 0.1, 0.07))
    p.put(shapes.box(2.4, 8, 7, 0.12), "loot_gold", (-11.6, 0, 5.6), (0, 8, 0))
    p.put(shapes.box(2.6, 3.6, 3, 0.0), "loot_matte", (-12, 0, 5.6), (0, 8, 0), (0.2, 0.05, 0.04))
    p.put(shapes.box(2, 7, 7, 0.1), "loot_matte", (-7.2, -4, 18), (12, 14, -24), (0.62, 0.5, 0.26))
    return p.finish()


def hat_bucket():
    p = Loot("HatBucket")
    p.put(shapes.lathe([(0, 0), (11.5, 0), (12, 1.6), (16.6, 23), (18.4, 24), (18.4, 26.4), (15, 26.4), (14, 20), (0, 20)], 16), "loot_metal", tint=(0.72, 0.76, 0.86))
    for z, r in ((5, 12.9), (17, 15.6)):
        p.put(torus(r, 1.5, 18, 5), "loot_metal", (0, 0, z), tint=(0.4, 0.42, 0.5))
    arc = [math.pi * i / 10 for i in range(11)]
    p.put(shapes.tube([(3 * math.sin(a), 18 * math.cos(a), 24 + 16 * math.sin(a)) for a in arc], [1.6] * 11, 6), "loot_metal", tint=DARK_STEEL)
    p.put(shapes.cylinder(2.9, 10, 2.9, 8), "loot_matte", (3, 5, 40), (90, 0, 0), WOOD)
    p.put(lump(1.8, 4.6, 5, 3, 0.2), "loot_matte", (-14, 5, 11), (0, -10, -20), RUST)
    # Not rinsed
    p.put(shapes.cylinder(14.6, 2.4, 14.6, 14), "flesh", (0, 0, 20.5))
    for y, end in ((-7, 14), (-2, 7), (3, 12)):
        p.put(shapes.tube([(-15.4, y, 25), (-18.6, y, 25.4), (-18.0, y, 20), (-18.4 + (20 - end) * 0.22, y, end)], [1.8, 1.8, 1.8, 2.3], 6), "flesh")
    return p.finish((6, 0, 0))


def hat_mushroom():
    p = Loot("HatMushroom")
    p.put(shapes.lathe([(0, 0), (8.6, 0), (7, 5), (7.6, 12), (0, 13)], 12), "loot_matte", tint=(0.95, 0.85, 0.66))
    p.put(shapes.lathe([(0, 9.4), (17, 9.6), (20.5, 12), (19.4, 17), (14.4, 24.5), (7, 29), (0, 30.4)], 16), "loot_gloss", tint=(0.78, 0.07, 0.05))
    p.put(torus(13.5, 3.6, 18, 6, 0.6), "loot_matte", (0, 0, 9.6), tint=(0.9, 0.66, 0.46))
    for a, r, z, s in ((200, 14.6, 22, 4.2), (150, 16.8, 17.5, 3.4), (260, 16.6, 18.4, 3.8), (330, 13.6, 23, 4.0), (60, 14.6, 22, 4.2), (120, 7, 28.6, 3.4), (230, 5.4, 29.4, 2.8)):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.put(shapes.ball(s, s, s * 0.6, 9, 6), "loot_matte", (c * r, d * r, z), (0, 52 * r / 16, a), (1.0, 0.95, 0.82))
    for at in ((-12, 9, 6), (-14, -4, 4), (-9, -13, 7), (7, 14, 5)):
        p.put(shapes.ball(2.2, 2.2, 2.2, 7, 5), "loot_glow_green", at)
    return p.finish((-6, 6, 0))


def hat_skull():
    p = Loot("HatSkull")
    kit.skull(p, (0, 0, 0), 1.62)
    for i in range(5):
        p.put(shapes.box(2, 2.8, 4.4, 0.1), "loot_gloss", (-17.4, -6.6 + i * 3.3, 2.0), tint=(1.0, 0.9, 0.7))
    brim(p, 17.5, (0.17, 0.12, 0.24), 28, 1.8)
    p.put(shapes.tube([(0, 0, 29), (0, -1, 37), (0, -5, 44), (0, -12, 47)], [9.6, 7.0, 4.0, 0], 10), "loot_matte", tint=(0.17, 0.12, 0.24))
    p.put(shapes.cylinder(10, 3.6, 9.2, 12), "loot_matte", (0, 0, 31), tint=(0.8, 0.5, 0.12))
    for y in (-6.8, 6.8):
        p.put(shapes.ball(2.0, 2.4, 2.4, 8, 6), "loot_glow_violet", (-20.6, y, 20.2))
    return p.finish((6, 0, 0)).scale(0.92)


def hat_eyes():
    p = Loot("HatEyes")
    velvet = (0.3, 0.07, 0.42)
    brim(p, 20, velvet, 0, 2.2)
    p.put(shapes.tube([(0, 0, 1), (0, 0, 11), (0, -1, 21), (0, -5, 30), (0, -13, 34)], [12.4, 10.6, 7.8, 4.6, 0], 11), "loot_matte", tint=velvet)
    p.put(shapes.cylinder(12.6, 3.4, 12, 12), "loot_gold", (0, 0, 2.6))
    irises = ((0.95, 0.6, 0.05), (0.1, 0.7, 0.2), (0.8, 0.05, 0.05), (0.1, 0.45, 1.0))
    for i, (a, z, r, s) in enumerate(((180, 12, 10.4, 6.0), (238, 9, 11.6, 4.4), (125, 9, 11.6, 4.6), (205, 22, 7.6, 4.2), (150, 23, 7, 3.4), (300, 13, 10.6, 5.0), (60, 12, 10.6, 5.2), (0, 14, 10, 5.4), (20, 24, 6.6, 3.6))):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        eye(p, (c * r, d * r - (1.5 if z > 20 else 0), z), s, a - 180, 12, irises[i % 4])
    eye(p, (0, -14, 33.5), 4.2, -20, 0, irises[2])
    return p.finish()


def hat_maw():
    p = Loot("HatMotherMaw")
    # A crown of gums that is mostly mouth, open upwards, with her tongue out to say hello
    p.put(shapes.lathe([(0, 3), (15, 0), (19.5, 5), (18.6, 13), (14.6, 19), (11, 17), (10, 9), (0, 6)], 18), "guts", tint=(0.95, 0.62, 0.66))
    p.put(shapes.lathe([(0, 9), (11.5, 9), (11.5, 11), (0, 11)], 14), "loot_matte", tint=(0.12, 0.0, 0.02))
    for i in range(14):
        a = math.tau * i / 14
        size = 12.5 if i % 2 == 0 else 8.5
        p.put(shapes.lathe([(0, 0), (2.9, 0), (2.5, size * 0.45), (0, size)], 7), "loot_gloss", (math.cos(a) * 14.6, math.sin(a) * 14.6, 16.5), (0, -14, math.degrees(a)), (1.0, 0.92, 0.7))
    p.put(shapes.tube([(2, 0, 11), (-8, 1, 18), (-17, 2, 19.5), (-23, 3, 12), (-24, 3, 3)], [4.4, 4.8, 4.8, 4.4, 2.4], 9), "loot_gloss", tint=(0.9, 0.16, 0.24))
    for a in (118, 242, 75, 285):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        eye(p, (c * 18.6, d * 18.6, 8), 4.4, a - 180, 0, (0.95, 0.7, 0.05))
    drips(p, (0, 0, 2), 16.5, 9, "flesh", 7, 8)
    for at in ((-3, -5, 13), (4, 4, 13), (3, -6, 12)):
        p.put(shapes.ball(3, 3, 2.4, 8, 5), "loot_glow_red", at)
    return p.finish()


def hat_halo():
    p = Loot("HatPrismHalo")
    colors = ("loot_glow_ice", "loot_glow_violet", "loot_glow_soul", "loot_glow_violet")
    p.put(torus(15, 2.0, 24, 6), "loot_gold", (0, 0, 14))
    for i in range(10):
        a = math.tau * i / 10
        long = 21 if i % 2 == 0 else 13
        c, s = math.cos(a), math.sin(a)
        crystal(p, colors[i % 4], (c * 18.5, s * 18.5, 16 + (2 if i % 2 == 0 else 0)), 4.0 if i % 2 == 0 else 3.0, long, (0, 24, math.degrees(a)))
    for i in range(5):
        a = math.tau * (i + 0.5) / 5
        crystal(p, colors[(i + 1) % 4], (math.cos(a) * 8, math.sin(a) * 8, 2 + 2 * (i % 2)), 2.6, 9, (20 * i, 30, 0))
    return p.finish((0, -14, 0))


# Robes, folded by somebody who was in a hurry

def fold(p, size, z, tint, seed, material="loot_matte", at=(0, 0), yaw=0.0):
    """One soft layer of cloth. Its long edges are round, like folded cloth is."""
    sx, sy, sz = size
    rng = random.Random(seed)
    profile = [(-sx / 2, 0.24), (-sx / 2 + 1.4, 0.0), (sx / 2 - 1.4, 0.0), (sx / 2, 0.24), (sx / 2, 0.76), (sx / 2 - 1.4, 1.0), (-sx / 2 + 1.4, 1.0), (-sx / 2, 0.76)]
    rings = []
    steps = 7
    for i in range(steps + 1):
        y = -sy / 2 + sy * i / steps
        droop = -1.6 * abs(2 * i / steps - 1) ** 3
        swell = 1.0 - (0.35 if i in (0, steps) else 0.0)
        rings.append([(x * (0.97 if i in (0, steps) else 1.0) + rng.uniform(-0.5, 0.5), y, (h - 0.5) * sz * swell + sz / 2 + droop + rng.uniform(-0.4, 0.4)) for x, h in profile])
    p.put(shapes._skin(rings), material, (at[0], at[1], z), (0, 0, yaw), tint)


def folded(name, main, trim, seed, layers=3, sleeves=True):
    p = Loot(name)
    for i in range(layers):
        shade = 0.72 + 0.14 * i
        fold(p, (28 - i, 38 - i * 1.5, 6.6), i * 5.8, tuple(c * shade for c in main), seed + i, yaw=(-3, 2, -1)[i % 3])
        # The hem shows as a line of another colour along the front
        fold(p, (3.2, 36 - i * 1.5, 2.6), i * 5.8 + 2, trim, seed + 9 + i, at=(-13.4 + i * 0.5, 0), yaw=(-3, 2, -1)[i % 3])
    top = layers * 5.8
    if sleeves:
        for side in (-1, 1):
            p.put(shapes.tube([(8, side * 13, top + 1), (-1, side * 9, top + 2.4), (-9, side * 1.5, top + 2.2)], [4.0, 4.2, 4.8], 9), "loot_matte", tint=main)
            p.put(torus(4.2, 1.6, 10, 5), "loot_matte", (-9.6, side * 1.0, top + 2.2), (0, 90, side * 40), trim)
    return p, top


def collar(p, top, tint, inside):
    p.put(torus(7.6, 3.4, 14, 7, 0.9), "loot_matte", (6, 0, top + 2.4), (0, -16, 0), tint)
    p.put(shapes.cylinder(6.4, 1.6, 6.4, 12), "loot_matte", (6, 0, top + 1.2), (0, -16, 0), inside)


def robe_apprentice():
    linen = (0.86, 0.7, 0.46)
    p, top = folded("RobeApprentice", linen, (0.46, 0.3, 0.16), 3, 2, False)
    # Apron strings in a bow
    for side in (-1, 1):
        p.put(torus(5.4, 1.7, 12, 5), "loot_matte", (-3, side * 6, top + 2), (24 * side, 0, 0), (0.62, 0.24, 0.12))
        p.put(shapes.tube([(-3, side, top + 2), (-10, side * 6, top + 1.4), (-15.5, side * 9, top - 5)], [1.7, 1.7, 1.5], 5), "loot_matte", tint=(0.62, 0.24, 0.12))
    p.put(shapes.ball(3, 3, 2.6, 8, 5), "loot_matte", (-3, 0, top + 2.2), tint=(0.62, 0.24, 0.12))
    for x, y, r in ((6, -9, 5.4), (8, 8, 4), (-8, 12, 3.4)):
        p.put(shapes.ball(r, r * 1.25, 1.0, 10, 4), "loot_matte", (x, y, top + 0.6), tint=(0.42, 0.05, 0.03))
    p.put(shapes.box(2.4, 13, 7, 0.1), "loot_matte", (-14.8, -5, 6.4), tint=(0.7, 0.54, 0.34))
    return p.finish()


def robe_quilt():
    p, top = folded("RobeQuilt", (0.55, 0.2, 0.24), (0.95, 0.8, 0.5), 6, 3, False)
    colors = ((0.8, 0.14, 0.12), (0.95, 0.72, 0.25), (0.16, 0.42, 0.5), (0.3, 0.5, 0.2), (0.62, 0.25, 0.5))
    for i in range(3):
        for j in range(4):
            p.put(shapes.ball(5.0, 5.0, 2.2, 8, 5), "loot_matte", (-8.6 + i * 8.6, -13 + j * 8.7, top + 0.8), tint=colors[(i * 2 + j) % 5])
    for j in range(4):
        p.put(shapes.ball(1.8, 4.6, 4.2, 8, 5), "loot_matte", (-13.4, -13 + j * 8.7, 13.4), tint=colors[(j + 3) % 5])
    collar(p, top + 1, (0.95, 0.8, 0.55), (0.2, 0.06, 0.08))
    return p.finish()


def robe_bandage():
    p = Loot("RobeBandage")
    linen, dirty = (0.92, 0.82, 0.62), (0.68, 0.55, 0.36)

    def roll(at, yaw, length, radius, stain):
        p.put(shapes.cylinder(radius, length, radius, 12), "loot_matte", at, (90, 0, yaw), linen)
        for k in range(3):
            d = shapes.rotate((0, 0, length * (0.2 + 0.3 * k)), (90, 0, yaw))
            tint = (0.55, 0.05, 0.04) if k == stain else dirty
            p.put(torus(radius, 1.3, 12, 5), "loot_matte", tuple(a + b for a, b in zip(at, d)), (90, 0, yaw), tint)
        for end in (-0.3, length + 0.1):
            d = shapes.rotate((0, 0, end), (90, 0, yaw))
            p.put(torus(radius * 0.5, 1.2, 10, 5), "loot_matte", tuple(a + b for a, b in zip(at, d)), (90, 0, yaw), dirty)

    roll((-7, 18, 7.5), 0, 36, 7.5, 1)
    roll((8, 18, 7.5), 4, 36, 7.5, 0)
    roll((0, 16, 19.5), -3, 32, 7.2, 2)
    p.put(shapes.cloth([(0, 0, 6), (-4, -7, 6), (-5, -14, 5.6), (-11, -19, 5)], 5, 3, 0.05, 1.8, 4), "loot_matte", (-6, -5, 20), tint=linen, flat=True)
    p.put(shapes.ball(4.2, 5.4, 1.4, 9, 5), "flesh", (-6.6, 6, 22.6), (0, -40, 0))
    return p.finish()


def robe_hide():
    fur = (0.42, 0.22, 0.1)
    p, top = folded("RobeHide", (0.5, 0.28, 0.14), (0.24, 0.12, 0.06), 11, 2, False)
    rng = random.Random(2)
    for i in range(26):
        a = math.tau * i / 26
        x, y = math.cos(a) * 12, math.sin(a) * 15
        tint = tuple(c * rng.uniform(0.7, 1.35) for c in fur)
        p.put(shapes.tube([(x, y, top), (x * 1.24, y * 1.18, top + 4.6), (x * 1.55, y * 1.3, top - 1)], [4.2, 3.0, 0], 5), "loot_matte", tint=tint, flat=True)
    p.put(torus(10, 5.4, 16, 7, 0.9), "loot_matte", (1, 0, top + 3), tint=fur)
    # It disagrees with the word 'was': the head is still on
    p.put(shapes.ball(8.6, 7.6, 6.4, 10, 7), "loot_matte", (-8, 0, top + 6), tint=(0.52, 0.3, 0.15))
    p.put(shapes.ball(6.4, 4.4, 3.6, 9, 6), "loot_matte", (-15.4, 0, top + 4), tint=(0.62, 0.42, 0.25))
    p.put(shapes.ball(2, 2.2, 1.8, 7, 5), "loot_gloss", (-21, 0, top + 5), tint=BLACK)
    for side in (-1, 1):
        p.put(shapes.ball(1.8, 1.9, 1.9, 7, 5), "loot_glow_amber", (-14, side * 4.6, top + 8.6))
        p.put(shapes.cone(3.4, 8, 6), "loot_matte", (-4, side * 5.6, top + 9), (side * -22, 0, 0), fur)
        tooth(p, (-17.6, side * 3.4, top + 3), 6, (180, 0, 0))
    return p.finish()


def robe_executioner():
    black = (0.1, 0.08, 0.12)
    p, top = folded("RobeExecutioner", black, (0.75, 0.03, 0.05), 15, 3, True)
    # The hood lies on top, empty, and still looks at you
    p.put(shapes.tube([(3, 0, top), (3, 0, top + 7), (4, 0, top + 13), (7, 0, top + 18), (11, 0, top + 20)], [10.6, 10, 7.6, 4, 0], 11), "loot_matte", tint=(0.15, 0.11, 0.17))
    for y in (-3.8, 3.8):
        p.put(shapes.ball(1.8, 2.7, 2.0, 8, 5), "loot_glow_red", (-6.2, y, top + 8.4), (18 if y > 0 else -18, 0, 0))
    p.put(torus(10.6, 1.8, 14, 6), "loot_matte", (3, 0, top + 1.6), tint=(0.75, 0.03, 0.05))
    p.put(shapes.box(2.4, 5, 5, 0.1), "loot_gold", (-15, 0, 9), (45, 0, 0))
    return p.finish()


def robe_winter():
    p, top = folded("RobeLastWinter", (0.34, 0.6, 0.86), (0.92, 0.97, 1.0), 19, 3, True)
    p.put(torus(9.4, 4.6, 16, 7, 0.9), "loot_matte", (4, 0, top + 3), tint=(0.95, 0.98, 1.0))
    for i in range(14):
        a = math.tau * i / 14
        p.put(shapes.ball(3.4, 3.4, 3, 7, 5), "loot_matte", (4 + math.cos(a) * 10, math.sin(a) * 10, top + 4 + (i % 2) * 1.6), tint=(0.9, 0.96, 1.0) if i % 2 else (0.66, 0.82, 0.95))
    p.put(shapes.cylinder(6.4, 1.4, 6.4, 12), "loot_matte", (4, 0, top + 1.4), tint=(0.05, 0.1, 0.24))
    for at, r, h, rot in (((4, -12, top + 11), 3.6, 19, (24, 0, 0)), ((6, 12, top + 11), 3.6, 19, (-24, 0, 0)), ((12, -5, top + 13), 3.4, 20, (8, 18, 0)), ((12, 6, top + 12), 3.0, 17, (-8, 20, 0))):
        crystal(p, "loot_glow_ice", at, r, h, rot)
    for y in (-14, -7, 1, 8, 14):
        p.put(shapes.cone(1.9, 7 + abs(y) * 0.2, 6), "loot_glow_ice", (-14.8, y, 5), (180, 0, 0))
    return p.finish()


# Rings, far too large, on whatever was at hand

def bone_finger(p, height=26, base=True):
    """Points up. The ring sits around its middle."""
    p.put(shapes.lathe([(0, 0), (4.6, 0), (5.4, 3), (3.4, 7), (3.2, 12), (4.6, 15), (0, 16)], 9), "bone")
    p.put(shapes.lathe([(0, 15), (4.4, 15.6), (3.0, 19), (2.8, height - 3), (3.6, height), (0, height + 1.6)], 9), "bone")
    p.put(shapes.tube([(0, 0, height + 1), (-1.6, 0, height + 6), (-5, 0, height + 10)], [3.3, 2.8, 1.2], 8), "bone")
    if base:
        p.put(lump(10, 10, 4.6, 4, 0.14), "flesh", (0, 0, 0))
        p.put(shapes.ball(5, 7, 2.6, 8, 5), "fat", (-4, 2, 2.4))


def band(p, at, radius, thick, material, tint=(1, 1, 1), rot=(0, 78, 0)):
    p.put(torus(radius, thick, 20, 8), material, at, rot, tint)


def stand(p, tint=DARK_WOOD):
    p.put(shapes.lathe([(0, 0), (12.5, 0), (13, 3), (10, 5), (4, 6.4), (0, 6.4)], 14), "loot_matte", tint=tint)
    p.put(torus(11.4, 1.3, 16, 5), "loot_gold", (0, 0, 4.0))


def ring_copper():
    p = Loot("RingCopper")
    bone_finger(p, 27)
    tilt = (0, -30, 0)
    band(p, (0, 0, 17), 11.5, 4.8, "loot_metal", (1.0, 0.4, 0.14), tilt)
    for a in (200, 262, 100, 20):
        d = shapes.rotate((math.cos(math.radians(a)) * 13, math.sin(math.radians(a)) * 13, 2.0), tilt)
        p.put(shapes.ball(4.0, 4.4, 3.4, 8, 5), "loot_matte", (d[0], d[1], d[2] + 17), tint=(0.14, 0.7, 0.45))
    return p.finish((8, 0, 0))


def molar(p, at, size, rot=(0, 0, 0)):
    def put(shape, offset, turn=(0, 0, 0), tint=(1.0, 0.92, 0.74)):
        verts, faces = shape
        moved = [tuple(c * size for c in shapes.rotate(v, turn)) for v in verts]
        d = shapes.rotate(tuple(c * size for c in offset), rot)
        p.put((moved, faces), "loot_gloss", tuple(a + b for a, b in zip(at, d)), rot, tint)

    put(shapes.box(12.4, 14.4, 10, 0.24), (0, 0, 7))
    for x in (-3, 3):
        for y in (-3.6, 3.6):
            put(shapes.ball(3.2, 3.6, 3.0, 8, 6), (x, y, 11.4))
            put(shapes.tube([(x, y, 5), (x * 1.3, y * 1.35, -2), (x * 1.0, y * 1.5, -8)], [3.2, 2.5, 0.8], 7), (0, 0, 0), tint=(0.95, 0.74, 0.44))


def ring_tooth():
    p = Loot("RingTooth")
    stand(p)
    band(p, (0, 0, 17), 10, 3.0, "loot_metal", (0.85, 0.88, 0.95), (0, 90, 0))
    molar(p, (0, 0, 29), 0.95)
    for y in (-6.6, 6.6):
        p.put(shapes.tube([(0, y * 0.8, 25), (-1, y * 1.15, 32), (-1, y * 0.8, 37)], [2.0, 1.6, 0.8], 6), "loot_metal", tint=(0.85, 0.88, 0.95))
    p.put(lump(6.4, 6, 2.6, 3, 0.2), "flesh", (0, 0, 28))
    return p.finish()


def ring_worm():
    p = Loot("RingWorm")
    bone_finger(p, 25)
    points = [(math.cos(a) * (9.4 + 0.5 * k), math.sin(a) * (9.4 + 0.5 * k), 10 + k * 0.62) for k, a in enumerate([math.pi * 0.9 + i * 0.52 for i in range(21)])]
    x, y, z = points[-1]
    points += [(x - 3, y - 5, z + 5), (x - 8, y - 7, z + 9)]
    radii = [0.8, 2.6] + [4.1 if i % 2 else 3.4 for i in range(19)] + [4.2, 4.6]
    p.put(shapes.tube(points, radii, 9), "loot_gloss", tint=(1.0, 0.42, 0.44))
    head = points[-1]
    p.put(shapes.ball(5.2, 5.2, 5.2, 10, 7), "loot_gloss", head, tint=(1.0, 0.5, 0.5))
    p.put(shapes.ball(2.4, 3.4, 3.4, 9, 6), "loot_matte", (head[0] - 4.0, head[1], head[2] - 0.4), tint=(0.25, 0.0, 0.03))
    for a in range(0, 360, 60):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.put(shapes.cone(1.1, 3.6, 5), "loot_gloss", (head[0] - 4.6, head[1] + c * 3.4, head[2] - 0.4 + s * 3.4), (0, -90, 0), (1.0, 0.95, 0.8))
    return p.finish()


def ring_finger():
    p = Loot("RingFinger")
    skin = (0.92, 0.58, 0.42)
    p.put(shapes.tube([(1, 0, 0), (0, 0, 10), (0, 0, 21), (-1, 0, 30), (-4.4, 0, 38), (-6.6, 0, 42)], [7.0, 6.6, 6.0, 6.2, 5.2, 2.4], 11), "loot_matte", tint=skin)
    p.put(shapes.ball(1.6, 3.4, 4.6, 8, 6), "loot_gloss", (-0.8, 0, 38.6), (0, -28, 0), (1.0, 0.86, 0.74))
    for z in (22.5, 25):
        p.put(torus(6.0, 0.9, 12, 5), "loot_matte", (0, 0, z), (0, -6, 0), (0.6, 0.28, 0.2))
    band(p, (0, 0, 13), 7.4, 2.8, "loot_gold", (1, 1, 1), (0, 6, 0))
    crystal(p, "loot_glow_red", (-10.6, 0, 14), 5.0, 11, (90, 0, 0))
    p.put(torus(4.4, 1.4, 10, 5), "loot_gold", (-9.6, 0, 14), (0, 90, 0))
    p.put(lump(8.0, 8.0, 4.4, 5, 0.2), "flesh", (1, 0, 0))
    p.put(shapes.cylinder(2.8, 8, 2.6, 7), "bone", (1, 0, -8))
    drips(p, (1, 0, -1), 6, 7, "flesh", 5, 8)
    return p.finish((13, 0, 0))


def ring_hourglass():
    p = Loot("RingHourglass")
    stand(p, (0.24, 0.08, 0.3))
    band(p, (0, 0, 15), 8.6, 2.7, "loot_gold", (1, 1, 1), (0, 90, 0))
    for z in (24, 43):
        p.put(shapes.cylinder(9, 3, 9, 12), "loot_gold", (0, 0, z))
    p.put(shapes.lathe([(0, 26), (7, 26.4), (6.6, 31), (1.9, 35), (6.6, 39), (7, 43), (0, 43.4)], 12), "loot_gloss", tint=(0.72, 0.9, 1.0))
    p.put(shapes.lathe([(0, 26.6), (7.4, 26.8), (7.0, 29.6), (0, 32)], 12), "loot_glow_violet")
    p.put(shapes.lathe([(0, 36), (5.4, 38.6), (7.2, 40.4), (0, 40.6)], 12), "loot_glow_violet")
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.put(shapes.cylinder(1.5, 18, 1.5, 6), "bone", (c * 8.2, s * 8.2, 26))
    return p.finish((7, 0, 0))


def ring_revenant():
    p = Loot("RingRevenantKnuckle")
    bone_finger(p, 22, False)
    p.put(shapes.lathe([(0, -3), (8.4, -3), (9.6, 0), (7.4, 5), (6.4, 7), (0, 7)], 8), "loot_metal", tint=DARK_STEEL, flat=True)
    band(p, (0, 0, 15), 9.4, 4.4, "loot_metal", (0.44, 0.42, 0.52), (0, 12, 0))
    for a in (90, 135, 225, 270, 0, 45, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.put(shapes.cone(3.0, 9.5, 6), "loot_metal", (c * 11, s * 11, 15 - c * 2), (0, 90, a), STEEL)
    kit.skull(p, (-10.6, 0, 9.5), 0.95, 0, 0)
    for y in (-4, 4):
        p.put(shapes.ball(1.9, 2.4, 2.4, 8, 6), "loot_glow_amber", (-21.6, y, 21.4))
    flame(p, (-3, 0, 27), 17)
    return p.finish()


# Crafting materials, by kind

def slime_gland():
    p = Loot("MatSlimeGland")
    p.put(lump(14, 15, 11, 21, 0.08, 14, 9), "loot_glow_green", (0, 0, 11))
    p.put(lump(7.4, 8, 7, 22, 0.08, 11, 7), "loot_glow_green", (4, -12, 8))
    p.put(shapes.tube([(3, 6, 19), (4, 8, 26), (1, 13, 30), (-3, 14, 27)], [4.4, 3.2, 3.0, 3.8], 8), "loot_gloss", tint=(0.72, 0.2, 0.42))
    for points in ([(-13, 6, 6), (-12, 3, 14), (-7, 1, 20), (0, -2, 22.4)], [(-13.6, -5, 9), (-10.6, -4, 17), (-4, -7, 20.6)]):
        p.put(shapes.tube(points, [1.5] * len(points), 5), "loot_gloss", tint=(0.5, 0.1, 0.32))
    shine(p, (-9.6, 6, 18.6), 3.2, 30)
    p.put(shapes.ball(17, 18, 2.4, 14, 5), "loot_gloss", (-1, -2, 1), tint=(0.2, 0.6, 0.1))
    return p.finish()


def knuckle_bones():
    p = Loot("MatKnuckleBones")
    rng = random.Random(12)
    for i in range(9):
        a, r = i * 2.4, 14 * math.sqrt((i + 0.2) / 9)
        at = (math.cos(a) * r, math.sin(a) * r, 5 + (9 - i) * 1.9)
        rot = (rng.uniform(55, 125), rng.uniform(-30, 30), rng.uniform(0, 360))
        long = rng.uniform(15, 19)
        p.put(shapes.lathe([(0, -long / 2), (5.0, -long / 2 + 1), (4.8, -long / 2 + 4), (2.5, 0), (4.2, long / 2 - 4), (4.6, long / 2 - 1), (0, long / 2)], 8), "loot_gloss", at, rot, (1.0, 0.88, 0.64) if i % 2 else (0.6, 0.46, 0.3))
        if i % 3 == 0:
            end = shapes.rotate((0, 0, long / 2), rot)
            p.put(lump(4.8, 4.8, 3.6, i, 0.2, 8, 5), "flesh", tuple(a + b for a, b in zip(at, end)))
    return p.finish()


def blood_cube():
    p = Loot("MatBloodCube")
    p.put(shapes.box(23, 23, 23, 0.16), "loot_gloss", (0, 0, 14), (0, 0, 30), (0.78, 0.015, 0.03), flat=True)
    # The top still catches the light, the middle still glows
    p.put(shapes.box(18, 18, 2, 0.1), "loot_glow_red", (0, 0, 25.4), (0, 0, 30), flat=True)
    p.put(shapes.ball(19, 21, 2.6, 14, 5), "flesh", (0, 0, 1.4))
    for a, end in ((172, 8), (250, 11), (118, 5)):
        c, d = math.cos(math.radians(a)) * 13.6, math.sin(math.radians(a)) * 13.6
        p.put(shapes.tube([(c * 0.8, d * 0.8, 26), (c, d, 24), (c, d, end)], [2.4, 2.2, 2.9], 7), "flesh")
    shine(p, (-13, -8.4, 20), 3.0, -32)
    return p.finish()


def sinew():
    p = Loot("MatSinew")
    # A hank of it, tied in the middle, with the ends still attached to a little of him
    for i in range(9):
        a = math.tau * i / 9
        r = 5.6 if i else 0
        y0, z0 = math.cos(a) * r, math.sin(a) * r
        path = [(z0 * 1.3 - 2, -19 + (i % 3) * 2, y0 * 1.6 + 6), (z0, -9, y0 * 1.5 + 11), (z0 * 0.5, 0, y0 * 0.55 + 12), (z0, 9, y0 * 1.5 + 11), (z0 * 1.3 - 1, 19 - (i % 2) * 3, y0 * 1.6 + 6)]
        tint = (1.0, 0.76, 0.56) if i % 3 else (0.9, 0.3, 0.26)
        p.put(shapes.tube(path, [1.0, 2.2, 2.2, 2.2, 1.0], 6), "loot_gloss", tint=tint)
    p.put(torus(5.6, 2.2, 12, 6), "loot_matte", (0, 0, 12), (90, 0, 0), (0.62, 0.05, 0.05))
    p.put(lump(7, 5.6, 6, 6, 0.2), "flesh", (-1, 19, 7))
    p.put(lump(5.6, 5, 5, 7, 0.2), "flesh", (-1, -19, 6))
    return p.finish((-12, 0, 0))


def eyeball():
    p = Loot("MatStaringEye")
    eye(p, (0, 0, 16), 14.5, 12, 10)
    shine(p, (-13.0, -8.5, 23), 2.8, -30)
    for points in ([(-9, 9, 24), (0, 11, 25.6), (7, 9, 24.6)], [(-10, -9.4, 9), (-4, -13.4, 11), (3, -14.6, 14)], [(-3, 4, 30), (3, 2, 30.4), (9, -1, 28)], [(-9, 11, 13), (-2, 14.4, 14), (5, 13.4, 17)]):
        p.put(shapes.tube(points, [1.0, 1.3, 1.5], 5), "flesh")
    p.put(lump(6.4, 6.4, 6.4, 3, 0.18), "flesh", (12.4, -2, 13))
    p.put(shapes.tube([(13, -2, 12), (20, -7, 7), (17, -15, 3), (8, -20, 2.4), (1, -20, 3)], [4.4, 3.6, 3.2, 2.8, 1.4], 8), "guts")
    return p.finish()


def tongue_jar():
    p = Loot("MatPickledTongue")
    p.put(shapes.lathe([(0, 0), (12, 0), (13.4, 3), (13.4, 19), (10, 23), (0, 23)], 14), "loot_glow_green", tint=(0.8, 0.9, 0.6))
    for z in (2.4, 20):
        p.put(torus(13.0 if z < 10 else 12.6, 1.6, 16, 5), "loot_gloss", (0, 0, z), tint=(0.75, 0.95, 0.75))
    p.put(torus(10.6, 2.2, 16, 6), "loot_gloss", (0, 0, 24), tint=(0.75, 0.95, 0.75))
    # It got the lid open by itself
    p.put(shapes.cylinder(11.4, 3.6, 11.4, 14), "loot_metal", (4, 0, 32), (0, 26, 0), BRASS)
    p.put(shapes.tube([(3, 0, 19), (0, 0, 27), (-8, 0, 30), (-15.6, 1, 26), (-18.4, 2, 17), (-19.4, 3, 9)], [5.6, 6.0, 6.4, 6.6, 6.2, 3.0], 10), "loot_gloss", tint=(1.0, 0.24, 0.32))
    p.put(shapes.tube([(-9, 0, 36), (-17.4, 1, 31.4), (-23.6, 2, 21), (-24.4, 3, 12)], [0.9, 1.3, 1.2, 0.8], 5), "loot_gloss", tint=(0.55, 0.05, 0.12))
    shine(p, (-10.4, -8.6, 13), 4.2, -38)
    return p.finish()


def liver():
    p = Loot("MatWarmLiver")
    dark = (0.42, 0.06, 0.05)
    p.put(lump(12.5, 15, 9, 31, 0.07, 14, 9), "loot_gloss", (0, -6, 9), (8, 0, 0), dark)
    p.put(lump(10.5, 11.5, 7.6, 32, 0.07, 13, 8), "loot_gloss", (-1, 12, 7.6), (-10, 0, 0), (0.5, 0.08, 0.06))
    p.put(shapes.ball(4.0, 5.6, 4.0, 10, 7), "loot_glow_green", (-10.5, 5, 7), tint=(0.7, 0.8, 0.4))
    for path in ([(2, 3, 14), (3, 5, 20), (0, 8, 25)], [(3, 1, 14), (5, -2, 21), (4, -6, 25)]):
        p.put(shapes.tube(path, [3.6, 3.2, 3.4], 8), "guts")
        p.put(shapes.ball(2.4, 2.4, 1.4, 7, 5), "loot_matte", (path[-1][0], path[-1][1], path[-1][2] + 1.4), tint=(0.2, 0.0, 0.02))
    p.put(shapes.ball(6, 4, 2, 9, 5), "fat", (1, -10, 17), (14, 0, 20))
    shine(p, (-8.6, -10, 14.6), 3.2, -40)
    return p.finish()


def screaming_tooth():
    p = Loot("MatScreamingTooth")
    molar(p, (0, 0, 12), 1.7)
    for y in (-5, 5):
        p.put(shapes.ball(2.0, 2.9, 3.4, 8, 6), "loot_matte", (-10.4, y, 29.6), (20 if y > 0 else -20, 0, 0), BLACK)
    p.put(shapes.ball(2.6, 4.2, 5.4, 10, 7), "loot_matte", (-10.8, 0, 20.4), tint=(0.16, 0.0, 0.02))
    p.put(shapes.ball(1.6, 2.6, 2.4, 8, 5), "loot_gloss", (-12.2, 0, 17.6), tint=(0.9, 0.12, 0.16))
    p.put(lump(9.5, 11, 5, 8, 0.2), "flesh", (0, 0, 9))
    drips(p, (0, 0, 7), 7.6, 4, "flesh", 4, 6)
    return p.finish((8, 0, 0))


def heart():
    p = Loot("MatBeatingHeart")
    red = (0.85, 0.05, 0.07)
    p.put(shapes.lathe([(0, 0), (4, 2), (9.4, 9), (12.6, 17), (11, 24), (5, 28), (0, 28.6)], 14), "loot_gloss", (0, -2, 0), (-14, 0, 0), red)
    p.put(shapes.ball(9, 9.4, 9, 12, 8), "loot_gloss", (0, 9.6, 20.5), tint=red)
    p.put(shapes.ball(5.4, 6.4, 6.4, 12, 8), "loot_glow_red", (-9.0, 1, 16.5))
    p.put(shapes.tube([(1, 3, 26), (1, 2, 34), (1, -4, 39), (1, -11, 37), (2, -13, 31)], [5.2, 5.0, 4.8, 4.4, 4.2], 9), "loot_gloss", tint=(0.95, 0.24, 0.2))
    p.put(shapes.tube([(4, 8, 26), (5, 11, 33), (5, 12, 38)], [4.2, 3.8, 4.2], 9), "loot_gloss", tint=(0.3, 0.2, 0.66))
    p.put(shapes.ball(2.8, 2.8, 1.4, 8, 5), "loot_matte", (5, 12.2, 38.6), tint=(0.1, 0.0, 0.05))
    for path in ([(-11.5, 0, 25), (-13.0, -3, 17), (-9.4, -4, 8)], [(-9.4, 12, 24), (-10.4, 9, 15), (-8.4, 3, 9)], [(-12.6, -2, 18), (-9.6, -10, 15)]):
        p.put(shapes.tube(path, [1.7, 1.5, 1.1][:len(path)], 6), "loot_gloss", tint=(0.35, 0.02, 0.1))
    p.put(shapes.ball(5, 6.4, 3, 9, 5), "fat", (-4, 6, 28), (0, -24, 0))
    return p.finish()


def last_words():
    p = Loot("MatBottledLastWords")
    p.put(shapes.lathe([(0, 0), (10.5, 0), (12, 3), (12, 18), (8.6, 24), (4.6, 27), (4.4, 34), (0, 34)], 8), "loot_glow_violet", flat=True)
    p.put(torus(5.6, 1.9, 12, 6), "loot_metal", (0, 0, 34), tint=BRASS)
    p.put(torus(11.6, 1.7, 16, 5), "loot_metal", (0, 0, 2.2), tint=DARK_STEEL)
    cork(p, 34, 4.2)
    p.put(shapes.ball(5.6, 5.6, 3.6, 10, 6), "loot_gloss", (0, 0, 41), tint=(0.8, 0.03, 0.05))
    drips(p, (0, 0, 40), 5, 3, "flesh", 3, 6)
    # Whoever is inside presses against the glass
    p.put(shapes.ball(3.4, 6.4, 7.4, 10, 7), "loot_glow_soul", (-10, 0, 13.5))
    for y in (-2.9, 2.9):
        p.put(shapes.ball(1.6, 1.9, 2.4, 8, 5), "loot_matte", (-12.8, y, 15.6), tint=BLACK)
    p.put(shapes.ball(1.6, 2.0, 2.8, 8, 5), "loot_matte", (-12.8, 0, 9.6), tint=BLACK)
    return p.finish((8, 0, 0))


# Light. Flat, drawn on both sides, and as bright as its vertices.

def light(name, points, faces, brightness):
    p = kit.Part(name)
    for face in faces:
        p.face([points[i] for i in face], [(0, 0)] * len(face), LIGHT, [(brightness[i],) * 3 for i in face], True)
    return p


def shaft():
    """Upright, 100 wide at the bottom and 100 tall, seen from the front. Fades out to the sides and to the top."""
    columns, rows = 14, 14
    points, bright = [], []
    for j in range(rows + 1):
        t = j / rows
        half = 50 * (0.34 + 0.66 * (1 - t) ** 1.6)
        for i in range(columns + 1):
            u = 2 * i / columns - 1
            points.append((0, half * u, 100 * t))
            soft = (1 - u * u) ** 2 * 0.42 + max(0.0, 1 - abs(u) * 4.2) * 0.58
            bright.append(soft * (1 - t) ** 1.35 * min(1.0, 0.08 + t * 6))
    faces = [(j * (columns + 1) + i, j * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i) for j in range(rows) for i in range(columns)]
    return light("Shaft", points, faces, bright)


def halo():
    """A soft round spot with a radius of 50, facing -X like the shaft."""
    sides, rings = 20, 6
    points, bright = [(0, 0, 0)], [1.0]
    for k in range(1, rings + 1):
        for i in range(sides):
            a, r = math.tau * i / sides, 50 * k / rings
            points.append((0, math.cos(a) * r, math.sin(a) * r))
            bright.append((1 - (k / rings) ** 2) ** 2)
    faces = [(0, 1 + i, 1 + (i + 1) % sides) for i in range(sides)]
    for k in range(rings - 1):
        a, b = 1 + k * sides, 1 + (k + 1) * sides
        faces += [(a + i, b + i, b + (i + 1) % sides, a + (i + 1) % sides) for i in range(sides)]
    return light("Halo", points, faces, bright)


# Strokes of the runes in a box from -1 to 1, first number outwards. Original signs, few and bold.
RUNES = (
    ((-1, 0, 1, 0), (0, 0, 1, 0.9), (0, 0, 1, -0.9)),
    ((-1, -0.8, 1, 0.8), (-1, 0.8, 1, -0.8), (-1, -0.8, 1, -0.8), (-1, 0.8, 1, 0.8)),
    ((1, 0, 0.1, 0.8), (0.1, 0.8, -1, -0.7), (1, 0, 0.1, -0.8), (0.1, -0.8, -1, 0.7)),
    ((-1, 0, 1, 0), (1, 0, 0.2, 0.9), (1, 0, 0.2, -0.9)),
    ((-1, 0, 0, 0.8), (0, 0.8, 1, 0), (1, 0, 0, -0.8), (0, -0.8, -1, 0)),
    ((-1, -0.4, 1, -0.4), (0.7, -0.4, 0, 0.8), (0, 0.8, -0.7, -0.4)),
    ((-1, 0, 1, 0), (0.7, -0.9, 0.1, 0.9), (-0.1, -0.9, -0.7, 0.9)),
)


def runes():
    """A ring of signs on the ground, 50 in radius, facing up."""
    points, faces, bright = [], [], []

    def quad(corners, value):
        start = len(points)
        points.extend(corners)
        bright.extend(value if isinstance(value, tuple) else (value,) * 4)
        faces.append((start, start + 1, start + 2, start + 3))

    def circle(inner, outer, value, sides=40):
        for i in range(sides):
            a, b = math.tau * i / sides, math.tau * (i + 1) / sides
            quad([(math.cos(q) * r, math.sin(q) * r, 0) for q, r in ((a, inner), (a, outer), (b, outer), (b, inner))], value)

    circle(46.5, 50, 1.0)
    circle(27, 29.5, 0.85)
    circle(29.5, 46.5, (0.02, 0.1, 0.1, 0.02))
    count = 8
    for i in range(count):
        a = math.tau * i / count
        out, side = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        for r0, s0, r1, s1 in RUNES[i % len(RUNES)]:
            start, end = (38 + r0 * 6.2, s0 * 6.4), (38 + r1 * 6.2, s1 * 6.4)
            d = (end[0] - start[0], end[1] - start[1])
            size = math.hypot(*d)
            n = (-d[1] / size * 1.6, d[0] / size * 1.6)
            corners = [(start[0] + n[0], start[1] + n[1]), (start[0] - n[0], start[1] - n[1]), (end[0] - n[0], end[1] - n[1]), (end[0] + n[0], end[1] + n[1])]
            quad([(out[0] * r + side[0] * s, out[1] * r + side[1] * s, 0.2) for r, s in corners], 1.0)
    # Three points that reach outwards make the turning visible
    for i in range(3):
        a = math.tau * i / 3
        tip, left, right = ((math.cos(a + w) * r, math.sin(a + w) * r, 0) for r, w in ((60, 0), (49, 0.1), (49, -0.1)))
        middle = (math.cos(a) * 49, math.sin(a) * 49, 0)
        quad([tip, left, middle, right], (0.7, 1.0, 1.0, 1.0))
    return light("Runes", points, faces, bright)


def spark():
    """A four-pointed star of radius 5, facing -X."""
    points, bright = [(0, 0, 0)], [1.0]
    for i in range(8):
        a, r = math.tau * i / 8, 5 if i % 2 == 0 else 2
        points.append((0, math.cos(a) * r, math.sin(a) * r))
        bright.append(0.35 if i % 2 == 0 else 0.6)
    return light("Spark", points, [(0, 1 + i, 1 + (i + 1) % 8) for i in range(8)], bright)


def models():
    """Every item. The names are the ones in the table of Source/RPG/Loot/RPGLootStyle.h."""
    return [
        gold_coin(), gold_small(), gold_large(),
        flask_small("HealthSmall", "loot_glow_red", RED_GLASS), flask_medium("HealthMedium", "loot_glow_red", RED_GLASS), flask_large("HealthLarge", "loot_glow_red", RED_GLASS),
        flask_small("ManaSmall", "loot_glow_blue", BLUE_GLASS), flask_medium("ManaMedium", "loot_glow_blue", BLUE_GLASS), flask_large("ManaLarge", "loot_glow_blue", BLUE_GLASS),
        wand_twig(), wand_broom(), wand_butcher(), wand_icicle(), wand_spine(), wand_lantern(), wand_meat_hook(), wand_rotroot(), wand_femur(), wand_cradle(), wand_noose(),
        wand_candle(), wand_nail(), wand_spade(), wand_thurible(), wand_red_vow(),
        hat_felt(), hat_bucket(), hat_mushroom(), hat_skull(), hat_eyes(), hat_maw(), hat_halo(),
        robe_apprentice(), robe_quilt(), robe_bandage(), robe_hide(), robe_executioner(), robe_winter(),
        ring_copper(), ring_tooth(), ring_worm(), ring_finger(), ring_hourglass(), ring_revenant(),
        slime_gland(), knuckle_bones(), blood_cube(), sinew(), eyeball(), tongue_jar(), liver(), screaming_tooth(), heart(), last_words(),
    ]


def lights():
    return [shaft(), halo(), runes(), spark()]
