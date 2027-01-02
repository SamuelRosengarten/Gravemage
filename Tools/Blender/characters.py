"""The enemies and bosses of the older lands and of the Blackwood. Original designs: menacing first, chibi second.

Everyone in the Red Courtyard is sculpted in courtiers.py and acts in acting.py. Those of the Blackwood
are sculpted the same way, at the end of this file, and the player's classes in heroes.py. The rest are simpler shapes that wait for their land.

On screen a character is about 45 pixels tall and a boss 100 to 150, so one pixel is about 3 cm. Everything here is meant to
read at that size: ragged silhouettes, dark bodies, one accent colour and glowing eyes at least two pixels wide.
"""

import math
import random

import numpy as np

import blackwood_folk
import brood
import broodmother
import courtiers
import gallows_folk
import gatekeeper
import grandfather
import gravefolk
import heroes
import heroes_reaper
import heroes_summoner
import heroes_alchemist
import heroes_ranger
import oathbound
import oathranks
import revenant
import seraphine
import wanderer_folk
import wanderers_two
import weaver_folk
from acting import frame, unit
from figures import Figure, along, hoop, limb, loft, mix, sheet, skirt, slab, spike
from rpg_mesh import Model, ball, blade, box, cloth, cone, cylinder, dome, gem, lathe, ragged, rock, sword, times, tube
from sculpted import BAKED, Sculpted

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
    "RotTreant": 286,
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


# The Blackwood, sculpted like the courtiers with figures.py. They act in animations.py.

OAK, DEAD_OAK, HEARTWOOD = (0.135, 0.088, 0.072), (0.30, 0.215, 0.155), (0.27, 0.115, 0.065)
EMBER, FURNACE = (1.0, 0.045, 0.012), (1.0, 0.17, 0.03)
VOID, FLESH, MEAT, SKIN = courtiers.VOID, courtiers.FLESH, courtiers.MEAT, (0.40, 0.37, 0.33)
ROPE, SHROUD, RAG = (0.40, 0.29, 0.15), (0.36, 0.31, 0.25), (0.24, 0.05, 0.05)


def gnarled(sections, sides, seed, deep=0.12, twist=0.02):
    """Trunk with ridges that wind around it. sections are (x, y, z, radius)."""
    verts, faces = loft([(x, y, z, r, r) for x, y, z, r in sections], sides)
    chance = random.Random(seed)
    ridge = [chance.uniform(0.4, 1.3) * (1 if i % 2 else -1) for i in range(sides)]
    result = []
    for i, (x, y, z) in enumerate(verts):
        cx, cy, _, r = sections[min(i // sides, len(sections) - 1)]
        k = 1 + deep * ridge[i % sides] + deep * 0.7 * math.sin(3 * math.atan2(y - cy, x - cx) + z * twist)
        a = twist * 0.35 * z / 10
        dx, dy = (x - cx) * k, (y - cy) * k
        result.append((cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a), z))
    return result, faces


def grain(light, dark):
    """Strips of pale dead wood between the bark."""
    def paint(x, y, z, c):
        v = math.sin(math.atan2(y, x) * 7 + z * 0.045 + 1.4 * math.sin(z * 0.05))
        return light if v > 0.78 else dark if v < -0.72 else None
    return paint


def bough(m, bone, path, radius, color, seed, twigs=3, sides=6, tip=0.0):
    """Crooked branch of dead wood with side twigs, sharp at the ends."""
    chance = random.Random(seed)
    count = len(path)
    radii = [radius * (1 - 0.72 * i / (count - 1)) for i in range(count)]
    radii[-1] = tip
    m.add(limb(path, radii, sides), color, bone=bone, kind="bone", smooth=False, wear=0.4)
    for i in range(twigs):
        k = 1 + i % max(1, count - 2)
        a, b = path[k], path[min(count - 1, k + 1)]
        start = mix(a, b, chance.uniform(0.1, 0.6))
        long = radius * chance.uniform(2.6, 4.4)
        side = 1 if (i + seed) % 2 else -1
        way = unit(np.array(b) - np.array(a))
        out = unit(np.cross(way, (0.0, 0.0, 1.0)) * side + np.array((0, 0, chance.uniform(0.2, 0.9))) + way * 0.5)
        middle = tuple(np.array(start) + out * long * 0.5)
        end = tuple(np.array(middle) + (out + np.array((0, 0, 0.45))) * long * 0.5)
        m.add(limb([start, middle, end], [radii[k] * 0.55, radii[k] * 0.38, 0], 4), color, bone=bone, kind="bone", smooth=False)


def corpse(m, neck, size, cloth, seed, bones):
    """Somebody who has hung for a while, limp below the neck at the given point. bones: (body, head, arm_l, arm_r, legs)."""
    body, head, arm_l, arm_r, leg_l, leg_r = bones
    chance = random.Random(seed)
    at = lambda x, y, z: (neck[0] + x * size, neck[1] + y * size, neck[2] + z * size)
    round_ = lambda *sizes: [s * size for s in sizes]
    lean = chance.choice((-1, 1))
    m.add(limb([at(0, 0, 2), at(-1, 0, -8), at(0, 0, -24), at(1, 0, -40)], round_(4.5, 10.5, 9.2, 10.5), 8, 0.78), cloth, bone=body)
    m.add(skirt([(neck[0], 9 * size, 11 * size, neck[2] - 36 * size), (neck[0], 11 * size, 13 * size, neck[2] - 58 * size)], seed, 11 * size, 9, 0.12, thick=1.8 * size)
          if not neck[1] else limb([at(1, 0, -38), at(1, 0, -50), at(0, 0, -60)], round_(10.5, 12, 8), 8, 0.8), times(cloth, 0.8), bone=body)
    m.add(ball(*round_(9, 8.2, 10), 9, 7), SKIN, at(3, lean * 4.5, 10), (lean * -34, 16, 0), bone=head, kind="skin")
    m.add(ball(*round_(9.4, 8.6, 6), 8, 5), times(LEATHER, 1.6), at(-0.5, lean * 7, 15), (lean * -34, 10, 0), bone=head, smooth=False)
    for y in (-3.4, 3.4):
        m.add(ball(*round_(2, 2.6, 2.4), 6, 4), VOID, at(11, lean * 4.5 + y, 9.6 + y * lean * -0.6), bone=head, kind="void", dirt=0)
    m.add(ball(*round_(2, 2.8, 3.4), 6, 4), (0.24, 0.02, 0.03), at(11, lean * 1.6, 4), bone=head, kind="flesh")
    m.add(hoop(6 * size, 9 * size, -1.6 * size, 1.8 * size, 8), ROPE, at(0, 0, 0), (lean * -12, 0, 0), bone=head)
    for side, bone in ((1, arm_l), (-1, arm_r)):
        m.add(limb([at(0, 10 * side, -7), at(-1, 14 * side, -20), at(1, 14 * side, -31)], round_(5, 4.6, 5), 6), cloth, bone=bone)
        m.add(limb([at(1, 14 * side, -31), at(2.5, 14 * side, -41), at(3.5, 13.5 * side, -50)], round_(2.8, 2.6, 3.4), 6), SKIN, bone=bone, kind="skin")
    for side, bone in ((1, leg_l), (-1, leg_r)):
        m.add(limb([at(1, 5 * side, -44), at(3, 5.6 * side, -60), at(0, 5.4 * side, -75)], round_(5.2, 4.2, 3.2), 6), times(SKIN, 0.85) if seed % 2 else times(LEATHER, 1.5), bone=bone, kind="skin")
        m.add(limb([at(0, 5.4 * side, -75), at(4, 5.8 * side, -81), at(8, 6 * side, -85)], round_(3.2, 3.2, 2), 6), SKIN, bone=bone, kind="skin")
    m.blood(at(8, 0, -14), 13 * size, 1.0)
    m.blood(at(8, lean * 3, 4), 6 * size, 0.8)
    m.blood(at(2, 0, -78), 14 * size, 1.0)


def hanged_man(m):
    """What the Grandfather throws. The rope is still around the neck."""
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 44), "root")
    m.bone("body", (0, 0, 48), "hips")
    m.bone("head", (0, 0, 86), "body")
    m.bone("arm_l", (0, 10, 79), "body")
    m.bone("arm_r", (0, -10, 79), "body")
    m.bone("leg_l", (1, 5, 42), "hips")
    m.bone("leg_r", (1, -5, 42), "hips")
    corpse(m, (0, 0, 86), 1.0, SHROUD, 4, ("body", "head", "arm_l", "arm_r", "leg_l", "leg_r"))
    m.add(limb([(-7, 0, 87), (-14, 2, 96), (-12, -3, 108), (-18, 0, 118)], [2.4, 2.2, 2.2, 1.6], 5), ROPE, bone="head")
    m.blood((8, 0, 60), 18, 1.0)


def felling_axe(m, bone, at, way, up, size=1.0):
    """Stuck in the wood by its blade. way points from the wound along the handle."""
    base = frame(np.array(way, float), np.array(up, float))
    put = lambda x, y, z: tuple(np.array(at) + base @ (np.array((x, y, z)) * size))
    m.add(limb([put(-4, 0, 0), put(18, 0, 0.5), put(42, 0, -1)], [2.3 * size, 2 * size, 2.4 * size], 6), courtiers.WOOD, bone=bone)
    verts, faces = slab([(-9, -2), (-11, -15), (0, -17), (11, -15), (8, -2), (5, 5), (-5, 5)], 4, 1)
    m.add(([put(p[1] * 0.9 + 1, p[0] * 0.5, p[2]) for p in verts], faces), courtiers.STEEL, bone=bone, kind="metal", smooth=False, wear=1)


def on_roots(stage, world, pose):
    """The knees of the oak point up and outwards, like those of a crab."""
    for side in ("fl", "fr", "bl", "br"):
        stage.leg(world, pose, side, np.array([0.35 if side[0] == "f" else -0.35, 0.3 if side[1] == "l" else -0.3, 1.0]))


def hollow_grandfather(m):
    """A dead oak that walks on its roots. Hollow, with a fire inside, one arm as long as itself, and the hanged in its crown."""
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 66), "root")
    m.bone("body", (0, 0, 100), "hips")
    m.bone("head", (-2, 0, 186), "body")
    shoulder, elbow, hand = (-2, 44, 196), (8, 104, 134), (40, 116, 40)
    flip = lambda p: (p[0], -p[1], p[2])
    m.bone("arm_l", (-2, 40, 182), "body")
    m.bone("arm_r", flip(shoulder), "body")
    legs = {"fl": ((22, 22, 62), (56, 46, 58), (72, 58, 6)), "bl": ((-24, 22, 62), (-52, 50, 56), (-70, 64, 6))}
    legs.update({k[0] + "r": tuple(flip(p) for p in v) for k, v in list(legs.items())})
    for k in ("fl", "fr", "bl", "br"):
        m.bone(f"leg_{k}", legs[k][0], "hips")
    m.bone("fore_l", (4, 74, 172), "arm_l")
    m.bone("fore_r", flip(elbow), "arm_r")
    m.bone("palm_l", (24, 92, 152), "fore_l")
    m.bone("palm_r", flip(hand), "fore_r")
    for k in ("fl", "fr", "bl", "br"):
        m.bone(f"shin_{k}", legs[k][1], f"leg_{k}")
        m.bone(f"foot_{k}", legs[k][2], f"shin_{k}")
    m.bone("jaw", (30, 0, 118), "body")
    m.extra = on_roots
    # Of the branches. They may sink into the ground when it falls.
    m.bone("crown", (-6, 0, 226), "head")

    bark, stem = grain(DEAD_OAK, times(OAK, 0.6)), along(["hips", "body", "head"], [66, 116, 200])
    m.add(gnarled([(0, 0, 34, 30), (0, 0, 44, 46), (0, 0, 62, 48), (1, 0, 86, 42), (2, 0, 112, 41), (0, 0, 142, 44), (-3, 0, 172, 48), (-4, 0, 200, 47), (-7, 0, 226, 40), (-10, 0, 244, 30), (-12, 0, 250, 12)], 18, 3),
          OAK, bone=stem, kind="bone", smooth=False, pattern=bark, wear=0.5)
    # Roots that hang below the trunk, and burls on it
    chance = random.Random(12)
    for i in range(14):
        a = math.tau * (i + 0.3) / 14
        r = chance.uniform(34, 46)
        m.add(limb([(r * math.cos(a), r * math.sin(a), 58), (r * 1.16 * math.cos(a), r * 1.16 * math.sin(a), 38), (r * 1.0 * math.cos(a + 0.2), r * math.sin(a + 0.2), chance.uniform(8, 20))], [8, 5.5, 0], 5), times(OAK, chance.uniform(0.8, 1.3)), bone="hips", kind="bone", smooth=False)
    for x, y, z, r in ((-34, 24, 128, 15), (-30, -30, 160, 17), (24, 34, 92, 13), (-8, 44, 156, 13), (20, -36, 104, 14)):
        m.add(rock(r, r, r * 1.1, int(z), 0.14, 8, 6), times(OAK, 1.15), (x, y, z), bone=stem, kind="bone", smooth=False)

    # The hollow: a gash from the belly to the throat, a furnace behind teeth of splintered wood
    front = lambda y, z: 44 - 0.013 * y * y + 0.05 * abs(z - 130)
    gash = [(-1, 90, 7), (1, 102, 15), (0, 118, 21), (-1, 136, 23), (1, 152, 19), (0, 166, 9)]
    hole = lambda wide, more: sheet([[(front(y0 + w * wide * t, z) + more - 7 * (1 - abs(t)), y0 + w * wide * t, z) for t in (-1, -0.5, 0, 0.5, 1)] for y0, z, w in gash], 3)
    m.add(hole(1.12, 3), VOID, bone=stem, kind="void", dirt=0)
    m.add(hole(0.84, 5.5), EMBER, bone=stem, glow=True, smooth=False)
    m.add(sheet([[(front(w * 0.42 * t, z) + 3.5, w * 0.42 * t, z) for t in (-1, 0, 1)] for _, z, w in gash[1:5]], 3), FURNACE, bone=stem, glow=True, smooth=False)
    # It burns through the cracks on every side
    for angle, low, high, wind in ((62, 92, 150, 0.3), (-70, 128, 176, -0.35), (118, 128, 196, -0.3), (172, 78, 150, 0.35), (214, 140, 206, 0.3), (-128, 70, 116, -0.3)):
        path = [(math.radians(angle) + wind * (t - 0.5) + 0.09 * (-1) ** k, low + (high - low) * t) for k, t in enumerate((0, 0.3, 0.55, 0.8, 1))]
        m.add(limb([(46 * math.cos(a), 46 * math.sin(a), z) for a, z in path], [0, 4.4, 5, 4, 0], 5), EMBER, bone=stem, glow=True, smooth=False)
    # Lips of bark
    for side in (1, -1):
        rim = [(front(w * 1.2, z) + 3, side * w * 1.2 + y, z) for y, z, w in gash]
        m.add(limb([(40, side * 3, 80)] + rim + [(43, side * 2, 176)], [4, 7.5, 9, 9.5, 9, 8, 7, 4], 7), DEAD_OAK, bone=stem, kind="bone", smooth=False, wear=0.6)
    for i, (y, z, long) in enumerate(((-13, 160, 24), (-5, 165, 30), (5, 166, 25), (13, 160, 29))):
        m.add(spike(4.2, long, 3, 5), DEAD_OAK, (47, y, z), (180, 0, 0), bone="body", kind="bone", smooth=False)
    for y, z, long in ((-15, 100, 22), (-6, 93, 28), (4, 92, 23), (13, 99, 27)):
        m.add(spike(4.2, long, 3, 5), DEAD_OAK, (47.5, y, z), bone="jaw", kind="bone", smooth=False)
    m.add(limb([(38, 22, 104), (49, 12, 93), (51, 0, 89), (49, -12, 93), (38, -22, 104)], [6, 8, 9, 8, 6], 7), OAK, bone="jaw", kind="bone", smooth=False, wear=0.6)
    # Eyes under a brow, and a nose that was a branch
    for side in (1, -1):
        m.add(ball(6, 12, 8.5, 10, 6), VOID, (39, 17 * side, 199), (side * 18, 0, side * 22), bone="head", kind="void", dirt=0)
        m.add(ball(4, 8.8, 4.8, 9, 5), FURNACE, (43.5, 17.4 * side, 199), (side * 24, 0, side * 22), bone="head", glow=True)
        m.add(limb([(46, 3 * side, 205), (45, 17 * side, 212), (30, 37 * side, 218), (22, 50 * side, 232)], [6, 8.5, 7, 0], 7), DEAD_OAK, bone="head", kind="bone", smooth=False, wear=0.6)
        m.add(limb([(43, 8 * side, 186), (39, 24 * side, 187), (30, 34 * side, 196)], [4, 6, 3], 6), times(OAK, 1.3), bone="head", kind="bone", smooth=False)
    m.add(limb([(42, 0, 206), (52, 1, 194), (62, -1, 183)], [7, 6.4, 3.4], 7), times(OAK, 1.35), bone="head", kind="bone", smooth=False, wear=0.6)
    # Beard of roots
    for i, y in enumerate((-20, -10, 0, 10, 20)):
        m.add(limb([(46 - abs(y) * 0.3, y, 90), (52 - abs(y) * 0.3, y * 1.15, 72), (47, y * 1.25, 46 + 6 * (i % 2))], [5, 4, 0], 5), times(OAK, 1.2), bone="jaw", kind="bone", smooth=False)

    # Legs of root
    for k, (hip, knee, ankle) in legs.items():
        fore, side = 1 if k[0] == "f" else -1, 1 if k[1] == "l" else -1
        m.add(limb([hip, mix(hip, knee, 0.5), knee], [21, 18, 15], 8), OAK, bone=f"leg_{k}", kind="bone", smooth=False, pattern=bark)
        m.add(rock(16, 15, 15, 5 + len(k) + fore, 0.12, 8, 6), times(OAK, 1.3), knee, bone=f"shin_{k}", kind="bone", smooth=False)
        m.add(spike(6, 24, -6 * fore, 5), DEAD_OAK, (knee[0], knee[1], knee[2] + 9), (side * -24, 0, 0), bone=f"shin_{k}", kind="bone", smooth=False)
        m.add(limb([knee, mix(knee, ankle, 0.5), ankle], [14, 12, 13], 8), OAK, bone=f"shin_{k}", kind="bone", smooth=False, pattern=bark)
        middle = math.atan2(ankle[1], ankle[0])
        for i, spread in enumerate((-1.15, -0.5, 0.1, 0.75)):
            a = middle + spread
            far = (30, 38, 34, 27)[i]
            m.add(limb([(ankle[0], ankle[1], 9), (ankle[0] + far * 0.55 * math.cos(a), ankle[1] + far * 0.55 * math.sin(a), 8), (ankle[0] + far * math.cos(a + 0.2), ankle[1] + far * math.sin(a + 0.2), 0.5)], [10, 6.5, 0], 6), times(OAK, 1.1), bone=f"foot_{k}", kind="bone", smooth=False)

    # The great arm, dragging on the ground
    s, e, h = flip(shoulder), flip(elbow), flip(hand)
    m.add(rock(29, 26, 25, 8, 0.12, 10, 7), times(OAK, 1.1), (-2, -48, 200), bone="arm_r", kind="bone", smooth=False)
    m.add(limb([s, mix(s, e, 0.5), e], [24, 19, 18], 9), OAK, bone="arm_r", kind="bone", smooth=False, pattern=bark)
    m.add(rock(20, 20, 20, 14, 0.14, 9, 6), times(OAK, 1.25), e, bone="fore_r", kind="bone", smooth=False)
    m.add(limb([e, mix(e, h, 0.4), mix(e, h, 0.8), h], [17, 18, 23, 20], 9), OAK, bone="fore_r", kind="bone", smooth=False, pattern=bark)
    for t, turn, long in ((0.0, 150, 34), (0.25, 200, 30), (0.45, 120, 26), (0.6, 230, 28)):
        x, y, z = mix(e, h, t)
        m.add(spike(6.5, long, 4, 5), DEAD_OAK, (x + 9 * math.cos(math.radians(turn)), y + 9 * math.sin(math.radians(turn)), z + 5), (0, 58, turn), bone="fore_r", kind="bone", smooth=False, wear=0.6)
    for i, (dx, dy, out) in enumerate(((15, -13, 1.0), (20, -3, 1.15), (18, 8, 1.1), (6, 16, 0.9), (-12, -4, 0.75))):
        m.add(limb([(h[0] + dx * 0.4, h[1] + dy * 0.5, h[2] - 4), (h[0] + dx * 1.7 * out, h[1] + dy * 1.4, h[2] - 11), (h[0] + dx * 2.5 * out, h[1] + dy * 1.7, h[2] - 27), (h[0] + dx * 2.6 * out, h[1] + dy * 1.6, h[2] - 39)], [10, 8.5, 6, 0], 6),
              DEAD_OAK if i % 2 else times(OAK, 1.4), bone="palm_r", kind="bone", smooth=False, wear=0.7)
    m.add(limb([(24, -58, 192), (28, -70, 176), (16, -92, 160), (0, -84, 168)], [2.4, 2.4, 2.4, 2.4], 5), ROPE, bone="arm_r")

    # The other arm broke off long ago
    m.add(limb([(-2, 34, 186), (2, 56, 180), (4, 74, 172)], [20, 15, 13], 8), OAK, bone="arm_l", kind="bone", smooth=False, pattern=bark)
    m.add(limb([(4, 74, 172), (14, 84, 162), (24, 92, 152)], [13, 11.5, 12], 8), OAK, bone="fore_l", kind="bone", smooth=False, pattern=bark)
    m.add(ball(9, 8, 8, 8, 5), HEARTWOOD, (27, 95, 149), bone="palm_l", kind="flesh", smooth=False)
    for dx, dy, dz, long in ((12, 8, -4, 26), (4, 13, 2, 20), (14, -2, 0, 18), (6, 4, -10, 16)):
        way = unit(np.array((14.0 + dx, 10.0 + dy, -12.0 + dz)))
        base = np.array((26.0, 94.0, 150.0)) + np.array((dx, dy, dz)) * 0.35
        m.add(limb([tuple(base), tuple(base + way * long * 0.6), tuple(base + way * long)], [4.6, 3, 0], 5), HEARTWOOD if dx > 10 else DEAD_OAK, bone="palm_l", kind="bone", smooth=False)

    # Crown
    boughs = [
        ([(-6, -18, 226), (-10, -46, 250), (4, -78, 262), (14, -112, 286), (6, -132, 312)], 15, 4),
        ([(-6, 18, 226), (-12, 48, 254), (8, 82, 268), (20, 112, 262), (22, 136, 280)], 15, 4),
        ([(-16, 4, 236), (-44, 14, 262), (-66, 44, 284), (-92, 58, 318)], 14, 4),
        ([(-16, -6, 236), (-46, -22, 268), (-78, -40, 282), (-96, -34, 316)], 13, 3),
        ([(4, -4, 236), (18, -14, 266), (12, -34, 296), (26, -44, 330)], 13, 4),
        ([(0, 8, 238), (-4, 24, 276), (14, 34, 304), (6, 52, 338)], 13, 4),
        ([(6, -14, 234), (30, -34, 262), (46, -62, 282), (70, -70, 308)], 11, 3),
    ]
    for i, (path, radius, twigs) in enumerate(boughs):
        bough(m, "crown", path, radius, times(OAK, 1.0 + 0.12 * (i % 3)), 20 + i, twigs)
    # Its fruit. Every rope swings on its own.
    fruit = (((12, -100, 278), 46, 0.86, SHROUD), ((14, 98, 262), 38, 0.8, RAG), ((-74, 46, 292), 52, 0.8, times(SHROUD, 0.7)), ((-88, -38, 296), 44, 0.72, times(RAG, 1.2)))
    for i, (knot, long, size, cloth_) in enumerate(fruit):
        neck = (knot[0], knot[1], knot[2] - long)
        rope, body = f"rope{i + 1}", f"hanged{i + 1}"
        m.bone(rope, knot, "crown")
        m.bone(body, neck, rope)
        m.chain([rope, body], (neck[0], neck[1], neck[2] - 80 * size), 0.04, 0.35)
        m.add(limb([(knot[0], knot[1], knot[2] + 5), mix(knot, neck, 0.5), (neck[0] - 3, neck[1], neck[2] + 2)], [2.2, 1.9, 2.2], 5), ROPE, bone=rope)
        m.add(hoop(4, 9, -4, 4, 7), ROPE, (knot[0], knot[1], knot[2] + 4), bone="crown")
        corpse(m, neck, size, cloth_, 5 + i, (body,) * 6)
    for x, y, z in ((-6, -70, 256), (4, 78, 264)):
        m.add(limb([(x, y, z), (x + 1, y, z - 34)], [1.8, 1.8], 5), ROPE, bone="crown")
        m.add(hoop(6, 9.4, -1.8, 1.8, 9), ROPE, (x + 1, y, z - 43), (90, 0, 20), bone="crown")
    # Those who came to fell it left their axes
    felling_axe(m, "body", (-26, -36, 140), (-0.55, -0.75, 0.35), (0, 0, 1), 1.25)
    felling_axe(m, "body", (6, 46, 124), (0.25, 0.9, 0.45), (0, 0.2, 1), 1.15)
    felling_axe(m, "hips", (-44, 14, 84), (-0.95, 0.2, 0.3), (0, 0, 1), 1.2)
    m.blood((46, 0, 88), 30, 1.1)
    m.blood((48, 0, 62), 24, 1.0)
    m.blood(h, 34, 1.0)
    m.blood((h[0] + 26, h[1], 8), 30, 1.2)
    m.blood((-26, -36, 140), 17, 1.0)
    m.blood((6, 46, 122), 16, 1.0)
    m.blood((36, 18, 188), 15, 0.9)


def blood_slime(m):
    """A crawling pool of blood. What it has eaten still reaches out of it: a skull, a rib cage, an arm."""
    blood, dark, wet = (0.30, 0.008, 0.014), (0.12, 0.005, 0.010), (0.95, 0.42, 0.38)
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 1), "root")
    m.bone("head", (8, 0, 30), "hips")
    m.bone("cage", (-14, 0, 34), "hips")
    m.bone("arm", (14, -30, 26), "hips")
    chance = random.Random(4)
    verts, faces = loft([(0, 0, 0, 47, 44), (0, 0, 5, 50, 47), (-1, 0, 13, 44, 42), (-3, 0, 24, 38, 38), (-6, 0, 36, 32, 33), (-9, 0, 46, 23, 25), (-11, 0, 53, 12, 13), (-12, 0, 55, 0, 0)], 18)
    lumps = [chance.uniform(0.86, 1.13) for _ in range(18)]
    verts = [(x * (0.5 + 0.5 * lumps[i % 18]) if z < 1 else x * lumps[i % 18], y * lumps[i % 18], z) for i, (x, y, z) in enumerate(verts)]
    clot = lambda x, y, z, c: dark if math.sin(x * 0.21 + 2 * math.sin(y * 0.13)) + math.sin(z * 0.3 + y * 0.12) > 0.75 or z < 5 else None
    m.add((verts, faces), blood, bone="hips", kind="flesh", pattern=clot, dirt=0.4, cell=8)
    # It leaves its puddle in long tongues, and more runs down its flanks
    for i in range(11):
        a = math.tau * (i + chance.uniform(-0.3, 0.3)) / 11
        c, s, far, wide = math.cos(a), math.sin(a), chance.uniform(50, 66), chance.uniform(8, 13)
        m.add(limb([(34 * c, 33 * s, 3), (48 * c, 46 * s, 2.6), (far * c, far * 0.95 * s, 1.4)], [wide, wide * 0.9, wide * 0.5], 8, 0.34), dark if i % 2 else blood, bone="hips", kind="flesh", dirt=0.2)
    for i in range(8):
        a = math.tau * (i + 0.4) / 8
        c, s, top = math.cos(a), math.sin(a), chance.uniform(24, 38)
        m.add(limb([(27 * c - 5, 27 * s, top), (38 * c - 2, 37 * s, top * 0.6), (45 * c, 43 * s, 6)], [3, 5, 7.5], 7), blood, bone="hips", kind="flesh", dirt=0.2)
    # The skull it looks out of. One eye is a fire, the other a hole.
    m.add(ball(16.5, 15, 15.5, 12, 8), BONE_PALE, (30, 3, 40), (8, 8, 0), bone="head", kind="bone")
    m.add(loft([(38, 2, 22, 8, 8.5), (40, 2, 27, 9.5, 10.5), (37, 2, 34, 11, 12.5)], 9), BONE_PALE, (0, 0, 0), bone="head", kind="bone", smooth=False)
    for y, glow in ((9.4, True), (-4.6, False)):
        m.add(ball(5, 5.6, 5.4, 9, 6), VOID, (42, y, 38.5), bone="head", kind="void", dirt=0)
        if glow:
            m.add(ball(3.6, 4.2, 3.6, 8, 5), (1.0, 0.66, 0.06), (45, y, 38.5), (14, 0, 0), bone="head", glow=True)
    m.add(slab([(0, 4), (3, -2), (-3, -2)], 3), VOID, (47.5, 2.4, 31), bone="head", kind="void", dirt=0)
    for y in (-5, -1.4, 2.2, 5.8, 9.2):
        m.add(box(3.4, 3, 6, 0.2), BONE_PALE, (47.4 - abs(y - 2) * 0.35, y, 23.5), bone="head", kind="bone", smooth=False)
    # Blood closes over it
    m.add(limb([(14, 20, 40), (24, 13, 53), (33, 2, 56), (30, -10, 52), (18, -18, 42)], [8, 6.5, 5.5, 6, 8], 7), blood, bone="head", kind="flesh", dirt=0)
    m.add(limb([(38, 14, 52), (43, 15, 42), (44, 15.4, 27)], [4, 3, 3.6], 6), blood, bone="head", kind="flesh", dirt=0)
    # Rib cage on its back, still closed over nothing: the outline of the creature
    for i in range(5):
        x, wide, high = 6 - i * 10, (16, 20, 21, 18, 13)[i], (25, 31, 32, 27, 19)[i]
        low = 46 - i * 2.6
        for side in (1, -1):
            m.add(limb([(x, 3 * side, low), (x - 2, wide * side, low + high * 0.22), (x - 5, wide * 1.12 * side, low + high * 0.58), (x - 9, wide * 0.7 * side, low + high * 0.92), (x - 12, 2.5 * side, low + high)], [2.6, 2.9, 2.7, 2.4, 1.6], 6), BONE_PALE, bone="cage", kind="bone")
    m.add(limb([(8, 0, 50), (-10, 0, 50), (-30, 0, 42), (-44, 0, 28)], [4.5, 5, 4.6, 3], 7), OLD_BONES, bone="cage", kind="bone", smooth=False)
    # The arm is not quite dead
    m.add(courtiers.bone_shaft((12, -30, 22), (24, -45, 40), 3.6), BONE_PALE, bone="arm", kind="bone")
    m.add(courtiers.bone_shaft((24, -45, 40), (46, -44, 34), 3.2), BONE_PALE, bone="arm", kind="bone")
    m.add(ball(5, 5.6, 4.4, 8, 5), BONE_PALE, (49, -44, 33), bone="arm", kind="bone")
    for y, long, drop in ((-51, 14, 9), (-46.5, 18, 8), (-42, 18, 8), (-37.5, 14, 10)):
        m.add(limb([(51, y * 0.5 - 22, 34), (51 + long * 0.6, y, 36), (51 + long, y, 36 - drop)], [2, 1.9, 0.5], 5), BONE_PALE, bone="arm", kind="bone")
    m.add(limb([(8, -28, 14), (15, -34, 26), (22, -43, 37)], [9, 6, 3], 7), blood, bone="arm", kind="flesh", dirt=0.2)
    for x, y, z, tilt in ((-22, 38, 14, 30), (6, 42, 10, -40), (-40, -16, 12, 70)):
        m.add(courtiers.bone_shaft((x - 7, y, z), (x + 8, y + 5, z + 7), 2.4), OLD_BONES, bone="hips", kind="bone")
    # Wet lights
    for x, y, z, r, tilt in ((-4, 27, 38, 5, 50), (-18, -23, 38, 4, -50), (30, 30, 14, 4, 40), (27, -26, 14, 3.6, -40)):
        m.add(ball(r * 1.5, r, r * 0.5, 7, 4), wet, (x, y, z), (-tilt, 0, 30), bone="hips", kind="skin", dirt=0)


BONE_PALE, OLD_BONES = (0.66, 0.55, 0.38), (0.44, 0.33, 0.2)


def briar(m, bone, path, radius, color, seed, thorns=6, long=9.0):
    """Vine with thorns on all sides."""
    chance = random.Random(seed)
    m.add(limb(path, [radius * (1 - 0.35 * i / (len(path) - 1)) for i in range(len(path))], 6), color, bone=bone, smooth=False)
    for i in range(thorns):
        t = (i + 0.5) / thorns * (len(path) - 1)
        k = min(len(path) - 2, int(t))
        at = mix(path[k], path[k + 1], t - k)
        turn = chance.uniform(0, 360)
        m.add(cone(radius * 0.7, long * chance.uniform(0.7, 1.3), 4), BONE_PALE if i % 2 else HEARTWOOD, at, (0, chance.uniform(20, 80), turn), bone=bone, kind="bone", smooth=False)


def thorn_wolf(m):
    """A wolf that a bramble has grown through. Black fur, a sail of thorns, and jaws that no longer close."""
    fur, belly, vine = (0.105, 0.092, 0.125), (0.21, 0.17, 0.17), (0.17, 0.13, 0.05)
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 46), "root")
    m.bone("body", (0, 0, 48), "hips")
    m.bone("head", (32, 0, 60), "body")
    m.bone("tail", (-36, 0, 52), "body")
    legs = {"fl": ((22, 13, 48), (13, 17, 27), (23, 17, 6)), "bl": ((-27, 12, 46), (-18, 16, 28), (-32, 16, 6))}
    legs.update({k[0] + "r": tuple((x, -y, z) for x, y, z in v) for k, v in list(legs.items())})
    for k in ("fl", "fr", "bl", "br"):
        m.bone(f"leg_{k}", legs[k][0], "hips")
    for k in ("fl", "fr", "bl", "br"):
        m.bone(f"shin_{k}", legs[k][1], f"leg_{k}")
        m.bone(f"foot_{k}", legs[k][2], f"shin_{k}")
    m.bone("jaw", (42, 0, 56), "head")
    m.bone("tail2", (-54, 0, 50), "tail")
    m.bone("tail3", (-70, 0, 52), "tail2")
    m.chain(["tail2", "tail3"], (-90, 0, 60), 0.45, 0.6)
    shag = lambda x, y, z, c: times(fur, 1.7) if math.sin(x * 0.5 + 1.7 * math.sin(y * 0.4 + z * 0.2)) > 0.75 else belly if z < 40 and abs(y) < 9 else None
    m.add(courtiers.loft_x([(37, 60, 9, 10), (28, 57, 16, 19), (12, 56, 19.5, 21.5), (-6, 53, 15.5, 16), (-20, 51, 12, 12.5), (-32, 50, 14, 14.5), (-42, 49, 8, 9)], 12), fur, bone="body", pattern=shag, cell=7, smooth=False)
    # Shaggy mane, all pointing back
    chance = random.Random(21)
    for ring, (x, r, z, count) in enumerate(((36, 14, 63, 9), (26, 18, 62, 10), (14, 20, 60, 10), (0, 17, 57, 8), (-26, 13, 54, 7))):
        for i in range(count):
            a = math.radians(-115 + 230 * (i + 0.5) / count)
            y, up = r * math.sin(a), r * 0.95 * math.cos(a)
            long = chance.uniform(15, 25) * (1.0 if ring < 4 else 0.75)
            m.add(limb([(x + 3, y * 0.7, z + up * 0.7), (x - long * 0.35, y * 1.12, z + up * 1.08), (x - long, y * 1.25, z + up * 1.05 - 3)], [5.5, 5, 0], 5), times(fur, chance.uniform(0.75, 1.9)), bone="body", smooth=False)
    # Wounds where the bramble comes out, and the sail
    for x, y, z in ((20, 9, 76), (4, -9, 74), (-14, 8, 65), (12, 19, 56), (-4, -16, 52)):
        m.add(ball(7, 6, 4.5, 8, 5), FLESH, (x, y, z), bone="body", kind="flesh")
    for x, y, high, back, lean, r in ((26, 3, 34, -12, 5, 4.6), (15, -5, 47, -20, -9, 5.4), (2, 5, 43, -22, 10, 5.2), (-11, -4, 34, -20, -8, 4.6), (-24, 3, 25, -17, 5, 4.0)):
        base = 72 - max(0, 12 - x) * 0.32
        path = [(x, y, base - 6), (x + 2, y + lean * 0.4, base + high * 0.4), (x + back * 0.4, y + lean, base + high * 0.76), (x + back, y + lean * 1.3, base + high)]
        m.add(limb(path, [r, r * 0.86, r * 0.55, 0], 6), HEARTWOOD, bone="body", kind="bone", smooth=False, wear=0.6, pattern=lambda px, py, pz, c, top=base + high: BONE_PALE if pz > top - high * 0.38 else None, cell=9)
        m.add(limb([path[1], (path[1][0] - 9, path[1][1] - lean * 0.7, path[1][2] + 7), (path[1][0] - 15, path[1][1] - lean, path[1][2] + 17)], [r * 0.6, r * 0.42, 0], 5), HEARTWOOD, bone="body", kind="bone", smooth=False)
    briar(m, "body", [(30, 15, 50), (18, 21, 62), (2, 18, 60), (-10, 15, 48), (-22, 13, 56)], 3.0, vine, 3, 7, 10)
    briar(m, "body", [(28, -16, 58), (14, -21, 52), (-2, -17, 62), (-16, -13, 54), (-30, -14, 48)], 3.0, vine, 5, 7, 10)
    # Legs
    for k, (hip, knee, ankle) in legs.items():
        front, side = k[0] == "f", 1 if k[1] == "l" else -1
        thick = 1.1 if front else 1.25
        m.add(limb([hip, mix(hip, knee, 0.5), knee], [11 * thick, 9 * thick, 5.6], 8), fur, bone=f"leg_{k}", pattern=shag, cell=8, smooth=False)
        m.add(limb([knee, mix(knee, ankle, 0.5), ankle], [5.6, 4.6, 4.8], 7), times(fur, 1.25), bone=f"shin_{k}", smooth=False)
        x, y, _ = ankle
        m.add(loft([(x + 3, y, 0, 9.5, 7.4), (x + 3, y, 4, 9.6, 7.4), (x, y, 8.5, 5.4, 5)], 8), times(fur, 1.4), bone=f"foot_{k}", smooth=False)
        for toe in (-5, 0, 5):
            m.add(limb([(x + 10, y + toe, 4.6), (x + 16, y + toe * 1.2, 4), (x + 21, y + toe * 1.25, 0.6)], [2.3, 2, 0], 5), BONE_PALE, bone=f"foot_{k}", kind="bone")
        m.add(cone(2.6, 13, 4), HEARTWOOD, (knee[0] - 2, knee[1] + 3 * side, knee[2] + 2), (side * -40, -62, 0), bone=f"shin_{k}", kind="bone", smooth=False)
    # Head: low and long, the lower jaw torn wide
    m.add(limb([(26, 0, 60), (36, 0, 63), (44, 0, 65)], [16, 14.5, 12.5], 10), fur, bone=along(["body", "head"], [28, 40], 0), pattern=shag, cell=8, smooth=False)
    m.add(ball(14, 13, 11.5, 11, 7), fur, (48, 0, 67), bone="head", smooth=False)
    m.add(limb([(52, 0, 68), (64, 0, 65), (78, 0, 62)], [10.5, 8, 6], 8, 0.95), times(fur, 1.6), bone="head", smooth=False)
    m.add(ball(4.4, 4.6, 3.6, 7, 5), VOID, (82.5, 0, 64), bone="head", kind="void")
    m.add(limb([(50, 0, 61), (64, 0, 58.5), (76, 0, 57.5)], [8, 6.4, 4.6], 7, 0.8), FLESH, bone="head", kind="flesh")
    m.pair(limb([(42, 8, 75), (35, 14, 87), (26, 16, 95)], [6.4, 4.6, 0], 5, 0.55), times(fur, 1.5), bone="head", smooth=False)
    for side in (1, -1):
        m.add(ball(4.6, 5, 4.2, 8, 5), VOID, (56.5, 8 * side, 70), (side * 16, 0, side * 24), bone="head", kind="void", dirt=0)
        m.add(ball(3, 4.2, 2.6, 8, 5), (1.0, 0.09, 0.03), (58.8, 8.6 * side, 70.6), (side * 24, 0, side * 24), bone="head", glow=True)
        m.add(limb([(62, 3 * side, 71), (57, 9 * side, 75), (48, 13 * side, 76)], [2.4, 3.4, 1.5], 6), times(fur, 1.9), bone="head", smooth=False)
        for i, x in enumerate((78, 71, 64, 57)):
            m.add(cone(2.3, 12.5 if i == 0 else 7.5, 4), BONE_PALE, (x, side * (4.4 + i * 0.8), 59.5 + i * 0.4), (180, 0, 0), bone="head", kind="bone", smooth=False)
            m.add(cone(2.1, 11 if i == 0 else 6.5, 4), BONE_PALE, (x - 5, side * (3.8 + i * 0.8), 45 + i * 2.2), bone="jaw", kind="bone", smooth=False)
    m.add(limb([(44, 0, 55), (57, 0, 47), (73, 0, 42)], [8, 6.6, 4.6], 8, 0.9), times(fur, 1.3), bone="jaw", smooth=False)
    m.add(limb([(48, 0, 58), (60, 0, 52), (70, 0, 49), (80, 3, 44)], [5, 5, 4, 1.6], 7), (0.55, 0.05, 0.07), bone="jaw", kind="flesh")
    # A crown of thorns between the ears
    for y, long, back in ((-6, 17, -40), (0, 23, -34), (6, 17, -40)):
        m.add(limb([(46, y, 76), (44, y * 1.3, 76 + long * 0.5), (44 - long * 0.5, y * 1.6, 76 + long)], [3.2, 2.4, 0], 5), HEARTWOOD, bone="head", kind="bone", smooth=False)
    # Tail of bramble
    m.add(limb([(-36, 0, 53), (-46, 0, 52), (-56, 0, 50)], [8.5, 7.5, 5], 7), fur, bone="tail", smooth=False)
    m.add(limb([(-52, 0, 50), (-62, 0, 50), (-72, 0, 52)], [4.6, 4, 3.4], 6), vine, bone="tail2", smooth=False)
    m.add(limb([(-70, 0, 52), (-82, 0, 56), (-94, 0, 66)], [3.4, 2.8, 0], 6), vine, bone="tail3", smooth=False)
    for i, (x, z) in enumerate(((-56, 51), (-62, 50), (-68, 52), (-75, 54), (-82, 57))):
        for turn in (20, 140, 260):
            m.add(cone(2, 12, 4), BONE_PALE if (i + turn) % 3 else HEARTWOOD, (x, 0, z), (turn + i * 40, -30, 0), bone="tail2" if x > -71 else "tail3", kind="bone", smooth=False)
    m.blood((76, 0, 54), 17, 1.1)
    m.blood((18, 0, 78), 13, 0.8)
    m.blood((0, 0, 72), 12, 0.7)
    m.blood((40, 0, 6), 13, 0.7)


def spore_shroom(m):
    """Bloated, wet and in pain. The cap sags like a hat over a face that never stops screaming."""
    pale, sore, cap, gill = (0.56, 0.43, 0.33), (0.46, 0.09, 0.08), (0.27, 0.018, 0.045), (0.55, 0.27, 0.22)
    courtiers.human_bones(m, hip=(0, 12, 24), knee=(5, 15, 15), ankle=(1, 15, 6), shoulder=(-8, 25, 50), elbow=(0, 42, 40), hand=(22, 41, 38), neck=62, weapon=False)
    m.bone("jaw", (14, 0, 36), "body")
    j = m.joints
    # Stubby legs and a swollen body, thickest below
    for side in (1, -1):
        name = "l" if side > 0 else "r"
        hip, knee, ankle = (courtiers.flipped(j[k], side) for k in ("hip", "knee", "ankle"))
        m.add(limb([hip, knee], [11, 9.5], 8), pale, bone=f"leg_{name}", kind="skin")
        m.add(limb([knee, ankle], [9.5, 9], 8), pale, bone=f"shin_{name}", kind="skin")
        m.add(loft([(ankle[0] + 4, ankle[1], 0, 13, 9.6), (ankle[0] + 4, ankle[1], 5, 12.5, 9.4), (ankle[0], ankle[1], 10, 7, 6.6)], 9), times(pale, 0.7), bone=f"foot_{name}", kind="skin", smooth=False)
        for toe in (-6, 0, 6):
            m.add(ball(4.6, 3.6, 3.4, 7, 5), times(pale, 0.8), (ankle[0] + 16, ankle[1] + toe, 3), bone=f"foot_{name}", kind="skin")
    blotch = lambda x, y, z, c: sore if math.sin(y * 0.33 + 1.6 * math.sin(z * 0.21)) + math.sin(z * 0.37 + x * 0.2) > 1.25 else times(pale, 0.74) if z < 22 else None
    start = len(m.verts)
    m.add(loft([(0, 0, 14, 17, 20), (1, 0, 20, 26, 29), (1, 0, 30, 28.5, 31), (0, 0, 42, 25, 28), (0, 0, 54, 23, 26), (0, 0, 66, 21, 24), (0, 0, 78, 14, 16)], 14), pale, bone="body", kind="skin", pattern=blotch, cell=8)
    # The scream
    m.add(ball(9, 13.5, 16, 12, 8), VOID, (21.5, 0, 34), (0, -8, 0), bone="body", kind="void", dirt=0)
    m.add(ball(6, 8, 8, 9, 6), (0.55, 0.05, 0.06), (25.5, 0, 27), bone="jaw", kind="flesh")
    lip = [(27.5 * 1 + (-3.4 if abs(k - 6) > 4 else 0.4), 14.6 * math.sin(math.tau * k / 12), 35 + 17 * math.cos(math.tau * k / 12)) for k in range(13)]
    m.add(limb(lip[3:10], [3.4, 4, 4.4, 4.8, 4.4, 4, 3.4], 7), sore, bone="jaw", kind="flesh")
    m.add(limb(lip[9:] + lip[1:4], [3.4, 3.6, 3.8, 4, 3.8, 3.6, 3.4], 7), sore, bone="body", kind="flesh")
    for y, long in ((-9.5, 8), (-5, 11), (0, 9), (5, 11.5), (9.5, 8)):
        m.add(cone(2.4, long, 4), BONE_PALE, (28.5, y, 50 - abs(y) * 0.5), (180, 0, 0), bone="body", kind="bone", smooth=False)
        m.add(cone(2.3, long * 0.85, 4), BONE_PALE, (28.5, y * 0.92, 19.5 + abs(y) * 0.5), bone="jaw", kind="bone", smooth=False)
    # Eyes pulled long by the weight of the cheeks
    for side in (1, -1):
        m.add(ball(5.4, 5, 8.4, 9, 6), VOID, (19.5, 11.5 * side, 59), (side * 16, 0, side * 22), bone="head", kind="void", dirt=0)
        m.add(ball(3.2, 3.6, 4.2, 8, 5), (1.0, 0.42, 0.04), (22.6, 12 * side, 57.5), (side * 16, 0, side * 22), bone="head", glow=True)
        m.add(limb([(24, 5 * side, 62), (20.5, 12 * side, 69), (13, 18.5 * side, 64)], [2.4, 3.2, 2.2], 6), times(pale, 0.85), bone="head", kind="skin")
        m.add(limb([(24.5, 13 * side, 51), (25, 15 * side, 43), (22, 17.5 * side, 33)], [2, 2.6, 1.6], 6), sore, bone="body", kind="flesh")
    # Thrown back in pain, so that the face looks up at whoever looks down on it
    lean = lambda p: (p[0] - 0.42 * max(0.0, p[2] - 16), p[1], p[2])
    m.verts[start:] = [lean(p) for p in m.verts[start:]]
    for side in (1, -1):
        # Thin arms, fingers spread in terror
        name = "l" if side > 0 else "r"
        shoulder, elbow, hand = (courtiers.flipped(j[k], side) for k in ("shoulder", "elbow", "hand"))
        m.add(limb([shoulder, mix(shoulder, elbow, 0.5), elbow], [6, 4.6, 4.4], 7), pale, bone=f"arm_{name}", kind="skin")
        m.add(limb([elbow, mix(elbow, hand, 0.5), hand], [4.4, 3.8, 4.6], 7), pale, bone=f"fore_{name}", kind="skin")
        m.add(ball(5.4, 5.6, 4.4, 8, 5), pale, hand, bone=f"palm_{name}", kind="skin")
        for dy, dz, long in ((-6, 3, 12), (-2.4, 5.4, 15), (2.4, 5.4, 14), (6, 2, 11)):
            m.add(limb([(hand[0] + 2, hand[1] + dy * 0.6, hand[2] + dz * 0.5), (hand[0] + long * 0.6, hand[1] + dy * 1.3, hand[2] + dz * 1.5), (hand[0] + long, hand[1] + dy * 1.6, hand[2] + dz * 1.4 - 4)], [2.2, 1.9, 0.5], 5), times(pale, 0.8), bone=f"palm_{name}", kind="skin")
    # Cap: wide, lopsided, hanging lower on one side
    tilt = lambda x, y, z: (x * 0.9 - 30 - 0.42 * (z - 70), y, z + 4 - 0.12 * y + 0.40 * x)
    chance = random.Random(6)
    lumps = [chance.uniform(0.92, 1.08) for _ in range(18)]
    verts, faces = loft([(0, 0, 62, 24, 26), (0, 0, 58, 38, 44), (0, 0, 63, 42, 49), (0, 0, 72, 39, 45), (0, 0, 83, 30, 35), (0, 0, 92, 18, 21), (0, 0, 97, 8, 9), (0, 0, 98, 0, 0)], 18)
    verts = [tilt(x * lumps[i % 18], y * lumps[(i * 5) % 18], z - (4 * (i % 2) if 18 <= i < 54 else 0)) for i, (x, y, z) in enumerate(verts)]
    veins = lambda x, y, z, c: times(cap, 0.45) if math.sin(math.atan2(y, x + 6) * 9 + z * 0.12) > 0.82 and z > 62 else gill if z < 58 else None
    m.add((verts, faces), cap, bone="head", kind="flesh", pattern=veins, cell=9, dirt=0.3)
    for i in range(16):
        a = math.tau * i / 16
        m.add(sheet([[tilt(r * math.cos(a), r * math.sin(a), 60), tilt(r * math.cos(a), r * math.sin(a), 53 - 3 * (r > 25))] for r in (16, 26, 36)], 2.2), gill, bone="head", kind="flesh", smooth=False)
    # Boils, ripe ones glowing, and slime from the rim
    for angle, r, z, size, ripe in ((8, 36, 84, 8, False), (62, 33, 87, 7, True), (118, 38, 82, 8.5, False), (175, 30, 89, 7, True), (228, 37, 83, 8, False), (290, 33, 87, 7.5, True), (330, 42, 77, 6, False), (30, 12, 99, 8, False), (205, 13, 98, 6, False)):
        a = math.radians(angle)
        x, y, h = tilt(r * 0.84 * math.cos(a), r * 0.93 * math.sin(a), z - 1.5)
        m.add(ball(size, size, size * 0.7, 8, 5), gill, (x, y, h - 1), bone="head", kind="skin", dirt=0)
        if ripe:
            m.add(ball(size * 0.55, size * 0.55, size * 0.5, 7, 5), (1.0, 0.34, 0.05), (x, y, h + size * 0.42), bone="head", glow=True)
    for angle, long in ((-52, 16), (-20, 11), (24, 19), (58, 12), (110, 15), (-104, 18), (165, 14)):
        a = math.radians(angle)
        top = tilt(39 * math.cos(a), 45 * math.sin(a), 61)
        m.add(limb([top, (top[0], top[1], top[2] - long * 0.6), (top[0], top[1], top[2] - long)], [3, 1.8, 2.6], 6), times(cap, 0.9), bone="head", kind="flesh", dirt=0)
    m.blood((25, 0, 22), 14, 1.0)
    m.blood((24, 0, 12), 13, 1.0)
    m.blood((8, 13, 50), 7, 0.8)
    m.blood((8, -13, 50), 7, 0.8)


# Id: (builder, rig used by animations.py). Those of the Red Courtyard are added below, from courtiers.py.
CHARACTERS = {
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


# Id: (builder, rig in animations.py, height in the game from the soles to the top of the head, the same in its own units,
# largest painted face in its own units).
FIGURES = {
    "HollowGrandfather": (hollow_grandfather, "oak", 396, 300, 21.0),
    "HangedMan": (hanged_man, "limp", 110, 104, 14.0),
    "Slime": (blood_slime, "gore", 82, 78, 9.5),
    "ThornWolf": (thorn_wolf, "bramble", 104.5, 92, 9.5),
    "SporeShroom": (spore_shroom, "shroom", 93.5, 92, 9.5),
}

# The standard since the Red Ford, see sculpted.py. Id: (builder, rig in animations.py, height in the game, triangles, texels per side
# of its textures, size of the finest form that is sculpted, in cm).
SCULPTED = {
    "Drowned": (brood.drowned, "drowned", 137, 17000, 1024, 0.42),
    "Broodling": (brood.broodling, "broodling", 50, 9000, 512, 0.24),
    "Broodmother": (broodmother.broodmother, "broodmother", 363, 39500, 1024, 0.95),
    # He stood here before, and his visual is borrowed by the Oathbroken and the Straggler of Enemies.json
    "CursedKnight": (oathbound.oathbroken, "oathbound", 137.5, 19500, 1024, 0.40),
    "BroodEgg": (brood.brood_egg, "egg", 66, 9000, 512, 0.36),
    "Hangman": (gallows_folk.hangman, "hangman", 148, 19500, 1024, 0.40),
    "CrowSwarm": (gallows_folk.crow_swarm, "flock", 150, 9800, 1024, 0.50),
    "Gatekeeper": (gatekeeper.gatekeeper, "gatekeeper", 475, 39500, 1024, 1.25),
    "BloodWeaver": (seraphine.blood_weaver, "weaver", 378, 39500, 2048, 0.95),
    "SpoolPuppet": (weaver_folk.spool_puppet, "puppet", 148, 18500, 1024, 0.40),
    "BoneNeedle": (weaver_folk.bone_needle, "needle", 200, 1800, 512, 0.50),
    # The mini bosses of the open land
    "Bellringer": (wanderer_folk.bellringer, "bellringer", 206, 19800, 1024, 0.60),
    "TaxCollector": (wanderer_folk.tax_collector, "taxcollector", 172, 19700, 1024, 0.46),
    "Newlyweds": (wanderer_folk.bride, "bride", 152, 19700, 1024, 0.42),
    "NewlywedGroom": (wanderer_folk.groom, "groom", 180, 19500, 1024, 0.44),
    "Coffin": (wanderer_folk.coffin, "coffin", 46, 6500, 512, 0.60),
    "OpenGrave": (wanderer_folk.open_grave, "needle", 71, 5500, 512, 1.0),
    "Strongbox": (wanderer_folk.thrown_box, "needle", 30, 1800, 256, 0.34),
    "Lamplighter": (wanderers_two.lamplighter, "lamplighter", 236, 19800, 1024, 0.56),
    "Choir": (wanderers_two.choir, "choir", 208, 19800, 1024, 0.54),
    "Huntsman": (wanderers_two.huntsman, "huntsman", 234, 19800, 1024, 0.56),
    "LampPost": (wanderers_two.lamp_post, "needle", 176, 3600, 512, 0.56),
    "JawTrap": (wanderers_two.jaw_trap, "jawtrap", 18, 2600, 512, 0.40),
    # The first enemies, rebuilt
    "CryptArcher": (gravefolk.grave_archer, "bowman", 110, 19500, 1024, 0.34),
    "CarrionHound": (gravefolk.carrion_hound, "hound", 104.5, 14000, 1024, 0.40),
    "OathKnightVeteran": (oathranks.veteran, "sergeant", 154, 19800, 1024, 0.42),
    "OathKnightCaptain": (oathranks.captain, "commander", 181.5, 19800, 1024, 0.56),
    "IronRevenant": (revenant.malgrave, "lord", 264, 39500, 1024, 0.85),
    "HollowGrandfather": (grandfather.hollow_grandfather, "oak", 396, 39500, 1024, 1.25),
    "HangedMan": (blackwood_folk.hanged_man, "limp", 110, 9000, 512, 0.42),
    "Slime": (blackwood_folk.blood_slime, "gore", 82, 14000, 1024, 0.42),
    "ThornWolf": (blackwood_folk.thorn_wolf, "bramble", 104.5, 14000, 1024, 0.38),
    "SporeShroom": (blackwood_folk.spore_shroom, "shroom", 93.5, 14000, 1024, 0.36),
    # The players
    "Mage": (heroes.mage, "hero_mage", 142, 24500, 1024, 0.32),
    "Warrior": (heroes.warrior, "hero_warrior", 147, 24500, 1024, 0.32),
    "Guardian": (heroes.guardian, "hero_guardian", 150, 24500, 1024, 0.32),
    "Assassin": (heroes.assassin, "hero_assassin", 143, 24500, 1024, 0.32),
    "Reaper": (heroes_reaper.reaper, "hero_reaper", 148, 24500, 2048, 0.32),
    "Summoner": (heroes_summoner.summoner, "hero_summoner", 136, 24500, 2048, 0.32),
    "Ranger": (heroes_ranger.ranger, "hero_ranger", 150, 25500, 2048, 0.32),
    "Alchemist": (heroes_alchemist.alchemist, "hero_alchemist", 140, 25500, 2048, 0.32),
}

CHARACTERS.update({name: (builder, rig) for name, (builder, rig, *_) in {**FIGURES, **courtiers.COURTIERS}.items() if name not in SCULPTED})
# build_all.py knows nothing of textures. build_characters.py exports these.


def sculpture(name):
    """What sculpt.py needs: the cages, and how finely to work them."""
    builder, _, _, triangles, texels, finest = SCULPTED[name]
    figure = Sculpted(name)
    builder(figure)
    return figure, triangles, texels, finest


def build(name):
    """Finished model and its rig. Uses the finest painting that stays within the triangle budget."""
    if name in SCULPTED:
        figure = sculpture(name)[0]
        figure.load()
        figure.validate()
        return figure, SCULPTED[name][1]
    if name in courtiers.COURTIERS:
        return courtiers.build(name)
    if name in FIGURES:
        builder, rig, height, own, cell = FIGURES[name]
        figure = Figure(name)
        builder(figure)
        figure.finish(height / own)
        figure.paint(cell * height / own, seed=len(name))
        figure.outline(height * 0.006 + 0.4 if height < 200 else 1.7)
        figure.validate()
        return figure, rig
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
