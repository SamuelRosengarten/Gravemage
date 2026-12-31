"""The enemies and bosses of the older lands. Original designs after docs/concepts: menacing first, chibi second.

Everyone in the Red Courtyard, the mage included, is sculpted in courtiers.py and acts in acting.py.

On screen a character is about 45 pixels tall and a boss 100 to 150, so one pixel is about 3 cm. Everything here is meant to
read at that size: ragged silhouettes, dark bodies, one accent colour and glowing eyes at least two pixels wide.
"""

import math
import random

import courtiers
from rpg_mesh import Model, ball, blade, box, cloth, cone, cylinder, dome, gem, lathe, ragged, rock, sword, times, tube

INK = (0.008, 0.006, 0.012)
BONE = (0.46, 0.37, 0.22)
OLD_BONE = (0.27, 0.2, 0.11)
BLOOD = (0.2, 0.006, 0.006)
GUMS = (0.13, 0.012, 0.014)
WOOD = (0.085, 0.045, 0.022)
LEATHER = (0.07, 0.035, 0.018)
IRON = (0.12, 0.125, 0.15)
RUST = (0.17, 0.06, 0.022)

# Body heights in cm. Enemy capsules are 110 cm times Scale in Enemies.json, so these follow 110 * Scale.
HEIGHTS = {
    "Slime": 82, "ThornWolf": 104, "SporeShroom": 94, "RotTreant": 286,
    "FrostImp": 88, "IceGolem": 176, "FrostWarden": 275,
    "BogLurker": 104, "MudBrute": 170, "BogMother": 330,
    "EmberFiend": 99, "HellHound": 121, "AshTyrant": 308,
    "NeonDrone": 82, "ChromeStalker": 143, "PrismCore": 297,
}

BOSSES = {"RotTreant", "FrostWarden", "BogMother", "AshTyrant", "PrismCore"}
MAX_TRIANGLES, MAX_BOSS_TRIANGLES = 6000, 12000


def between(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


# Shared parts

def glare(m, bone, x, y, z, size, color, slant=24, socket=INK):
    """Two narrowed, glowing eyes in dark sockets, looking along +X."""
    if socket:
        m.pair(ball(size * 0.45, size * 1.4, size * 1.05, 8, 5), socket, (x - size * 0.22, y, z), (slant, 0, 0), bone=bone, shade=1)
    m.pair(ball(size * 0.45, size, size * 0.55, 8, 4), color, (x + size * 0.1, y, z), (slant, 0, 0), bone=bone, glow=True)


def fangs(m, bone, x, z, width, size, count, down=True, curve=0.0, color=BONE):
    """Uneven row of teeth across the front. curve pulls the corners of the mouth back."""
    for i in range(count):
        t = 2.0 * (i + 0.5) / count - 1.0
        long = size * (1.25 if i % 2 == 0 else 0.8)
        m.add(cone(size * 0.42, long, 4), color, (x - curve * t * t, width * t / 2, z), (180 if down else 0, 0, 0), bone=bone, smooth=False)


def skull(m, bone, at, size, yaw=0.0, tint=BONE, eye=None):
    """Skull of about 2 x size, looking along +X turned by yaw."""
    a = math.radians(yaw)

    def put(shape, color, offset, **options):
        x, y, z = (c * size for c in offset)
        m.add(shape, color, (at[0] + x * math.cos(a) - y * math.sin(a), at[1] + x * math.sin(a) + y * math.cos(a), at[2] + z), (0, 0, yaw), bone=bone, **options)

    put(ball(size, size * 0.92, size * 0.9, 8, 6), tint, (0, 0, 0.15))
    put(box(size * 0.8, size * 1.05, size * 0.6, 0.2), tint, (0.5, 0, -0.62), smooth=False)
    for side in (-0.4, 0.4):
        put(ball(size * 0.25, size * 0.32, size * 0.34, 6, 4), eye or INK, (0.84, side, 0.08), glow=eye is not None, shade=1)
    put(box(size * 0.2, size * 0.75, size * 0.12, 0), INK, (0.86, 0, -0.62), smooth=False, shade=1)


def branch(m, bone, path, radius, color, seed, twigs=3, sides=6):
    """Crooked tapering branch with thin side twigs."""
    chance = random.Random(seed)
    count = len(path)
    m.add(tube(path, [radius * (1 - 0.8 * i / (count - 1)) if i < count - 1 else 0 for i in range(count)], sides), color, bone=bone, smooth=False)
    for i in range(twigs):
        k = 1 + i % (count - 2) if count > 2 else 0
        start = path[k]
        reach = radius * chance.uniform(2.2, 3.6)
        side = 1 if i % 2 else -1
        middle = (start[0] + chance.uniform(-0.5, 0.5) * reach, start[1] + side * reach * 0.5, start[2] + reach * 0.45)
        tip = (middle[0] + chance.uniform(-0.4, 0.4) * reach, middle[1] + side * reach * 0.2, middle[2] + reach * 0.8)
        m.add(tube([start, middle, tip], [radius * 0.45, radius * 0.32, 0], 4), color, bone=bone, smooth=False)


def claws(m, bone, at, spread, length, thickness, count=3, color=BONE, pitch=120):
    """Row of claws reaching forward and down from at, mirrored like Model.pair."""
    for i in range(count):
        t = 2.0 * i / (count - 1) - 1.0
        m.pair(cone(thickness, length * (1 - 0.12 * abs(t)), 4), color, (at[0], at[1] + t * spread, at[2]), (0, pitch, t * 14), bone=bone, smooth=False)


def biped_bones(m, hips, chest, neck, shoulder, hip_width):
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, hips), "root")
    m.bone("body", (0, 0, hips + 2), "hips")
    m.bone("head", (0, 0, neck), "body")
    m.bone("arm_l", (0, shoulder, chest), "body")
    m.bone("arm_r", (0, -shoulder, chest), "body")
    m.bone("leg_l", (0, hip_width, hips), "hips")
    m.bone("leg_r", (0, -hip_width, hips), "hips")


def quad_bones(m, length, height, width, neck):
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, height), "root")
    m.bone("body", (0, 0, height + 1), "hips")
    m.bone("head", neck, "body")
    m.bone("tail", (-length, 0, height + 6), "body")
    for name, x, y in (("leg_fl", length, width), ("leg_fr", length, -width), ("leg_bl", -length, width), ("leg_br", -length, -width)):
        m.bone(name, (x, y, height), "hips")


# Forest

def slime(m):
    deep, body, pale = (0.012, 0.075, 0.018), (0.035, 0.2, 0.035), (0.15, 0.42, 0.05)
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 1), "root")
    m.bone("head", (0, 0, 40), "hips")
    m.add(lathe([(0, 0), (43, 0), (45, 5), (39, 15), (39, 28), (33, 45), (19, 57), (0, 61)], 16), deep, bone="hips", top=pale, shade=1)
    # Dripping skirt with a dark rim.
    chance = random.Random(4)
    for i in range(11):
        a = math.tau * i / 11
        size = chance.uniform(9, 16)
        m.add(dome(size * 1.3, size, size * 0.62, 8, 3), deep, (43 * math.cos(a), 43 * math.sin(a), 0), (0, 0, math.degrees(a)), bone="hips", top=body, shade=1)
        if i % 2:
            m.add(tube([(41 * math.cos(a), 41 * math.sin(a), 3), (40 * math.cos(a), 40 * math.sin(a), 16), (34 * math.cos(a), 34 * math.sin(a), 32)], [7, 5, 0], 6), body, bone="hips")
    # What it swallowed shows through, tinted by the slime.
    tinted = between(BONE, body, 0.35)
    skull(m, "hips", (33, -21, 18), 11, -28, times(tinted, 1.25))
    m.add(tube([(29, 6, 9), (39, 23, 19)], [3.2, 3.2], 6), tinted, bone="hips")
    for x, y, z in ((28, 4, 11), (32, 7, 7), (38, 25, 17), (37, 22, 22)):
        m.add(ball(4.6, 4.6, 4.6, 6, 4), tinted, (x, y, z), bone="hips")
    m.add(tube([(-30, 15, 30), (-24, 27, 40), (-8, 30, 46)], [2.6, 3, 2], 5), tinted, bone="hips")
    glare(m, "hips", 35, 15, 38, 8, (1.0, 0.85, 0.05), 26, deep)
    m.add(tube([(38, -14, 25), (42, 0, 29), (38, 14, 25)], [1.5, 3, 1.5], 6), INK, bone="hips", shade=1)
    # Wet highlights.
    m.add(ball(5, 10, 6, 8, 4), (0.62, 0.9, 0.42), (17, 17, 53), (25, 28, 0), bone="hips", shade=1)
    m.add(ball(3, 4, 3, 6, 4), (0.62, 0.9, 0.42), (28, 24, 44), bone="hips", shade=1)
    m.add(tube([(0, 0, 57), (3, 0, 66), (1, 0, 75)], [3.4, 2.4, 1.6], 5), (0.05, 0.13, 0.02), bone="head")
    m.add(ball(5, 13, 3.4, 8, 4), (0.09, 0.27, 0.03), (3, 12, 79), (28, 0, 8), bone="head", smooth=False)
    m.add(ball(4, 9, 3, 8, 4), (0.09, 0.27, 0.03), (0, -8, 77), (-20, 0, -14), bone="head", smooth=False)


def beast(m, fur, mane, belly, eye, seed):
    """Prowling wolf: high shoulders, low head, open jaws. Shared by the thorn wolf and the hell hound."""
    quad_bones(m, 22, 30, 11, (30, 0, 46))
    m.add(rock(25, 19, 21, seed, 0.07, 9, 6), fur, (15, 0, 43), bone="body", smooth=False, shade=0.45)
    m.add(ball(27, 12, 13, 9, 6), fur, (-10, 0, 41), (0, 6, 0), bone="body", smooth=False, shade=0.45)
    m.add(rock(16, 15, 16, seed + 1, 0.07, 8, 6), fur, (-27, 0, 39), bone="body", smooth=False, shade=0.45)
    # Front legs reach forward, hind legs are bent to jump.
    m.pair(tube([(20, 11, 38), (17, 14, 20), (25, 14, 5)], [9.5, 6, 4.5], 7), fur, (0, 0, 0), bone="leg_f{}", smooth=False)
    m.pair(tube([(-25, 11, 38), (-18, 14, 24), (-33, 14, 14), (-27, 14, 4)], [11, 8, 4.5, 4.5], 7), fur, (0, 0, 0), bone="leg_b{}", smooth=False)
    for name, x in (("leg_f{}", 30), ("leg_b{}", -23)):
        m.pair(ball(9, 7.5, 4.5, 7, 4), belly, (x, 14, 4), bone=name, smooth=False)
        claws(m, name, (x + 6, 14, 4), 5, 8, 1.8, 3, times(BONE, 0.8), 105)
    # Ragged mane and back.
    chance = random.Random(seed)
    for i in range(16):
        x = 35 - i * 4.2
        for side in (-1, 1) if i < 9 else (0,):
            long = chance.uniform(17, 27) * (1 - i * 0.03)
            m.add(cone(5.5, long, 4), times(mane, chance.uniform(0.7, 1.2)), (x, side * chance.uniform(5, 14), 55 - abs(x - 16) * 0.18 - abs(side) * 2), (side * -38, -58 + chance.uniform(-10, 10), 0), bone="body", smooth=False)
    m.add(tube([(-36, 0, 44), (-52, 0, 40), (-68, 0, 46), (-82, 0, 60)], [6, 9, 7, 0], 6), fur, bone="tail", smooth=False, top=mane)
    for x, z, tilt in ((-50, 47, -70), (-60, 50, -60), (-58, 36, -110)):
        m.add(cone(4.5, 17, 4), mane, (x, 0, z), (0, tilt, 0), bone="tail", smooth=False)
    # Head, lower than the shoulders.
    m.add(tube([(26, 0, 48), (38, 0, 50)], [17, 15], 8), fur, bone="head", smooth=False)
    m.add(rock(16, 15, 13, seed + 2, 0.06, 8, 6), fur, (46, 0, 51), bone="head", smooth=False)
    m.add(tube([(52, 0, 53), (64, 0, 50), (77, 0, 47)], [11, 8.5, 6.5], 6), fur, bone="head", smooth=False, top=times(fur, 1.3))
    m.add(ball(4, 5, 3.5, 6, 4), INK, (81, 0, 49), bone="head")
    m.add(tube([(46, 0, 41), (58, 0, 33), (71, 0, 28)], [9, 7, 5], 6), belly, bone="head", smooth=False)
    m.add(tube([(48, 0, 45), (60, 0, 40), (70, 0, 37)], [9, 7, 3], 6), GUMS, bone="head", shade=1)
    for i, x in enumerate((76, 70, 64, 58)):
        m.pair(cone(2.4, 10 if i == 0 else 6.5, 4), BONE, (x, 5.5 + i * 0.6, 44 + i * 0.8), (180, 0, 0), bone="head", smooth=False)
        m.pair(cone(2.1, 8 if i == 0 else 5.5, 4), BONE, (x - 6, 4 + i * 0.6, 31 + i * 1.7), bone="head", smooth=False)
    m.pair(cone(6.5, 23, 4), fur, (38, 11, 59), (-24, -42, 0), bone="head", smooth=False, top=mane)
    glare(m, "head", 57, 8.5, 57, 5, eye, 24)


def thorn_wolf(m):
    beast(m, (0.065, 0.095, 0.04), (0.13, 0.16, 0.065), (0.085, 0.065, 0.04), (1.0, 0.07, 0.03), 21)
    thorn = (0.2, 0.105, 0.045)
    for i, (x, y, height, lean) in enumerate(((22, 5, 36, 8), (10, -8, 44, -16), (-3, 7, 36, 14), (-17, -4, 31, -10))):
        branch(m, "body", [(x, y, 52), (x - 7, y + lean * 0.4, 52 + height * 0.45), (x - 16, y + lean, 52 + height * 0.75), (x - 18, y + lean * 1.5, 52 + height)], 4.2, thorn, 30 + i, 3, 5)


def hell_hound(m):
    beast(m, (0.05, 0.02, 0.018), (0.12, 0.022, 0.012), (0.075, 0.025, 0.018), (1.0, 0.32, 0.03), 41)
    ember = (1.0, 0.2, 0.015)
    for i, (x, height) in enumerate(((24, 26), (10, 33), (-5, 29), (-19, 22), (-32, 16))):
        m.add(gem(4.2, height, 4), ember, (x, 0, 55 - i * 1.6), (0, -14 - i * 5, 0), bone="body", glow=True, smooth=False)
        if i < 4:
            m.pair(cone(4, height * 0.7, 4), (0.06, 0.03, 0.03), (x - 3, 9, 52 - i * 1.6), (-32, -34, 0), bone="body", smooth=False)
    # Burning cracks along the ribs, and fire in the throat.
    for x, z, tilt in ((22, 47, 30), (9, 42, -24), (-6, 43, 28), (-24, 42, -20)):
        m.pair(box(3.5, 2.5, 17, 0), ember, (x, 16.5 if x > 0 else 12.5, z), (0, tilt, 0), bone="body", glow=True, smooth=False)
    m.add(ball(9, 5, 3.5, 7, 4), (1.0, 0.36, 0.04), (58, 0, 42), (0, 20, 0), bone="head", glow=True)
    m.pair(tube([(34, 10, 62), (26, 20, 70), (34, 25, 80)], [5, 4, 0], 6), OLD_BONE, (0, 0, 0), bone="head", smooth=False)


def spore_shroom(m):
    flesh, cap, spot = (0.3, 0.23, 0.14), (0.27, 0.03, 0.05), (0.42, 0.29, 0.2)
    biped_bones(m, 16, 38, 48, 17, 8)
    m.pair(tube([(0, 0, 18), (1, 0, 9), (2, 0, 3)], [8, 7, 8], 7), flesh, (0, 10, 0), bone="leg_{}")
    m.pair(ball(11, 8, 5, 7, 4), times(flesh, 0.8), (6, 10, 4.5), bone="leg_{}", smooth=False)
    m.add(lathe([(0, 9), (20, 10), (25, 20), (24, 36), (20, 52), (0, 56)], 12), flesh, bone="body", shade=0.45)
    m.pair(tube([(0, 0, 0), (6, 10, -9), (15, 12, -14)], [6, 5.5, 5], 6), flesh, (0, 20, 38), bone="arm_{}", smooth=False)
    claws(m, "arm_{}", (17, 32, 25), 4.5, 10, 2.2)
    # The mouth is as wide as the body.
    m.add(ball(8, 19, 13, 12, 7), INK, (19, 0, 28), bone="body", shade=1)
    m.add(ball(5, 13, 5, 10, 5), GUMS, (22.5, 0, 20), bone="body", shade=1)
    fangs(m, "body", 27, 40, 34, 11, 6, True, 7)
    fangs(m, "body", 28, 16, 30, 9, 5, False, 7)
    glare(m, "body", 21.5, 9.5, 47, 5, (1.0, 0.5, 0.06), 28)
    # Cap tilted back, with gills below.
    m.add(lathe([(0, -3), (28, -2), (33, 4), (0, 5)], 14), times(flesh, 0.45), (-6, 0, 56), (0, -16, 0), bone="head", smooth=False)
    for i in range(14):
        a = math.tau * i / 14
        m.add(box(23, 2.4, 7, 0), times(flesh, 1.25), (-6 + 21 * math.cos(a) * 0.96, 21 * math.sin(a), 53.5 + 6 * math.cos(a)), (0, -16 * math.cos(a), math.degrees(a)), bone="head", smooth=False)
    chance = random.Random(6)
    verts, faces = lathe([(0, 2), (35, -1), (42, 4), (39, 16), (28, 29), (13, 37), (0, 39)], 14)
    lumpy = [(x * (k := chance.uniform(0.92, 1.06)), y * k, z + chance.uniform(-2, 2)) for x, y, z in verts]
    m.add((lumpy, faces), cap, (-6, 0, 58), (0, -16, 0), bone="head", smooth=False, top=times(cap, 1.9), shade=0.4)
    for angle, radius, height, size in ((10, 31, 25, 8), (75, 28, 27, 7), (135, 32, 23, 8), (200, 30, 23, 7), (262, 27, 27, 8), (318, 34, 19, 7), (30, 9, 38, 9)):
        a = math.radians(angle)
        m.add(ball(size, size, size * 0.55, 7, 4), spot, (-6 + radius * math.cos(a) - height * 0.27, radius * math.sin(a), 58 + height + radius * math.cos(a) * 0.27), (0, -16 + 30 * math.cos(a), 0), bone="head", smooth=False)


def rot_treant(m):
    bark, pale, moss, eye = (0.075, 0.046, 0.026), (0.2, 0.13, 0.065), (0.075, 0.115, 0.018), (0.35, 1.0, 0.06)
    biped_bones(m, 34, 88, 98, 36, 17)
    # Legs are bundles of roots.
    for i, (x, y) in enumerate(((34, 16), (12, 38), (-26, 30), (-30, 8), (28, 34))):
        m.pair(tube([(0, 17, 44), (x * 0.3, 17 + (y - 17) * 0.5, 24), (x * 0.62, y * 0.9, 7), (x, y, 0)], [15, 11, 8, 0], 6), times(bark, 0.8 + i * 0.09), (0, 0, 0), bone="leg_{}", smooth=False)
    m.add(tube([(-4, 0, 30), (-6, 0, 52), (-2, 0, 74), (0, 0, 96)], [27, 23, 33, 27], 9), bark, bone="body", smooth=False, shade=0.4)
    # Hollow chest with ribs and something alive inside.
    m.add(ball(14, 22, 25, 10, 7), INK, (18, 0, 66), bone="body", shade=1)
    m.add(rock(10, 13, 17, 8, 0.15, 7, 5), eye, (26, 0, 64), bone="body", glow=True, smooth=False)
    for i, z in enumerate((82, 67, 52)):
        wide = (30, 31, 27, 22)[i]
        m.pair(tube([(6, wide, z + 4), (25, wide * 0.72, z), (34, 5, z - 5)], [5.5, 5, 2.6], 6), pale, (0, 0, 0), bone="body", smooth=False)
    for x, y, z, size in ((-8, 34, 97, 19), (-12, -36, 96, 22), (-24, 6, 92, 20), (24, -20, 41, 11)):
        m.add(rock(size, size, size * 0.55, int(z + y), 0.2, 8, 5), moss, (x, y, z), bone="body", smooth=False, top=times(moss, 2.1))
    for y in (-33, -20, 18, 32):
        m.add(cone(5, 26 + abs(y) * 0.3, 4), times(moss, 0.8), (16 - abs(y) * 0.4, y, 92), (180, -6, 0), bone="body", smooth=False)
    # Arms reach almost to the ground and end in root claws.
    m.pair(tube([(-2, 32, 90), (4, 54, 82), (14, 62, 56), (24, 60, 32)], [16, 14, 10, 12], 7), bark, (0, 0, 0), bone="arm_{}", smooth=False, shade=0.55)
    for x, y, z, bend in ((56, 74, 6, 6), (62, 61, 3, 8), (54, 48, 4, 6), (36, 40, 9, 2)):
        m.pair(tube([(24, 60, 34), (24 + (x - 24) * 0.55, 60 + (y - 60) * 0.7, 28 + bend), (x, y, z)], [8, 6, 0], 5), times(bark, 1.5), (0, 0, 0), bone="arm_{}", smooth=False)
    for i, (y, z) in enumerate(((50, 92), (62, 70))):
        m.pair(cone(5, 30, 4), pale, (-2 + i * 8, y, z), (-42 - i * 20, -18, 0), bone="arm_{}", smooth=False)
    # Long wooden face with a torn mouth.
    m.add(tube([(14, 0, 122), (22, 0, 108), (28, 0, 90), (27, 0, 77)], [17, 21, 16, 7], 7), times(bark, 1.35), bone="head", smooth=False, shade=0.5)
    m.add(ball(8, 12, 13, 8, 6), INK, (37, 0, 94), bone="head", shade=1)
    fangs(m, "head", 44, 105, 22, 8, 4, True, 3, pale)
    fangs(m, "head", 43, 83, 17, 8, 3, False, 3, pale)
    glare(m, "head", 40, 10.5, 113, 6.6, eye, 30)
    for y, long in ((-11, 24), (-4, 33), (5, 29), (12, 21)):
        m.add(cone(4.5, long, 4), moss, (30, y, 82), (180, -8, 0), bone="head", smooth=False)
    # Boughs like antlers, with trophies.
    for side, seed in ((1, 3), (-1, 9)):
        high = 1.0 if side > 0 else 0.86
        branch(m, "head", [(8, side * 9, 116), (0, side * 28, 130 * high + 4), (-4, side * 54, 137 * high), (4, side * 80, 149 * high), (0, side * 95, 164 * high)], 9.5, bark, seed, 6)
        branch(m, "head", [(-2, side * 26, 132), (-14, side * 30, 146), (-8, side * 42, 166 * high)], 6.5, bark, seed + 1, 4)
        branch(m, "head", [(4, side * 50, 137 * high), (26, side * 62, 143 * high), (36, side * 72, 154 * high)], 5.5, bark, seed + 2, 2)
        m.add(rock(13, 15, 7, seed, 0.2, 7, 4), moss, (-3, side * 46, 140 * high), bone="head", smooth=False, top=times(moss, 2.1))
        m.add(tube([(4, side * 66, 143 * high), (9, side * 66, 118)], [1.7, 1.7], 4), WOOD, bone="head")
        skull(m, "head", (12, side * 66, 108), 11.5, side * -14)


# Snow

def imp(m, skin, belly, horn, eye, seed):
    """Hunched, grinning and all claws. Shared by the frost imp and the ember fiend."""
    biped_bones(m, 20, 45, 50, 13, 7)
    m.pair(tube([(0, 7, 21), (8, 11, 13), (0, 12, 5)], [7, 5, 3.6], 6), skin, (0, 0, 0), bone="leg_{}", smooth=False)
    m.pair(ball(9, 5.5, 3.4, 7, 4), skin, (6, 12, 3.4), bone="leg_{}", smooth=False)
    claws(m, "leg_{}", (12, 12, 3), 3.5, 6, 1.6, 3, times(BONE, 0.8), 100)
    m.add(tube([(-3, 0, 17), (-6, 0, 32), (1, 0, 49)], [11, 13, 13], 9), skin, bone="body", smooth=False, shade=0.45)
    m.add(ball(6, 8.5, 12, 8, 6), belly, (6, 0, 33), bone="body", smooth=False)
    m.add(ragged([(14, 8), (13, 17), (0, 25)], 9, seed, 8), LEATHER, (-3, 0, 0), bone="body", smooth=False)
    # Long arms.
    m.pair(tube([(0, 12, 46), (0, 26, 38), (14, 31, 26)], [6, 4.6, 5.4], 6), skin, (0, 0, 0), bone="arm_{}", smooth=False)
    claws(m, "arm_{}", (16, 31, 25), 5, 14, 2.2, 3, times(horn, 0.9), 118)
    m.pair(cone(3, 12, 4), horn, (-3, 25, 39), (-50, -40, 0), bone="arm_{}", smooth=False)
    m.add(tube([(-10, 0, 21), (-26, 0, 16), (-36, 0, 26), (-34, 0, 40)], [4, 3.4, 2.6, 0], 5), skin, bone="body", smooth=False)
    # Head: wide grin, long ears, swept horns.
    m.add(rock(20, 22, 18, seed, 0.05, 10, 7), skin, (7, 0, 65), bone="head", smooth=False, shade=0.5)
    m.add(tube([(20, 0, 56), (26, 0, 53)], [11, 5], 6), skin, bone="head", smooth=False)
    m.add(ball(6, 16, 6, 10, 5), INK, (21, 0, 57), bone="head", shade=1)
    fangs(m, "head", 27, 61, 28, 6, 7, True, 6)
    fangs(m, "head", 27, 52, 22, 5, 5, False, 6)
    glare(m, "head", 24.5, 10, 70, 6.2, eye, 28)
    m.pair(tube([(4, 18, 66), (-3, 34, 73), (-12, 50, 84)], [8, 6.5, 0], 4), skin, (0, 0, 0), bone="head", smooth=False, top=belly)
    m.pair(tube([(8, 11, 79), (0, 18, 90), (-2, 17, 103), (7, 14, 113)], [6.5, 5.2, 3.6, 0], 6), horn, (0, 0, 0), bone="head", smooth=False)


def frost_imp(m):
    ice = (0.16, 0.6, 1.0)
    imp(m, (0.05, 0.17, 0.36), (0.2, 0.42, 0.62), (0.2, 0.42, 0.6), ice, 5)
    # Hair and collar of icicles.
    for y, height, lean in ((-9, 17, 18), (-3, 25, 5), (4, 22, -7), (10, 15, -20)):
        m.add(gem(4.5, height, 4), (0.45, 0.66, 0.78), (-2, y, 78), (lean, -32, 0), bone="head", smooth=False)
    for angle in range(-150, 151, 50):
        a = math.radians(angle)
        m.add(cone(4, 16, 4), (0.4, 0.6, 0.72), (13 * math.cos(a), 14 * math.sin(a), 49), (0, 128, angle), bone="body", smooth=False)


def ember_fiend(m):
    flame = (1.0, 0.24, 0.015)
    imp(m, (0.17, 0.028, 0.018), (0.28, 0.06, 0.022), (0.075, 0.045, 0.035), (1.0, 0.55, 0.05), 15)
    # Hair of fire, brighter in the middle.
    for x, y, height, radius in ((0, 0, 38, 10), (-10, 9, 30, 8), (-10, -9, 27, 8), (-19, 0, 24, 8), (-24, -9, 14, 6)):
        m.add(tube([(x, y, 76), (x - 2, y * 1.3, 76 + height * 0.4), (x - 9, y * 1.1, 76 + height * 0.75), (x - 6, y * 1.6, 76 + height)], [radius * 0.8, radius, radius * 0.5, 0], 5), flame, bone="head", glow=True, smooth=False)
    m.add(tube([(8, 0, 80), (6, 0, 92), (1, 0, 104)], [6, 6, 0], 5), (1.0, 0.62, 0.1), bone="head", glow=True, smooth=False)
    for x, y, z, tilt in ((8, 5, 40, 24), (9, -5, 34, -26)):
        m.add(box(3, 3, 12, 0), flame, (x + 3, y, z), (tilt, 0, 0), bone="body", glow=True, smooth=False)


def ice_golem(m):
    deep, ice, light, core = (0.018, 0.07, 0.17), (0.055, 0.2, 0.4), (0.25, 0.56, 0.8), (0.1, 0.6, 1.0)
    biped_bones(m, 34, 88, 98, 36, 17)

    def chunk(size, at, seed, bone, mirrored=False, color=ice):
        shape = rock(*size, seed, 0.17, 7, 5)
        (m.pair if mirrored else m.add)(shape, color, at, (0, 0, 0), bone=bone, smooth=False, top=light, shade=0.4)

    # Separate blocks with dark gaps between them.
    chunk((17, 14, 9), (6, 20, 9), 1, "leg_{}", True, deep)
    chunk((13, 13, 14), (0, 18, 28), 2, "leg_{}", True)
    chunk((20, 25, 11), (0, 0, 41), 3, "body", color=deep)
    chunk((23, 22, 13), (5, 0, 58), 4, "body")
    chunk((25, 24, 20), (5, 20, 82), 5, "body", True)
    chunk((24, 18, 17), (-14, 0, 88), 7, "body", color=deep)
    m.add(gem(8, 30, 4), core, (22, 0, 57), (0, 8, 0), bone="body", glow=True, smooth=False)
    m.pair(box(4, 4, 17, 0), core, (25, 10, 69), (-38, 0, 0), bone="body", glow=True, smooth=False)
    chunk((22, 19, 19), (-3, 49, 92), 9, "arm_{}", True)
    chunk((14, 14, 15), (4, 57, 66), 11, "arm_{}", True, deep)
    chunk((20, 19, 23), (14, 59, 39), 12, "arm_{}", True)
    chunk((17, 17, 12), (22, 58, 15), 13, "arm_{}", True, deep)
    claws(m, "arm_{}", (32, 58, 15), 11, 20, 5, 3, light, 112)
    # Asymmetric shards.
    for bone, x, y, z, height, rot in (("arm_l", -8, 48, 102, 42, (-24, -18, 0)), ("arm_l", -8, 64, 96, 30, (-52, -12, 0)), ("arm_r", -8, -50, 102, 28, (30, -20, 0)),
                                       ("body", -24, 8, 98, 40, (-10, -36, 0)), ("body", -26, -14, 94, 30, (16, -44, 0)), ("arm_r", 4, -72, 48, 26, (72, 0, 0))):
        m.add(gem(8, height, 5), ice, (x, y, z), rot, bone=bone, smooth=False, top=light, shade=0.6)
    chunk((19, 19, 17), (17, 0, 111), 15, "head")
    m.add(box(17, 26, 9, 0.2), deep, (26, 0, 97), (0, 6, 0), bone="head", smooth=False)
    fangs(m, "head", 35, 99, 21, 7, 4, False, 3, light)
    m.add(box(9, 34, 7, 0.2), light, (31, 0, 121), (0, 22, 0), bone="head", smooth=False)
    glare(m, "head", 34, 9.5, 112, 6, core, 24)


def knight(m, steel, cloth_color, trim, eye, boss=False):
    """Battered armour, heavier on the right side. The base of every knight."""
    biped_bones(m, 24, 56, 63, 19, 9)
    wide = 1.32 if boss else 1.0
    edge = times(steel, 2.0)
    m.pair(tube([(0, 10, 25), (2, 12, 14), (1, 12, 4)], [9, 7.5, 9], 7), steel, (0, 0, 0), bone="leg_{}", smooth=False)
    m.pair(box(21, 13, 9, 0.25), times(steel, 0.8), (7, 12, 4.5), bone="leg_{}", smooth=False)
    m.pair(cone(5.5, 13, 4), edge, (7, 12, 15), (0, 28, 0), bone="leg_{}", smooth=False)
    m.add(ragged([(24 * wide, 9), (20, 24), (17, 34), (0, 36)], 11, 7, 12), cloth_color, bone="body", smooth=False, shade=0.5)
    # Overlapping hip plates.
    for y, tilt in ((-15, 16), (15, -16)):
        m.add(box(20, 11, 15, 0.2), steel, (6, y * wide, 25), (tilt, -8, 0), bone="body", smooth=False, top=edge)
    m.add(lathe([(0, 31), (19, 31), (20, 36), (0, 37)], 10), LEATHER, bone="body")
    m.add(rock(20, 23 * wide, 18, 17, 0.05, 8, 6), steel, (0, 0, 48), bone="body", smooth=False, top=edge, shade=0.4)
    m.add(tube([(20, 1, 58), (22, -2, 49), (17, 3, 40)], [2.2, 2.6, 0], 4), INK, bone="body", smooth=False)
    m.add(cloth([(-14, 60, 17 * wide), (-23, 44, 24 * wide), (-31, 24, 30 * wide), (-40, 6, 34 * wide)], 11 if boss else 9, 20), cloth_color, bone="body", smooth=False, shade=0.4)
    # Pauldrons: a big one with spikes on the sword arm, a smaller broken one on the other.
    m.add(rock(16 * wide, 15 * wide, 13 * wide, 3, 0.08, 8, 5), steel, (-1, -24 * wide, 60), bone="arm_r", smooth=False, top=edge)
    m.add(rock(13, 11, 9, 5, 0.1, 8, 5), steel, (0, 22 * wide, 57), bone="arm_l", smooth=False, top=edge)
    for x, tilt, height in ((-6, 38, 19), (4, 58, 23), (-10, 14, 15)):
        m.add(cone(4.2, height, 4), trim, (x, -28 * wide, 66), (tilt, -8, 0), bone="arm_r", smooth=False)
    for side, name in ((1, "arm_l"), (-1, "arm_r")):
        m.add(tube([(0, side * 21 * wide, 55), (4, side * 27 * wide, 43), (13, side * 28 * wide, 33)], [7, 6, 7.5], 7), times(steel, 0.75), bone=name, smooth=False)
        m.add(ball(6.5, 6.5, 6.5, 7, 5), INK, (16, side * 28 * wide, 31), bone=name)
    # Helmet: everything but the eyes is in the dark.
    m.add(lathe([(0, 60), (15, 60), (18, 68), (18.5, 80), (13, 92), (0, 98)], 9), steel, (1, 0, 0), bone="head", smooth=False, shade=0.45)
    m.add(tube([(19, 0, 88), (10, 0, 99), (-4, 0, 101), (-17, 0, 92), (-20, 0, 76)], [3.4, 4, 4, 4, 2], 4), edge, bone="head", smooth=False)
    m.pair(box(13, 12, 5, 0.2), edge, (14, 9, 89), (18, 22, 0), bone="head", smooth=False)
    m.add(box(14, 32, 11, 0.1), INK, (17, 0, 80), bone="head", smooth=False, shade=1)
    m.add(tube([(24, 0, 92), (26, 0, 80), (25, 0, 65)], [3, 3, 5], 4), edge, bone="head", smooth=False)
    m.pair(box(11, 4, 19, 0.2), steel, (18, 13, 68), (0, 8, -18), bone="head", smooth=False)
    m.pair(ball(3, 6, 3.6, 8, 4), eye, (24, 9, 80), (18, 0, 0), bone="head", glow=True)


def great_sword(m, length, width, steel, guard, seed, stain=BLOOD):
    """Points forward, out to the side and down, so that it never hides the body."""
    at, rot = (16, -30, 31), (62, 16, -46)

    def along(distance):
        x, y, z = (distance * math.cos(math.radians(16)), 0, -distance * math.sin(math.radians(16)))
        a = math.radians(-46)
        return (at[0] + x * math.cos(a), at[1] + x * math.sin(a), at[2] + z)

    m.add(tube([(-15, 0, 0), (8, 0, 0)], [2.6, 2.6], 6), LEATHER, at, rot, bone="arm_r")
    m.add(box(6, 6, width * 2.1, 0.2), guard, along(9), rot, bone="arm_r", smooth=False)
    m.add(sword(length, width, 5, seed), steel, along(11), rot, bone="arm_r", smooth=False, shade=0.8)
    if stain:
        m.add(sword(length * 0.36, width * 0.72, 6.4, seed + 1), stain, along(11 + length * 0.58), rot, bone="arm_r", smooth=False, shade=1)


def frost_warden(m):
    steel, ice, light, eye = (0.04, 0.095, 0.18), (0.08, 0.29, 0.52), (0.3, 0.62, 0.85), (0.12, 0.65, 1.0)
    knight(m, steel, (0.035, 0.06, 0.12), ice, eye, True)
    great_sword(m, 88, 19, ice, steel, 5, None)
    # Great horns, frozen beard, fur collar and a chest of ice.
    m.pair(tube([(0, 17, 88), (-3, 31, 90), (3, 41, 102), (7, 38, 118), (0, 31, 129)], [8, 7.5, 6, 4, 0], 7), OLD_BONE, (0, 0, 0), bone="head", smooth=False, top=BONE)
    for y in (-8, -3, 3, 8):
        m.add(gem(4, 25 - abs(y), 4), light, (23, y, 67), (180, -10, 0), bone="head", smooth=False)
    for i in range(11):
        a = math.tau * (i + 0.5) / 11
        m.add(cone(8, 21, 4), (0.34, 0.36, 0.38), (19 * math.cos(a), 25 * math.sin(a), 63), (0, 118, math.degrees(a)), bone="body", smooth=False)
    m.add(gem(8, 24, 5), eye, (20, 0, 38), (0, 6, 0), bone="body", glow=True, smooth=False)
    for name, x, y, z, height, rot in (("arm_r", -6, -38, 66, 32, (44, -14, 0)), ("arm_r", 2, -30, 68, 40, (22, -6, 0)), ("arm_r", -12, -26, 66, 30, (12, -34, 0)),
                                       ("arm_l", 0, 32, 62, 26, (-40, -8, 0)), ("arm_l", -8, 25, 62, 20, (-14, -28, 0)), ("body", -18, 9, 56, 34, (-14, -48, 0)), ("body", -18, -9, 52, 28, (14, -54, 0))):
        m.add(gem(7, height, 5), ice, (x, y, z), rot, bone=name, smooth=False, top=light)
    skull(m, "body", (22, 15, 30), 6.5, 14)
    skull(m, "body", (22, -15, 30), 6.5, -14)


# Mud

def toad(m, body, head, front, back, skin, pale, wart, seed):
    """Squat body with a jaw as wide as itself. front and back are the bones of the legs."""
    m.add(rock(38, 34, 25, seed, 0.07, 12, 7), skin, (-10, 0, 33), bone=body, smooth=False, shade=0.4)
    m.add(ball(30, 29, 13, 11, 6), pale, (4, 0, 18), bone=body, smooth=False, shade=0.5)
    # Folded hind legs.
    m.pair(rock(19, 11, 17, seed + 1, 0.08, 8, 6), skin, (-24, 32, 22), bone=back, smooth=False, shade=0.5)
    m.pair(tube([(-10, 40, 16), (-24, 46, 6), (-2, 47, 3)], [6, 6, 5], 6), skin, (0, 0, 0), bone=back, smooth=False)
    m.pair(tube([(20, 22, 26), (24, 38, 22), (28, 38, 5)], [10, 8, 6], 7), skin, (0, 0, 0), bone=front, smooth=False)
    for name, x, y in ((front, 30, 38), (back, 0, 47)):
        for toe in (-32, 0, 32):
            a = math.radians(toe)
            m.pair(tube([(x, y, 4), (x + 13 * math.cos(a), y + 13 * math.sin(a), 3), (x + 19 * math.cos(a), y + 19 * math.sin(a), 2)], [4, 3.4, 4], 5), pale, (0, 0, 0), bone=name, smooth=False)
    # Lower jaw, throat and upper head, wide open.
    m.add(ball(30, 34, 10, 13, 6), pale, (24, 0, 25), (0, 9, 0), bone=head, smooth=False, shade=0.5)
    m.add(ball(27, 31, 12, 12, 6), INK, (26, 0, 35), bone=head, shade=1)
    m.add(ball(20, 14, 5, 9, 4), GUMS, (30, 0, 31), (0, 6, 0), bone=head, shade=1, top=(0.3, 0.03, 0.035))
    m.add(rock(33, 35, 15, seed + 2, 0.05, 13, 6), skin, (18, 0, 52), (0, -11, 0), bone=head, smooth=False, shade=0.45, top=times(skin, 1.8))
    fangs(m, head, 49, 49, 56, 10, 9, True, 23)
    fangs(m, head, 50, 27, 52, 9, 7, False, 24)
    chance = random.Random(seed)
    for _ in range(11):
        a, r = chance.uniform(0.6, 5.7), chance.uniform(0.35, 0.9)
        size = chance.uniform(3.5, 6)
        m.add(dome(size, size, size * 0.8, 6, 2), wart, (-10 + 36 * r * math.cos(a), 32 * r * math.sin(a), 33 + 24 * math.sqrt(1 - r * r) - 1), bone=body, smooth=False)


def bog_lurker(m):
    skin, pale = (0.075, 0.085, 0.028), (0.2, 0.17, 0.075)
    quad_bones(m, 20, 22, 17, (24, 0, 32))
    toad(m, "body", "head", "leg_f{}", "leg_b{}", skin, pale, times(pale, 1.1), 3)
    m.pair(ball(11, 10, 10, 9, 6), skin, (24, 19, 65), bone="head", smooth=False)
    m.pair(ball(5, 8, 7, 8, 5), (1.0, 0.6, 0.04), (31, 20, 66), bone="head", glow=True)
    m.pair(ball(2, 2.4, 6.5, 6, 4), INK, (36, 20.5, 66), bone="head", shade=1)
    m.pair(ball(9, 11, 4.5, 8, 5), times(skin, 1.3), (30, 19, 73), (20, 12, 0), bone="head", smooth=False)
    # Lure to the front.
    m.add(tube([(12, 0, 63), (12, -10, 86), (28, -22, 100), (48, -30, 95), (56, -32, 84)], [4, 3.2, 2.6, 2.2, 2], 5), times(skin, 1.3), bone="head", smooth=False)
    m.add(ball(8, 8, 8.5, 9, 6), (0.55, 1.0, 0.1), (56, -32, 77), bone="head", glow=True)
    for i, x in enumerate((2, -12, -26, -38)):
        m.add(cone(6, 21 - i * 2, 4), pale, (x, 0, 56 - i * i * 1.3), (0, -34 - i * 6, 0), bone="body", smooth=False)
    m.add(tube([(-40, 0, 30), (-54, 0, 18), (-68, 0, 14)], [13, 8, 0], 6), skin, bone="tail", smooth=False)


def bog_mother(m):
    skin, pale, egg = (0.06, 0.075, 0.022), (0.19, 0.155, 0.065), (0.4, 0.95, 0.07)
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 2), "root")
    m.bone("body", (0, 0, 14), "hips")
    m.bone("head", (18, 0, 42), "body")
    m.bone("arm_l", (18, 26, 34), "body")
    m.bone("arm_r", (18, -26, 34), "body")
    toad(m, "body", "head", "arm_{}", "hips", skin, pale, times(pale, 1.2), 13)
    # Hooded eyes: three pairs, the largest in front.
    for x, y, z, size in ((34, 17, 66, 8), (20, 25, 67, 5.5), (12, 13, 72, 4.5)):
        m.pair(ball(size * 1.35, size * 1.3, size * 1.2, 8, 5), skin, (x - size * 0.7, y, z), bone="head", smooth=False)
        m.pair(ball(size * 0.6, size, size * 0.8, 8, 5), (1.0, 0.45, 0.03), (x + size * 0.4, y, z), bone="head", glow=True)
        m.pair(ball(size * 1.05, size * 1.4, size * 0.55, 8, 5), times(skin, 1.4), (x + size * 0.1, y, z + size * 0.85), (22, 12, 0), bone="head", smooth=False)
    m.pair(ball(1.8, 2.3, 6.5, 6, 4), INK, (41.5, 17, 66), bone="head", shade=1)
    # A back full of eggs in a nest of moss, bones and dark skin.
    chance = random.Random(2)
    for i, (x, y, z, size) in enumerate(((-8, 0, 66, 12), (-24, 12, 62, 12), (-24, -13, 61, 13), (-38, 1, 54, 12), (-10, 20, 58, 10), (-9, -21, 58, 10), (-38, 21, 45, 10),
                                         (-38, -21, 45, 10), (-50, 9, 38, 9), (-50, -11, 37, 9), (-22, 29, 47, 8), (-22, -30, 47, 8))):
        m.add(dome(size * 1.25, size * 1.25, size * 0.9, 8, 3), times(skin, 0.7), (x, y, z - size * 0.75), bone="body", smooth=False)
        m.add(ball(size, size, size * 1.12, 9, 6), times(egg, (0.42, 0.2, 0.3)[i % 3]), (x, y, z), bone="body", glow=True)
        m.add(ball(size * 0.3, size * 0.4, size * 0.25, 6, 4), times(egg, 1.0), (x + size * 0.35, y - size * 0.3, z + size * 0.95), bone="body", glow=True)
        if i % 3 == 0:
            m.add(ball(size * 0.35, size * 0.55, size * 0.4, 6, 4), INK, (x + size * 0.75, y, z + size * 0.35), bone="body", shade=1)
    for i in range(12):
        a = chance.uniform(1.0, 5.3)
        m.add(cone(4, chance.uniform(14, 26), 4), (0.05, 0.085, 0.015), (-12 + 38 * math.cos(a), 34 * math.sin(a), chance.uniform(30, 42)), (180, 0, 0), bone="body", smooth=False)
    skull(m, "body", (6, -28, 52), 7.5, -30)
    m.add(tube([(-44, 17, 48), (-52, 26, 62), (-46, 30, 72)], [2.8, 2.6, 2], 5), OLD_BONE, bone="body")
    # Spines on the brow, claws on the hands, and the last meal on the tongue.
    for y, height in ((-24, 13), (-12, 20), (0, 25), (12, 20), (24, 13)):
        m.add(cone(5, height, 4), OLD_BONE, (4 - abs(y) * 0.2, y, 63), (-y * 0.9, -38, 0), bone="head", smooth=False)
    claws(m, "arm_{}", (40, 38, 7), 10, 17, 3.6, 3, OLD_BONE, 104)
    skull(m, "head", (47, -9, 36), 7, -20)
    m.add(tube([(38, 6, 32), (50, 17, 33)], [2.4, 2.4], 6), BONE, bone="head")
    # A towering mother rather than a flat one.
    m.verts = [(x * 0.84, y * 0.84, z) for x, y, z in m.verts]
    m.bones = [(name, (x * 0.84, y * 0.84, z), parent) for name, (x, y, z), parent in m.bones]


def mud_brute(m):
    mud, wet, eye = (0.065, 0.04, 0.02), (0.13, 0.085, 0.04), (0.85, 0.9, 0.12)
    biped_bones(m, 34, 88, 98, 36, 17)
    m.pair(tube([(0, 18, 42), (3, 20, 22), (0, 20, 4)], [17, 14, 18], 8), mud, (0, 0, 0), bone="leg_{}", smooth=False)
    m.pair(dome(25, 21, 9, 9, 3), mud, (4, 20, 0), bone="leg_{}", smooth=False)
    m.add(tube([(-4, 0, 30), (0, 0, 52), (-4, 0, 78), (-2, 0, 98)], [27, 33, 40, 29], 10), mud, bone="body", smooth=False, top=wet, shade=0.5)
    m.add(rock(26, 34, 21, 6, 0.14, 9, 6), wet, (4, 0, 81), bone="body", smooth=False, shade=0.45)
    # One arm is a shapeless club.
    m.add(tube([(-2, 34, 92), (6, 56, 74), (16, 60, 46), (22, 58, 24)], [19, 16, 15, 20], 8), mud, bone="arm_l", smooth=False, top=wet)
    m.add(rock(26, 25, 21, 8, 0.15, 8, 6), wet, (25, 58, 21), bone="arm_l", smooth=False, shade=0.4)
    m.add(tube([(-2, -34, 92), (4, -52, 74), (16, -54, 48), (24, -52, 32)], [17, 13, 12, 13], 8), mud, bone="arm_r", smooth=False, top=wet)
    for x, y, z in ((44, -64, 10), (50, -52, 7), (44, -40, 10)):
        m.add(tube([(24, -52, 30), (38, y * 0.96, 27), (x, y, z)], [8, 7, 0], 5), wet, bone="arm_r", smooth=False)
    # Sagging face without a neck.
    m.add(rock(22, 23, 22, 11, 0.1, 9, 6), mud, (15, 0, 109), bone="head", smooth=False, top=times(wet, 1.4), shade=0.5)
    m.add(ball(9, 12, 13, 8, 6), INK, (31, 0, 97), bone="head", shade=1)
    for y, long in ((-9, 17), (-3, 25), (4, 20), (10, 14)):
        m.add(cone(3.8, long, 4), wet, (37 - abs(y) * 0.3, y, 109), (180, 0, 0), bone="head", smooth=False)
    glare(m, "head", 33, 10, 116, 6.4, eye, 26)
    # Drips, and the bones of others.
    chance = random.Random(9)
    for i in range(13):
        a = math.tau * i / 13
        m.add(cone(5.5, chance.uniform(16, 33), 4), wet if i % 2 else mud, (-2 + 34 * math.cos(a), 36 * math.sin(a), chance.uniform(62, 78)), (180, 0, 0), bone="body", smooth=False)
    for bone, y, z in (("arm_l", 58, 40), ("arm_l", 48, 66), ("arm_r", -54, 60)):
        m.add(cone(6, 24, 4), mud, (8, y, z), (180, 0, 0), bone=bone, smooth=False)
    for bone, a, b in (("body", (-20, 20, 98), (-34, 34, 134)), ("body", (-18, -12, 98), (-26, -20, 124)), ("arm_l", (20, 66, 60), (16, 92, 72)), ("arm_r", (0, -44, 90), (-8, -62, 112))):
        m.add(tube([a, b], [3.6, 3.6], 6), BONE, bone=bone)
        for side in (-3, 3):
            m.add(ball(4.8, 4.8, 4.8, 6, 4), BONE, (b[0], b[1] + side, b[2]), bone=bone)
    skull(m, "body", (30, 17, 66), 10, 20)
    for i, z in enumerate((60, 53, 46)):
        m.add(tube([(22, -28 + i * 3, z + 2), (32, -14, z), (33, -3, z - 3)], [2.6, 2.6, 1.4], 5), OLD_BONE, bone="body")


# Hell

def ash_tyrant(m):
    stone, plate, lava, fire = (0.06, 0.036, 0.032), (0.125, 0.075, 0.062), (1.0, 0.14, 0.01), (1.0, 0.42, 0.04)
    biped_bones(m, 34, 88, 98, 36, 17)
    # Goat legs with hooves.
    m.pair(tube([(0, 18, 44), (10, 22, 28), (-8, 23, 15), (0, 23, 4)], [17, 14, 8, 9], 7), stone, (0, 0, 0), bone="leg_{}", smooth=False)
    m.pair(cylinder(12, 10, 8, 6), INK, (3, 23, 0), bone="leg_{}", smooth=False)
    m.add(ragged([(27, 14), (24, 34), (21, 44), (0, 46)], 10, 4, 15), (0.05, 0.022, 0.014), bone="body", smooth=False)
    # Muscles as slabs of cooled rock.
    m.add(tube([(-2, 0, 36), (0, 0, 56), (-4, 0, 80), (-4, 0, 98)], [21, 22, 34, 25], 9), stone, bone="body", smooth=False, shade=0.5)
    m.pair(rock(18, 20, 15, 3, 0.09, 8, 6), plate, (17, 16, 82), bone="body", smooth=False, shade=0.4)
    for i, z in enumerate((64, 53)):
        m.pair(rock(9, 10, 6.5, 5 + i, 0.1, 7, 5), plate, (19 - i, 9, z), bone="body", smooth=False, shade=0.4)
    for a, b, c in (((33, 0, 96), (35, 3, 82), (30, -2, 70)), ((30, 0, 71), (29, 2, 58), (24, -1, 44)), ((34, 2, 82), (32, 20, 74), (18, 32, 76)), ((34, 2, 82), (32, -16, 88), (20, -31, 92)),
                    ((30, 1, 66), (26, 14, 58), (16, 21, 52))):
        m.add(tube([a, b, c], [2.6, 3.6, 0], 4), lava, bone="body", glow=True, smooth=False)
    m.pair(rock(22, 20, 18, 9, 0.1, 8, 6), plate, (-3, 45, 94), bone="arm_{}", smooth=False, shade=0.4)
    m.pair(tube([(0, 44, 88), (6, 57, 68), (18, 58, 46), (24, 56, 32)], [15, 14, 11, 12], 8), stone, (0, 0, 0), bone="arm_{}", smooth=False, shade=0.5)
    m.pair(tube([(16, 64, 82), (20, 66, 66), (28, 64, 48)], [0, 3.4, 0], 4), lava, (0, 0, 0), bone="arm_{}", glow=True, smooth=False)
    m.pair(rock(14, 13, 12, 12, 0.1, 7, 5), plate, (27, 56, 27), bone="arm_{}", smooth=False, shade=0.4)
    for x, y in ((30, 68), (38, 61), (38, 51)):
        m.add(cone(4.4, 21, 4), OLD_BONE, (x, y, 25), (0, 130, 0), bone="arm_l", smooth=False)
    # Spikes of rock on shoulders and back, burning at the root.
    for name, x, y, z, height, rot in (("arm_l", -4, 48, 106, 34, (-26, -14, 0)), ("arm_l", -6, 60, 100, 28, (-56, -8, 0)), ("arm_r", -4, -48, 106, 40, (24, -14, 0)), ("arm_r", -8, -60, 100, 26, (54, -8, 0)),
                                       ("body", -28, 14, 96, 36, (-14, -44, 0)), ("body", -28, -14, 96, 36, (14, -44, 0)), ("body", -34, 0, 78, 32, (0, -62, 0))):
        m.add(cone(8, height, 5), stone, (x, y, z), rot, bone=name, smooth=False, top=times(plate, 1.6))
        m.add(cone(9.5, height * 0.3, 5), lava, (x, y, z), rot, bone=name, glow=True, smooth=False)
    # Beast face with tusks.
    m.add(rock(20, 19, 18, 14, 0.06, 9, 6), stone, (15, 0, 112), bone="head", smooth=False, top=plate, shade=0.5)
    m.add(tube([(24, 0, 108), (38, 0, 103)], [14, 11], 6), plate, bone="head", smooth=False, shade=0.5)
    m.add(box(17, 24, 8, 0.2), stone, (31, 0, 90), (0, 10, 0), bone="head", smooth=False)
    m.add(ball(9, 11, 5, 8, 4), fire, (36, 0, 96), bone="head", glow=True)
    fangs(m, "head", 46, 100, 18, 7, 4, True, 3)
    m.pair(cone(4, 19, 5), BONE, (41, 10, 91), (-10, 14, 0), bone="head", smooth=False)
    m.add(box(10, 34, 8, 0.2), plate, (29, 0, 122), (0, 20, 0), bone="head", smooth=False)
    glare(m, "head", 33, 9.5, 114, 6.2, fire, 26)
    m.add(cone(7, 26, 4), stone, (22, 0, 90), (180, -14, 0), bone="head", smooth=False)
    # Curled ram horns.
    m.pair(tube([(8, 14, 122), (-4, 30, 134), (-20, 44, 130), (-22, 53, 114), (-4, 57, 102), (13, 56, 110), (16, 54, 121)], [11, 11, 10, 8.5, 6.5, 4.5, 0], 8), OLD_BONE, (0, 0, 0), bone="head", smooth=False, top=times(BONE, 0.9))
    # Burning greatsword in the right hand.
    at, rot = (30, -58, 27), (58, 12, -36)

    def along(distance, lift=0.0):
        a, b = math.radians(12), math.radians(-36)
        x = distance * math.cos(a) + lift * math.sin(a)
        return (at[0] + x * math.cos(b), at[1] + x * math.sin(b), at[2] - distance * math.sin(a) + lift * math.cos(a))

    m.add(tube([(-24, 0, 0), (13, 0, 0)], [4, 4], 6), LEATHER, at, rot, bone="arm_r")
    m.add(box(10, 10, 46, 0.2), stone, along(15), rot, bone="arm_r", smooth=False, top=plate)
    m.add(sword(104, 24, 8, 8), (0.05, 0.03, 0.03), along(18), rot, bone="arm_r", smooth=False)
    m.add(sword(108, 15, 10, 9), lava, along(19), rot, bone="arm_r", glow=True, smooth=False)
    for i in range(6):
        m.add(tube([(0, 0, 0), (-4, 0, 11), (-13, 0, 25 - i * 2)], [7, 5.5, 0], 4), fire if i % 2 else lava, along(32 + i * 14, 6), (0, 0, -36), bone="arm_r", glow=True, smooth=False)


# New age

def neon_drone(m):
    shell, dark, plate = (0.075, 0.09, 0.105), (0.02, 0.023, 0.032), (0.14, 0.16, 0.18)
    red, cyan = (1.0, 0.04, 0.03), (0.04, 0.6, 0.85)
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 45), "root")
    m.bone("body", (0, 0, 46), "hips")
    m.bone("ring", (0, 0, 46), "hips")
    m.bone("arm_l", (0, 24, 40), "body")
    m.bone("arm_r", (0, -24, 40), "body")
    m.add(ball(26, 26, 24, 10, 7), shell, (0, 0, 48), bone="body", smooth=False, shade=0.45, top=plate)
    # Bolted plates, one of them missing.
    for angle, tilt in ((60, -30), (140, -35), (220, -30), (300, -30)):
        a = math.radians(angle)
        m.add(box(7, 25, 20, 0.2), plate, (22 * math.cos(a), 22 * math.sin(a), 61), (0, tilt, angle), bone="body", smooth=False)
    m.add(box(6, 14, 11, 0), dark, (3, 24, 40), (0, 0, 90), bone="body", smooth=False)
    m.add(box(3, 9, 3, 0), cyan, (3, 28, 40), (0, 0, 90), bone="body", glow=True, smooth=False)
    # A single furious eye.
    m.add(cylinder(17, 12, 15, 10), plate, (16, 0, 47), (0, 90, 0), bone="body", smooth=False)
    m.add(ball(6, 13, 13, 10, 6), INK, (27, 0, 47), bone="body", shade=1)
    m.add(ball(6, 8.5, 8.5, 9, 6), red, (29, 0, 47), bone="body", glow=True)
    m.add(ball(2.5, 3, 3, 6, 4), (1.0, 0.75, 0.6), (35, 0, 49), bone="body", glow=True)
    m.add(box(15, 34, 7, 0.2), shell, (25, 0, 62), (0, 26, 0), bone="body", smooth=False, top=plate)
    m.add(tube([(-8, 9, 68), (-12, 13, 84), (-10, 12, 97)], [2.4, 1.8, 1.4], 5), dark, bone="body")
    m.add(ball(3.6, 3.6, 3.6, 6, 4), red, (-10, 12, 98), bone="body", glow=True)
    m.add(tube([(-10, -8, 68), (-18, -13, 88)], [2.4, 1.4], 5), dark, bone="body")
    # Orbiting blades instead of polite thrusters.
    for i in range(4):
        a = math.tau * (i + 0.5) / 4
        deg = math.degrees(a)
        m.add(box(11, 13, 10, 0.2), shell, (35 * math.cos(a), 35 * math.sin(a), 46), (0, 0, deg), bone="ring", smooth=False, top=plate)
        m.add(sword(24, 11, 4, i), plate, (39 * math.cos(a), 39 * math.sin(a), 46), (0, 12, deg), bone="ring", smooth=False)
        m.add(box(4, 9, 4, 0), cyan, (38 * math.cos(a), 38 * math.sin(a), 51), (0, 0, deg), bone="ring", glow=True, smooth=False)
    # Arms with pincers, and torn cables that almost touch the ground.
    m.pair(tube([(0, 21, 38), (12, 30, 28), (25, 25, 20)], [4.6, 4, 3.4], 6), dark, (0, 0, 0), bone="arm_{}", smooth=False)
    m.pair(cone(3.6, 19, 4), plate, (25, 28, 21), (0, 116, -16), bone="arm_{}", smooth=False)
    m.pair(cone(3.6, 17, 4), plate, (24, 22, 19), (0, 128, 16), bone="arm_{}", smooth=False)
    for x, y, end in ((-6, 9, 3), (4, -8, 0), (-12, -4, 9), (2, 3, 13)):
        m.add(tube([(x, y, 27), (x - 5, y * 1.6, 18), (x + 3, y * 1.4, end)], [2.8, 2.4, 2], 5), dark, bone="body")
        m.add(ball(2.8, 2.8, 2.8, 6, 4), cyan if end < 5 else dark, (x + 3, y * 1.4, end + 2), bone="body", glow=end < 5)


def chrome_stalker(m):
    chrome, dark, red = (0.17, 0.18, 0.21), (0.025, 0.026, 0.034), (1.0, 0.03, 0.03)
    bright = (0.45, 0.47, 0.52)
    biped_bones(m, 42, 78, 88, 15, 8)
    # Backwards knees and split feet.
    m.pair(tube([(0, 9, 43), (13, 11, 30), (-9, 12, 16), (2, 12, 4)], [7.5, 6, 4.5, 4], 6), dark, (0, 0, 0), bone="leg_{}", smooth=False)
    m.pair(box(9, 11, 19, 0.2), chrome, (9, 11, 34), (0, -28, 0), bone="leg_{}", smooth=False, top=bright)
    m.pair(box(7, 9, 17, 0.2), chrome, (-4, 12, 14), (0, 32, 0), bone="leg_{}", smooth=False, top=bright)
    m.pair(cone(4, 21, 4), chrome, (0, 9, 4), (0, 97, -12), bone="leg_{}", smooth=False)
    m.pair(cone(4, 21, 4), chrome, (0, 15, 4), (0, 97, 12), bone="leg_{}", smooth=False)
    m.add(tube([(0, 0, 40), (-5, 0, 56), (0, 0, 72)], [9, 6, 9], 6), dark, bone="body", smooth=False)
    m.add(box(17, 25, 11, 0.25), chrome, (0, 0, 43), bone="body", smooth=False, top=bright)
    # Split breastplate over a red core.
    m.pair(rock(14, 12, 15, 4, 0.08, 7, 5), chrome, (5, 11, 76), bone="body", smooth=False, top=bright, shade=0.4)
    m.add(tube([(17, 0, 84), (19, 0, 74), (14, 0, 62)], [2.4, 3.8, 0], 4), red, bone="body", glow=True, smooth=False)
    m.add(rock(16, 16, 13, 5, 0.08, 7, 5), chrome, (0, -25, 87), bone="arm_r", smooth=False, top=bright, shade=0.4)
    m.add(rock(12, 11, 10, 6, 0.08, 7, 5), chrome, (0, 22, 84), bone="arm_l", smooth=False, top=bright, shade=0.4)
    m.add(cone(5, 25, 4), chrome, (-3, -31, 92), (42, -14, 0), bone="arm_r", smooth=False, top=bright)
    # Forearms are blades, wet at the ends.
    m.pair(tube([(0, 19, 79), (-5, 30, 64), (9, 32, 52)], [5.5, 4.5, 5.5], 6), dark, (0, 0, 0), bone="arm_{}", smooth=False)
    m.pair(sword(66, 15, 4.5, 11), bright, (5, 32, 54), (0, 27, 6), bone="arm_{}", smooth=False, shade=0.6)
    m.pair(sword(25, 11, 6, 12), BLOOD, (42, 36, 35), (0, 27, 6), bone="arm_{}", smooth=False, shade=1)
    # Narrow head with one burning slit.
    m.add(tube([(-13, 0, 111), (4, 0, 108), (19, 0, 99)], [12, 17, 9], 8), chrome, bone="head", smooth=False, top=bright, shade=0.4)
    m.add(box(9, 32, 10, 0.1), INK, (15, 0, 105), (0, 24, 0), bone="head", smooth=False, shade=1)
    m.pair(box(4, 14, 4.6, 0.1), red, (20.5, 7.5, 105.5), (16, 22, -14), bone="head", glow=True, smooth=False)
    m.pair(box(13, 4, 15, 0.2), chrome, (14, 9, 94), (0, 14, -24), bone="head", smooth=False)
    m.pair(sword(38, 11, 4, 14), chrome, (-4, 11, 114), (0, -148, -14), bone="head", smooth=False, top=bright)
    # Segmented tail with a hook.
    path = [(-9, 0, 45), (-24, 0, 36), (-40, 0, 40), (-52, 0, 56), (-52, 0, 74)]
    for a, b in zip(path, path[1:]):
        m.add(tube([a, between(a, b, 0.85)], [5.5, 4], 5), chrome, bone="body", smooth=False)
    m.add(tube([(-52, 0, 72), (-46, 0, 88), (-32, 0, 92)], [5, 4, 0], 4), bright, bone="body", smooth=False)


def prism_core(m):
    deep, facet, light, eye = (0.05, 0.018, 0.085), (0.11, 0.03, 0.155), (0.32, 0.1, 0.38), (1.0, 0.08, 0.5)
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 80), "root")
    m.bone("body", (0, 0, 81), "hips")
    m.bone("ring", (0, 0, 80), "hips")
    m.bone("ring2", (0, 0, 80), "hips")
    m.bone("arm_l", (0, 46, 80), "hips")
    m.bone("arm_r", (0, -46, 80), "hips")
    # Heart of grown crystals around one great shard. Neighbouring facets differ in value.
    chance = random.Random(3)
    rings = [(0, 22), (20, 46), (37, 76), (31, 104), (16, 132), (0, 154)]
    for start in range(7):
        a, b = math.tau * start / 7, math.tau * (start + 1) / 7
        for (r0, z0), (r1, z1) in zip(rings, rings[1:]):
            outer = [(r0 * math.cos(a), r0 * math.sin(a), z0), (r0 * math.cos(b), r0 * math.sin(b), z0), (r1 * math.cos(b), r1 * math.sin(b), z1), (r1 * math.cos(a), r1 * math.sin(a), z1)]
            corners = outer[1:] if r0 == 0 else outer[:3] if r1 == 0 else outer
            inside = (0.0, 0.0, 0.5 * (z0 + z1))
            count = len(corners)
            faces = [tuple(range(count))] + [((i + 1) % count, i, count) for i in range(count)]
            m.add((corners + [inside], faces), between(deep, light, chance.uniform(0.05, 0.75)), bone="body", smooth=False, shade=0.8)
    for x, y, z, radius, height, rot in ((-14, 24, 96, 12, 56, (-28, -14, 0)), (-12, -26, 92, 13, 48, (32, -12, 0)), (-26, 2, 90, 13, 60, (0, -34, 0)), (-6, 26, 66, 11, 46, (-148, 0, 0)),
                                         (-6, -26, 66, 11, 50, (146, 0, 0)), (-22, 0, 62, 11, 44, (0, -146, 0)), (12, 20, 112, 8, 34, (-34, 22, 0)), (12, -18, 114, 8, 30, (30, 22, 0))):
        m.add(gem(radius, height, 5), facet, (x, y, z), rot, bone="body", smooth=False, top=light, shade=0.4)
    # The eye opens in a dark wound.
    m.add(ball(13, 29, 19, 12, 7), INK, (29, 0, 82), bone="body", shade=1)
    m.add(ball(12, 20, 17, 11, 7), eye, (34, 0, 82), bone="body", glow=True, top=(1.0, 0.35, 0.7))
    m.add(ball(4, 3.6, 13, 7, 5), INK, (44, 0, 82), bone="body", shade=1)
    for y, z, tilt, rise in ((13, 101, -22, 1), (-13, 101, 22, 1), (13, 63, 24, -1), (-13, 63, -24, -1)):
        m.add(box(20, 34, 11, 0.25), facet, (32, y, z + rise * 6), (tilt, 24 * rise, 0), bone="body", smooth=False, top=light)
    for a, b, c in (((34, 6, 108), (26, 14, 124), (14, 9, 142)), ((36, -8, 60), (26, -12, 46), (12, -4, 32)), ((30, 26, 84), (14, 36, 92), (-6, 35, 104))):
        m.add(tube([a, b, c], [2.4, 3.2, 0], 4), eye, bone="body", glow=True, smooth=False)
    # Two rings of shards turn against each other.
    for i in range(6):
        a = math.tau * i / 6
        deg = math.degrees(a)
        far = 66 + (i % 2) * 8
        m.add(gem(9.5, 48 - (i % 3) * 7, 4), facet, (far * math.cos(a), far * math.sin(a), 62 + (i % 2) * 14), (0, 14, deg), bone="ring", smooth=False, top=light, shade=0.4)
        m.add(gem(4, 18, 4), eye, ((far + 9) * math.cos(a), (far + 9) * math.sin(a), 74 + (i % 2) * 14), (0, 14, deg), bone="ring", glow=True, smooth=False)
        b = a + 0.5
        low = 0 if i % 2 == 0 else 14
        m.add(gem(7, 32, 4), deep, (46 * math.cos(b), 46 * math.sin(b), low), (0, 10, math.degrees(b)), bone="ring2", smooth=False, top=facet)
        m.add(gem(6, 26, 4), facet, (40 * math.cos(b), 40 * math.sin(b), 126 + low), (0, 20, math.degrees(b)), bone="ring2", smooth=False, top=light)
    # Floating hands of broken crystal.
    m.pair(rock(15, 13, 17, 6, 0.16, 6, 5), facet, (18, 98, 78), bone="arm_{}", smooth=False, top=light, shade=0.4)
    m.pair(gem(9, 40, 5), deep, (2, 96, 86), (-18, -40, 0), bone="arm_{}", smooth=False, top=light)
    for spread, long in ((-13, 34), (-4, 42), (5, 41), (13, 31)):
        m.pair(gem(5, long, 4), light, (26, 98 + spread, 70), (0, 126, spread * 1.6), bone="arm_{}", smooth=False, shade=0.4)
    m.pair(ball(6, 6, 6, 7, 5), eye, (30, 98, 80), bone="arm_{}", glow=True)


# Id: (builder, rig used by animations.py). Those of the Red Courtyard are added below, from courtiers.py.
CHARACTERS = {
    "Slime": (slime, "blob"),
    "ThornWolf": (thorn_wolf, "quad"),
    "SporeShroom": (spore_shroom, "biped"),
    "RotTreant": (rot_treant, "heavy"),
    "FrostImp": (frost_imp, "biped"),
    "IceGolem": (ice_golem, "heavy"),
    "FrostWarden": (frost_warden, "heavy"),
    "BogLurker": (bog_lurker, "quad"),
    "MudBrute": (mud_brute, "heavy"),
    "BogMother": (bog_mother, "blob"),
    "EmberFiend": (ember_fiend, "biped"),
    "HellHound": (hell_hound, "quad"),
    "AshTyrant": (ash_tyrant, "heavy"),
    "NeonDrone": (neon_drone, "floater"),
    "ChromeStalker": (chrome_stalker, "biped"),
    "PrismCore": (prism_core, "floater"),
}


CHARACTERS.update({name: (builder, rig) for name, (builder, rig, *_) in courtiers.COURTIERS.items()})


def build(name):
    """Finished model and its rig. Uses the finest painting that stays within the triangle budget."""
    if name in courtiers.COURTIERS:
        return courtiers.build(name)
    builder, rig = CHARACTERS[name]
    limit = MAX_BOSS_TRIANGLES if name in BOSSES else MAX_TRIANGLES
    for cell in (0.06, 0.075, 0.09, 0.11, 0.14, 0.18, 0.25, 0):
        model = Model(name)
        builder(model)
        model.fit_height(HEIGHTS[name])
        model.paint(HEIGHTS[name] * cell, noise=0.14, ground=0.55, shine=0.45)
        model.outline(HEIGHTS[name] * 0.006 + 0.4)
        if model.triangles() <= limit:
            break
    else:
        raise ValueError(f"{name}: {model.triangles()} triangles, at most {limit} are allowed")
    model.validate()
    return model, rig
