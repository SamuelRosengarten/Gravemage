"""The Red Ford's building kit in plain Python (no bpy): huts, boats, bridges, standing stones, nets, webs and eggs.
Continues kit.py and kit_forest.py, and uses their materials first.

Centimetres, Z up, +X is up the screen. Props stand on their origin unless noted. What people walk on has its top at
Z = 0 and reaches down into the water. Reeds, webs and nets are cards that face the camera: place them with a small yaw.
"""

import math
import random

import deadkit
import growth
import kit
import kit_forest as forest
import rpg_mesh as shapes
from kit import IRON, OLD_WOOD, Part, bone_stick, skull, stone
from kit_forest import limb

kit.TILE.update({"swamp_mud": 520, "wet_planks": 190, "thatch": 230, "egg_skin": 210})

WATER_Z = -75
BLACK_WOOD, SWOLLEN = (0.5, 0.44, 0.48), (0.86, 0.82, 0.84)
SLIME = (0.62, 0.78, 0.6)


def turn(part, rot, at=(0, 0, 0)):
    """Tips a finished prop over."""
    part.verts = [tuple(a + b for a, b in zip(shapes.rotate(v, rot), at)) for v in part.verts]
    return part


def join(part, other, at=(0, 0, 0), rot=(0, 0, 0)):
    """Puts a finished prop into another one, turned around all axes."""
    forest.merge(part, turn(other, rot), at)


def pole(part, a, b, radius=6, tint=BLACK_WOOD, rng=random, rough=0.08):
    limb(part, [a, tuple((p + q) / 2 + rng.uniform(-2, 2) for p, q in zip(a, b)), b], [radius, radius * 0.93, radius * 0.82], 7, tint=tint, rough=rough, rng=rng)


def rope(part, a, b, sag=0.0, radius=1.7, tint=(0.62, 0.52, 0.42)):
    points = [tuple(p + (q - p) * k / 5 - (sag * math.sin(math.pi * k / 5) if i == 2 else 0) for i, (p, q) in enumerate(zip(a, b))) for k in range(6)]
    growth.turned(part, shapes.tube(points, [radius] * 6, 7), "tent_cloth", tint=tint)


def board(part, at, length, width, thick=8, rot=(0, 0, 0), tint=SWOLLEN, rng=random):
    """One plank, long along its Y, that shows one board of the painting."""
    shift = ((rng.randrange(6) + 0.5) / 6, rng.random())
    growth.plank(part, (width, length, thick + 1), at, rot, growth.own_rng(at, (length,)), tint, "wet_planks", 1.3, shift=shift)


def hanging(part, material, corners, rng, rows=5, columns=5, belly=16, repeat=1):
    """A sheet of net or web between four corners (top left, top right, bottom right, bottom left), one picture wide."""
    a, b, c, d = corners
    n = shapes._normal(shapes._cross(shapes._sub(b, a), shapes._sub(d, a)))
    phase, grid, rows, columns = rng.uniform(0, 6), [], rows * 2, columns * 2
    for j in range(rows + 1):
        v, row = j / rows, []
        for i in range(columns + 1):
            u = i / columns
            q = [(p + (w - p) * u) * (1 - v) + (r + (s - r) * u) * v for p, w, r, s in zip(a, b, d, c)]
            dip = -belly * math.sin(math.pi * u) * math.sin(math.pi * (0.15 + 0.75 * v)) + 5 * math.sin(u * 9 + v * 4 + phase) * v
            sag = belly * 0.5 * math.sin(math.pi * u) * (1 - v)
            row.append((q[0] + n[0] * dip, q[1] + n[1] * dip, q[2] + n[2] * dip - sag))
        grid.append(row)
    faces = [(j * (columns + 1) + i, j * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i) for j in range(rows) for i in range(columns)]
    uvs = [[((i + x) / columns * repeat, 1 - (j + y) / rows) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))] for j in range(rows) for i in range(columns)]
    growth.put(part, [q for row in grid for q in row], faces, material, uvs)


# The water's edge

def reeds(seed, width=150, height=150):
    """A thicket of reeds, a few cards deep. Hides what is behind it up to its height."""
    p, rng = Part(f"Reeds{seed}"), random.Random(seed + 1000)
    count = max(3, round(width / 32))
    for i in range(count):
        y = -width / 2 + width * (i + 0.5) / count + rng.uniform(-10, 10)
        h = height * rng.uniform(0.72, 1.12) * (1.08 - 0.5 * abs(y / width))
        x, wide, yaw, lean = rng.uniform(-34, 34), h * rng.uniform(0.75, 1.0) * rng.choice((-1, 1)), rng.uniform(-24, 24), rng.uniform(-4, 14)
        # Blades bow over, a young row stands in front, and the foot of the thicket is dark
        growth.bent_card(p, "reeds", (x, y, -14), h * 1.03, 0, lean - 4, yaw, 0.5, 1.0, 0.16, aspect=wide / h, rows=4, root=0)
        growth.bent_card(p, "reeds", (x - 16, y + 13 * (1 if i % 2 else -1), -14), h * 0.66, (9 if i % 2 else -9), lean - 9, -yaw, 0.55, 1.05, -0.1, aspect=-wide / h * 1.1, rows=3, root=0)
    return p


def wattle(seed, length=200, height=34):
    """The plaited edge that holds the bank up, along Y. Stakes, willow between them, and stones at its foot."""
    p, rng = Part(f"Wattle{seed}"), random.Random(seed + 1020)
    count = round(length / 33)
    for i in range(count + 1):
        y, h = -length / 2 + length * i / count, height * rng.uniform(0.75, 1.45)
        limb(p, [(rng.uniform(-2, 2), y, WATER_Z - 25), (rng.uniform(-3, 3), y, h - 5), (0, y + rng.uniform(-2, 2), h)], [5.6, 5.2, 3.4], 6, tint=(0.95, 0.84, 0.76), rng=rng)
    for k in range(7):
        z = -62 + k * 13.5
        if k == 6 and rng.random() < 0.6:
            continue
        points = [(5.5 * (1 if (i + k) % 2 else -1), -length / 2 + length * i / count, z + rng.uniform(-2.5, 2.5)) for i in range(count + 1)]
        limb(p, points, [4.6] * (count + 1), 5, tint=(0.72, 0.6, 0.56), rng=rng)
    if seed % 3 == 1:
        # One stake carries somebody who came too near
        skull(p, (0, -length / 2 + length / count * 2, height * 1.25), 1.0, rng.uniform(-30, 30), 6)
    return p


def bank_stone(seed, size=62):
    """Pale stones half in the water, which mark the edge."""
    p, rng = Part(f"BankStone{seed}"), random.Random(seed + 1040)
    for i in range(4):
        s = size * rng.uniform(0.45, 1.0)
        at = (rng.uniform(-24, 30), (i - 1.5) * size * 0.8, rng.uniform(-24, -4))
        shade = lambda z, s=s: 0.4 + 0.6 * min(1.0, max(0.0, (z + s * 0.5) / s))
        p.add(shapes.rock(s * 0.8, s, s * 0.62, seed * 11 + i, 0.2, 9, 6), "cliff_rock", at, (0, 0, rng.uniform(0, 360)), shade=shade, tint=(1.0, 0.94, 0.98))
    return p


def step_stone(seed, size=118):
    """One flat stone of the ford. The top is level with the ground and safe to stand on."""
    p, rng = Part(f"StepStone{seed}"), random.Random(seed + 1060)
    sides, rings = 11, []
    lumps = [rng.uniform(0.84, 1.1) for _ in range(sides)]
    for scale, z in ((1.16, WATER_Z - 55), (1.14, WATER_Z + 12), (1.05, -20), (1.0, -5), (0.9, 0.5)):
        rings.append([(math.cos(math.tau * i / sides) * size * lumps[i] * scale + rng.uniform(-3, 3), math.sin(math.tau * i / sides) * size * lumps[i] * scale * 1.06 + rng.uniform(-3, 3), z) for i in range(sides)])
    size_uv = kit.TILE["cliff_rock"]
    du, dv = rng.random(), rng.random()
    for k, (low, high) in enumerate(zip(rings, rings[1:])):
        for i in range(sides):
            j = (i + 1) % sides
            quad = [low[i], low[j], high[j], high[i]]
            tone = (0.28, 0.5, 0.78, 1.15)[k]
            p.face(quad, [(math.tau * q / sides * size / size_uv + du, w / size_uv + dv) for q, w in ((i, quad[0][2]), (i + 1, quad[1][2]), (i + 1, quad[2][2]), (i, quad[3][2]))], "cliff_rock", [(tone, tone * 0.95, tone)] * 4)
    top = rings[-1]
    for i in range(sides):
        j = (i + 1) % sides
        tri = [(0, 0, 1.5), top[i], top[j]]
        p.face(tri, [(q[1] / size_uv + du, -q[0] / size_uv + dv) for q in tri], "cliff_rock", [(1.0, 0.98, 1.0), (0.78, 0.8, 0.8), (0.78, 0.8, 0.8)])
    for _ in range(3):
        a, r = rng.uniform(0, math.tau), size * rng.uniform(0.3, 0.62)
        patch = [(math.cos(a) * r + math.cos(q * math.tau / 7) * size * rng.uniform(0.12, 0.24), math.sin(a) * r + math.sin(q * math.tau / 7) * size * rng.uniform(0.12, 0.24), 2.2) for q in range(7)]
        p.face(patch, [(q[1] / 520, -q[0] / 520) for q in patch], "swamp_mud", [(0.8, 0.95, 0.75)] * 7)
    # A pale scar around the rim and weed that the river combs
    for i in range(6):
        a = rng.uniform(0, math.tau)
        x, y = math.cos(a) * size * 1.02, math.sin(a) * size * 1.06
        limb(p, [(x * 0.94, y * 0.94, -3), (x * 1.08, y * 1.08, -28), (x * 1.13, y * 1.13, WATER_Z + 2)], [6, 7, 3], 5, tint=SLIME, rng=rng)
    return p


def mooring(seed, height=120):
    """Black posts in the water, tied together. They carry a skull or a rope's end."""
    p, rng = Part(f"Mooring{seed}"), random.Random(seed + 1080)
    for i in range(3):
        a = math.tau * i / 3 + rng.uniform(-0.3, 0.3)
        h = height * rng.uniform(0.6, 1.1)
        pole(p, (math.cos(a) * 24, math.sin(a) * 24, WATER_Z - 60), (math.cos(a) * 11, math.sin(a) * 11, h), 10, rng=rng)
    growth.lashing(p, (0, 0, height * 0.37), 21, rng, (4, 0, 0), 3, 2.4)
    growth.lashing(p, (0, 0, height * 0.45), 20.5, rng, (-5, 3, 0), 2, 2.4)
    if seed % 2:
        skull(p, (0, 0, height * 0.98), 1.25, rng.uniform(-20, 20), 8)
    rope(p, (-20, 0, height * 0.4), (-46, 26, WATER_Z), -8)
    return p


def reaching(seed):
    """Arms that stand out of the water. Origin at the ground's height."""
    p, rng = Part(f"Reaching{seed}"), random.Random(seed + 1100)
    for i in range(3):
        x, y, lean = rng.uniform(-40, 40), (i - 1) * 52 + rng.uniform(-10, 10), rng.uniform(-22, 22)
        top = rng.uniform(-18, 14)
        deadkit.arm(p, (x, y, WATER_Z - 14), (x - 4, y, WATER_Z + 32), (x - 14, y + lean, top), (1, 0, 1)[i])
        growth.turned(p, shapes.lathe([(0, 0), (15, 0), (17, 1.4), (0, 1.4)], 15), "blood_water", (x, y, WATER_Z + 1))
    return p


# Boats

def boat(seed, state="afloat", length=430, width=140):
    """A river boat along Y. afloat: origin at the water. deck: boards across it at Z = 0, to walk over. wreck: broken open."""
    p, rng = Part(f"Boat{state.title()}{seed}"), random.Random(seed + 1120)
    stations, fine, size = 12, 2, kit.TILE["wet_planks"]
    lift = 0.0 if state != "deck" else -62.0

    def ring_at(k):
        t = k / stations * 2 - 1
        w, up = width / 2 * (1 - abs(t) ** 2.7) ** 0.8 + 3, 20 * t * t
        y = t * length / 2
        return [(-w, y, 52 + up * 1.5), (-w * 0.93, y, 26 + up), (-w * 0.62, y, 2 + up), (0, y * 0.97, -10 + up * 1.2), (w * 0.62, y, 2 + up), (w * 0.93, y, 26 + up), (w, y, 52 + up * 1.5)]

    rings = [ring_at(k) for k in range(stations + 1)]
    lost = {(k, i) for k in range(stations) for i in range(6) if state == "wreck" and rng.random() < 0.26 and i != 3}
    tint = lambda i, dark: tuple(c * dark * (0.8 + 0.08 * (i % 3)) for c in SWOLLEN)
    # Every strake laps over the one below it: its lower edge stands out, and throws a shadow on the next
    hull = [ring_at(k / fine) for k in range(stations * fine + 1)]
    for i in range(6):
        down, here = (1 if i < 3 else -1), []
        for ring in hull:
            a, b = (ring[i], ring[i + 1]) if i < 3 else (ring[i + 1], ring[i])  # From the gunwale towards the keel
            out = shapes._normal((-(b[2] - a[2]) * -down if abs(b[2] - a[2]) > 1 else 0, 0, -abs(b[0] - a[0]) - 0.1))
            wave = rng.uniform(-0.5, 0.5)
            place = lambda t, o: (a[0] + (b[0] - a[0]) * t + out[0] * o, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t + out[2] * o + lift)
            here.append([place(-0.02, 0.2), place(0.5, 1.6 + wave), place(1.03, 2.8), place(1.02, -0.6), place(0.5, -2.4), place(-0.02, -2.6)])
        for k in range(stations * fine):
            if (k // fine, i) in lost:
                continue
            verts, light = here[k] + here[k + 1], [0.8, 0.95, 1.0, 0.25, 0.5, 0.55] * 2
            faces = [(6 + j, 6 + j + 1, j + 1, j) for j in range(5)]
            uvs = [[((i + (min(j, 4 - j) + d) * 0.5) * 31.7 / size, (k / fine + e / fine) * length / stations / size) for d, e in ((0, 1), (1, 1), (1, 0), (0, 0))] for j in range(5)]
            if i >= 3:
                faces, uvs = [f[::-1] for f in faces], [u[::-1] for u in uvs]
            growth.put(p, verts, faces, "wet_planks", uvs, light, 40, tint(i, 0.96), rng=rng)
    for side in (0, 6):
        points = [(q[side][0], q[side][1], q[side][2] + lift) for q in rings]
        if state == "wreck" and side:
            points = points[:7]
        limb(p, points, [5.5] * len(points), 6, tint=BLACK_WOOD, rng=rng)
    for y in (-length / 2, length / 2):
        limb(p, [(0, y * 0.94, 2 + lift), (0, y * 1.0, 60 + lift), (0, y * 1.05, 104 + lift)], [8, 8, 5], 6, tint=BLACK_WOOD, rng=rng)
    for k in range(2, stations - 1, 2):
        ribs = [(q[0] * 0.92, q[1], q[2] + 5 + lift) for q in rings[k]]
        limb(p, ribs, [4] * 7, 5, tint=BLACK_WOOD, rng=rng)
    if state == "deck":
        y = -length * 0.4
        while y < length * 0.4:
            wide = rng.uniform(26, 36)
            reach = width * (1 - abs(y / length * 2) ** 2.7) ** 0.8 + rng.uniform(6, 34)
            board(p, (rng.uniform(-5, 5), y + wide / 2, -3), reach, wide - 3, 7, (rng.uniform(-1, 1), 0, 90 + rng.uniform(-3, 3)), tuple(c * rng.uniform(0.75, 1.05) for c in SWOLLEN), rng)
            y += wide
        return p
    for y in (-length * 0.24, length * 0.1):
        if state == "afloat" or y < 0:
            board(p, (0, y, 38), width * 0.9, 27, 6, (rng.uniform(-3, 3), 0, 90 + rng.uniform(-5, 5)), SWOLLEN, rng)
    if state == "afloat":
        # Its last passengers, and an oar that nobody holds
        forest.corpse_into(p, (0, length * 0.26, 14), rng, 90 + rng.uniform(-6, 6), lost=("handL",), narrow=True)
        if seed % 2:
            forest.corpse_into(p, (0, -length * 0.3, 14), rng, -90 + rng.uniform(-6, 6), head=False, narrow=True)
        limb(p, [(-width * 0.55, -70, 66), (width * 0.7, 40, 52)], [4, 3.6], 6, tint=OLD_WOOD, rng=rng)
        growth.cut(p, (54, 17, 4), "wet_planks", (width * 0.86, 55, 49), (0, 5, 41), tint=SWOLLEN)
    return p


# Ways over the water. They lie along Y, their boards along X.

def deck(seed, length=240, width=320, broken=0.0, piers=True):
    """A stretch of bridge or boardwalk with its top at Z = 0. broken from 0 to 1 bites boards off at both sides, never in the middle."""
    p, rng = Part(f"Deck{seed}"), random.Random(seed + 1160)
    y = -length / 2
    while y < length / 2 - 8:
        wide = min(rng.uniform(24, 38), length / 2 - y)
        ends = [-width / 2 + rng.uniform(-14, 10), width / 2 + rng.uniform(-10, 14)]
        for k in (0, 1):
            if rng.random() < broken:
                ends[k] *= rng.uniform(0.66, 0.86)
        if rng.random() > 0.04:
            board(p, ((ends[0] + ends[1]) / 2, y + wide / 2, -4 + rng.uniform(-1.6, 1.2)), ends[1] - ends[0], wide - 3.5, 8, (0, rng.uniform(-1.2, 1.2), 90 + rng.uniform(-1.4, 1.4)), tuple(c * rng.uniform(0.78, 1.12) for c in SWOLLEN), rng)
        y += wide
    for x in (-width * 0.33, 0, width * 0.33):
        limb(p, [(x, -length / 2 - 8, -20), (x + rng.uniform(-5, 5), 0, -22), (x, length / 2 + 8, -20)], [12, 12, 12], 7, tint=BLACK_WOOD, rng=rng)
    if piers:
        for x in (-width * 0.43, width * 0.43):
            high = rng.uniform(4, 62)
            pole(p, (x * 1.07, 0, -330), (x, 0, high), 15, rng=rng, rough=0.12)
            growth.turned(p, shapes.lathe([(14, WATER_Z - 4), (22, WATER_Z - 4), (20, WATER_Z + 10), (14, WATER_Z + 14)], 14), "bark_dead", (x * 1.03, 0, 0), tint=SLIME)
        pole(p, (-width * 0.5, 0, -30), (width * 0.5, 0, -30), 12, rng=rng)
        pole(p, (-width * 0.45, 5, WATER_Z - 20), (width * 0.4, 5, -34), 7, rng=rng)
    return p


def rail(seed, length=240):
    """What is left of a railing along Y. Low, so that it hides nothing."""
    p, rng = Part(f"Rail{seed}"), random.Random(seed + 1180)
    tops = []
    for i in range(3):
        y, h = (i - 1) * length * 0.42, rng.uniform(52, 78) * (0.4 if rng.random() < 0.25 else 1)
        lean = rng.uniform(-9, 9)
        pole(p, (0, y, -30), (lean, y, h), 7.5, rng=rng)
        tops.append((lean, y, h - 9))
    if seed % 3:
        pole(p, tops[0], tops[1], 5, rng=rng)
    pole(p, tops[1], (tops[2][0], tops[2][1] * 0.8, 2 if seed % 2 else tops[2][2]), 5, rng=rng)
    rope(p, tops[0], tops[2], 26)
    return p


def wreckage(seed):
    """Beams and boards of a bridge that lie in the water. Origin at the ground's height."""
    p, rng = Part(f"Wreckage{seed}"), random.Random(seed + 1200)
    for i in range(4):
        a, at = rng.uniform(0, math.pi), (rng.uniform(-70, 70), rng.uniform(-70, 70), WATER_Z + rng.uniform(-14, 10))
        c, s, reach = math.cos(a), math.sin(a), rng.uniform(70, 150)
        pole(p, tuple(q - w * reach for q, w in zip(at, (c, s, 0.18))), tuple(q + w * reach for q, w in zip(at, (c, s, 0.24))), 11, rng=rng)
    for i in range(6):
        board(p, (rng.uniform(-90, 90), rng.uniform(-90, 90), WATER_Z + rng.uniform(0, 12)), rng.uniform(90, 170), 28, 7, (rng.uniform(-9, 9), rng.uniform(-12, 12), rng.uniform(0, 180)), SWOLLEN, rng)
    return p


# The drowned village

def _board_wall(p, a, b, height, rng, gap=None, base=0.0, tint=SWOLLEN, lost=0.07):
    """Upright boards from a to b. gap = (from, to, height) leaves a door or a window out."""
    length = math.dist(a, b)
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    count = max(1, round(length / 27))
    for i in range(count):
        t = (i + 0.5) / count
        if rng.random() < lost:
            continue
        low = base + rng.uniform(-9, 2)
        if gap and gap[0] < t < gap[1]:
            low = base + gap[2]
            if height + base - low < 12:
                continue
        top = base + height * rng.uniform(0.95, 1.02)
        growth.cut(p, (length / count - 1.5, 7, top - low), "wet_planks", (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (top + low) / 2), (rng.uniform(-1.5, 1.5), 0, yaw + rng.uniform(-1.5, 1.5)), tint=tuple(c * rng.uniform(0.7, 1.0) for c in tint), shade=lambda z, h=height: 0.55 + 0.45 * min(1, max(0, (z + h / 2) / 90)))


def _thatch_roof(p, length, span, eaves, rise, rng, bare=0.0):
    """Ridge along Y. Thick ragged courses of reed on both sides, with rafters where it has rotted through."""
    slope, size = math.hypot(span / 2 + 42, rise * (1 + 84 / span)), kit.TILE["thatch"]
    angle = math.atan2(rise, span / 2)
    columns, rows, own = 7, 4, random.Random(round(length * 3 + span + bare * 100))
    for side in (-1, 1):
        for r in range(rows):
            for c in range(columns):
                if rng.random() < bare * (0.6 + 0.3 * r):
                    continue
                d0, d1 = slope * r / rows - 5, slope * (r + 1) / rows + rng.uniform(8, 24)
                y0, y1 = (-length / 2 - 26) + (length + 52) * c / columns - 2, (-length / 2 - 26) + (length + 52) * (c + 1) / columns + 2
                fat = 15 + rng.uniform(-2, 4)
                spot = lambda d, y, up: (side * (d * math.cos(angle) + up * math.sin(angle)), y, eaves + rise - d * math.sin(angle) + up * math.cos(angle))
                sag = [rng.uniform(-3, 3) for _ in range(2)]
                # A bundle of reed: round at its lower end, where the stalks stick out unevenly
                wide, verts, light, uv_of = 5, [], [], []
                rim = [own.uniform(-7, 7) for _ in range(wide + 1)]
                for share, up, bright in ((0.0, 8, 0.8), (0.45, 12, 1.05), (0.84, fat + 1, 1.45), (1.0, fat - 5, 1.6), (0.97, -3, 0.35), (0.0, -4, 0.2)):
                    for q in range(wide + 1):
                        t, rough = q / wide, own.uniform(-1.6, 1.6)
                        d = d0 + (d1 - d0) * share + rim[q] * (share > 0.9) + rim[q] * 0.3 * (share > 0.8)
                        round_ = -4.5 * (q in (0, wide)) * (up > 0)
                        verts.append(spot(d, y0 + (y1 - y0) * t, up + round_ + rough * (up > 0) + sag[0] * (1 - t) + sag[1] * t))
                        light.append(bright * (0.93 if q in (0, wide) else own.uniform(0.94, 1.06)))
                        uv_of.append(((y0 + (y1 - y0) * t) / size, -d / size))
                n = wide + 1
                faces = [(j * n + q, j * n + n + q, j * n + n + q + 1, j * n + q + 1) for j in range(5) for q in range(wide)]
                if side < 0:
                    faces = [f[::-1] for f in faces]
                growth.put(p, verts, faces, "thatch", [[uv_of[q] for q in f] for f in faces], light, 60, (1, 0.97, 1), rng=own)
        for c in range(6):
            y = -length / 2 + length * c / 5
            pole(p, (side * (slope + 6) * math.cos(angle), y, eaves + rise - (slope + 6) * math.sin(angle)), (-side * 20, y, eaves + rise + 16), 5, rng=rng)
    limb(p, [(0, -length / 2 - 44, eaves + rise + 6), (0, 0, eaves + rise - 2), (0, length / 2 + 44, eaves + rise + 8)], [9, 9, 8], 7, tint=BLACK_WOOD, rng=rng)


def hut(seed, lean=(0, 0), length=330, span=270, stilts=60, wall=165, rise=165, bare=0.12):
    """A fisher's hut on stilts, its long side with the door towards the camera (-X). lean tips it: sideways, then forwards.
    Origin at the ground's height under its middle. The stage puts a light behind the door."""
    p, rng = Part(f"Hut{seed}"), random.Random(seed + 1240)
    x, y, z = span / 2, length / 2, stilts
    for sx in (-1, 1):
        for sy in (-1, 0, 1):
            pole(p, (sx * x * 1.05, sy * y, WATER_Z - 170), (sx * x * 0.98, sy * y * 0.98, z + wall * (0.99 if sy else 0.2)), 11, rng=rng)
    for i in range(10):
        board(p, (-26, -y + length * (i + 0.5) / 10, z - 4), span + 60, length / 10 - 2, 8, (0, 0, 90 + rng.uniform(-1, 1)), SWOLLEN, rng)
    door = 0.5 + 0.18 * (1 if seed % 2 else -1)
    _board_wall(p, (-x, -y), (-x, y), wall, rng, (door - 0.13, door + 0.13, 132), z)
    _board_wall(p, (x, -y), (x, y), wall, rng, None, z)
    for side in (-1, 1):
        _board_wall(p, (-x, side * y), (x, side * y), wall, rng, (0.36, 0.64, 300) if side > 0 else None, z)
        for i in range(8):
            t = (i + 0.5) / 8
            high = rise * (1 - abs(2 * t - 1)) * 0.96
            growth.cut(p, (span / 8 - 2, 7, high + 4), "wet_planks", (-x + span * t, side * y, z + wall + high / 2 - 4), tint=tuple(c * 0.75 for c in SWOLLEN))
    dy = -y + length * door
    for s in (-1, 1):
        pole(p, (-x - 5, dy + s * length * 0.14, z), (-x - 5, dy + s * length * 0.14, z + 138), 6, tint=OLD_WOOD, rng=rng)
    growth.cut(p, (12, length * 0.34, 12), "wood_planks", (-x - 6, dy, z + 140), (rng.uniform(-3, 3), 0, 0), tint=OLD_WOOD)
    # A door that hangs open on one hinge, a step, and what they nailed over it
    growth.cut(p, (6, length * 0.24, 118), "wood_planks", (-x - 42, dy - length * 0.2, z + 62), (6, -4, 62), tint=(0.62, 0.52, 0.5))
    skull(p, (-x - 18, dy, z + 130), 1.1, rng.uniform(-10, 10))
    _thatch_roof(p, length, span, z + wall, rise, rng, bare)
    if seed % 2:
        hanging(p, "fish_net", [(-x - 34, y * 0.95, z + wall - 4), (-x - 30, y * 0.2 + 50, z + wall - 8), (-x - 24, y * 0.28 + 50, z + 18), (-x - 30, y * 0.98, z + 4)], rng)
    else:
        for i in range(3):
            fish = (-x - 30, -y * 0.86 + i * 26, z + wall - 34)
            rope(p, (fish[0], fish[1], z + wall), (fish[0], fish[1], fish[2] + 14), radius=1.2)
            growth.turned(p, shapes.ball(5, 7, 19, 10, 6), "skin", fish, tint=(0.62, 0.7, 0.72), smooth=True)
    return turn(p, (lean[0], lean[1], 0))


def roof_wreck(seed):
    """Only the roof is still above the water. Origin at the ground's height."""
    p, rng = Part(f"RoofWreck{seed}"), random.Random(seed + 1280)
    _thatch_roof(p, 300, 250, WATER_Z + 4, 150, rng, 0.24)
    if seed % 2:
        # Somebody waited on it
        forest.corpse_into(p, (-52, 30, WATER_Z + 120), rng, 105, drape=True)
    return turn(p, (rng.uniform(5, 9), rng.uniform(-6, 0), 0), (0, 0, -18))


def drying_rack(seed):
    """A frame on which they dried nets and fish. Later it was used for something else."""
    p, rng = Part(f"DryingRack{seed}"), random.Random(seed + 1300)
    for y in (-112, 112):
        for x in (-34, 34):
            pole(p, (x, y, -20), (-x * 0.16, y, 206), 6.5, tint=OLD_WOOD, rng=rng)
    pole(p, (0, -138, 194), (0, 138, 196), 6, tint=OLD_WOOD, rng=rng)
    hanging(p, "fish_net", [(-8, 104, 190), (-8, -20, 188), (-26, -34, 34), (-34, 92, 22)], rng)
    forest.merge(p, forest.hanged(seed * 3 + 1, 14), (0, -66, 192), 12)
    return p


def net_catch(seed, height=330):
    """A crane on the bank whose net was pulled up full. Bends towards the right (+Y), the net hangs 150 beside the post."""
    p, rng = Part(f"NetCatch{seed}"), random.Random(seed + 1320)
    limb(p, [(0, -10, -60), (0, 0, height * 0.5), (-4, 20, height * 0.9), (-6, 80, height * 1.04), (-8, 156, height)], [14, 12, 10, 8, 6], 8, tint=BLACK_WOOD, rough=0.12, rng=rng)
    pole(p, (0, 6, height * 0.55), (-5, 78, height * 1.0), 6, rng=rng)
    top = (-8, 150, height - 4)
    rope(p, top, (top[0], top[1], top[2] - 52), radius=2.4)
    low, sides = height - 230, 24
    bag = growth.path([(5, height - 52), (34, height - 90), (62, height - 140), (67, height - 186), (46, low - 4), (6, low - 24)], 3)
    bulge, verts = growth.noise(rng, 46), []
    for r, z in bag:
        for i in range(sides):
            a = math.tau * i / sides
            far = r * (1 + 0.09 * bulge((math.cos(a) * r, math.sin(a) * r, z)) + 0.03 * math.cos(6 * a) * (z > low + 60))
            verts.append((top[0] + math.cos(a) * far, top[1] + math.sin(a) * far, z))
    rows = len(bag) - 1
    growth.put(p, verts, [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for j in range(rows) for i in range(sides)], "fish_net",
               [[((i + a) / sides * 2, -(j + b) / rows) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))] for j in range(rows) for i in range(sides)], rng=rng)
    growth.lashing(p, (top[0], top[1], height - 54), 5, rng, (0, 0, 0), 4, 1.8)
    forest.corpse_into(p, (top[0] + 14, top[1], low + 4), rng, 30, seat=True)
    forest.corpse_into(p, (top[0] - 2, top[1] - 6, low + 26), rng, 200, seat=True, lost=("handL",))
    for i, (x, y) in enumerate(((-52, -22), (-48, 26))):
        deadkit.arm(p, (top[0] + x * 0.7, top[1] + y, low + 52), (top[0] + x * 1.15, top[1] + y * 1.2, low + 36), (top[0] + x * 1.3, top[1] + y * 1.25, low + 4), i)
    forest.guts(p, (top[0] - 20, top[1] + 8, low - 10), 70, rng)
    return p


def wisp():
    """A light that nobody carries. Hangs in the air, so its origin is its middle."""
    p = Part("Wisp")
    growth.turned(p, shapes.ball(7.5, 7.5, 8.5, 13, 7), "wisp", smooth=True)
    for i in range(4):
        a = math.tau * i / 4
        c, s = math.cos(a), math.sin(a)
        growth.turned(p, shapes.tube([(c * 4, s * 4, 3), (c * 7 - s * 2, s * 7 + c * 2, 14 + i * 2), (c * 2 - s * 6, s * 2 + c * 6, 25 + i * 5)], [4.4, 3, 0], 8), "wisp", smooth=True)
    return p


# The circle

RUNES = (((0, -1, 0, 1), (0, -0.4, 0.6, -1), (0, 0.3, 0.6, -0.2)), ((-0.5, -1, -0.5, 1), (0.5, -1, 0.5, 1), (-0.5, 0.1, 0.5, -0.3)), ((0, -1, 0, 1), (-0.6, 0.6, 0, 1), (0.6, 0.6, 0, 1), (-0.5, -0.2, 0.5, -0.2)))


def menhir(seed, height=400, width=150, victim=None):
    """A standing stone. Its face looks towards the camera, with signs in which old blood still shines."""
    p, rng = Part(f"Menhir{seed}"), random.Random(seed + 1360)
    victim = seed % 3 == 0 if victim is None else victim
    thick, lean = width * 0.52, rng.uniform(-14, 14)
    face = growth.standing(p, rng, height, width, thick, lean)
    front = -thick / 2 * 1.06 - 3

    def mark(y0, z0, y1, z1, w=6):
        """A stroke of a sign: it lies in the stone and only its light stands out."""
        spots = [(y0 + (y1 - y0) * t, z0 + (z1 - z0) * t) for t in (0, 0.33, 0.67, 1)]
        line = [(face(y, z) - w * 0.1, y, z) for y, z in spots]
        groove = shapes.tube([(x + w * 0.35, y, z) for x, y, z in line], [w * 1.25, w * 1.35, w * 1.35, w * 1.15], 6)
        growth.solid(p, groove, "cliff_rock", tint=(0.16, 0.13, 0.15), sharp=None, rng=rng)
        growth.solid(p, shapes.tube([(x - w * 0.72, y, z) for x, y, z in line], [w * 0.4, w * 0.62, w * 0.58, w * 0.25], 6), "crystal", tint=(0.8, 0.8, 0.8), sharp=None, rng=rng)

    for k in range(3):
        z, big = height * (0.72 - k * 0.19), width * 0.17
        if victim and k:
            break
        for a, b, c, d in RUNES[(seed + k) % 3]:
            mark(lean * z / height + a * big, z + b * big, lean * z / height + c * big, z + d * big, 4.2)
    if victim:
        # Tied to it with rope, opened, and left for what comes out of the river
        z = height * 0.3
        at = lambda x, y, d: (front + x, y + lean * 0.4 + rng.uniform(-3, 3), z + d)
        forest.body(p, {"head": at(-22, 10, 82), "neck": at(-15, 0, 70), "hip": at(-15, 0, 4), "elbowL": at(-6, -44, 78), "elbowR": at(-6, 44, 80), "handL": at(6, -70, 108), "handR": at(6, 68, 112), "kneeL": at(-20, -13, -34), "kneeR": at(-18, 13, -36), "footL": at(-10, -11, -76), "footR": at(-10, 12, -78)}, rng, (0.5, 0.5, 0.6), kind=(seed // 3) % 2, droop=45)
        forest.guts(p, (front - 24, lean * 0.4, z + 12), 92, rng)
        for d in (-14, 52):
            growth.cut(p, (thick + 40, width * 1.12, 6), "tent_cloth", (-8, lean * 0.4, z + d), (0, 0, 0), tint=(0.6, 0.5, 0.4))
    for i in range(7):
        a = math.tau * i / 7 + rng.uniform(-0.3, 0.3)
        big = rng.uniform(0.6, 1.1)
        growth.small_stone(p, (math.cos(a) * thick * 0.78, math.sin(a) * width * 0.66, 3), (22 * big, 18 * big, 14 * big), rng, tint=(0.85, 0.84, 0.88), moss=0.1 if i % 3 == 0 else 0)
    return p


def fallen_stone(seed, height=300):
    """One that lies on its side along Y, half sunk. Low enough for the near side of the circle."""
    p = turn(menhir(seed + 50, height, 140, False), (90, 0, 0), (0, height / 2, 26))
    p.name = f"FallenStone{seed}"
    return p


def broken_stone(seed, height=95):
    p = menhir(seed + 70, height, 140, False)
    p.name = f"BrokenStone{seed}"
    return p


def duckboard(seed, length=230, width=150):
    """Boards laid over the mud along Y, just above it, for the way through."""
    p = deck(seed + 30, length, width, 0.35, False)
    p.verts = [(x, y, z + 4 if z > -9 else z) for x, y, z in p.verts]
    p.name = f"Duckboard{seed}"
    return p


def trilithon(seed, height=380, gap=250):
    """Two stones along Y that carry a third. Two dead hang from it."""
    p, rng = Part(f"Trilithon{seed}"), random.Random(seed + 1400)
    for side in (-1, 1):
        forest.merge(p, menhir(seed * 7 + side + 20, height, 135, False), (0, side * (gap / 2 + 60), 0))
    # The stone on top is hewn: cut flat on six sides, and then by the weather
    sides = [(tuple(float(s * (k == i)) for k in range(3)), 0.62) for i in range(3) for s in (-1, 1)]
    verts, faces = growth.cut_stone(rng, 95, (gap + 330) / 1.24, 69, planes=8, sides=26, rings=14, rough=0.025, extra=sides)
    verts = growth.moved((verts, faces), (0, 0, height + 30), (rng.uniform(-2.5, 2.5), 0, rng.uniform(-3, 3)))[0]
    growth.put(p, verts, faces, "cliff_rock", None, [0.55 + 0.45 * growth.smooth((v[2] - height + 20) / 70) for v in verts], 27, rng=rng)
    growth.lay_moss(p, verts, faces, [shapes._normal((v[0] / 118, v[1] / (gap + 330), (v[2] - height - 30) / 50)) for v in verts], -0.1, (-0.1, 0.1, 1), 60, rng, 4)
    for i, y in enumerate((-gap * 0.26, gap * 0.24)):
        forest.merge(p, forest.hanged(seed * 5 + i, 30 + 34 * i), (-46, y, height - 8), rng.uniform(-15, 15))
    return p


# Silk and eggs

def cocoon(p, at, length, rng, rot=(0, 0, 0), face=True):
    """Somebody wrapped in silk, from `at` downwards: one still sees shoulders, knees and a face that pushes through."""
    place = lambda q: tuple(a + b for a, b in zip(shapes.rotate(q, rot), at))
    profile = [(0.0, 0.0), (0.03, -0.02), (0.085, -0.09), (0.105, -0.17), (0.125, -0.25), (0.185, -0.33), (0.2, -0.42), (0.175, -0.55), (0.165, -0.64), (0.15, -0.74), (0.105, -0.86), (0.075, -0.95), (0.03, -1.0)]
    sides, lumps = 18, growth.noise(rng, length * 0.16)
    spread = growth.path(profile, 2)
    wound = lambda a, z: math.sin(a * 2 + z * 62) * 0.5 + math.sin(-a + z * 47) * 0.5  # Layers of silk run around it in two directions
    far = lambda a, z, r: length * r * (1 + 0.05 * lumps((math.cos(a) * 30, math.sin(a) * 30, z * length)) + 0.022 * wound(a, z))
    form = lambda a, z, r: (math.cos(a) * far(a, z, r) * (0.82 + 0.1 * math.exp(-((z + 0.66) / 0.07) ** 2)), math.sin(a) * far(a, z, r) * 1.06, z * length)
    verts, light = [], []
    for r, z in spread:
        for i in range(sides):
            a = math.tau * i / sides
            verts.append(place(form(a, z, max(r, 0.006))))
            light.append((0.8 + 0.2 * wound(a, z)) * (1.0 - 0.35 * max(0.0, -z - 0.5)))
    rows = len(spread) - 1
    growth.put(p, verts, [(j * sides + i, (j + 1) * sides + i, (j + 1) * sides + (i + 1) % sides, j * sides + (i + 1) % sides) for j in range(rows) for i in range(sides)] + [tuple(range(rows * sides, (rows + 1) * sides))[::-1]], "tent_cloth", None, light, None, (1.0, 0.98, 1.1), rng=rng)
    radius = lambda z: growth.along([r for r, _ in spread], next((j + (spread[j][1] - z) / max(1e-6, spread[j][1] - spread[j + 1][1]) for j in range(rows) if spread[j][1] >= z >= spread[j + 1][1]), rows) / rows)
    for k in range(12):
        start, pitch, side = rng.uniform(0, math.tau), rng.uniform(0.1, 0.2), 1 if k % 2 else -1
        line = []
        for i in range(15):
            a, z = start + side * i * 0.52, -0.08 - 0.072 * k - pitch * i / 14
            z = max(z, -0.98)
            q = form(a, z, radius(z))
            line.append(place((q[0] * 1.03, q[1] * 1.03, q[2])))
        growth.solid(p, shapes.tube(line, [0.5] + [1.15] * 13 + [0.5], 4), "silk", tint=(0.8, 0.77, 0.82), sharp=None, rng=rng)
    if face:
        deadkit.head(p, rng.choice((0, 1)), place((-length * 0.085, 0, -length * 0.315)), rot[2], -8, length / 172, lod=deadkit.HEAP)
    growth.solid(p, growth.moved(shapes.ball(length * 0.035, length * 0.075, length * 0.085, 12, 8), (-length * 0.135, length * 0.03, -length * 0.5)), "flesh", at, rot, (0.3, 0.2, 0.22), None, None, rng)
    for i in range(3):
        x, y, z = -length * 0.15, length * (0.0 + 0.03 * i), -length * 0.53
        growth.solid(p, shapes.tube([(x, y, z), (x - 2, y + 1, z - length * 0.06), (x + 3, y, z - length * rng.uniform(0.1, 0.2))], [2.2, 1.5, 0.7], 6), "guts", at, rot, (0.6, 0.45, 0.48), None, None, rng)


def hung_cocoon(seed, cord=90):
    """Origin at the branch, like the hanged."""
    p, rng = Part(f"HungCocoon{seed}"), random.Random(seed + 1440)
    growth.turned(p, shapes.tube([(0, 0, 4), (2, rng.uniform(-3, 3), -cord - 8)], [2.2, 3.2], 7), "silk")
    cocoon(p, (2, 0, -cord), rng.uniform(170, 200), rng, (rng.uniform(-5, 5), rng.uniform(-5, 5), rng.uniform(-25, 25)))
    return p


def silk_tree(seed, height=600):
    """A dead tree with webs in its arms and cocoons that hang from them."""
    p, rng = forest.bare_tree(seed + 40, height, False, 1.15), random.Random(seed + 1460)
    p.name = f"SilkTree{seed}"
    for i, (y, z, w, h) in enumerate(((-0.2, 0.86, 0.36, 0.42), (0.21, 0.8, 0.34, 0.36), (0.02, 1.0, 0.4, 0.4))):
        y, z, w, h = y * height, z * height, w * height, h * height
        hanging(p, "web", [(-30 - i * 16, y + w / 2, z + rng.uniform(-30, 20)), (-30 - i * 16, y - w / 2, z + rng.uniform(-30, 20)), (-48, y - w * 0.4, z - h), (-48, y + w * 0.42, z - h)], rng, belly=30)
    for i, (y, cord) in enumerate(((-0.25, 40), (0.24, 90))):
        forest.merge(p, hung_cocoon(seed * 3 + i, cord), (-34, y * height, height * 0.72), 0)
    return p


def web_wall(seed, width=300, height=270):
    """Sheets of silk between two crooked poles, along Y."""
    p, rng = Part(f"WebWall{seed}"), random.Random(seed + 1480)
    for side in (-1, 1):
        y = side * width / 2
        limb(p, [(0, y, -30), (rng.uniform(-10, 10), y * 0.96, height * 0.6), (rng.uniform(-16, 16), y * 0.86, height * 1.12)], [13, 10, 4], 7, tint=forest.PALE, rough=0.16, rng=rng)
    # Sheets of different height, pulled to one side, so that no two stretches look like washing on a line
    tilt = rng.choice((-1, 1)) * rng.uniform(0.16, 0.3)
    for i in range(3):
        x, near, far = -14 + i * 18, height * (1.02 + tilt - 0.17 * i), height * (1.0 - tilt - 0.12 * i)
        hanging(p, "web", [(x, width * 0.46, near), (x, -width * 0.46, far), (x - 26, -width * (0.56 - 0.1 * i), -8), (x - 26, width * (0.56 - 0.13 * i), -8)], rng, 6, 7, 58, 1)
    if seed % 2:
        cocoon(p, (-30, rng.uniform(-60, 60), height * rng.uniform(0.7, 0.84)), rng.uniform(140, 170), rng, (rng.uniform(-24, 24), 0, 0))
    return p


def egg(p, at, size, rng, split=False, tilt=None):
    """One sac, size is half its width. A split one has let something out."""
    x, y, z = at
    rot = tilt or (rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 360))
    glow = lambda q: 0.62 + 0.5 * min(1.0, max(0.0, (q + size) / (2.2 * size)))
    if not split:
        growth.turned(p, shapes.lathe([(0, -size * 0.7)] + [(max(0.01, r * (1 + 0.012 * math.sin(k * 5))), z) for k, (r, z) in enumerate(growth.path([(size * 0.72, -size * 0.6), (size, -size * 0.05), (size * 0.93, size * 0.45), (size * 0.62, size * 0.98), (size * 0.22, size * 1.27)], 3))] + [(0, size * 1.32)], 18), "egg_skin", (x, y, z + size * 0.62), rot, shade=glow, smooth=True)
    else:
        sides = 11
        for i in range(sides):
            a, b = math.tau * i / sides, math.tau * (i + 1) / sides
            top = [size * rng.uniform(0.35, 0.9) for _ in range(2)]
            ring = lambda r, q, h: (x + math.cos(q) * r, y + math.sin(q) * r, z + h)
            low, mid = [ring(size * 0.72, q, 0) for q in (a, b)], [ring(size * 1.02, q, size * 0.55) for q in (a, b)]
            tip = ring(size * 1.12, (a + b) / 2, size * 0.75 + top[0])
            for face in ([low[0], low[1], mid[1], mid[0]], [mid[0], mid[1], tip]):
                uv = [(q[1] / 210, q[2] / 210) for q in face]
                p.face(face, uv, "egg_skin", [(0.85, 0.8, 0.8)] * len(face), True)
                p.face(face[::-1], uv[::-1], "flesh", [(0.9, 0.7, 0.7)] * len(face), True)
        growth.turned(p, shapes.lathe([(0, 0), (size * 0.8, 0), (size * 0.86, 3), (0, 5)], 15), "guts", (x, y, z + size * 0.2), smooth=True)
        growth.turned(p, shapes.tube([(x - size * 0.8, y, z + size * 0.4), (x - size * 1.3, y + 5, z + 5), (x - size * 1.9, y - 6, z + 2)], [size * 0.2, size * 0.16, 2], 8), "guts", smooth=True)


def eggs(seed, count=5, size=22):
    """A clutch, held together by silk. size grows towards the boss: 16 to 60."""
    p, rng = Part(f"Eggs{seed}"), random.Random(seed + 1500)
    placed = []
    for i in range(count * 30):
        if len(placed) == count:
            break
        s = size * (rng.uniform(1.0, 1.25) if not placed else rng.uniform(0.5, 0.95))
        a, r = rng.uniform(0, math.tau), size * (0.0 if not placed else rng.uniform(1.0, 2.7))
        x, y = math.cos(a) * r, math.sin(a) * r * 1.3
        if all(math.hypot(x - u, y - v) > (s + w) * 0.84 for u, v, w in placed):
            egg(p, (x, y, -s * 0.12), s, rng, split=len(placed) == 2 and seed % 2 == 1)
            placed.append((x, y, s))
    for x, y, s in placed:
        for _ in range(3):
            a = rng.uniform(0, math.tau)
            far = s * rng.uniform(1.7, 2.6)
            growth.turned(p, shapes.tube([(x + math.cos(a) * s * 0.7, y + math.sin(a) * s * 0.7, s * 1.05), (x + math.cos(a) * s * 1.2, y + math.sin(a) * s * 1.2, s * 0.35), (x + math.cos(a) * far, y + math.sin(a) * far, 0)], [2.2, 1.8, 1.2], 7), "silk")
    return p


def nest(seed=1, radius=330):
    """A flat saucer of branches, bones and silk, low enough to fight on. The boss lies in it."""
    p, rng = Part("Nest"), random.Random(seed + 1540)
    for i in range(64):
        a, r = math.tau * i / 64 + rng.uniform(-0.06, 0.06), radius * rng.uniform(0.74, 1.05)
        reach, bend = rng.uniform(50, 110), a + math.pi / 2 + rng.uniform(-0.5, 0.5)
        x, y, z = math.cos(a) * r, math.sin(a) * r, rng.uniform(2, 13)
        ends = [(x - math.cos(bend) * reach, y - math.sin(bend) * reach, max(0, z - 5)), (x, y, z), (x + math.cos(bend) * reach, y + math.sin(bend) * reach, max(0, z - 6))]
        if i % 4 == 0:
            bone_stick(p, (x, y, z + 4), rng.uniform(40, 62), (90, 0, math.degrees(bend) + 90))
        else:
            limb(p, ends, [3, rng.uniform(5, 8), 2], 5, tint=forest.PALE if i % 3 else BLACK_WOOD, rng=rng)
    for i in range(30):
        a = math.tau * i / 30 + rng.uniform(-0.1, 0.1)
        growth.turned(p, shapes.tube([(math.cos(a) * radius * 0.1, math.sin(a) * radius * 0.1, 2), (math.cos(a + 0.1) * radius * 0.6, math.sin(a + 0.1) * radius * 0.6, 3), (math.cos(a) * radius * 1.35, math.sin(a) * radius * 1.35, 1)], [2.6, 2.2, 1.2], 7), "silk", tint=(0.8, 0.76, 0.8))
    for i in range(7):
        a = i * 0.9
        skull(p, (math.cos(a) * radius * 0.88, math.sin(a) * radius * 0.88, 6), 1.1, rng.uniform(-50, 50), rng.uniform(-20, 40))
    return p


def sleeping_brood():
    """The Broodmother asleep on her eggs, under silk: a swollen belly, folded legs, and a head that nobody notices at first.
    The game takes this away when she gets up. Faces the camera."""
    p, rng = Part("SleepingBrood"), random.Random(77)
    shade = lambda q: 0.5 + 0.6 * min(1.0, max(0.0, (q + 120) / 260))
    p.add(shapes.rock(190, 225, 150, 5, 0.07, 16, 10), "egg_skin", (110, 10, 128), (0, -8, 0), shade=shade, smooth=True)
    p.add(shapes.rock(96, 112, 82, 6, 0.12, 12, 8), "egg_skin", (-86, 0, 86), tint=(0.5, 0.26, 0.32), smooth=True)
    p.add(shapes.rock(48, 58, 42, 7, 0.14, 11, 7), "egg_skin", (-168, -4, 54), tint=(0.62, 0.32, 0.36), smooth=True)
    for i, (y, z, r) in enumerate(((-24, 70, 7), (22, 71, 7), (-40, 58, 4.5), (38, 58, 4.5), (-10, 82, 4), (9, 82, 4))):
        growth.turned(p, shapes.ball(r * 0.7, r, r * 0.55, 10, 5), "iron", (-205 + abs(y) * 0.45, y, z), tint=(0.05, 0.02, 0.04), smooth=True)
    for side in (-1, 1):
        growth.turned(p, shapes.tube([(-204, side * 14, 46), (-232, side * 22, 30), (-236, side * 8, 6)], [9, 7, 0.5], 10), "bone", tint=(0.55, 0.34, 0.3), smooth=True)
        for k, (x, reach, high) in enumerate(((-120, 210, 190), (-70, 262, 238), (-10, 280, 252), (60, 268, 226))):
            root, knee = (x, side * 74, 92), (x - 30 + k * 18, side * reach, high)
            shin, foot = (x - 58 + k * 14, side * (reach + 62), 96), (x - 96 + k * 24, side * (reach - 14), 0)
            limb(p, [root, tuple((a + b) / 2 + c for a, b, c in zip(root, knee, (0, 0, 24))), knee, shin, foot], [22, 20, 15, 11, 2], 8, "egg_skin", (0.4, 0.2, 0.26), 0.12, rng)
            for t in (0.3, 0.6, 0.9):
                at = tuple(a + (b - a) * t for a, b in zip(root, knee))
                growth.turned(p, shapes.tube([at, (at[0] - 8, at[1] + side * 6, at[2] + 44)], [4, 0], 7), "bone", tint=(0.45, 0.26, 0.26))
    # Sores on her back, out of which the next ones look
    for i in range(12):
        a, up = rng.uniform(-1.2, 1.2), rng.uniform(0.35, 1.0)
        n = shapes._normal((-math.cos(a) * (1.1 - up * 0.6), math.sin(a), up))
        at = (110 + n[0] * 176, 10 + n[1] * 208, 128 + n[2] * 140)
        r = rng.uniform(15, 30)
        growth.turned(p, shapes.ball(r, r, r * 0.8, 13, 6), "egg_skin", at, tint=(1.1, 0.8, 0.76), smooth=True)
        growth.turned(p, shapes.ball(r * 0.34, r * 0.34, r * 0.34, 9, 5), "crystal", tuple(q + w * r * 0.72 for q, w in zip(at, n)), smooth=True)
    # The silk over her
    for i in range(4):
        y = -150 + i * 100
        hanging(p, "web", [(30 + 14 * i, y + 95, 292 - abs(y + 0) * 0.35), (30 + 14 * i, y - 75, 292 - abs(y - 20) * 0.35), (-120, y - 90, 118), (-120, y + 90, 118)], rng, belly=-26)
    return p


def gallows(seed, width=420, height=400):
    """Two posts and a beam along Y, for four. Stands on the hill of the next area."""
    p, rng = Part(f"Gallows{seed}"), random.Random(seed + 1600)
    for side in (-1, 1):
        y = side * width / 2
        foot, head = (0, y * 1.03, -40), (0, y, height)
        growth.timber(p, foot, head, 27, rng, OLD_WOOD, wear=1.3)
        growth.timber(p, (0, y, height - 104), (0, y - side * 92, height + 2), 16, rng, OLD_WOOD)
        for z in (height * 0.45, height - 26):
            growth.strap(p, (28, 28), (0, y * (1.03 - 0.03 * (z + 40) / (height + 40)), z), rng)
        for k in range(6):
            a = math.tau * k / 6 + rng.uniform(-0.3, 0.3)
            growth.small_stone(p, (math.cos(a) * 29, y * 1.02 + math.sin(a) * 29, 3), (17, 14, 11), rng, sides=10, rings=7, moss=0.1 if k % 3 == 0 else 0)
    growth.timber(p, (0, -width / 2 - 65, height + rng.uniform(4, 12)), (0, width / 2 + 65, height + rng.uniform(4, 12)), 27, rng, OLD_WOOD, wear=1.3)
    for i in range(4):
        if (i + seed) % 4 != 1:
            forest.merge(p, forest.hanged(seed * 4 + i, 36 + 22 * (i * 2 % 3)), (0, -width * 0.36 + i * width * 0.24, height - 4), rng.uniform(-30, 30))
    return p
