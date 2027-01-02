"""The Gallows Gate's building kit in plain Python (no bpy): gallows of every kind, siege engines, what an army leaves behind,
broken masonry, the gatehouse and its keeper. Continues kit.py, kit_forest.py and kit_river.py, and uses their materials first.

Centimetres, Z up, +X is up the screen. Props stand on their origin and face the camera (-X) unless noted. What hangs is
marked in Part.sway, as kit_ground.hang() does it for the trees of the forest, so that the storm can swing it.
"""

import math
import random

import built_camp as camp
import built_parts as built
import deadkit
import growth
import kit
import kit_forest as forest
import kit_river as river
import rpg_mesh as shapes
from kit import IRON, OLD_WOOD, Part, bone_stick, skull, stone
from built_parts import cut, round_ as turned
from kit_forest import limb

kit.TILE.update({"rutted_mud": 430, "rusted_iron": 190, "scorched_wood": 170})

ROPE, SWING = (0.85, 0.72, 0.55), 260.0  # As in kit_ground.py
WEATHERED, LEATHER = (0.8, 0.72, 0.7), (0.42, 0.24, 0.2)
CAME, HELD = 0, 1  # Whose banner: the army that came, or the castle's
RAGS = ((0.7, 0.56, 0.5), (0.5, 0.5, 0.6), (0.78, 0.68, 0.56), (0.56, 0.4, 0.38), (0.42, 0.46, 0.56))


# Building blocks

def swing(part, first, top):
    """Everything from this face on hangs from the height top."""
    marks = part.__dict__.setdefault("sway", {})
    for i in range(first, len(part.faces)):
        marks[i] = [min(1.0, max(0.0, (top - part.verts[k][2]) / SWING)) for k in part.faces[i]]


def beam(part, a, b, size, tint=OLD_WOOD, material="wood_planks", flat=1.0, bevel=0.06):
    """A squared timber from a to b with the grain along it, its edges worn and its ends uneven. flat makes it a plank."""
    fresh = material == "wood_planks"
    built.timber(part, a, b, size, None, built.wood_tone(tint) if fresh else tint, flat, built.TIMBER if fresh else material, steps=2 if flat == 1 and math.dist(a, b) < 260 else 0)


def iron_band(part, a, b, t, size, high=8):
    """A strap with rivets around a beam from a to b, at t from 0 to 1."""
    built.strap(part, a, b, t, size, high)


def chain(part, a, b, sag=0.0, size=9.0, tint=IRON, material="iron", loose=False):
    """Links between two points. loose ones swing from the higher end."""
    first = len(part.faces)
    growth.links(part, a, b, growth.own_rng(a, b), size * 2.7, tint, sag, size * 0.25, material)
    if loose:
        swing(part, first, max(a[2], b[2]))


def hang_one(part, seed, at, rope=80, yaw=0.0, far=False, crowd=False):
    """One of the hundreds. far ones have a tenth of the corners, and those in a crowd two thirds. Most of them came with an army."""
    first = len(part.faces)
    forest.merge(part, forest.hanged(seed, rope, (3, 0, 1, 3, 0, 2, 1)[seed % 7], deadkit.FAR if far else deadkit.HEAP if crowd else deadkit.NEAR), at, yaw)
    swing(part, first, at[2])


def foot_stones(part, rng, at=(0, 0), count=6, reach=30):
    for i in range(count):
        a = math.tau * i / count + rng.uniform(-0.3, 0.3)
        x, y, size = at[0] + math.cos(a) * reach, at[1] + math.sin(a) * reach, (rng.uniform(13, 19) * 1.7, rng.uniform(12, 16) * 1.7, rng.uniform(9, 13) * 1.5)
        built.block(part, size, (x, y, 4), (rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(0, 360)), growth.own_rng((x, y, 4), size), built.ABBEY, 3, False, foot=False)


def flag(part, army, at, width, height, rng, columns=6, rows=8, wave=9.0):
    """Painted cloth that hangs from `at`, the middle of its upper edge, in front of whatever carries it."""
    first, phase = len(part.faces), rng.uniform(0, 6)
    point = lambda i, j: (at[0] - 3 - wave * (0.4 + 0.6 * math.sin(i * 1.25 + j * 0.5 + phase)) * (j / rows) ** 0.7, at[1] - width / 2 + width * i / columns + 5 * math.sin(j * 0.8 + phase) * j / rows, at[2] - height * j / rows)
    for i in range(columns):
        for j in range(rows):
            quad = [point(i + a, j + b) for a, b in ((0, 1), (1, 1), (1, 0), (0, 0))]
            uvs = [(army * 0.5 + (i + a) / columns * 0.5, 1 - (j + b) / rows) for a, b in ((0, 1), (1, 1), (1, 0), (0, 0))]
            light = 0.86 + 0.24 * math.sin(i * 1.25 + j * 0.5 + phase + 1)
            # Left to right is +Y, and the face has to look down the screen
            part.face(quad[::-1], uvs[::-1], "banner_cloth", [(light,) * 3] * 4)
    swing(part, first, at[2])


# Gallows

def gallows_arm(seed, height=430, far=False):
    """One post, one arm towards the right (+Y), one man."""
    p, rng = Part(f"GallowsArm{seed}"), random.Random(seed + 2100)
    lean = rng.uniform(-9, 9)
    beam(p, (0, 0, -20), (lean, 0, height), 24)
    beam(p, (lean, -34, height - 8), (lean, 158, height + rng.uniform(-10, 6)), 20)
    beam(p, (lean, 4, height - 96), (lean, 88, height - 12), 14)
    hang_one(p, seed * 7 + 1, (lean, 132, height - 16), 50 + 20 * (seed % 3), rng.uniform(-25, 25), far)
    for t in (0.34, 0.66, 0.9):
        iron_band(p, (0, 0, -20), (lean, 0, height), t, 24)
    iron_band(p, (lean, -34, height - 8), (lean, 158, height - 2), 0.82, 20)
    foot_stones(p, rng)
    return p


def gallows_triple(seed, height=470, radius=190, far=False):
    """Three posts and three beams between them, the kind that is built when there are many."""
    p, rng = Part(f"GallowsTriple{seed}"), random.Random(seed + 2120)
    posts = [(math.cos(math.tau * i / 3) * radius, math.sin(math.tau * i / 3) * radius) for i in range(3)]
    for x, y in posts:
        beam(p, (x * 1.06, y * 1.06, -30), (x * 0.97, y * 0.97, height + 30), 26)
        iron_band(p, (x * 1.06, y * 1.06, -30), (x * 0.97, y * 0.97, height + 30), 0.88, 26)
        foot_stones(p, rng, (x, y), 5, 27)
    for i in range(3):
        a, b = posts[i], posts[(i + 1) % 3]
        out = lambda t: a[0] + (b[0] - a[0]) * t, lambda t: a[1] + (b[1] - a[1]) * t
        beam(p, (out[0](-0.12), out[1](-0.12), height), (out[0](1.12), out[1](1.12), height + rng.uniform(-5, 5)), 22)
        count = 2 if i != 1 else 3
        for k in range(count):
            t = (k + 0.8 + rng.uniform(-0.1, 0.1)) / (count + 0.6)
            hang_one(p, seed * 11 + i * 3 + k, (out[0](t), out[1](t), height - 12), 40 + 26 * ((i + k * 2 + seed) % 4), rng.uniform(-35, 35), far or i == 0, True)
    return p


def gallows_line(seed, width=760, height=420):
    """A long beam on three posts for eight, seen from afar."""
    p, rng = Part(f"GallowsLine{seed}"), random.Random(seed + 2140)
    for y in (-width / 2, 0, width / 2):
        beam(p, (0, y, -40), (rng.uniform(-8, 8), y, height + 26), 25)
        for side in (-1, 1):
            if abs(y + side * 70) <= width / 2:
                beam(p, (0, y, height - 76), (0, y + side * 70, height - 8), 13)
    for a, b in ((-width / 2 - 46, 4), (-4, width / 2 + 46)):
        beam(p, (0, a, height + rng.uniform(-5, 5)), (0, b, height + rng.uniform(-5, 5)), 23)
    for k in range(8):
        if (k * 5 + seed) % 9 != 4:
            hang_one(p, seed * 13 + k, (0, -width / 2 + width * (k + 0.5) / 8 + rng.uniform(-14, 14), height - 10), 34 + 30 * ((k * 3 + seed) % 4), rng.uniform(-40, 40), True)
    return p


def gallows_mast(seed, height=600, radius=185, far=False):
    """A wheel on a mast, from which they hang in a ring. It still turns a little."""
    p, rng = Part(f"GallowsMast{seed}"), random.Random(seed + 2160)
    beam(p, (0, 0, -30), (0, 0, height + 46), 34)
    for a in range(0, 360, 90):
        c, s = math.cos(math.radians(a + 20)), math.sin(math.radians(a + 20))
        beam(p, (c * 92, s * 92, -6), (c * 10, s * 10, 128), 17)
    for i in range(12):
        a, b = math.tau * i / 12, math.tau * (i + 1) / 12
        beam(p, (math.cos(a) * radius, math.sin(a) * radius, height), (math.cos(b) * radius, math.sin(b) * radius, height), 17)
    for i in range(6):
        a = math.tau * i / 6 + 0.26
        beam(p, (math.cos(a) * 12, math.sin(a) * 12, height + 2), (math.cos(a) * radius, math.sin(a) * radius, height + 2), 13)
        beam(p, (math.cos(a) * 14, math.sin(a) * 14, height - 92), (math.cos(a) * radius * 0.6, math.sin(a) * radius * 0.6, height - 5), 9)
        hang_one(p, seed * 17 + i, (math.cos(a) * (radius - 4), math.sin(a) * (radius - 4), height - 8), 44 + 30 * ((i * 2 + seed) % 3), rng.uniform(-40, 40), far or math.cos(a) > 0.2, True)
    for i in range(12):
        a = math.tau * i / 12
        turned(p, shapes.tube([(math.cos(a) * radius, math.sin(a) * radius, height + 6), (math.cos(a) * (radius + 9), math.sin(a) * (radius + 9), height + 44)], [4, 0], 7), "iron", tint=IRON)
    skull(p, (0, 0, height + 44), 1.5, rng.uniform(-15, 15), 6)
    foot_stones(p, rng, count=8, reach=56)
    return p


def scaffold():
    """The first gallows of the hill, with a floor that opens, and a block for those of better family. Steps lead down the screen."""
    p, rng = Part("Scaffold"), random.Random(2180)
    wide, deep, top = 520, 260, 118
    for x in (-deep / 2 + 14, 0, deep / 2 - 14):
        for y in (-wide / 2 + 16, -wide / 6, wide / 6, wide / 2 - 16):
            beam(p, (x, y, -20), (x, y, top - 6), 20)
    for y0, y1 in ((-wide / 2, -wide / 6), (-wide / 6, wide / 6), (wide / 6, wide / 2)):
        beam(p, (-deep / 2 + 6, y0 + 12, 8), (-deep / 2 + 6, y1 - 12, top - 14), 11, tint=WEATHERED)
    for i in range(20):
        y = -wide / 2 + wide * (i + 0.5) / 20
        if i in (9, 10):
            # The trap hangs open
            cut(p, (82, wide / 20 - 2, 7), "wood_planks", (-26, y, top - 40), (0, 76, 0), tint=OLD_WOOD)
            cut(p, (86, wide / 20 - 2, 8), "wood_planks", (86, y, top), tint=WEATHERED)
            continue
        board(p, deep + rng.uniform(-12, 16), wide / 20 - 2, "wood_planks", (rng.uniform(-5, 5), y, top + rng.uniform(-1.5, 1.5)), (0, 0, 90 + rng.uniform(-1, 1)), tint=tuple(c * rng.uniform(0.84, 1.1) for c in WEATHERED))
    for i in range(4):
        cut(p, (34, 128, 12), "wood_planks", (-deep / 2 - 104 + i * 30, -170, 18 + i * 28), tint=WEATHERED)
    for side in (-1, 1):
        beam(p, (-deep / 2 - 124, -170 + side * 66, 2), (-deep / 2 + 4, -170 + side * 66, top + 2), 15)
    for y in (-150, 230):
        beam(p, (52, y, top), (52, y, top + 330), 25)
        beam(p, (52, y, top + 236), (52, y + (84 if y < 0 else -84), top + 322), 14)
    beam(p, (52, -196, top + 330), (52, 276, top + 334), 24)
    for i, y in enumerate((-84, 4, 92, 172)):
        hang_one(p, 31 + i, (52, y, top + 318), (38, 118, 52, 30)[i], rng.uniform(-22, 22), crowd=True)
    # The block and the axe in it
    turned(p, shapes.cylinder(31, 48, 29, 15), "bark_dead", (-64, 196, top + 3))
    beam(p, (-64, 204, top + 52), (-26, 250, top + 168), 7)
    cut(p, (7, 52, 38), "iron", (-66, 200, top + 60), (38, 0, 20), tint=(0.5, 0.5, 0.56))
    forest.severed_head(p, (-112, 168, top + 3), rng, 1.0, 20, 50)
    forest.severed_head(p, (-96, 226, top + 3), rng, 1.0, -30, -20)
    growth.lump(p, (-72, 190, top + 5), (28, 34, 5), rng, tint=(0.5, 0.4, 0.42))
    for i in range(5):
        y = 140 + i * 24
        turned(p, shapes.tube([(-deep / 2 - 9, y, top - 2), (-deep / 2 - 12, y + 2, top - rng.uniform(30, 90))], [2.2, 0.9], 7), "flesh", tint=(0.35, 0.24, 0.26), smooth=True)
    return p


def board(part, length, width, material, at, rot=(0, 0, 0), tint=(1, 1, 1), thick=9):
    """Lies along Y before it is turned, with the grain along it."""
    cut(part, (width, length, thick), material, at, rot, tint)


# Siege engines

def catapult(seed, state="whole"):
    """A mangonel that throws up the screen (+X), 340 long. state is whole, loaded or broken. About 230 high."""
    p, rng = Part(f"Catapult{state.title()}{seed}"), random.Random(seed + 2200)
    broken = state == "broken"
    tint = WEATHERED if seed % 2 else OLD_WOOD
    for side in (-1, 1):
        beam(p, (-170, side * 68, 52), (170, side * 68, 52), 26, tint)
        beam(p, (-30, side * 68, 56), (40, side * 62, 218), 22, tint)
        iron_band(p, (-30, side * 68, 56), (40, side * 62, 218), 0.8, 22)
        for t in (0.08, 0.5, 0.92):
            iron_band(p, (-170, side * 68, 52), (170, side * 68, 52), t, 26)
        beam(p, (120, side * 68, 56), (44, side * 62, 210), 17, tint)
        for x in (-116, 118):
            if not (broken and x > 0 and side < 0):
                camp.wagon_wheel(p, (x, side * 98, 46), 46, (0, rng.uniform(0, 30), 0), tint, missing=rng.choice((0, 0, 1)))
    for x in (-160, -88, 30, 160):
        beam(p, (x, -96, 48), (x, 96, 48), 18, tint)
    beam(p, (42, -84, 214), (42, 84, 214), 28, tint)
    turned(p, shapes.lathe([(0, -56), (22, -56), (24, 0), (22, 56), (0, 56)], 14), "tent_cloth", (24, 0, 214), (90, 0, 0), tint=LEATHER)
    # The bundle of ropes that gives the strength
    rows = [(0, -90)]
    for k in range(37):
        y = -88 + 176 * k / 36
        rows.append((15.5 + 8 * abs(y / 88) ** 1.6 + (1.5 if k % 2 else -0.9), y))
    turned(p, shapes.lathe(rows + [(0, 90)], 12), "tent_cloth", (-34, 0, 62), (90, 0, 0), tint=ROPE, smooth=True)
    for side in (-1, 1):
        turned(p, shapes.lathe([(0, -5), (28, -5), (30.5, -3), (30.5, 3), (28, 5), (21, 5), (19, 3), (9, 3), (8, 9), (0, 10)], 20), "iron", (-34, side * 94, 62), (-90 * side, 0, 0), tint=IRON)
        for k in range(8):
            built.rivet(p, (-34 + math.cos(math.tau * k / 8) * 25, side * 99, 62 + math.sin(math.tau * k / 8) * 25), (0, side, 0), 2.6)
    if broken:
        beam(p, (-34, 0, 62), (-4, 10, 150), 21, tint)
        beam(p, (-210, 120, 12), (-60, 190, 16), 20, tint)
        turned(p, shapes.lathe([(0, 0), (30, 4), (40, 20), (34, 22), (0, 9)], 15), "wood_planks", (-226, 112, 10), (30, 20, 0), tint=tint)
    else:
        down = state == "loaded"
        tip = (-196, 0, 92) if down else (18, 0, 330)
        beam(p, (-34, 0, 62), tip, 23, tint)
        for t in (0.3, 0.62, 0.9):
            iron_band(p, (-34, 0, 62), tip, t, 23)
        turned(p, shapes.lathe([(0, 0), (30, 4), (42, 24), (36, 26), (0, 10)], 15), "wood_planks", (tip[0] - (22 if down else 0), 0, tip[2] + (4 if down else 0)), (0, 0 if down else -78, 0), tint=tint)
        if down:
            # They had run out of stones
            for i, (x, y) in enumerate(((-12, -12), (6, 14), (-20, 12), (-4, 0))):
                forest.severed_head(p, (tip[0] - 18 + x, y, tip[2] + (18 if i < 3 else 36)), rng, 0.95, rng.uniform(-50, 50), rng.uniform(-20, 30))
            built.rope(p, (tip[0], 0, tip[2]), (-166, 0, 60), 0, 2.3)
        else:
            built.rope(p, (-20, 0, 130), (-160, 0, 62), 24, 2.3)
    turned(p, shapes.lathe([(0, -70), (10, -70), (10, -46), (15, -44), (15, 44), (10, 46), (10, 70), (0, 70)], 12), "wood_planks", (-160, 0, 66), (90, 0, 0), tint=tint)
    for side in (-1, 1):
        beam(p, (-196, side * 78, 60), (-126, side * 78, 72), 8, tint)
    return p


def trebuchet(seed=1, burnt=False):
    """The great one: as high as the wall it was built for. Throws up the screen. Its last load never left the sling."""
    p, rng = Part(f"Trebuchet{seed}"), random.Random(seed + 2220)
    wood, tint = ("scorched_wood", (1, 1, 1)) if burnt else ("wood_planks", OLD_WOOD)
    timber = lambda a, b, size, flat=1.0: beam(p, a, b, size, tint, wood, flat)
    axle = 440
    for side in (-1, 1):
        y = side * 104
        timber((-290, y, 18), (290, y, 18), 34)
        timber((-210, y * 1.1, 22), (0, y * 0.82, axle + 24), 30)
        timber((210, y * 1.1, 22), (0, y * 0.82, axle + 24), 30)
        timber((0, y * 1.02, 24), (0, y * 0.82, axle), 24)
        for z, reach in ((130, 148), (262, 86)):
            timber((-reach, y * 1.02, z), (reach, y * 1.02, z), 17)
        timber((-20, side * 290, 8), (-4, y * 0.92, 300), 19)
    for x in (-280, -140, 140, 280):
        timber((x, -150, 14), (x, 150, 14), 24)
    turned(p, shapes.cylinder(17, 236, 17, 14), "iron", (0, 118, axle), (90, 0, 0), tint=IRON)
    # The arm: its short end with the weight has come down in front
    low, high = (122, 0, axle - 178), (-330, 0, axle + 420)
    timber(low, (0, 0, axle), 44)
    timber((8, 0, axle - 10), high, 32)
    for t in (0.15, 0.4, 0.65, 0.88):
        at = tuple(a + (b - a) * t for a, b in zip((0, 0, axle), high))
        built.strap(p, (0, 0, axle), high, t, 34, 13, rng=rng)
    for t in (0.27, 0.52, 0.76):
        built.wound(p, tuple(a + (b - a) * t for a, b in zip((0, 0, axle), high)), 19, shapes._sub(high, (0, 0, axle)), rng, 4, 2.4, sides=8)
    first = len(p.faces)
    for side in (-1, 1):
        timber((low[0], side * 30, low[2] + 16), (low[0], side * 42, low[2] - 66), 12)
    built.planked(p, (148, 128, 112), (low[0], 0, low[2] - 116), rng, tint if burnt else built.OAK, 26, wood if burnt else built.TIMBER)
    for z in (-76, -156):
        cut(p, (154, 134, 13), "rusted_iron", (low[0], 0, low[2] + z))
    for i in range(9):
        built.block(p, (40, 44, 32), (low[0] + rng.uniform(-50, 50), rng.uniform(-42, 42), low[2] - 58 + rng.uniform(-4, 9)), (rng.uniform(-20, 20), rng.uniform(-20, 20), rng.uniform(0, 90)), rng, built.CASTLE, 3, False)
    swing(p, first, low[2] + 120)
    for i in range(2):
        hang_one(p, seed * 5 + 60 + i, (high[0] + 6 + 60 * i, 0, high[2] - 6 - 80 * i), 130 - 70 * i, rng.uniform(-30, 30))
    return p


TOWER = {"wide": 270, "levels": (0, 190, 370, 540), "flames": ((-60, -70, 372, 250), (-30, 80, 372, 230), (-70, 50, 545, 270), (-150, 30, 196, 190), (-165, -70, 62, 130))}


def siege_tower():
    """Four floors on wheels, hung with wet hides that did not help. The upper half is burning: TOWER says where (x, y, z, size).
    It was meant to go up the screen, and its bridge hangs open at the top."""
    p, rng = Part("SiegeTower"), random.Random(2240)
    half, levels = TOWER["wide"] / 2, TOWER["levels"]
    lean = lambda x, y, z: (x * (1 - z / 3400), y * (1 - z / 3400) + z * 0.035, z)
    for i, z0 in enumerate(levels):
        z1 = levels[i + 1] if i < 3 else 690
        burnt = i >= 1
        wood, tint = ("scorched_wood", (1, 1, 1)) if burnt else ("wood_planks", OLD_WOOD)
        for sx in (-1, 1):
            for sy in (-1, 1):
                top = z1 if i < 3 else z1 * rng.uniform(0.84, 1.03)
                beam(p, lean(sx * half, sy * half, z0 + (34 if not i else 0)), lean(sx * half, sy * half, top), 27, tint, wood)
        for a, b in (((-1, -1), (-1, 1)), ((-1, 1), (1, 1)), ((1, 1), (1, -1)), ((1, -1), (-1, -1))):
            z = z0 + (44 if not i else 0)
            beam(p, lean(a[0] * half, a[1] * half, z), lean(b[0] * half, b[1] * half, z), 24, tint, wood)
            if i < 3 and a[0] == -1 or i == 0:
                beam(p, lean(a[0] * half, a[1] * half, z + 14), lean(b[0] * half, b[1] * half, z1 - 12), 13, tint, wood)
        for k in range(9):
            if not burnt or rng.random() < 0.72 - 0.12 * i:
                y = -half + 2 * half * (k + 0.5) / 9
                board(p, 2 * half + 14, 2 * half / 9 - 2, wood, lean(0, y, z0 + (48 if not i else 8)), (rng.uniform(-2, 2) * i, 0, 90), tint=tint)
        # Boards and hides on the side that looks at us, with more and more missing
        for k in range(8):
            if rng.random() < (0.95, 0.72, 0.56, 0.3)[i]:
                y = -half + 2 * half * (k + 0.5) / 8
                low, high = z0 + (60 if not i else 14), z1 - rng.uniform(14, 90)
                beam(p, lean(-half - 12, y, low), lean(-half - 12, y, high), 2 * half / 8 - 3, tint, wood, flat=0.24)
    for sign, y, z, w, h, burn in ((-1, -72, 366, 120, 150, 0.5), (-1, 66, 196, 128, 130, 0.2), (-1, 70, 540, 110, 130, 0.7), (-1, -84, 190, 104, 116, 0.25)):
        q = lambda dy, dz: lean(-half - 24, y + dy, z + dz)
        first = len(p.faces)
        forest.sheet(p, [q(-w / 2, 0), q(w / 2, 4), q(w / 2 - 8, -h), q(-w / 2 + 6, -h + 12)], rng, 5, 5, 8, 0.1 + burn * 0.3, LEATHER, 20, burn)
        swing(p, first, z + 40)
    for side in (-1, 1):
        for x in (-96, 0, 96):
            camp.wagon_wheel(p, (x, side * (half + 30), 46), 48, (0, rng.uniform(0, 30), 0), OLD_WOOD)
    for x in (-1, 1):
        beam(p, lean(-half - 30, -30 + x * 24 - 50, 2), lean(-half - 14, -30 + x * 24 - 50, 372), 9, WEATHERED)
    for k in range(11):
        z = 24 + k * 32
        beam(p, lean(-half - 29 + z * 0.04, -108, z), lean(-half - 29 + z * 0.04, -52, z), 6, WEATHERED)
    # The bridge at the top, half down
    for k in range(5):
        beam(p, lean(half, -84 + k * 42, 548), lean(half + 150, -84 + k * 42, 640), 38, (1, 1, 1), "scorched_wood", flat=0.22)
    forest.corpse_into(p, lean(-half - 20, 40, 420), rng, 190, drape=True)
    return p


def wagon(seed, state="covered"):
    """A supply wagon along Y, 300 long. covered has a torn canvas on hoops, open is loaded with the dead."""
    p, rng = Part(f"Wagon{state.title()}{seed}"), random.Random(seed + 2260)
    for i in range(6):
        board(p, 290, 22, "wood_planks", (-58 + i * 23, 0, 74), (0, 0, 0), tint=WEATHERED)
    for x in (-72, 72):
        for z in (92, 116):
            board(p, 290 if x > 0 or z < 100 else 210, 20, "wood_planks", (x, 0 if x > 0 or z < 100 else -38, z), (0, 90, 0), tint=OLD_WOOD)
        for y in (-136, -46, 46, 136):
            beam(p, (x * 1.06, y, 60), (x * 1.1, y, 130), 10)
        for y in (-92, 92):
            if not (seed % 3 == 2 and x < 0 and y > 0):
                camp.wagon_wheel(p, (x * 1.34, y, 50), 50, (0, rng.uniform(0, 30), 90), OLD_WOOD, missing=rng.choice((0, 0, 2)))
    for y in (-92, 92):
        beam(p, (-98, y, 50), (98, y, 50), 13)
    for x in (-26, 26):
        beam(p, (x, -140, 62), (x * 0.7, -300, 14), 10)
    if state == "covered":
        arc = lambda y, a, r=1.0: (-math.cos(a) * 74 * r, y, 118 + math.sin(a) * 104 * r)
        hoops, parts = (-132, -66, 0, 66, 132), 7
        for y in hoops:
            turned(p, shapes.tube([arc(y, math.pi * k / 8) for k in range(9)], [3.4] * 9, 7), "wood_planks", tint=OLD_WOOD)
        size, tint = kit.TILE["built_canvas"], camp.LINEN[seed % 4]
        gaps, fray, long = growth.noise(rng, 46), growth.noise(rng, 10), hoops[-1] - hoops[0] + 34

        def canvas(u, v):
            """Stretched over the hoops, hollow between them, torn where it was pulled, loose along its lower edges."""
            y, a = hoops[0] - 17 + long * u, math.pi * (0.5 + (v - 0.5) * 1.14)
            span = (y - hoops[0]) / 66
            hollow = math.sin(math.pi * (span % 1)) ** 2 if 0 <= span <= 4 else 0.0
            low = abs(v - 0.5) * 2
            fold = math.sin(u * 46 + 2 * math.sin(v * 7)) * (0.25 + low ** 3)
            x, _, z = arc(y, a, 1.075 - 0.1 * hollow * (1 - 0.5 * low) + 0.012 * fold)
            spot = (y, v * 300, 0)
            left = (0.98 - gaps(spot) - 0.2 * fray(spot) - 0.5 * math.exp(-((u - 0.62) / 0.1) ** 2 - ((v - 0.35) / 0.16) ** 2)) * 30
            left = min(left, (1 - low) * 190 + 6 - 15 * (0.5 + gaps((y * 2, 9, v * 50))) - 3 * fray(spot), min(u, 1 - u) * long + 5 + 5 * fray((v * 300, 0, 0)))
            dark = growth.clamp(0.3 + left / 14, 0.2, 1) * (0.62 + 0.4 * math.sin(math.pi * v)) * (0.96 + 0.05 * fold) * (1.1 - 0.34 * hollow)
            return (x, y, z), left, dark, (v * 300 / size, y / size + seed * 0.3)

        growth.torn_sheet(p, canvas, 14, 20, "built_canvas", tint)
        for y in (hoops[0], hoops[-1]):
            for k in (1, 7):
                built.wound(p, arc(y, math.pi * k / 8), 4.6, shapes._sub(arc(y, math.pi * (k + 1) / 8), arc(y, math.pi * (k - 1) / 8)), rng, 2, 1.5, sides=6)
        forest.merge(p, kit.barrel(), (-34, 96, 78), 20)
        forest.merge(p, kit.crate(), (20, 92, 78), 8)
    else:
        for i, (x, y, z, yaw) in enumerate(((0, -60, 78, 80), (-14, 50, 78, 262), (20, 0, 100, 96), (-10, -20, 122, 276))):
            forest.corpse_into(p, (x, y, z), rng, yaw + rng.uniform(-9, 9), lost=(("footL",), ("handR",), (), ("handL", "footR"))[i], head=i != 1, narrow=i < 2)
        deadkit.arm(p, (-78, 20, 116), (-98, 26, 100), (-102, 30, 70), 1)
    return p


def ram():
    """A ram under a roof of hides, 420 long, which got as far as the gate. Points up the screen."""
    p, rng = Part("Ram"), random.Random(2280)
    for x in (-180, 0, 180):
        for side in (-1, 1):
            beam(p, (x, side * 84, 24), (x, side * 70, 176), 20)
            beam(p, (x, side * 96, 160), (x, 0, 262), 17)
        beam(p, (x, -84, 34), (x, 84, 34), 17)
    for side in (-1, 1):
        beam(p, (-204, side * 84, 30), (204, side * 84, 30), 22)
        for x in (-120, 120):
            camp.wagon_wheel(p, (x, side * 108, 44), 44, (0, rng.uniform(0, 30), 0))
        for i in range(8):
            if rng.random() < 0.74:
                x = -196 + i * 56
                beam(p, (x, side * 118, 150), (x, side * 2, 272), 50, OLD_WOOD, "scorched_wood" if i in (1, 2, 5) else "wood_planks", flat=0.14)
                if side < 0:
                    arrow(p, (x + 8, side * 62, 212), -rng.uniform(20, 50), rng.uniform(60, 120), 50)
    beam(p, (-214, 0, 268), (214, 0, 268), 18)
    for x0, x1, side in ((-190, -60, -1), (20, 190, -1)):
        first = len(p.faces)
        forest.sheet(p, [(x0, 0, 282), (x1, 0, 282), (x1 + 8, side * 128, 148), (x0 - 6, side * 130, 140)], rng, 4, 5, 6, 0.12, LEATHER, 20, 0.2)
        swing(p, first, 220)
    first = len(p.faces)
    built.pole(p, [(-250, 0, 118), (0, 0, 122), (214, 0, 118)], [25, 27, 26], rng, built.OAK, 10, 3)
    for x in (-190, -60, 70, 180):
        built.strap(p, (x - 1, 0, 120), (x + 1, 0, 120), 0.5, 48, 11, rng=rng)
    turned(p, shapes.lathe([(0, -10), (34, -10), (36, 34), (28, 60), (0, 84)], 12), "rusted_iron", (200, 0, 118), (0, 90, 0))
    for x in (-150, 130):
        for side in (-1, 1):
            chain(p, (x, side * 20, 236), (x, side * 24, 128), 0, 7)
    swing(p, first, 300)
    return p


# What an army leaves behind

def stakes(seed, width=260):
    """Sharpened logs along Y that lean down the screen, against whoever comes. Some of them worked."""
    p, rng = Part(f"Stakes{seed}"), random.Random(seed + 2300)
    count = round(width / 34)
    for i in range(count):
        y, high = -width / 2 + width * (i + 0.5) / count + rng.uniform(-6, 6), rng.uniform(96, 142)
        out = -high * rng.uniform(0.62, 0.9)
        hue = tuple(a + (b - a) * rng.random() for a, b in zip(built.OAK, built.GREY))
        built.pole(p, [(16, y, -16), (out, y + rng.uniform(-14, 14), high)], [12, 11, 9], rng, hue, 7, 2, point=True)
        built.wound(p, (0, y, 20), 12, (-0.5, 1, 0.1), rng, 1, 2.2, sides=6)
    built.pole(p, [(2, -width / 2 - 8, 24), (0, 0, 27), (2, width / 2 + 8, 22)], [8.6, 8.4, 7.4], rng, built.OAK, 7, 2)
    camp.foot(p, rng, [(rng.uniform(4, 30), rng.uniform(-0.5, 0.5) * width) for _ in range(6)])
    if seed % 2:
        forest.corpse_into(p, (-62, rng.uniform(-50, 50), 98), rng, 185, drape=True, lost=("handL",) if seed % 4 == 1 else ())
    return p


def gabion(seed, count=2):
    """Baskets of woven willow, full of earth and stones, along Y, behind which the archers knelt. About 800 triangles for each."""
    p, rng = Part(f"Gabion{seed}"), random.Random(seed + 2320)
    for k in range(count):
        x, y = rng.uniform(-9, 9), (k - (count - 1) / 2) * 92
        high, sides, rows = rng.uniform(88, 104), 16, 9
        lump = growth.noise(rng, 60)
        # Rods go in front of one stake and behind the next
        ring = lambda r, z, flip: [(x + math.cos(math.tau * i / sides) * (r + lump((i * 9, z, 0)) * 3 + (2.6 if (i + flip) % 2 else -2.2)), y + math.sin(math.tau * i / sides) * (r + lump((i * 9, z, 0)) * 3 + (2.6 if (i + flip) % 2 else -2.2)), z) for i in range(sides)]
        for j in range(rows):
            z0, z1 = high * j / rows, high * (j + 1) / rows - 1
            hue = built.scaled(tuple(a + (b - a) * rng.random() for a, b in zip(built.OAK, built.GREY)), rng.uniform(0.85, 1.1))
            low, mid, top = ring(41, z0, j), ring(45, (z0 + z1) / 2, j), ring(41, z1, j)
            lane = rng.uniform(0, 0.6)
            for i in range(sides):
                n = (i + 1) % sides
                for a_, b_, light in ((low, mid, (0.34, 0.95)), (mid, top, (1.0, 0.9))):
                    part = [a_[i], a_[n], b_[n], b_[i]]
                    p.face(part, [(lane, i * 0.06), (lane, i * 0.06 + 0.06), (lane + 0.03, i * 0.06 + 0.06), (lane + 0.03, i * 0.06)], built.TIMBER, [built.scaled(hue, light[0])] * 2 + [built.scaled(hue, light[1])] * 2)
        for i in range(0, sides, 2):
            a = math.tau * (i + 0.5) / sides
            built.timber(p, (x + math.cos(a) * 44, y + math.sin(a) * 44, high * 0.72), (x + math.cos(a) * 43, y + math.sin(a) * 43, high + rng.uniform(4, 18)), 6, rng, built.GREY, steps=1, ends="broken")
        fill = [(x + math.cos(math.tau * i / 12) * r, y + math.sin(math.tau * i / 12) * r, z + 4 * lump((i * 30, r, 0))) for r, z in ((40, high - 9), (22, high + 1)) for i in range(12)] + [(x, y, high + 5)]
        growth.put(p, fill, [(i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i) for i in range(12)] + [(12 + i, 12 + (i + 1) % 12, 24) for i in range(12)], built.STONE, None, [0.34] * 12 + [0.5] * 13, 30, built.shown(0.8, 0.66, 0.54), rng=rng)
        for _ in range(5):
            s = rng.uniform(10, 19)
            built.block(p, (s * 1.4, s * 1.2, s), (x + rng.uniform(-22, 22), y + rng.uniform(-22, 22), high + 5), (rng.uniform(-25, 25), rng.uniform(-25, 25), rng.uniform(0, 90)), rng, built.ABBEY, 3, False, foot=False)
    return p


def arrow(part, at, lean, turn, length=62, tint=(0.95, 0.86, 0.76)):
    """Sticks in something at `at`."""
    way = shapes.rotate((0, 0, 1), (0, lean, turn))
    tail = tuple(a + w * length for a, w in zip(at, way))
    turned(part, shapes.tube([tuple(a - w * 5 for a, w in zip(at, way)), tail], [1.5, 1.3], 7), "wood_planks", tint=tint)
    side = shapes._normal(shapes._cross(way, (0.3, 1.0, 0.1)))
    for s in (side, shapes._cross(way, side)):
        a, b = tuple(t - w * 15 for t, w in zip(tail, way)), tuple(t - w * 1 for t, w in zip(tail, way))
        quad = [tuple(q + e * 4.6 for q, e in zip(a, s)), tuple(q + e * 4.6 for q, e in zip(b, s)), tuple(q - e * 4.6 for q, e in zip(b, s)), tuple(q - e * 4.6 for q, e in zip(a, s))]
        for order in (1, -1):
            part.face(quad[::order], [(0, 0)] * 4, "bone", [(0.42, 0.3, 0.3)] * 4)


def arrows(seed, count=9, spread=90):
    """A volley that hit nothing but the ground. All of them came down from the wall."""
    p, rng = Part(f"Arrows{seed}"), random.Random(seed + 2340)
    for _ in range(count):
        arrow(p, (rng.uniform(-spread, spread), rng.uniform(-spread, spread), 0), rng.uniform(22, 44), rng.uniform(-28, 28), rng.uniform(46, 66))
    return p


def mantlet(seed):
    """A shield on wheels for two archers, along Y, full of arrows."""
    p, rng = Part(f"Mantlet{seed}"), random.Random(seed + 2360)
    for i in range(7):
        y = -93 + i * 31
        beam(p, (0, y, 14), (34, y, rng.uniform(158, 184)), 29, WEATHERED if i % 2 else OLD_WOOD, flat=0.3)
    for z, x in ((46, 2), (128, 20)):
        cut(p, (10, 220, 14), "rusted_iron", (x, 0, z), (0, 11, 0))
    for side in (-1, 1):
        beam(p, (26, side * 78, 140), (116, side * 78, 12), 11)
        camp.wagon_wheel(p, (30, side * 116, 34), 34, (0, 0, 0))
    for _ in range(8):
        z = rng.uniform(40, 150)
        arrow(p, (z * 0.2 - 2, rng.uniform(-90, 90), z), -rng.uniform(56, 84), rng.uniform(-16, 16), 46)
    return p


def pillory(seed):
    """A post with a board around neck and hands. Nobody came to open it."""
    p, rng = Part(f"Pillory{seed}"), random.Random(seed + 2380)
    beam(p, (6, -72, -10), (6, -72, 150), 17)
    beam(p, (6, 72, -10), (6, 72, 150), 17)
    for z, h in ((109, 23), (133, 23)):
        cut(p, (13, 164, h), "wood_planks", (0, 0, z), (rng.uniform(-1, 1), 0, 0), tint=WEATHERED)
    for y in (-74, 74):
        cut(p, (17, 9, 54), "iron", (-1, y, 121), tint=IRON)
        for z in (102, 121, 140):
            built.rivet(p, (-10, y, z), (-1, 0, 0), 2.6)
        foot_stones(p, rng, (6, y), 5, 17)
    dead = seed % 2
    joints = {"head": (-21, 0, 118 - 8 * dead), "neck": (-3, 0, 121), "hip": (52, rng.uniform(-6, 6), 94 - 24 * dead), "elbowL": (22, -36, 106), "elbowR": (22, 36, 106), "handL": (-14, -43, 121), "handR": (-14, 43, 121),
              "kneeL": (54 - 8 * dead, -14, 50 - 30 * dead), "kneeR": (58, 14, 46 - 26 * dead), "footL": (76 + 24 * dead, -15, 4), "footR": (84, 16, 4)}
    forest.body(p, joints, rng, RAGS[seed % 5], lost=("handL",) if seed % 3 == 2 else ())
    growth.lump(p, (-28, 0, 2), (26, 32, 5), growth.own_rng((seed, 0, 0), (1,)), tint=(0.5, 0.4, 0.42))
    return p


def stocks(seed):
    """Three sit in a row with their feet in the same beam, along Y."""
    p, rng = Part(f"Stocks{seed}"), random.Random(seed + 2400)
    for y in (-150, 0, 150):
        beam(p, (-34, y, -12), (-34, y, 64), 16)
        built.strap(p, (-34, y, -12), (-34, y, 64), 0.6, 17, 7, rng=rng)
    for z in (22, 45):
        cut(p, (12, 330, 21), "wood_planks", (-34, 0, z), (rng.uniform(-0.6, 0.6), 0, 0), tint=WEATHERED)
    cut(p, (40, 320, 9), "wood_planks", (40, 0, 36), tint=OLD_WOOD)
    for x in (28, 52):
        for y in (-140, 0, 140):
            beam(p, (x, y, -4), (x, y, 32), 10)
    for i, y in enumerate((-96, 2, 100)):
        fall = (0, 34, -16)[(i + seed) % 3]
        joints = {"head": (22 - fall, y + fall * 0.5, 116 - abs(fall) * 0.7), "neck": (30 - fall * 0.5, y + fall * 0.3, 98 - abs(fall) * 0.3), "hip": (40, y, 48), "elbowL": (34, y - 30, 74), "elbowR": (30, y + 30, 72), "handL": (8, y - 20, 54), "handR": (6, y + 20, 54),
                  "kneeL": (-4, y - 14, 50), "kneeR": (-2, y + 14, 52), "footL": (-58, y - 14, 32), "footR": (-58, y + 14, 32)}
        forest.body(p, joints, rng, RAGS[(i + seed) % 5], sack=(i + seed) % 3 == 1, lost=("footR",) if (i + seed) % 3 == 2 else (), head=(i * 2 + seed) % 5 != 3)
    return p


def shield(part, at, rot, army=CAME, size=1.0):
    """A kite shield that faces -X before it is turned."""
    edge = [(0, 44), (24, 40), (30, 16), (24, -20), (0, -58), (-24, -20), (-30, 16), (-24, 40)]
    place = lambda x, y, z: tuple(a + b for a, b in zip(at, shapes.rotate((x * size, y * size, z * size), rot)))
    color = ((0.34, 0.5, 0.78), (0.95, 0.26, 0.24))[army]
    for a, b in zip(edge, edge[1:] + edge[:1]):
        for x, order, light in ((-7, 1, 1.0), (0, -1, 0.4)):
            tri = [place(x - (5 if x else 0), 0, 0), place(0, *a), place(0, *b)]
            part.face(tri[::order], [(0.1, 0.2), (0.2, 0.2), (0.2, 0.4)][::order], "wood_planks", [tuple(c * light * k for c in color) for k in (1.7, 0.95, 0.95)][::order])
        turned(part, shapes.tube([place(-1, *a), place(-1, *b)], [2.6 * size] * 2, 7), "iron", tint=(0.3, 0.3, 0.36))
    turned(part, shapes.ball(6 * size, 9 * size, 9 * size, 10, 5), "iron", place(-12, 0, 0), rot, tint=(0.5, 0.5, 0.56))


def sword(part, at, rot, length=92):
    """Stands on its tip at `at`."""
    put = lambda shape, material, z, tint: part.add(([tuple(c for c in (v[0], v[1], v[2] + z)) for v in shape[0]], shape[1]), material, at, rot, tint=tint)
    put(shapes.box(2.4, 7.5, length, 0.3), "iron", length / 2, (0.72, 0.72, 0.8))
    put(shapes.box(5, 28, 5, 0.2), "iron", length, (0.34, 0.28, 0.24))
    put(shapes.cylinder(2.5, 20, 2.5, 6), "tent_cloth", length, LEATHER)
    put(shapes.ball(4.4, 4.4, 4.4, 6, 4), "iron", length + 22, (0.4, 0.34, 0.28))


def helmet(part, at, rng):
    rot = (rng.uniform(-30, 30), rng.uniform(40, 110), rng.uniform(0, 360))
    turned(part, shapes.lathe([(0, 0), (15, 0), (16, 9), (14, 20), (7, 27), (0, 30)], 14), "iron", at, rot, tint=(0.36, 0.36, 0.42))
    turned(part, shapes.lathe([(14, 1), (20, 0), (20, 3), (14, 4)], 14), "iron", at, rot, tint=(0.3, 0.26, 0.26))


def litter(seed):
    """Swords, shields, helmets and spears where they were dropped. Low enough to fight on."""
    p, rng = Part(f"Litter{seed}"), random.Random(seed + 2420)
    spot = lambda r=80: (rng.uniform(-r, r), rng.uniform(-r, r))
    for i in range(2):
        x, y = spot()
        shield(p, (x, y, 7), (rng.uniform(-9, 9), 82 + rng.uniform(-8, 8), rng.uniform(0, 360)), (seed + i) % 2, 0.95)
    x, y = spot(50)
    sword(p, (x, y, -12), (rng.uniform(-16, 16), rng.uniform(-22, 10), rng.uniform(-40, 40)), 74)
    x, y = spot()
    sword(p, (x, y, 3), (88, 0, rng.uniform(0, 360)))
    for _ in range(2):
        x, y, a = *spot(), rng.uniform(0, 360)
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        turned(p, shapes.tube([(x - c * 70, y - s * 70, 2), (x + c * 70, y + s * 70, 5)], [2.2, 2.2], 7), "wood_planks", tint=WEATHERED)
        turned(p, shapes.tube([(x + c * 68, y + s * 68, 5), (x + c * 78, y + s * 78, 5), (x + c * 100, y + s * 100, 5)], [2, 4.4, 0], 7), "iron", tint=(0.6, 0.6, 0.68))
    for _ in range(2):
        helmet(p, (*spot(), 12), rng)
    for _ in range(4):
        arrow(p, (*spot(100), 0), rng.uniform(20, 46), rng.uniform(-30, 30), 54)
    return p


def _ball(p, at, size, rng, tint=(0.95, 0.94, 0.96)):
    """A stone that a mason made round for the engines, with the flat marks of his chisel."""
    verts, faces = growth.cut_stone(rng, size, size, size, 26, 16, 10, 0.02)
    growth.put(p, [tuple(a + b for a, b in zip(v, at)) for v in verts], faces, built.STONE, None, [0.5 + 0.5 * growth.smooth(v[2] / size * 0.7 + 0.6) for v in verts], 15, built.shown(*tint), rng=rng)


def shot(seed, size=46):
    """A stone that a catapult threw, in the hole that it made."""
    p, rng = Part(f"Shot{seed}"), random.Random(seed + 2440)
    _ball(p, (0, 0, size * 0.5), size, rng)
    for i in range(11):
        a, r, s = math.tau * i / 11 + rng.uniform(-0.2, 0.2), size * rng.uniform(1.15, 1.6), rng.uniform(12, 25)
        built.block(p, (s * 1.5, s * 2.2, s), (math.cos(a) * r, math.sin(a) * r, 1), (rng.uniform(-10, 10), -24, math.degrees(a)), rng, built.shown(0.72, 0.6, 0.5), 3, False, foot=False)
    return p


def shot_pile():
    """Nine stones and a few of the other kind, ready to be thrown."""
    p, rng = Part("ShotPile"), random.Random(2460)
    for level, n in ((0, 3), (1, 2)):
        for i in range(n):
            for j in range(n):
                _ball(p, ((i - (n - 1) / 2) * 58, (j - (n - 1) / 2) * 58, 28 + level * 43), 30, rng, tuple(rng.uniform(0.82, 1.06) * c for c in (1, 0.98, 0.95)))
    for x, y, z in ((-98, 30, 0), (-92, -50, 0), (-4, 0, 96)):
        forest.severed_head(p, (x, y, z), rng, 1.05, rng.uniform(-40, 40), rng.uniform(-10, 30))
    return p


def torch(height=150):
    """An iron basket of coals on a pole. The stage puts a flame at its height, and the light a little in front."""
    p, rng = Part("Torch"), random.Random(2480)
    beam(p, (0, 0, -10), (0, 0, height - 20), 10)
    for i in range(6):
        a = math.tau * i / 6
        c, s = math.cos(a), math.sin(a)
        turned(p, shapes.tube([(c * 5, s * 5, height - 34), (c * 17, s * 17, height - 16), (c * 21, s * 21, height + 8)], [2.2, 2.2, 1.4], 7), "iron", tint=IRON)
    turned(p, shapes.lathe([(17, height - 11), (21, height - 11), (21, height - 6), (17, height - 6)], 14), "iron", tint=IRON)
    for i in range(7):
        a, r = rng.uniform(0, math.tau), rng.uniform(0, 12)
        p.add(shapes.rock(8, 8, 6, i, 0.3, 6, 4), "lamp", (math.cos(a) * r, math.sin(a) * r, height - 8 + rng.uniform(-2, 5)), tint=(1, 0.5, 0.2))
    foot_stones(p, rng, count=5, reach=17)
    return p


def banner_pole(seed, army, height=430):
    """A standard with a crossbar. The cloth is 120 wide and 250 long."""
    p, rng = Part(f"Standard{'Came' if army == CAME else 'Held'}{seed}"), random.Random(seed + 2500)
    lean = rng.uniform(-22, 22)
    top = (rng.uniform(0, 14), lean, height)
    built.pole(p, [(0, 0, -14), (4, lean * 0.4, height * 0.5), top], [7.4, 6.4, 5], rng, built.OAK, 7, 2)
    built.wound(p, (top[0] - 4, top[1], height - 24), 7, (0.2, 1, 0.6), rng, 3, 1.8, sides=6)
    tilt = rng.uniform(-9, 9)
    turned(p, shapes.tube([(top[0] - 9, top[1] - 70, height - 24 - tilt), (top[0] - 9, top[1] + 70, height - 24 + tilt)], [3.4, 3.4], 7), "wood_planks", tint=OLD_WOOD)
    turned(p, shapes.cone(8, 42, 9), "iron", top, tint=(0.6, 0.58, 0.62))
    flag(p, army, (top[0] - 11, top[1], height - 26), 122, 250, rng, wave=15)
    foot_stones(p, rng, count=5, reach=18)
    return p


def wall_banner(seed, army, width=150, height=330):
    """Hangs on a wall. Origin at the wall, at the height of its rod."""
    p, rng = Part(f"WallBanner{'Came' if army == CAME else 'Held'}{seed}"), random.Random(seed + 2520)
    turned(p, shapes.tube([(-16, -width / 2 - 14, 0), (-16, width / 2 + 14, 0)], [4, 4], 8), "iron", tint=IRON)
    for y in (-width / 2 - 14, width / 2 + 14):
        turned(p, shapes.ball(7, 7, 7, 10, 5), "iron", (-16, y, 0), tint=IRON)
        turned(p, shapes.tube([(0, y * 0.9, 16), (-16, y * 0.9, 0)], [2.6, 2.6], 7), "iron", tint=IRON)
    flag(p, army, (-18, 0, -2), width, height, rng, 6, 9, 10)
    return p


def ladder(seed, length=560):
    """Leans up the screen against a wall. Origin at its foot."""
    p, rng = Part(f"Ladder{seed}"), random.Random(seed + 2540)
    top = lambda t: (length * 0.3 * t, rng.uniform(-1, 1), length * 0.95 * t)
    for side in (-1, 1):
        beam(p, (0, side * 27, -8), (length * 0.3, side * 25, length * 0.95), 9, WEATHERED)
    for k in range(round(length / 36)):
        t = (k + 0.6) * 36 / length
        if rng.random() < 0.86:
            x, _, z = top(t)
            beam(p, (x - 2, -30, z + rng.uniform(-3, 3)), (x - 2, 30, z + rng.uniform(-3, 3)), 6.5, WEATHERED)
    if seed % 2:
        forest.corpse_into(p, (length * 0.3 * 0.62 - 26, 0, length * 0.95 * 0.62), rng, 180, drape=True)
    return p


def wall_hanged(seed, count=3, width=230):
    """Thrown over the battlements with a rope around the neck. Origin at the top edge of the wall."""
    p, rng = Part(f"WallHanged{seed}"), random.Random(seed + 2560)
    for i in range(count):
        y = -width / 2 + width * (i + 0.5) / count + rng.uniform(-14, 14)
        turned(p, shapes.tube([(40, y, 8), (-6, y, 9), (-20, y, 0)], [2.8, 2.8, 2.6], 7), "tent_cloth", tint=ROPE)
        hang_one(p, seed * 19 + i, (-20, y, 0), 96 + 68 * ((i * 2 + seed) % 3), rng.uniform(-20, 20), far=i % 2 == 1)
    return p


def cage(seed, drop=150):
    """An iron cage on a chain, and somebody in it. Origin where the chain is fastened."""
    p, rng = Part(f"Cage{seed}"), random.Random(seed + 2580)
    first = len(p.faces)
    chain(p, (0, 0, 0), (0, 0, -drop), 0, 7)
    rings = ((8, -drop), (36, -drop - 30), (42, -drop - 92), (42, -drop - 150), (30, -drop - 172))
    for r, z in rings:
        growth.hoop(p, (0, 0, z), r - 2.4, 5, 7, rng)
    for i in range(10):
        a = math.tau * i / 10
        growth.turned(p, shapes.tube([(math.cos(a) * r, math.sin(a) * r, z) for r, z in rings], [2] * 5, 7), "iron", tint=IRON)
    growth.turned(p, shapes.cylinder(30, 5, 30, 15), "rusted_iron", (0, 0, -drop - 176))
    forest.corpse_into(p, (22, 0, -drop - 168), rng, rng.uniform(-20, 20), seat=True, lost=("footL",), lod=deadkit.HEAP)
    swing(p, first, 0)
    return p


# Broken masonry

def round_wall(part, at, radius, height, sides=18, top=None, base=0.0, ring=True, **more):
    """A tower. top(angle) is how much of its height still stands there, angle 180 looks at the camera. See built_parts.tower()."""
    still = lambda i: height * (top(math.degrees(math.tau * i / sides) % 360) if top else 1.0)
    for i in range(sides):
        # As in kit.wall(): what the older tower drew
        for _ in range(max(2, round(height / 130))):
            if random.random() < 0.34:
                random.random(), random.random(), random.random()
        broken = (still(i) + still(i + 1)) / 2 < height * 0.98
        for _ in range(1 if broken else 2):
            for _ in range(4 if broken else 3):
                random.random()
    built.tower(part, at, radius, height, top, base, ring, **more)


def slit(part, at, yaw=0.0, high=92):
    """A loophole on a wall that faces -X at yaw 0: a cross of darkness in a frame of hewn stone, with what the smoke of its lamp has left above."""
    off = lambda x, y, z: tuple(a + b for a, b in zip(at, shapes.rotate((x, y, z), (0, 0, yaw))))
    for w, h, z in ((15, high, 0), (42, 13, 8)):
        part.add(shapes.box(8, w, h, 0.0), "built_stone", off(-9, 0, z), (0, 0, yaw), tint=(0.012, 0.012, 0.014))
    rng = growth.own_rng(at, (high, 1))
    for y, z, w, h in ((0, high / 2 + 14, 74, 26), (0, -high / 2 - 11, 66, 20), (-34, 34, 24, 27), (34, 38, 24, 27), (-34, -26, 22, 31), (34, -22, 22, 29)):
        built.block(part, (19, w, h), off(-7, y, z), (0, 0, yaw), rng, built.CASTLE, 1, fine=False)
    built.block(part, (30, 84, 11), off(-10, 0, -high / 2 - 25), (0, 0, yaw), rng, tuple(1.06 * c for c in built.CASTLE), 1, fine=True)


def rubble_fan(part, at, reach, width, height, rng, count=90):
    """What fell out of a breach: a heap that runs down the screen from `at`, big blocks at the edge and small ones on top."""
    for i in range(count):
        t, u = rng.random() ** 0.8, rng.uniform(-1, 1)
        side = u * width / 2 * (0.62 + 0.5 * t)
        z = height * (1 - t) ** 1.25 * (1 - 0.72 * u * u) + rng.uniform(-8, 10)
        s = rng.uniform(0.55, 1.5) * (1.15 if t > 0.75 else 1.0)
        block = (stone(62 * s, 44 * s, 32 * s, 0.14), "wall_trim") if rng.random() < 0.7 else (shapes.rock(34 * s, 38 * s, 26 * s, rng.randrange(999), 0.28, 8, 6), "built_stone")
        part.add(*block, (at[0] - reach * t, at[1] + side, at[2] + z), (rng.uniform(-28, 28), rng.uniform(-28, 28), rng.uniform(0, 360)), tint=(0.94, 0.9, 0.96) if block[1] == "wall_trim" else built.shown(0.8, 0.76, 0.72))


def fallen_wall(seed, length=230, height=150):
    """A piece of the wall that came down whole. Lies on its back, tilted towards the camera."""
    p, rng = Part(f"FallenWall{seed}"), random.Random(seed + 2600)
    kit.wall(p, (0, -length / 2), (0, length / 2), height, 64, ruin=0.5, all_round=True, green=0.4, ivies=0)
    river.turn(p, (rng.uniform(-10, 10), 58 + rng.uniform(-8, 8), 0), (-50, 0, 18))
    for _ in range(9):
        s = rng.uniform(0.6, 1.2)
        cut(p, (46 * s, 36 * s, 26 * s), "wall_trim", (rng.uniform(-90, 110), rng.uniform(-length * 0.6, length * 0.6), 8), (rng.uniform(-22, 22), rng.uniform(-22, 22), rng.uniform(0, 360)))
    return p


def portcullis(part, at, width, height, rng):
    """Raised: `at` is the middle of its points. Two of the bars are bent."""
    x, y0, z0 = at
    count = round(width / 42)
    own = growth.own_rng(at, (width, height))
    for i in range(count + 1):
        y, bent = y0 - width / 2 + width * i / count, 16 if i in (2, count - 3) else 0
        cut(part, (13, 13, height), "rusted_iron", (x, y, z0 + height / 2 + 24))
        turned(part, shapes.tube([(x, y, z0 + 30), (x - bent, y + bent * 0.5, z0 + 12), (x - bent * 1.4, y + bent, z0 - 22)], [9, 9, 0], 4), "rusted_iron")
    for k in range(round(height / 62)):
        z = z0 + 46 + k * 62
        cut(part, (10, width, 12), "rusted_iron", (x - 7, y0, z))
        for i in range(0, count + 1):
            built.rivet(part, (x - 12.4, y0 - width / 2 + width * i / count, z), (-1, 0, 0), 4.6)


GATE = {"half": 205, "spring": 330, "depth": 500, "radius": 215, "towers": 430, "wall": 720}


def gatehouse(part, at, rng):
    """Two round towers and the passage between them, whose front is at `at`. The left tower was hit and has lost its crown.
    Opening: GATE["half"] to both sides, and round above GATE["spring"]."""
    x, y, _ = at
    half, spring, depth, radius, off, high = (GATE[k] for k in ("half", "spring", "depth", "radius", "towers", "wall"))
    own = growth.own_rng(at, (half, high))
    size = kit.TILE["wall_brick"]
    arched = lambda t: spring + math.sqrt(max(0.0, half * half - t * t)) if abs(t) <= half else 0.0
    # The front, with everything that ran down from the gallery
    face = lambda u, v, o: (x - o, y + u, v)
    free = lambda a, b, c, d: d <= spring and (b < -half + 8 or a > half - 8) or c >= spring - 40 and (min(abs(a), abs(b)) if a * b > 0 else 0) ** 2 + (max(0, c - spring)) ** 2 > (half + 14) ** 2
    black = built.weather(own, high, 0.7, [(-150, 420, 120, "blood"), (-96, 380, 130, "blood"), (118, 400, 130, "blood"), (164, 440, 110, "blood"), (0, spring + half + 40, 190, "soot")])
    built.courses(part, face, -off, off, 0, lambda u: high, own, (32, 38, 44, 50), stain=black, free=free)
    for a, b, low in ((-off, -half - 6, 0), (half + 6, off, 0), *((-half + half * k / 6 - 6, -half + half * (k + 1) / 6 + 6, arched(0 if k in (5, 6) else -half + half * (k + (k < 6)) / 6) + 20) for k in range(12))):
        q = [(x + 9, y + b, low), (x + 9, y + a, low), (x + 9, y + a, high), (x + 9, y + b, high)]
        part.face(q, [(0, 0)] * 4, "built_stone", [(0.07,) * 3] * 4)
    cuts = [-half + half * 2 * k / 12 for k in range(13)]
    for a, b in zip(cuts, cuts[1:]):
        vault = [(x - 6, y + a, arched(a)), (x - 6, y + b, arched(b)), (x + depth, y + b, arched(b)), (x + depth, y + a, arched(a))]
        part.face(vault, [(q[1] / size, q[0] / size) for q in vault], "wall_brick", [(0.5,) * 3, (0.5,) * 3, (0.2,) * 3, (0.2,) * 3])
    for side in (-1, 1):
        # The passage
        inner = (lambda u, v, o: (x + u, y - half + o, v)) if side < 0 else (lambda u, v, o: (x + u, y + half - o, v))
        built.courses(part, inner, 30, depth, 0, lambda u: spring + 4, own, (38, 44, 50), (1.6, 3.0), tuple(0.5 * c for c in built.CASTLE))
        q = [inner(u, v, -9) for u, v in ((0, 0), (depth, 0), (depth, spring), (0, spring))]
        part.face(q[::side], [(0, 0)] * 4, "built_stone", [(0.05,) * 3] * 4)
        for k in range(9):
            rng.uniform(-2, 2)
            built.block(part, (70 if k % 2 else 54, 66 if k % 2 else 46, 36), (x + (2 if k % 2 else -4), y + side * (half + (29 if k % 2 else 19)), 19 + k * 37), (0, 0, own.uniform(-1.5, 1.5)), own, built.CASTLE, 1, True, foot=False)
        round_wall(part, (x + 60, y + side * off), radius, high + 90, 18, (lambda a: 0.74 - 0.2 * math.sin(math.radians(a * 1.5 + 40))) if side < 0 else None,
                   marks=[(math.radians(200) * (radius + 16), 560, 240, "soot")] if side < 0 else ())
        slit(part, (x + 60 - radius, y + side * off, 300), 0)
        slit(part, (x + 60 - radius, y + side * off, 540), 0, 80)
    kit.arch(part, (x - 8, y, spring), half, 76, 90, 15, 50)
    # A row of corbels and a gallery over the gate, from which they poured
    for _ in range(7):
        rng.uniform(-1, 1)
    for k in range(9):
        t = -232 + 58 * k
        for deep, z in ((66, high - 124), (44, high - 156)):
            built.block(part, (deep, 30, 32), (x + 6 - deep / 2, y + t, z), (0, 0, 0), own, built.CASTLE, 1, z > high - 130)
    for k in range(7):
        built.block(part, (88, 77, 34), (x - 32, y - 234 + 78 * k, high - 90), (0, 0, own.uniform(-1, 1)), own, built.CASTLE, 1, True)
    for k in range(7):
        if k not in (1, 4):
            for n in range(3 if k % 2 == 0 else 1):
                rng.uniform(-2, 2)
                built.block(part, (54, 73, 35), (x - 46, y - 234 + 78 * k, high - 56 + n * 35), (0, 0, own.uniform(-2, 2)), own, built.CASTLE, 1, True, foot=False)
            if k % 2 == 0:
                built.block(part, (66, 84, 14), (x - 46, y - 234 + 78 * k, high + 38), (0, 0, own.uniform(-2, 2)), own, tuple(1.08 * c for c in built.CASTLE), 2, True, foot=False)
                built.cushion(part, lambda a, b, h, k=k: (x - 80 + a, y - 234 + 78 * k + b, high + 44.5 + h), 70, 40, own, 4, 10)
    for k in range(8):
        rng.uniform(-2, 2), rng.uniform(-3, 3)
        built.block(part, (70, 82, 32), (x + 20, y - 280 + 80 * k, high + 12), (own.uniform(-2, 2), 0, own.uniform(-3, 3)), own, built.CASTLE, 2, True, foot=False)
    for u, v, long, wide in ((-300, high - 120, 300, 130), (290, high - 100, 420, 170)):
        built.ivy(part, lambda a, b, o: face(a, b, o + 4), u, v, long, wide, own, 120)
    # What was poured has run down the wall
    for t, long in ((-150, 150), (-96, 210), (118, 180), (164, 120)):
        turned(part, shapes.tube([(x - 5, y + t, high - 140), (x - 7, y + t + 5, high - 140 - long * 0.6), (x - 6, y + t + 2, high - 140 - long)], [11, 7, 1], 7), "flesh", tint=(0.34, 0.3, 0.32), smooth=True)


# The keeper

def key(part, at, size, rng, tint=(0.62, 0.46, 0.3), rot=(0, 0, 0)):
    """Hangs from `at` with its teeth down."""
    def put(shape, offset):
        part.add(([shapes.rotate(tuple((a + b) * size for a, b in zip(v, offset)), rot) for v in shape[0]], shape[1]), "iron", at, tint=tint)

    ring = [(0, math.cos(a) * 0.17, -0.18 + math.sin(a) * 0.17) for a in (math.tau * i / 8 for i in range(9))]
    put(shapes.tube(ring, [0.045] * 9, 4), (0, 0, 0))
    put(shapes.tube([(0, 0, -0.34), (0, 0, -1.0)], [0.05, 0.045], 5), (0, 0, 0))
    for z, w in ((-0.95, 0.24), (-0.8, 0.17), (-0.68, 0.22)):
        put(shapes.box(0.05, w, 0.075, 0.1), (0, w / 2, z))


def keeper(rng, wrists=((30, -232, 566), (30, 232, 580)), anchors=((360, -130, 590), (360, 130, 590))):
    """The Gatekeeper, asleep on his feet in front of the gate: an executioner as high as a house, chained to the raised portcullis.
    His chest is open, and the keys of both armies hang from his ribs. The game takes this away when he wakes. Faces the camera."""
    p = Part("ChainedKeeper")
    flesh = (0.94, 0.8, 0.76)
    shade = lambda q: 0.66 + 0.4 * min(1.0, max(0.0, (q + 90) / 170))
    lump = lambda size, at, seed, tint=flesh, rough=0.08, material="skin", rot=(0, 0, 0): p.add(shapes.rock(*size, seed, rough, 13, 9), material, at, rot, tint=tint, smooth=True, shade=shade)
    for side in (-1, 1):
        limb(p, [(4, side * 46, 196), (-16, side * 58, 108), (4, side * 62, 22)], [47, 37, 27], 10, "tent_cloth", (0.44, 0.34, 0.34), 0.06, rng)
        growth.turned(p, shapes.lathe([(33, 20), (40, 26), (43, 66), (38, 96), (33, 96)], 15), "rusted_iron", (0, side * 61, 0))
        lump((48, 31, 20), (-20, side * 64, 15), 3, (0.9, 0.8, 0.8), 0.1, "tent_cloth")
        growth.turned(p, shapes.lathe([(28, 92), (46, 96), (46, 108), (28, 112)], 15), "iron", (-4, side * 60, 0), tint=(0.3, 0.27, 0.3))
    lump((92, 104, 78), (4, 0, 224), 11)
    lump((86, 126, 88), (16, 0, 336), 12)
    lump((60, 92, 42), (22, 0, 404), 13, (0.84, 0.72, 0.7))
    # The open chest: a dark hollow with torn lips, ribs across it, and what is left behind them
    growth.turned(p, shapes.ball(44, 66, 76, 17, 8), "flesh", (-44, 0, 320), tint=(0.34, 0.26, 0.28), smooth=True)
    for i in range(12):
        a = math.tau * i / 12
        lump((17, 20, 19), (-66 + 10 * abs(math.cos(a)), math.sin(a) * 68, 320 + math.cos(a) * 78), 20 + i, (0.95, 0.8, 0.8), 0.3, "flesh")
    growth.turned(p, shapes.ball(20, 24, 27, 13, 7), "crystal", (-66, 12, 330), tint=(0.8, 0.8, 0.8), smooth=True)
    for i in range(5):
        z, reach = 272 + i * 25, 70 - abs(i - 2.2) * 6
        for side in (-1, 1):
            long = 0.5 if (i, side) in ((1, 1), (3, -1)) else 1.0
            path = [(-50, side * reach, z + 8), (-82, side * reach * 0.82, z + 6), (-102, side * reach * (0.82 - 0.38 * long), z + 2), (-106, side * reach * (0.82 - 0.68 * long), z - 3)]
            growth.turned(p, shapes.tube(path, [8, 7.5, 6.5, 4], 10), "bone", tint=(1.1, 1.0, 0.92), smooth=True)
    gut = [(-64 - 12 * math.sin(k * 0.9), 22 * math.sin(k * 1.5), 256 - k * 11) for k in range(9)]
    growth.turned(p, shapes.tube(gut, [7] + [12, 10] * 3 + [9, 3], 11), "guts", smooth=True)
    first = len(p.faces)
    for i, (y, z, size) in enumerate(((-52, 268, 74), (-30, 292, 58), (-10, 270, 88), (14, 292, 62), (34, 268, 80), (55, 290, 56), (-44, 318, 48), (40, 322, 50), (0, 318, 46))):
        x = -98 - 9 * (i % 2)
        growth.turned(p, shapes.tube([(x + 4, y, z + 8), (x - 2, y, z - 2)], [2.4, 2.4], 7), "iron", tint=IRON)
        key(p, (x - 3, y, z + 2), size, rng, ((0.85, 0.6, 0.3), (0.42, 0.42, 0.5), (0.7, 0.34, 0.24))[i % 3], (rng.uniform(-10, 10), 0, rng.uniform(-50, 50)))
    swing(p, first, 330)
    # Apron and belt
    forest.sheet(p, [(-84, -74, 236), (-84, 74, 236), (-92, 88, 54), (-92, -84, 44)], rng, 7, 6, 12, 0.03, (0.42, 0.2, 0.18), 34, 0.3)
    growth.turned(p, shapes.tube([(4 + math.cos(k * math.tau / 16) * 90, math.sin(k * math.tau / 16) * 102, 236) for k in range(17)], [13] * 17, 8), "tent_cloth", tint=LEATHER)
    growth.cut(p, (14, 48, 40), "rusted_iron", (-104, 0, 236))
    for y in (-58, 62):
        forest.severed_head(p, (-104, y, 186), rng, 1.25, rng.uniform(-20, 20), 8)
        growth.turned(p, shapes.tube([(-98, y, 226), (-98, y, 244)], [2.4, 2.4], 7), "tent_cloth", tint=ROPE)
    # Arms, pulled up by the chains
    for side, wrist, anchor in zip((-1, 1), wrists, anchors):
        shoulder, elbow = (16, side * 124, 398), (-8, side * 212, 438)
        lump((50, 52, 48), shoulder, 30 + side)
        growth.turned(p, shapes.tube([shoulder, tuple((a + b) / 2 + c for a, b, c in zip(shoulder, elbow, (-4, 0, 7))), elbow], [42, 45, 31], 14), "skin", tint=flesh, smooth=True)
        growth.turned(p, shapes.tube([elbow, tuple((a + b) / 2 + c for a, b, c in zip(elbow, wrist, (-6, side * 9, 0))), wrist], [31, 35, 21], 14), "skin", tint=flesh, smooth=True)
        up = shapes._normal(shapes._sub(wrist, elbow))
        fist = tuple(a + b * 32 for a, b in zip(wrist, up))
        lump((27, 31, 28), fist, 40, (0.84, 0.68, 0.66), 0.12)
        for f in range(4):
            growth.turned(p, shapes.ball(13, 9, 9, 10, 5), "skin", (fist[0] - 21, fist[1] - 22 + f * 15, fist[2] + 7), tint=(0.76, 0.6, 0.58), smooth=True)
        for t in (-12, 8):
            growth.turned(p, shapes.tube([tuple(a + b * (t - 8) for a, b in zip(wrist, up)), tuple(a + b * (t + 8) for a, b in zip(wrist, up))], [30, 30], 14), "rusted_iron")
        chain(p, tuple(a + b for a, b in zip(wrist, (8, 0, 0))), anchor, 12, 17, (0.28, 0.25, 0.28))
        chain(p, (-4 + 30, side * 100, 102), (150, side * 190, 4), 20, 13, (0.28, 0.25, 0.28))
    for i, (x, y, z) in enumerate(((-54, -98, 372), (-58, 96, 300), (-76, -62, 236), (-20, -176, 424), (-30, 190, 428), (-26, 226, 500), (-24, -222, 486))):
        lump((12, 26, 9), (x, y, z), 60 + i, (0.6, 0.45, 0.46), 0.3, "flesh", (rng.uniform(-50, 50), 0, 0))
        arrow(p, (x - 4, y + 8, z), -rng.uniform(60, 86), rng.uniform(-40, 40), 54)
    for i in range(3):
        a = -0.6 + i * 0.6
        growth.turned(p, shapes.tube([(16 - 18 * math.cos(a), 140 + 26 * math.sin(a) + 10, 434), (10 - 34 * math.cos(a), 158 + 50 * math.sin(a), 494)], [12, 0], 8), "rusted_iron")
    growth.turned(p, shapes.dome(60, 62, 50, 15, 4), "rusted_iron", (16, 134, 406), (-28, 0, 0))
    chain(p, (-74, -108, 410), (-104, 74, 262), 6, 12, (0.3, 0.27, 0.3))
    # The hood, sunk on his chest, and the noose that did not hold him
    growth.turned(p, shapes.lathe([(0, -48), (38, -44), (50, -18), (47, 12), (33, 40), (17, 62), (0, 86)], 18), "cloth", (-34, 0, 456), (0, -20, 0), tint=(0.3, 0.3, 0.34), shade=lambda z: 0.7 + 0.5 * min(1, max(0, (z + 40) / 90)), smooth=True)
    growth.turned(p, shapes.lathe([(40, -56), (70, -50), (76, -30), (46, -14)], 18), "cloth", (-12, 0, 458), (0, -14, 0), tint=(0.24, 0.24, 0.28))
    for y in (-18, 18):
        growth.turned(p, shapes.ball(6, 12, 9, 11, 5), "iron", (-80, y, 446), tint=(0.02, 0.01, 0.02), smooth=True)
        growth.turned(p, shapes.ball(4, 5, 4.4, 10, 5), "crystal", (-85, y, 445), smooth=True)
    for k in range(4):
        growth.turned(p, shapes.tube([(-78, -12 + k * 8, 426), (-78, -12 + k * 8 + 1, 408)], [1.8, 1.8], 7), "tent_cloth", tint=ROPE)
    ring = [(-12 + math.cos(a) * 66, math.sin(a) * 66, 416 + 9 * math.cos(a + 2)) for a in (math.tau * i / 14 for i in range(15))]
    growth.turned(p, shapes.tube(ring, [9] * 15, 8), "tent_cloth", tint=ROPE)
    first = len(p.faces)
    growth.turned(p, shapes.tube([(-74, 20, 414), (-96, 30, 390), (-100, 34, 330), (-98, 38, 282)], [9, 8, 8, 6], 8), "tent_cloth", tint=ROPE)
    swing(p, first, 414)
    return p


def great_axe():
    """The Gatekeeper's axe, 430 long, sunk into a block. The block is at the origin."""
    p, rng = Part("GreatAxe"), random.Random(2660)
    limb(p, [(0, 0, -12), (0, 0, 34), (4, 2, 78)], [84, 72, 66], 12, rough=0.1, rng=rng)
    growth.turned(p, shapes.cylinder(62, 5, 60, 18), "wood_planks", (4, 2, 76), tint=(0.9, 0.6, 0.55))
    p.add(shapes.rock(50, 56, 7, 5, 0.3, 10, 5), "flesh", (-4, 0, 80), smooth=True)
    tilt = (30, 0, 12)
    put = lambda shape, material, offset, tint=(1, 1, 1): p.add(([tuple(a + b for a, b in zip(v, offset)) for v in shape[0]], shape[1]), material, (0, 0, 84), tilt, tint=tint)
    put(shapes.cylinder(8, 380, 7, 8), "bark_dead", (0, 0, 14), WEATHERED)
    for z in (150, 250, 350):
        put(shapes.cylinder(10.5, 26, 10.5, 8), "tent_cloth", (0, 0, z), LEATHER)
    outline = [(-16, 90), (-22, 40), (-98, 62), (-128, 22), (-126, -34), (-84, -58), (-22, 4), (-14, -12), (14, -12), (14, 90)]
    for x, order in ((-9, 1), (9, -1)):
        for a, b in zip(outline, outline[1:] + outline[:1]):
            tri = [(x, -30, 28), (x * (0.15 if a[0] < -80 else 1), a[0], a[1] + 30), (x * (0.15 if b[0] < -80 else 1), b[0], b[1] + 30)]
            p.face([tuple(u + v for u, v in zip(shapes.rotate(t, tilt), (0, 0, 84))) for t in tri][::order], [(t[1] / 190, t[2] / 190) for t in tri][::order], "rusted_iron", [(1.1, 1.1, 1.15) if t[1] < -80 else (0.8, 0.78, 0.8) for t in tri][::order])
    return p
