"""Environment props of the six themes.

Names, sizes and which props block must match the tables in Source/RPG/World/RPGZoneTheme.cpp: the game places these meshes
exactly where it would put the placeholders. Run "python Tools/Blender/check_props.py" after changing either side.
"""

import math
import random

from rpg_mesh import Model, ball, blade, box, cone, cylinder, dome, gem, lathe, rock, tube

BONE = (0.62, 0.55, 0.4)
OLD_BLOOD = (0.09, 0.006, 0.006)


def times(color, amount):
    return tuple(min(1.0, c * amount) for c in color)


def ring(count, radius, start=0.0):
    for i in range(count):
        a = start + math.tau * i / count
        yield i, radius * math.cos(a), radius * math.sin(a), math.degrees(a)


def stain(m, radius, seed, at=(0, 0)):
    """Irregular dried pool of blood, almost flat."""
    chance = random.Random(seed)
    for _ in range(3):
        x, y = at[0] + chance.uniform(-0.3, 0.3) * radius, at[1] + chance.uniform(-0.3, 0.3) * radius
        size = radius * chance.uniform(0.55, 0.9)
        m.add(lathe([(0, 0), (size, 0), (size * 0.93, 3), (0, 3.2)], 11), OLD_BLOOD, (x, y, 0), shade=1)


# Trees

def round_tree(m, trunk, leaf, seed):
    chance = random.Random(seed)
    m.add(tube([(0, 0, 0), (2, 3, 70), (-3, 0, 130), (0, 0, 185)], [31, 21, 19, 14], 9), trunk)
    for _, x, y, _ in ring(5, 20):
        m.add(tube([(x * 0.6, y * 0.6, 22), (x * 1.4, y * 1.4, 7), (x * 2.2, y * 2.2, -2)], [10, 8, 0], 6), trunk)
    m.add(tube([(0, 0, 120), (-28, 28, 160), (-52, 46, 190)], [11, 9, 6], 7), trunk)
    m.add(tube([(0, 0, 135), (24, -30, 175), (40, -48, 205)], [10, 8, 5], 7), trunk)
    lumps = [(0, 0, 268, 118), (-70, 60, 222, 82), (62, -62, 236, 78), (-55, -62, 246, 76), (60, 56, 250, 74), (10, -8, 338, 82), (-30, 30, 312, 72)]
    for i, (x, y, z, size) in enumerate(lumps):
        tone = chance.uniform(0.85, 1.15)
        m.add(rock(size, size, size * 0.72, seed + i, 0.1, 11, 7), times(leaf, tone), (x, y, z), smooth=False, top=times(leaf, tone * 1.6), shade=0.5)
    m.collide((0, 0, 100), (48, 48, 200))


def pine(m, trunk, leaf, tip, width=1.0, seed=1):
    m.add(tube([(0, 0, 0), (0, 0, 60), (0, 0, 110)], [27, 18, 14], 8), trunk)
    chance = random.Random(seed)
    for i, (z, radius, height) in enumerate(((62, 142, 160), (145, 118, 145), (222, 92, 130), (292, 64, 145))):
        sides = 12
        r = radius * width
        # Star-shaped tiers with drooping tips.
        verts, faces = lathe([(0, 18), (r, 0), (r * 0.62, height * 0.32), (0, height)], sides)
        shaped = []
        for x, y, vz in verts:
            index = round(math.degrees(math.atan2(y, x)) / (360 / sides))
            k = (1.08 if index % 2 == 0 else 0.8) if math.hypot(x, y) > r * 0.9 else 1.0
            shaped.append((x * k, y * k, vz - (7 if k > 1 else 0)))
        color = times(leaf, 0.85 + i * 0.12)
        m.add((shaped, faces), color, (0, 0, z), (0, 0, chance.uniform(0, 30)), smooth=False, top=tip, shade=0.6)
    m.collide((0, 0, 100), (42, 42, 200))


def dead_tree(m, trunk):
    m.add(tube([(0, 0, 0), (6, 0, 80), (-6, 5, 180), (8, 0, 260), (0, -8, 325)], [32, 21, 16, 9, 0], 8), trunk, smooth=False)
    for path in ([(0, 0, 135), (6, 45, 175), (-4, 82, 235)], [(-4, 4, 185), (0, -40, 225), (14, -72, 262)], [(2, 0, 110), (45, 6, 138), (74, 0, 180)],
                 [(0, 45, 178), (24, 62, 200)], [(4, -45, 230), (-20, -60, 262)]):
        m.add(tube(path, [9, 6, 0][-len(path):] if len(path) == 3 else [5, 0], 6), trunk, smooth=False)
    for _, x, y, _ in ring(5, 1, 0.4):
        m.add(tube([(x * 14, y * 14, 24), (x * 34, y * 34, 6), (x * 56, y * 56, -2)], [10, 7, 0], 6), trunk, smooth=False)
    m.collide((0, 0, 100), (46, 46, 200))


def willow(m):
    trunk, moss = (0.09, 0.06, 0.035), (0.1, 0.15, 0.03)
    m.add(tube([(0, 0, 0), (8, 0, 70), (-6, 4, 150), (0, 0, 230)], [42, 29, 26, 18], 9), trunk)
    for _, x, y, _ in ring(6, 1):
        m.add(tube([(x * 22, y * 22, 30), (x * 48, y * 48, 8), (x * 74, y * 74, -3)], [13, 9, 0], 6), trunk)
    m.add(rock(140, 140, 82, 31, 0.1, 12, 7), moss, (0, 0, 280), smooth=False, top=times(moss, 1.7), shade=0.5)
    for i, x, y, _ in ring(13, 122):
        length = 95 + (i * 37) % 70
        m.add(tube([(x * 0.8, y * 0.8, 275), (x * 1.06, y * 1.06, 235), (x * 1.08, y * 1.08, 250 - length)], [22, 17, 0], 6), times(moss, 0.8 + (i % 3) * 0.2), smooth=False)
    m.collide((0, 0, 100), (62, 62, 200))


# Ground dressing

def bush(m, leaf, berry, seed=5):
    for i, (x, y, z, size) in enumerate(((0, 0, 36, 52), (-22, 44, 28, 38), (20, -40, 28, 37), (30, 26, 24, 32), (-34, -18, 26, 33))):
        m.add(rock(size, size, size * 0.78, seed + i, 0.12, 9, 6), times(leaf, 0.85 + 0.1 * i), (x, y, z), smooth=False, top=times(leaf, 1.7), shade=0.5)
    for i, x, y, _ in ring(7, 42, 0.3):
        m.add(ball(5.5, 5.5, 5.5, 7, 5), berry, (x, y, 50 + (i * 5) % 16))


def boulder(m, stone, cap, seed=2):
    m.add(rock(70, 58, 56, seed, 0.16, 10, 7), stone, (0, 0, 34), smooth=False, shade=0.55)
    m.add(rock(38, 34, 29, seed + 1, 0.16, 8, 6), times(stone, 0.85), (-20, 62, 16), smooth=False, shade=0.55)
    m.add(rock(22, 20, 16, seed + 2, 0.16, 7, 5), times(stone, 1.1), (46, -42, 9), smooth=False, shade=0.55)
    m.add(rock(50, 41, 17, seed + 3, 0.12, 10, 5), cap, (4, -2, 80), smooth=False)
    m.collide((0, 0, 42), (125, 100, 90))


def grass(m, color, seed=3, height=40, count=9):
    chance = random.Random(seed)
    for i, x, y, deg in ring(count, 1):
        reach = chance.uniform(2, 14)
        tall = height * chance.uniform(0.6, 1.0)
        m.add(blade(3.4, tall, chance.uniform(6, 17)), times(color, chance.uniform(0.8, 1.25)), (x * reach, y * reach, 0), (0, 0, deg + chance.uniform(-25, 25)),
              smooth=False, top=times(color, 1.9), shade=0.5)


def flower(m, petal):
    green = (0.08, 0.25, 0.05)
    for x, y, height, size in ((0, 0, 30, 1.0), (13, 9, 22, 0.8), (-9, 13, 18, 0.7)):
        m.add(tube([(x, y, 0), (x + 1, y, height * 0.6), (x, y, height)], [1.5, 1.2, 1], 5), green)
        for i, px, py, deg in ring(5, 7 * size):
            m.add(ball(6 * size, 4 * size, 1.8 * size, 7, 4), petal, (x + px, y + py, height), (0, -16, deg), top=times(petal, 1.4))
        m.add(ball(3.8 * size, 3.8 * size, 3 * size, 7, 5), (0.9, 0.6, 0.08), (x, y, height + 1.5))
    m.add(blade(4, 17, 11), green, (0, 0, 0), (0, 0, 200), smooth=False)
    m.add(blade(4, 15, 10), green, (0, 0, 0), (0, 0, 320), smooth=False)


def mushroom(m, cap, glows):
    stem = (0.6, 0.5, 0.36)
    for x, y, height, radius, lean in ((0, 0, 42, 29, 3), (-14, 28, 21, 16, -4), (20, -20, 15, 12, 4)):
        m.add(tube([(x, y, 0), (x + lean * 0.4, y, height * 0.5), (x + lean, y, height)], [radius * 0.32, radius * 0.23, radius * 0.27], 8), stem)
        shape = lathe([(0, -1), (radius * 0.4, 0), (radius, -radius * 0.12), (radius * 0.98, radius * 0.16), (radius * 0.62, radius * 0.55), (0, radius * 0.72)], 12)
        m.add(shape, cap, (x + lean, y, height - 2), glow=glows, top=times(cap, 1.35))
        if not glows:
            for _, sx, sy, _ in ring(5, radius * 0.62, 0.5):
                m.add(ball(radius * 0.16, radius * 0.16, radius * 0.08, 6, 4), (0.85, 0.8, 0.68), (x + lean + sx, y + sy, height + radius * 0.46))


def crystal(m, color, core):
    for x, y, radius, height, tilt in ((0, 0, 29, 165, (0, 3, 0)), (-12, 34, 19, 105, (-24, 0, 0)), (24, 20, 13, 70, (-12, 26, 0)), (22, -28, 15, 82, (22, 18, 0))):
        m.add(gem(radius, height), color, (x, y, -3), tilt, smooth=False, top=times(color, 1.7), shade=0.5)
    m.add(gem(15, 92), core, (-14, -32, -3), (26, -6, 0), glow=True, smooth=False)
    m.add(gem(9, 52), core, (34, 6, -3), (0, 32, 0), glow=True, smooth=False)
    m.collide((0, 0, 70), (70, 75, 140))


def reeds(m, stalk, head, leaf, height):
    for i, (x, y) in enumerate(((0, 0), (9, 12), (-11, 9), (4, -13), (-8, -9))):
        tall = height * (1 - i * 0.1)
        m.add(tube([(x, y, 0), (x + 1, y, tall * 0.5), (x + 3, y, tall)], [1.8, 1.6, 1.2], 5), stalk)
        if i < 3:
            m.add(tube([(x + 3, y, tall - 22), (x + 3, y, tall - 18), (x + 3, y, tall - 3), (x + 3, y, tall)], [1.5, 4.6, 4.6, 1.5], 7), head)
    for i, x, y, deg in ring(6, 9):
        m.add(blade(4, height * (0.5 + 0.1 * (i % 3)), 15), leaf, (x, y, 0), (0, 0, deg), smooth=False, top=times(leaf, 1.6))


# Props of every theme

def fence(m, wood):
    m.add(tube([(-90, 0, -4), (-88, 1, 50), (-91, 0, 94)], [9.5, 8.5, 7.5], 7), wood, smooth=False)
    m.add(tube([(90, 0, -4), (91, -1, 45), (89, 1, 87)], [9.5, 8.5, 7.5], 7), wood, smooth=False)
    m.add(box(196, 6, 14, 0.2), times(wood, 1.3), (0, -7, 65), (2, 1.5, 0), smooth=False)
    m.add(box(192, 6, 13, 0.2), times(wood, 1.15), (0, -7, 33), (-2, -2.2, 0), smooth=False)
    for x, z in ((-89, 66), (89, 64), (-89, 36), (89, 30)):
        m.add(ball(2.4, 2, 2.4, 6, 4), (0.1, 0.09, 0.09), (x, -11, z))
    m.collide((0, 0, 48), (196, 16, 96))


def ruin(m, stone, alt):
    m.add(box(125, 125, 26, 0.14), alt, (0, 0, 13), (0, 0, 4), smooth=False)
    m.add(box(98, 98, 14, 0.16), stone, (0, 0, 33), smooth=False)
    for i, (z, turn, shift) in enumerate(((40, 0, 0), (98, 14, 3), (154, -9, -3))):
        # Fluted drums that no longer line up.
        verts, faces = cylinder(34 - i, 56, 33 - i, 14)
        m.add(([(x * (0.93 if j % 2 else 1), y * (0.93 if j % 2 else 1), vz) for j, (x, y, vz) in enumerate(verts)], faces),
              times(stone, 1 - i * 0.06), (shift, -shift, z), (0, 0, turn), smooth=False)
    m.add(box(90, 90, 17, 0.2), alt, (6, -4, 206), (-3, 7, 16), smooth=False)
    m.add(cylinder(29, 84, 28, 12), stone, (-85, 94, 27), (90, 0, 8), smooth=False)
    for x, y, size in ((-40, -80, 17), (62, 78, 14), (76, -60, 20)):
        m.add(rock(size, size, size * 0.7, size, 0.2, 7, 5), alt, (x, y, size * 0.4), smooth=False)
    m.collide((0, 0, 110), (100, 100, 220))


def skull(m, at, size=1.0, yaw=0):
    x, y, z = at

    def put(shape, color, offset, **options):
        a = math.radians(yaw)
        ox, oy, oz = (c * size for c in offset)
        m.add(shape, color, (x + ox * math.cos(a) - oy * math.sin(a), y + ox * math.sin(a) + oy * math.cos(a), z + oz), (0, 0, yaw), **options)

    s = size
    put(ball(18 * s, 16 * s, 15 * s, 11, 7), BONE, (0, 0, 17))
    put(box(15 * s, 19 * s, 11 * s, 0.25), BONE, (-11, 0, 7), smooth=False)
    for side in (-7, 7):
        put(ball(4 * s, 5 * s, 5.2 * s, 8, 5), (0.015, 0.008, 0.008), (-15, side, 18))
    put(cone(2.4 * s, 5 * s, 4), (0.015, 0.008, 0.008), (-18, 0, 10), smooth=False)
    for tooth in (-6, -2, 2, 6):
        put(box(3 * s, 3 * s, 5 * s), times(BONE, 1.3), (-18, tooth, 3), smooth=False)


def long_bone(m, at, length, yaw):
    a = math.radians(yaw)
    dx, dy = math.cos(a) * length / 2, math.sin(a) * length / 2
    x, y, z = at
    m.add(tube([(x - dx, y - dy, z), (x, y, z + 1), (x + dx, y + dy, z)], [4, 3, 4], 7), BONE)
    for sign in (-1, 1):
        for side in (-3, 3):
            m.add(ball(5, 5, 4.6, 7, 5), BONE, (x + sign * dx - math.sin(a) * side, y + sign * dy + math.cos(a) * side, z))


def bones(m):
    stain(m, 62, 4, (0, 6))
    skull(m, (0, 0, 2))
    long_bone(m, (12, 40, 6), 60, 110)
    long_bone(m, (-10, -38, 6), 54, 65)
    for i in range(4):
        y = 14 + i * 9
        m.add(tube([(30, y, 2), (38, y + 1, 20), (30, y + 2, 34), (18, y + 2, 38)], [2.6, 2.8, 2.3, 0], 6), BONE)


def cage(m, wood, metal):
    m.add(tube([(0, 0, -4), (3, 0, 140), (0, 0, 283)], [12, 10, 9], 8), wood, smooth=False)
    m.add(tube([(0, -18, 262), (0, 40, 272), (0, 112, 270)], [7, 8, 6], 7), wood, smooth=False)
    m.add(tube([(0, 6, 205), (0, 52, 266)], [5, 5], 6), wood, smooth=False)
    for i in range(5):
        m.add(lathe([(1.5, -4), (3.6, 0), (1.5, 4)], 6), metal, (0, 95, 224 + i * 9))
    m.add(lathe([(0, 210), (37, 208), (38, 214), (14, 224), (0, 226)], 12), metal, (0, 95, 0), smooth=False)
    m.add(lathe([(0, 106), (37, 106), (38, 112), (0, 113)], 12), metal, (0, 95, 0), smooth=False)
    for _, x, y, _ in ring(10, 34):
        m.add(tube([(x, 95 + y, 110), (x * 1.12, 95 + y * 1.12, 160), (x, 95 + y, 210)], [2, 2, 2], 5), metal)
    # The last prisoner.
    skull(m, (-6, 92, 114), 0.85, 20)
    long_bone(m, (6, 108, 117), 40, 30)
    m.add(tube([(-32, 86, 122), (-44, 84, 112), (-48, 84, 92)], [2.6, 2.4, 2], 6), BONE)
    stain(m, 46, 8, (0, 95))
    m.collide((0, 0, 100), (26, 26, 200))


def campfire(m, stone, wood, flame):
    m.add(lathe([(0, 0), (52, 0), (46, 5), (0, 6)], 12), times(stone, 0.4))
    for i, x, y, _ in ring(9, 52):
        m.add(rock(13, 12, 10, i, 0.18, 7, 5), stone, (x, y, 6), smooth=False)
    for turn in (0, 62, 125):
        a = math.radians(turn)
        m.add(tube([(-44 * math.cos(a), -44 * math.sin(a), 9), (0, 0, 22), (44 * math.cos(a), 44 * math.sin(a), 9)], [7.5, 7.5, 7], 7), wood, smooth=False)
    for x, y, height, radius, bright in ((0, 0, 82, 20, 0.75), (-13, 13, 56, 13, 0.95), (13, -9, 60, 13, 0.85), (0, 0, 50, 13, 1.4)):
        m.add(lathe([(0, 0), (radius * 0.8, 5), (radius, height * 0.22), (radius * 0.55, height * 0.6), (0, height)], 8), times(flame, bright), (x, y, 12), glow=True)


def ritual_stone(m, stone, ritual):
    m.add(tube([(0, 0, -10), (3, 0, 90), (8, 4, 190), (14, 6, 236)], [48, 43, 34, 14], 5), times(stone, 0.7), (0, 0, 0), (0, 0, 36), smooth=False, shade=0.5)
    # Glowing carvings on the side that faces the arena.
    for y, z, height, width, tilt in ((0, 118, 88, 8, 0), (0, 146, 8, 44, 24), (0, 112, 8, 36, -24)):
        m.add(box(22, width, height, 0.1), ritual, (-31 + z * 0.045, y, z), (tilt, 2, 0), glow=True, smooth=False)
    stain(m, 58, 12, (-12, 0))
    m.collide((4, 0, 105), (72, 78, 220))


def ritual_circle(m, stone, ritual):
    m.add(lathe([(0, 0), (490, 0), (484, 3), (0, 3)], 40), times(stone, 0.35), shade=1)
    segments = 48
    for radius, width in ((420, 12), (380, 5)):
        for i in range(segments):
            a, b = math.tau * i / segments, math.tau * (i + 0.86) / segments
            points = [(radius * math.cos(k), radius * math.sin(k), 3.5) for k in (a, (a + b) / 2, b)]
            m.add(tube(points, [width / 2, width / 2, width / 2], 4), ritual, glow=True, smooth=False)
    for k in range(3):
        a, b = math.tau * k / 3, math.tau * (k + 1) / 3
        m.add(tube([(378 * math.cos(a), 378 * math.sin(a), 3.5), (378 * math.cos(b), 378 * math.sin(b), 3.5)], [5, 5], 4), ritual, glow=True, smooth=False)
    for _, x, y, deg in ring(6, 400, 0.5):
        m.add(lathe([(18, 0), (24, 0), (24, 5), (18, 5), (18, 0.01)], 4), ritual, (x, y, 2), (0, 0, deg), glow=True, smooth=False)
    # Channels of old blood run to the middle.
    for i in range(3):
        stain(m, 150 - i * 25, 20 + i, (30 - i * 60, -20 + i * 30))
    for _, x, y, _ in ring(6, 455, 0.2):
        m.add(cylinder(8, 20, 7, 9), (0.7, 0.62, 0.45), (x, y, 2))
        m.add(lathe([(0, 0), (4, 4), (0, 15)], 7), (1.0, 0.6, 0.15), (x, y, 22), glow=True)


# Props of a single theme

def stump(m):
    trunk = (0.16, 0.075, 0.03)
    m.add(tube([(0, 0, -3), (0, 0, 20), (0, 0, 42)], [43, 36, 34], 10), trunk, smooth=False)
    m.add(cylinder(31, 3, 31, 10), (0.42, 0.27, 0.12), (0, 0, 41))
    m.add(cylinder(17, 1.5, 17, 10), (0.32, 0.19, 0.08), (0, 0, 43.5))
    for _, x, y, _ in ring(5, 1, 0.3):
        m.add(tube([(x * 26, y * 26, 14), (x * 46, y * 46, 4), (x * 62, y * 62, -2)], [11, 7, 0], 6), trunk, smooth=False)
    m.add(tube([(8, 10, 44), (8, 10, 54)], [3, 3.5], 6), (0.6, 0.5, 0.36))
    m.add(dome(10, 10, 8, 9, 3), (0.6, 0.05, 0.03), (8, 10, 52))
    m.collide((0, 0, 22), (72, 72, 44))


def snow_mound(m):
    snow = (0.72, 0.79, 0.88)
    m.add(dome(75, 60, 21, 14, 4), snow, shade=0.85)
    m.add(dome(45, 40, 14, 12, 4), snow, (25, 50, 0), shade=0.85)
    m.add(dome(28, 26, 9, 10, 3), snow, (-62, -30, 0), shade=0.85)


def icicles(m):
    for x, y, r, h in ((0, 0, 10, 58), (3, 20, 8, 36), (-9, -14, 7, 30), (12, -9, 5, 22)):
        m.add(gem(r, h, 5), (0.4, 0.7, 0.9), (x, y, -2), (x, -y * 0.5, 0), smooth=False, top=(0.85, 0.95, 1.0))


def mud_bubble(m):
    mud = (0.05, 0.03, 0.015)
    m.add(lathe([(0, 0), (64, 0), (58, 3), (0, 3)], 13), mud, shade=1)
    for x, y, r in ((12, 8, 17), (-24, -14, 10), (30, -20, 7), (-16, 24, 6)):
        m.add(dome(r, r, r * 0.85, 10, 4), (0.13, 0.085, 0.04), (x, y, 1), top=(0.3, 0.2, 0.1))


def grave(m):
    slab, earth = (0.25, 0.25, 0.27), (0.12, 0.08, 0.045)
    m.add(dome(66, 36, 14, 11, 3), earth, (-58, 0, 0), smooth=False)
    # Headstone with a rounded top, facing -X.
    outline = [(-30, 0), (30, 0), (30, 62)] + [(30 * math.cos(math.pi * i / 6), 62 + 32 * math.sin(math.pi * i / 6)) for i in range(1, 6)] + [(-30, 62)]
    count = len(outline)
    verts = [(-8, y, z) for y, z in outline] + [(8, y, z) for y, z in outline]
    faces = [tuple(range(count)), tuple(range(2 * count - 1, count - 1, -1))] + [(i, i + count, (i + 1) % count + count, (i + 1) % count) for i in range(count)]
    m.add((verts, faces), slab, (0, 0, -3), (3, 5, 0), smooth=False)
    m.add(box(5, 7, 34), times(slab, 0.4), (-6, 0, 56), (3, 5, 0), smooth=False)
    m.add(box(5, 25, 7), times(slab, 0.4), (-6, 0, 62), (3, 5, 0), smooth=False)
    # Someone got out.
    m.add(tube([(-70, 8, 8), (-73, 9, 24), (-70, 9, 34)], [3.6, 3, 4.5], 6), BONE)
    for finger in (-4, -1, 2, 5):
        m.add(tube([(-70, 9 + finger, 34), (-76, 9 + finger * 1.4, 43), (-82, 9 + finger * 1.5, 42)], [1.4, 1.3, 1], 5), BONE)
    m.collide((0, 0, 45), (24, 62, 95))


def lantern(m):
    iron = (0.045, 0.045, 0.055)
    m.add(lathe([(0, 0), (20, 0), (18, 8), (9, 14), (0, 15)], 8), iron, smooth=False)
    m.add(tube([(0, 0, 10), (0, 0, 154)], [6, 5], 8), iron)
    m.add(lathe([(0, 150), (17, 153), (17, 156), (0, 157)], 6), iron, smooth=False)
    m.add(lathe([(0, 157), (11, 157), (14, 184), (0, 184)], 6), (1.0, 0.5, 0.13), glow=True, smooth=False)
    for _, x, y, _ in ring(6, 1):
        m.add(tube([(x * 14, y * 14, 156), (x * 17, y * 17, 185)], [1.6, 1.6], 4), iron)
    m.add(lathe([(0, 184), (24, 184), (12, 197), (4, 208), (0, 214)], 6), iron, smooth=False)


def crate(m):
    wood, frame = (0.28, 0.16, 0.07), (0.15, 0.085, 0.04)
    m.add(box(62, 62, 62, 0.04), wood, (0, 0, 32), smooth=False)
    for x in (-29, 29):
        for y in (-29, 29):
            m.add(box(10, 10, 67, 0.15), frame, (x, y, 33), smooth=False)
    for z in (5, 61):
        for side in (-29, 29):
            m.add(box(62, 9, 9, 0.15), frame, (0, side, z), smooth=False)
            m.add(box(9, 62, 9, 0.15), frame, (side, 0, z), smooth=False)
    m.add(box(4, 76, 9, 0.15), frame, (-31, 0, 33), (45, 0, 0), smooth=False)
    m.collide((0, 0, 33), (66, 66, 66))


def moat_stone(m):
    m.add(box(55, 82, 36, 0.22), (0.27, 0.265, 0.26), (0, 0, 15), (3, 0, 4), smooth=False)
    m.add(box(38, 34, 24, 0.25), (0.22, 0.225, 0.22), (8, 52, 9), (0, 5, -14), smooth=False)


def spire(m):
    basalt = (0.07, 0.045, 0.047)
    for x, y, r, h, lean in ((0, 0, 76, 400, 14), (15, 72, 50, 240, -6), (-45, -60, 45, 165, -14), (55, -30, 34, 120, 12)):
        m.add(tube([(x, y, -12), (x + lean * 0.3, y, h * 0.35), (x + lean, y + 4, h * 0.72), (x + lean * 1.8, y, h)], [r, r * 0.72, r * 0.38, 0], 6),
              basalt, smooth=False, top=(0.2, 0.09, 0.08), shade=0.6)
    m.add(tube([(-44, 6, 30), (-38, 12, 90), (-22, 4, 150)], [5, 6, 0], 4), (1.0, 0.25, 0.03), glow=True, smooth=False)
    m.collide((0, 0, 100), (118, 104, 200))
    m.collide((15, 72, 60), (70, 66, 120))


def lava_crack(m):
    crust, lava = (0.02, 0.012, 0.012), (1.0, 0.25, 0.02)
    m.add(lathe([(0, 0), (135, 0), (126, 2.5), (0, 2.6)], 12), crust, (0, 0, 0), shade=1)
    paths = ([(-118, -14, 2), (-60, 8, 2.5), (-14, -4, 2.5), (40, 14, 2.5), (112, -8, 2)], [(-14, -4, 2.5), (4, -44, 2.5), (-8, -86, 2)], [(40, 14, 2.5), (62, 52, 2.5), (52, 94, 2)])
    for path, widths in zip(paths, ([2, 8, 10, 8, 0], [8, 6, 0], [7, 5, 0])):
        m.add(tube(path, widths, 4), lava, glow=True, smooth=False)
    for i, (x, y) in enumerate(((-70, 34), (76, -36), (10, 46), (-46, -46))):
        m.add(rock(17, 14, 7, i, 0.2, 7, 4), times(crust, 2.2), (x, y, 2), smooth=False)


def rib_cage(m):
    m.add(tube([(-128, 0, 6), (-60, 0, 13), (40, 0, 14), (112, 0, 8)], [6, 10, 11, 8], 8), BONE)
    for i, x in enumerate((-90, -52, -14, 24, 62, 94)):
        size = (0.75, 0.95, 1.0, 1.0, 0.9, 0.7)[i]
        m.pair(tube([(x, 5, 12), (x + 4, 52 * size, 40 * size), (x + 2, 58 * size, 104 * size), (x - 6, 26 * size, 168 * size)], [8, 8, 6.5, 0], 7), BONE, (0, 0, 0), top=times(BONE, 1.2))
    skull(m, (142, 0, 0), 1.9, 180)


def slag(m):
    m.add(rock(44, 35, 27, 6, 0.18, 9, 6), (0.08, 0.045, 0.045), (0, 0, 9), smooth=False)
    m.add(rock(23, 20, 15, 7, 0.18, 7, 5), (0.055, 0.04, 0.045), (22, 34, 5), smooth=False)


def tower(m):
    dark, panel = (0.06, 0.065, 0.1), (0.16, 0.18, 0.25)
    cyan, pink = (0.1, 0.75, 1.0), (1.0, 0.1, 0.6)
    m.add(box(158, 158, 40, 0.1), panel, (0, 0, 20), smooth=False)
    m.add(box(146, 146, 260, 0.05), dark, (0, 0, 155), smooth=False)
    m.add(box(122, 122, 130, 0.07), dark, (0, 0, 340), smooth=False)
    m.add(box(158, 158, 14, 0.2), panel, (0, 0, 288), smooth=False)
    m.add(box(134, 134, 14, 0.2), panel, (0, 0, 407), smooth=False)
    for face in range(4):
        a = math.radians(face * 90)
        c, s = round(math.cos(a)), round(math.sin(a))
        for row in range(5):
            for column in (-40, 0, 40):
                lit = (row * 7 + column // 40 * 3 + face * 5) % 4
                if lit < 2:
                    color = cyan if lit else pink
                    m.add(box(5, 22, 15, 0.1), times(color, 0.8), (73 * c - column * s, 73 * s + column * c, 75 + row * 45), (0, 0, face * 90), glow=True, smooth=False)
        m.add(box(4, 118, 5), cyan, (79 * c, 79 * s, 288), (0, 0, face * 90), glow=True, smooth=False)
    m.add(tube([(40, 40, 410), (40, 40, 490)], [4, 2], 6), panel)
    m.add(ball(6, 6, 6, 8, 5), pink, (40, 40, 492), glow=True)
    m.add(box(48, 40, 24, 0.1), panel, (-22, -20, 424), smooth=False)
    m.collide((0, 0, 200), (158, 158, 400))


def holo_tree(m):
    panel, dark = (0.16, 0.18, 0.25), (0.05, 0.05, 0.08)
    m.add(lathe([(0, 0), (46, 0), (42, 16), (30, 20), (0, 20)], 8), dark, smooth=False)
    m.add(lathe([(31, 20), (35, 20), (35, 23), (31, 23), (31, 20.01)], 8), (0.1, 0.8, 1.0), glow=True, smooth=False)
    m.add(tube([(0, 0, 16), (0, 0, 118)], [13, 9], 8), panel, smooth=False)
    for i, (z, r, h, color) in enumerate(((112, 66, 88, (0.05, 0.6, 0.9)), (168, 52, 78, (0.35, 0.3, 0.95)), (220, 36, 74, (0.95, 0.12, 0.6)))):
        # Floating faceted tiers.
        m.add(lathe([(0, 10), (r, 0), (r * 0.7, h * 0.25), (0, h)], 6), color, (0, 0, z), (0, 0, i * 30), glow=True, smooth=False)
    m.collide((0, 0, 100), (30, 30, 200))


def neon_sign(m):
    panel, dark = (0.16, 0.18, 0.25), (0.045, 0.05, 0.075)
    for y in (-48, 48):
        m.add(tube([(0, y, 0), (0, y, 150)], [5, 4.5], 6), panel)
        m.add(box(24, 20, 8, 0.2), panel, (0, y, 4), smooth=False)
    m.add(box(14, 136, 74, 0.08), dark, (0, 0, 170), smooth=False)
    pink, cyan, gold = (1.0, 0.08, 0.6), (0.06, 0.7, 1.0), (1.0, 0.6, 0.1)
    for y, z, sy, sz in ((0, 203, 126, 4), (0, 137, 126, 4), (-62, 170, 4, 66), (62, 170, 4, 66)):
        m.add(box(5, sy, sz), pink, (-8, y, z), glow=True, smooth=False)
    # An invented glyph: a potion bottle and two bars.
    m.add(lathe([(12, 0), (16, 0), (16, 4), (12, 4), (12, 0.01)], 10), cyan, (-10, 30, 164), (0, 90, 0), glow=True, smooth=False)
    m.add(box(5, 8, 18), cyan, (-9, 30, 186), glow=True, smooth=False)
    m.add(box(5, 46, 7), gold, (-9, -24, 180), glow=True, smooth=False)
    m.add(box(5, 32, 7), gold, (-9, -17, 160), glow=True, smooth=False)


def planter(m):
    panel = (0.16, 0.18, 0.25)
    m.add(box(120, 62, 42, 0.12), panel, (0, 0, 21), smooth=False)
    m.add(box(112, 3, 4), (0.1, 0.8, 1.0), (0, -31.5, 31), glow=True, smooth=False)
    m.add(box(112, 3, 4), (0.1, 0.8, 1.0), (0, 31.5, 31), glow=True, smooth=False)
    for i, x in enumerate((-38, 0, 38)):
        leaf = ((0.05, 0.2, 0.17), (0.2, 0.07, 0.26))[i % 2]
        m.add(rock(29, 27, 25, i, 0.13, 9, 6), leaf, (x, 0, 58), smooth=False, top=times(leaf, 2))
    m.collide((0, 0, 40), (120, 62, 80))


def tech_crate(m):
    panel, cyan = (0.16, 0.18, 0.25), (0.06, 0.65, 1.0)
    m.add(box(80, 80, 66, 0.1), panel, (0, 0, 34), smooth=False)
    m.add(box(84, 84, 5, 0.1), cyan, (0, 0, 47), glow=True, smooth=False)
    for x in (-37, 37):
        for y in (-37, 37):
            m.add(box(13, 13, 70, 0.2), times(panel, 0.5), (x, y, 35), smooth=False)
    m.collide((0, 0, 35), (86, 86, 70))


def cables(m):
    for i, (color, y) in enumerate((((0.05, 0.055, 0.08), 0), ((0.22, 0.05, 0.18), 13), ((0.04, 0.12, 0.16), -12))):
        m.add(tube([(-34, y, 0), (-22, y + 4, 14 + i * 4), (0, y - 5, 5), (18, y + 3, 18 - i * 3), (34, y, 0)], [2.8, 2.6, 2.6, 2.6, 2.8], 5), color)
    m.add(ball(3, 3, 3, 6, 4), (1.0, 0.1, 0.6), (0, 8, 5), glow=True)


def floor_plate(m):
    panel = (0.11, 0.125, 0.175)
    m.add(box(150, 150, 2.4, 0.3), panel, (0, 0, 1.2), (0, 0, 0), smooth=False, shade=1)
    m.add(box(112, 112, 2.4, 0.3), times(panel, 0.7), (0, 0, 1.8), smooth=False, shade=1)
    for x in (-66, 66):
        for y in (-66, 66):
            m.add(cylinder(4, 1.4, 4, 6), times(panel, 1.8), (x, y, 2))


def pool_edge(m):
    m.add(box(42, 95, 24, 0.15), (0.16, 0.18, 0.25), (0, 0, 10), smooth=False)
    m.add(box(5, 88, 4), (0.06, 0.7, 1.0), (-19, 0, 21), glow=True, smooth=False)


def common(wood, stone, alt, metal, flame, ritual):
    return {
        "Fence": lambda m: fence(m, wood),
        "Ruin": lambda m: ruin(m, stone, alt),
        "Bones": bones,
        "Cage": lambda m: cage(m, wood, metal),
        "Campfire": lambda m: campfire(m, stone, wood, flame),
        "RitualStone": lambda m: ritual_stone(m, stone, ritual),
        "RitualCircle": lambda m: ritual_circle(m, stone, ritual),
    }


TRUNK = (0.16, 0.075, 0.03)
SNOW = (0.72, 0.79, 0.88)

# Theme: {prop: builder}. Forest comes first, because it is the first zone and gets the most care.
THEMES = {
    "Forest": {
        "Oak": lambda m: round_tree(m, TRUNK, (0.1, 0.27, 0.035), 11),
        "Pine": lambda m: pine(m, times(TRUNK, 0.8), (0.025, 0.16, 0.07), (0.09, 0.32, 0.11)),
        "Bush": lambda m: bush(m, (0.06, 0.23, 0.04), (0.65, 0.03, 0.05)),
        "Rock": lambda m: boulder(m, (0.23, 0.22, 0.2), (0.1, 0.2, 0.05)),
        "Grass": lambda m: grass(m, (0.13, 0.34, 0.05)),
        "Flower": lambda m: flower(m, (0.75, 0.16, 0.32)),
        "Mushroom": lambda m: mushroom(m, (0.6, 0.05, 0.03), False),
        "GlowMushroom": lambda m: mushroom(m, (0.12, 1.0, 0.75), True),
        "Stump": stump,
        "Reeds": lambda m: reeds(m, (0.12, 0.28, 0.06), (0.2, 0.09, 0.03), (0.16, 0.36, 0.07), 92),
        **common((0.23, 0.12, 0.05), (0.27, 0.26, 0.23), (0.2, 0.22, 0.16), (0.05, 0.045, 0.045), (1.0, 0.36, 0.05), (1.0, 0.05, 0.03)),
    },
    "Snow": {
        "Pine": lambda m: pine(m, (0.12, 0.07, 0.05), (0.05, 0.17, 0.17), SNOW, 1.0, 2),
        "DeadTree": lambda m: dead_tree(m, (0.2, 0.16, 0.16)),
        "Rock": lambda m: boulder(m, (0.23, 0.26, 0.33), SNOW, 7),
        "IceCrystal": lambda m: crystal(m, (0.22, 0.55, 0.8), (0.13, 0.6, 1.0)),
        "FrostGrass": lambda m: grass(m, (0.38, 0.5, 0.56), 4, 34),
        "SnowMound": snow_mound,
        "Icicles": icicles,
        **common((0.2, 0.13, 0.09), (0.3, 0.35, 0.44), (0.6, 0.68, 0.78), (0.07, 0.08, 0.1), (1.0, 0.42, 0.1), (0.06, 0.35, 1.0)),
    },
    "Mud": {
        "Willow": willow,
        "DeadTree": lambda m: dead_tree(m, (0.12, 0.08, 0.045)),
        "Bush": lambda m: bush(m, (0.11, 0.15, 0.035), (0.4, 0.1, 0.4), 15),
        "Rock": lambda m: boulder(m, (0.16, 0.14, 0.1), (0.1, 0.15, 0.03), 12),
        "SwampGrass": lambda m: grass(m, (0.19, 0.2, 0.06), 5, 46, 8),
        "GlowMushroom": lambda m: mushroom(m, (0.6, 1.0, 0.08), True),
        "MudBubble": mud_bubble,
        "Reeds": lambda m: reeds(m, (0.2, 0.2, 0.07), (0.13, 0.06, 0.025), (0.18, 0.22, 0.06), 102),
        **common((0.12, 0.075, 0.04), (0.18, 0.18, 0.14), (0.12, 0.15, 0.07), (0.09, 0.045, 0.025), (0.5, 1.0, 0.12), (0.35, 1.0, 0.05)),
    },
    "Medieval": {
        "Cypress": lambda m: pine(m, (0.12, 0.07, 0.04), (0.035, 0.12, 0.05), (0.07, 0.2, 0.07), 0.6, 3),
        "Maple": lambda m: round_tree(m, (0.12, 0.07, 0.04), (0.42, 0.15, 0.025), 23),
        "Bush": lambda m: bush(m, (0.09, 0.17, 0.04), (0.5, 0.02, 0.03), 25),
        "Rock": lambda m: boulder(m, (0.26, 0.245, 0.23), (0.2, 0.21, 0.16), 17),
        "Grass": lambda m: grass(m, (0.28, 0.26, 0.07), 6, 42),
        "Flower": lambda m: flower(m, (0.5, 0.02, 0.03)),
        "Grave": grave,
        "Lantern": lantern,
        "Crate": crate,
        "MoatStone": moat_stone,
        **common((0.19, 0.11, 0.055), (0.31, 0.3, 0.3), (0.23, 0.22, 0.21), (0.05, 0.05, 0.06), (1.0, 0.36, 0.06), (1.0, 0.05, 0.4)),
    },
    "Hell": {
        "Spire": spire,
        "DeadTree": lambda m: dead_tree(m, (0.035, 0.02, 0.02)),
        "Rock": lambda m: boulder(m, (0.07, 0.045, 0.047), (0.15, 0.06, 0.045), 22),
        "EmberCrystal": lambda m: crystal(m, (0.3, 0.03, 0.02), (1.0, 0.13, 0.02)),
        "AshGrass": lambda m: grass(m, (0.15, 0.06, 0.045), 7, 34, 7),
        "LavaCrack": lava_crack,
        "RibCage": rib_cage,
        "Slag": slag,
        **common((0.06, 0.035, 0.03), (0.11, 0.075, 0.075), (0.16, 0.08, 0.065), (0.03, 0.025, 0.028), (1.0, 0.2, 0.02), (1.0, 0.045, 0.012)),
    },
    "NewAge": {
        "Tower": tower,
        "HoloTree": holo_tree,
        "NeonSign": neon_sign,
        "Planter": planter,
        "Crate": tech_crate,
        "Rock": lambda m: boulder(m, (0.14, 0.135, 0.18), (0.21, 0.2, 0.28), 27),
        "Cables": cables,
        "FloorPlate": floor_plate,
        "PoolEdge": pool_edge,
        **common((0.13, 0.14, 0.2), (0.2, 0.21, 0.29), (0.12, 0.13, 0.19), (0.09, 0.1, 0.14), (0.13, 0.47, 1.0), (1.0, 0.06, 0.65)),
    },
}


def build(theme, prop):
    model = Model(f"{theme}_{prop}")
    THEMES[theme][prop](model)
    model.paint(0)
    model.validate()
    return model
