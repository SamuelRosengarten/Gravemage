"""Everyone who fights in the Red Courtyard. Original designs.

The camera looks down at 42 degrees and one pixel is 2 cm, so rank and front are told by what is seen from above: helmet, crest,
shoulders, cape and weapon. Each figure has one pale, one mid and one saturated colour, and only gaps are nearly black.
"""

import math
import random

import numpy as np

from acting import frame, unit
from figures import along, around_legs, cape, edge_blade, hoop, limb, loft, mix, sheet, share, skirt, slab, smooth_step, spike
from rpg_mesh import ball, box, cone, cylinder, dome, gem, lathe, rock, times

VOID = (0.012, 0.009, 0.018)
STEEL, DARK_STEEL, MAIL = (0.115, 0.125, 0.165), (0.058, 0.058, 0.082), (0.055, 0.052, 0.07)
GOLD, BRASS, RUST = (0.62, 0.36, 0.09), (0.36, 0.21, 0.08), (0.22, 0.085, 0.035)
CRIMSON, WINE = (0.36, 0.018, 0.026), (0.15, 0.011, 0.024)
IVORY, BONE, OLD_BONE = (0.62, 0.54, 0.42), (0.66, 0.55, 0.37), (0.42, 0.32, 0.19)
LEATHER, WOOD, DARK_WOOD = (0.17, 0.085, 0.042), (0.22, 0.115, 0.05), (0.1, 0.055, 0.03)
FLESH, MEAT, FAT = (0.42, 0.05, 0.05), (0.3, 0.02, 0.026), (0.6, 0.38, 0.24)
FUR = (0.17, 0.135, 0.12)
SPIRIT = (0.08, 0.62, 1.0)


# Shared parts

def human_bones(m, hip=(0, 10, 46), knee=(5, 12, 27), ankle=(0, 12, 8), shoulder=(0, 22, 84), elbow=(-4, 33, 66), hand=(16, 34, 52), neck=92, weapon=True):
    """The eight bones every biped of the game has, in the same order, and then the ones that make it bend."""
    flip = lambda p: (p[0], -p[1], p[2])
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, hip[2]), "root")
    m.bone("body", (0, 0, hip[2] + 4), "hips")
    m.bone("head", (0, 0, neck), "body")
    m.bone("arm_l", shoulder, "body")
    m.bone("arm_r", flip(shoulder), "body")
    m.bone("leg_l", hip, "hips")
    m.bone("leg_r", flip(hip), "hips")
    m.bone("fore_l", elbow, "arm_l")
    m.bone("fore_r", flip(elbow), "arm_r")
    m.bone("palm_l", hand, "fore_l")
    m.bone("weapon" if weapon else "palm_r", flip(hand), "fore_r")
    m.bone("shin_l", knee, "leg_l")
    m.bone("shin_r", flip(knee), "leg_r")
    m.bone("foot_l", ankle, "shin_l")
    m.bone("foot_r", flip(ankle), "shin_r")
    m.joints = dict(hip=hip, knee=knee, ankle=ankle, shoulder=shoulder, elbow=elbow, hand=hand)


def flipped(p, side):
    return (p[0], p[1] * side, p[2])


def bone_shaft(a, b, radius):
    """A long bone with knuckles at both ends."""
    way = lambda t: tuple(p + (q - p) * t for p, q in zip(a, b))
    return limb([a, way(0.16), way(0.5), way(0.84), b], [radius * 1.5, radius * 0.9, radius * 0.75, radius * 0.9, radius * 1.45], 7)


def armoured_leg(m, side, steel, trim, thick=1.0):
    j, name = m.joints, "l" if side > 0 else "r"
    hip, knee, ankle = (flipped(j[k], side) for k in ("hip", "knee", "ankle"))
    m.add(limb([hip, mix(hip, knee, 0.6), knee], [9.5 * thick, 8.8 * thick, 7 * thick], 8), MAIL, bone=f"leg_{name}")
    k, a = knee, ankle
    m.add(loft([(a[0] + 0.5, a[1], a[2] - 3, 6.5 * thick, 6.2 * thick), (a[0] + 1, a[1], a[2] + 3, 5.8 * thick, 5.4 * thick), (a[0] + 1.5, a[1], a[2] + 10, 7.8 * thick, 7.2 * thick),
                (k[0] + 0.5, k[1], k[2] - 2, 8.2 * thick, 7.6 * thick), (k[0], k[1], k[2] + 1, 6 * thick, 6 * thick)], 8), steel, bone=f"shin_{name}", kind="metal", smooth=False)
    m.add(ball(6.4 * thick, 7 * thick, 6 * thick, 8, 5), trim, (k[0] + 3.5, k[1], k[2] + 1), bone=f"shin_{name}", kind="metal", smooth=False)
    foot(m, side, steel, thick)


def foot(m, side, color, thick=1.0, kind="metal"):
    x, y, _ = flipped(m.joints["ankle"], side)
    name = "foot_l" if side > 0 else "foot_r"
    m.add(loft([(x + 3, y, 0, 11 * thick, 6.4 * thick), (x + 3.5, y, 3.5, 11.6 * thick, 6.8 * thick), (x + 1.5, y, 7.5, 8 * thick, 5.8 * thick), (x - 1, y, 11, 4.8 * thick, 4.8 * thick)], 8, 0.4),
          color, bone=name, kind=kind, smooth=False)


def bare_leg(m, side, thick=1.0):
    """What is left below a torn trouser leg."""
    j, name = m.joints, "l" if side > 0 else "r"
    hip, knee, ankle = (flipped(j[k], side) for k in ("hip", "knee", "ankle"))
    m.add(limb([hip, mix(hip, knee, 0.55), mix(hip, knee, 0.9)], [9 * thick, 8.6 * thick, 8.8 * thick], 8), times(MAIL, 1.2), bone=f"leg_{name}")
    m.add(ball(5.4, 5.6, 4.6, 8, 5), FLESH, mix(hip, knee, 0.98), bone=f"leg_{name}", kind="flesh")
    m.add(bone_shaft(knee, ankle, 4.0 * thick), BONE, bone=f"shin_{name}", kind="bone")
    x, y, _ = ankle
    m.add(loft([(x + 2, y, 0, 8, 5), (x + 2.5, y, 3, 8.4, 5.2), (x, y, 7, 4.5, 4)], 7), OLD_BONE, bone=f"foot_{name}", kind="bone", smooth=False)
    for toe in (-3.4, 0, 3.4):
        m.add(limb([(x + 7, y + toe, 2.6), (x + 13, y + toe * 1.3, 1.6)], [2, 1.5], 5), BONE, bone=f"foot_{name}", kind="bone")


def mailed_arm(m, side, steel, thick=1.0, sleeve=MAIL, glove=None):
    j, name = m.joints, "l" if side > 0 else "r"
    shoulder, elbow, hand = (flipped(j[k], side) for k in ("shoulder", "elbow", "hand"))
    m.add(limb([shoulder, mix(shoulder, elbow, 0.5), elbow], [8 * thick, 7.6 * thick, 6.4 * thick], 8), sleeve, bone=f"arm_{name}")
    m.add(ball(6.2 * thick, 6.2 * thick, 6 * thick, 8, 5), steel, elbow, bone=f"fore_{name}", kind="metal", smooth=False)
    m.add(limb([mix(elbow, hand, 0.18), mix(elbow, hand, 0.5), mix(elbow, hand, 0.82)], [5.8 * thick, 6.8 * thick, 8.2 * thick], 8), steel, bone=f"fore_{name}", kind="metal", smooth=False)
    m.add(ball(6.6 * thick, 6.2 * thick, 6 * thick, 8, 5), glove or DARK_STEEL, hand, bone=f"fore_{name}", kind="metal")


def bare_arm(m, side, thick=1.0):
    j, name = m.joints, "l" if side > 0 else "r"
    shoulder, elbow, hand = (flipped(j[k], side) for k in ("shoulder", "elbow", "hand"))
    m.add(bone_shaft(shoulder, elbow, 3.7 * thick), BONE, bone=f"arm_{name}", kind="bone")
    m.add(limb([mix(shoulder, elbow, 0.05), mix(shoulder, elbow, 0.4), mix(shoulder, elbow, 0.75)], [7, 5.6, 2.6], 7), FLESH, bone=f"arm_{name}", kind="flesh")
    m.add(bone_shaft(elbow, hand, 3.2 * thick), BONE, bone=f"fore_{name}", kind="bone")
    m.add(ball(5.2, 5.4, 5.2, 8, 5), OLD_BONE, hand, bone=f"fore_{name}", kind="bone")


def lames(m, bone, at, size, color, trim, count=3, tilt=0, drop=0.62):
    """Shoulder plate of overlapping bands, seen from above as a stack of bright rims. at is its top, on the left side."""
    x, y, z = at
    side = 1 if y > 0 else -1
    for i in range(count):
        grow = 1 + 0.10 * i
        out, down = i * size * 0.34, i * size * 0.40
        shell = lambda s: [(0, 0, 0, s * 0.96, s * 0.9), (0, 0, s * 0.18, s, s * 0.94), (0, 0, s * 0.5, s * 0.74, s * 0.68), (0, 0, s * 0.68, 0, 0)]
        m.add(loft(shell(size * grow * (1 - 0.06 * i)), 10), times(color, 0.62) if i % 2 else color, (x, y + side * out, z - down - size * drop), (side * -(14 + 13 * i) + tilt, 0, 0), bone=bone, kind="metal", smooth=False)
        if trim:
            r = size * grow * (1 - 0.06 * i)
            m.add(hoop(r * 0.84, r * 1.06, -r * 0.03, r * 0.12, 10), trim, (x, y + side * out, z - down - size * drop), (side * -(14 + 13 * i) + tilt, 0, 0), bone=bone, kind="metal", wear=1.0)


def slit_eyes(m, x, y, z, long, high, color=SPIRIT, slant=10, bone="head"):
    """Two burning slits, at least two pixels high."""
    m.pair(ball(2.4, long, high, 8, 5), color, (x, y, z), (slant, 0, 0), bone=bone, glow=True)


def arc(radius, start, end, rows, columns=8, thick=2.2, x=0.0, squash=1.0):
    """Curved plate around the head or chest. rows are (z, extra radius)."""
    angle = lambda j: math.radians(start + (end - start) * j / columns)
    return sheet([[(x + (radius + more) * math.cos(angle(j)), (radius + more) * squash * math.sin(angle(j)), z) for j in range(columns + 1)] for z, more in rows], thick)


def helmet(m, steel, trim, z=0.0, x=0.0, wide=1.0, cheeks=True, nasal=True):
    """Dome, dark face, brow band, cheek plates and nose guard. The eyes sit in front of the dark at z + 105."""
    r = 16.5 * wide
    m.add(loft([(x, 0, z + 90, r * 0.8, r * 0.8), (x, 0, z + 97, r * 0.98, r * 0.97), (x, 0, z + 108, r * 1.04, r), (x - 0.5, 0, z + 117, r * 0.88, r * 0.84), (x - 1.5, 0, z + 124, r * 0.5, r * 0.46), (x - 2, 0, z + 127, 0, 0)], 12),
          steel, bone="head", kind="metal", smooth=False)
    m.add(arc(r + 0.6, -64, 64, [(z + 111.5, 0), (z + 105, 0.6), (z + 98, 0.4)], 8, 2, x), VOID, bone="head", kind="void", dirt=0)
    m.add(arc(r + 0.4, -20, 20, [(z + 100, 0.4), (z + 88, -2.5)], 3, 2, x), VOID, bone="head", kind="void", dirt=0)
    m.add(arc(r + 1.4, -82, 82, [(z + 115.5, -1), (z + 110.5, 1.4)], 10, 2.6, x), trim, bone="head", kind="metal", smooth=False, wear=1)
    if cheeks:
        for side in (1, -1):
            m.add(arc(r + 1.2, side * 17, side * 84, [(z + 100.5, 0.6), (z + 94, 0.4), (z + 87.5 , -2.2)], 5, 2.4, x), steel, bone="head", kind="metal", smooth=False, wear=1)
    if nasal:
        m.add(limb([(x + r + 2.4, 0, z + 112), (x + r + 3.6, 0, z + 105), (x + r + 3, 0, z + 98)], [2.2, 2, 2.6], 5), trim, bone="head", kind="metal", smooth=False, wear=1)


def plume(path, width, tall, seed, columns=2):
    """Horsehair along a curve, taller than wide, with a ragged lower edge."""
    chance = random.Random(seed)
    grid = []
    for i, (x, y, z) in enumerate(path):
        k = 1.0 - 0.25 * (i / (len(path) - 1))
        hang = tall * k * (chance.uniform(0.7, 1.1) if i else 0.6)
        grid.append([(x + 0.3 * hang, y, z - hang), (x, y - width * k, z - hang * 0.35), (x, y, z), (x, y + width * k, z - hang * 0.35), (x + 0.3 * hang + 0.1, y + 0.4, z - hang)])
    ends = [[(path[0][0] + 1, 0, path[0][2] - 4)] * 5] + grid + [[(path[-1][0] - 1, path[-1][1], path[-1][2] - tall * 1.0)] * 5]
    verts, faces = [], []
    for row in ends:
        verts += row[:4]
    rows = len(ends)
    for i in range(rows - 1):
        for j in range(4):
            a, b = i * 4 + j, i * 4 + (j + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces += [(3, 2, 1, 0), tuple(range((rows - 1) * 4, rows * 4))]
    return verts, faces


def ribs(m, x, z, width, depth, rows=3, gap=6.5, side=(-1, 1), bone="body", color=BONE, thick=1.9):
    for i in range(rows):
        w, h = width * (1 - 0.07 * i), z - i * gap
        for s in side:
            m.add(limb([(x - depth * 0.55, s * w * 0.75, h + 3), (x + depth * 0.2, s * w, h + 1), (x + depth * 0.8, s * w * 0.68, h - 1.5), (x + depth, s * 2.5, h - 1)], [thick * 0.8, thick, thick, thick * 0.9], 6), color, bone=bone, kind="bone")


def tatters(m, bone, points, long, color, seed, width=3.4):
    chance = random.Random(seed)
    for x, y, z in points:
        l = long * chance.uniform(0.7, 1.25)
        m.add(sheet([[(x, y - width, z), (x + 0.6, y, z), (x, y + width, z)], [(x + 1, y - width * 0.8, z - l * 0.6), (x + 1.8, y, z - l * 0.6), (x + 1, y + width * 0.7, z - l * 0.55)],
                     [(x, y - width * 0.2, z - l), (x + 0.4, y, z - l * 1.05), (x, y + width * 0.15, z - l * 0.92)]], 1.6), color, bone=bone)


def cloak(m, rows, color, seed, chains, tear=16, pattern=None, top="body", columns=12, folds=2.2, wrap=0.3, stiff=0.16, behind=5, cell=None):
    """A cape on its own bones, one chain per entry of chains = ((y, names suffix), ...). rows as in figures.cape."""
    count = 3
    zs = [r[1] for r in rows]
    xs = [r[0] for r in rows]
    at = lambda z: next(((xs[i] + (xs[i + 1] - xs[i]) * (zs[i] - z) / max(1e-6, zs[i] - zs[i + 1])) for i in range(len(zs) - 1) if zs[i] >= z >= zs[i + 1]), xs[-1])
    long = zs[0] - zs[-1]
    stops = [zs[0] - long * k for k in (0.06, 0.38, 0.70, 1.0)]
    names = {}
    for y, suffix in chains:
        bones = [f"cape{i + 1}{suffix}" for i in range(count)]
        parent = top
        for i, bone in enumerate(bones):
            m.bone(bone, (at(stops[i]), y * (1 + 0.35 * i), stops[i]), parent)
            parent = bone
        m.chain(bones, (at(stops[3]), y * 2.05, stops[3]), stiff, 1.0, behind)
        names[y] = bones
    lines = {y: along([top] + bones, [zs[0], stops[0] - long * 0.10, stops[1] - long * 0.14, stops[2] - long * 0.12]) for y, bones in names.items()}

    def weigh(p):
        if len(lines) == 1:
            return next(iter(lines.values()))(p)
        (ya, a), (yb, b) = sorted(lines.items())
        t = smooth_step(ya * 1.2, yb * 1.2, p[1])
        total = {}
        for part, amount in ((a(p), 1 - t), (b(p), t)):
            for bone, w in part:
                total[bone] = total.get(bone, 0) + w * amount
        return share(*sorted(total.items(), key=lambda q: -q[1])[:4])

    # Twice the rows, or the outline shell and the finer painted cloth would bend differently and cut through each other.
    rows = [r for a, b in zip(rows, rows[1:]) for r in (a, mix(a, b, 0.5))] + [rows[-1]]
    m.add(cape(rows, seed, tear, columns, folds, wrap), color, bone=weigh, pattern=pattern, cell=cell)


def crest_bones(m, name, points, stiff=0.35, parent="head"):
    """Chain through points, for plumes and other things that nod after the head."""
    for i, p in enumerate(points[:-1]):
        m.bone(f"{name}{i + 1}", p, parent)
        parent = f"{name}{i + 1}"
    m.chain([f"{name}{i + 1}" for i in range(len(points) - 1)], points[-1], stiff, 0.8)


def soaked(top, hem, high, low, trim=None, at=None):
    """Cloth that gets darker towards the hem, in ragged tongues. trim is a band of another colour around height at."""
    def paint(x, y, z, c):
        tongue = 5 * math.sin(y * 0.55) + 3 * math.sin(y * 1.3 + 2)
        t = smooth_step(high, low, z + tongue)
        color = mix(top, hem, t)
        # Every other fold lies in the shade
        color = times(color, 0.72 if math.sin(y * 0.62 + z * 0.03) > 0.35 else 1.0)
        return trim if trim and at and abs(z - at) < 1.8 else color
    return paint


# The Oathbroken

def oathbroken(m):
    """Foot soldier: kettle helmet, one shoulder of armour, one arm and one leg of bone, a round shield with a bite taken out of it."""
    human_bones(m)
    armoured_leg(m, -1, STEEL, BRASS)
    bare_leg(m, 1)
    # Quilted coat, torn open over the left ribs.
    m.add(loft([(0, 0, 42, 13, 16), (0, 0, 50, 14, 16.5), (0, 0, 58, 13.5, 16), (0, 0, 70, 15, 19), (-1, 0, 82, 13, 18), (-1, 0, 89, 7, 9), (-1, 0, 91, 0, 0)], 12), times(MAIL, 1.25), bone="body")
    m.add(ball(9, 11, 12, 9, 6), MEAT, (7, 8, 63), bone="body", kind="flesh")
    ribs(m, 3, 71, 15, 16, 3, 6, (1,))
    plates = [[(math.cos(a) * (15.5 + 2.2 * math.sin(math.pi * i / 4)) - 0.5, math.sin(a) * (17 + 2.4 * math.sin(math.pi * i / 4)), 57 + i * 7.2) for a in (math.radians(d) for d in range(-130, 31, 20))] for i in range(5)]
    m.add(sheet(plates, 2.6), STEEL, bone="body", kind="metal", smooth=False)
    # Surcoat: one torn panel in front, one behind.
    crest = lambda x, y, z, c: IVORY if abs(y + 2) < 3.4 else None
    m.add(skirt([(16, 18.5, 56), (19, 21, 44), (22, 24, 30), (22, 24, 18)], 4, 11, 16, 0.07), CRIMSON, bone=around_legs(50, 26, 0.85), pattern=crest)
    m.add(lathe([(0, 53), (17, 53), (17.5, 57.5), (0, 58)], 12), LEATHER, bone="body")
    m.add(box(4, 8, 7, 0.2), BRASS, (17.5, -2, 55), bone="body", kind="metal", smooth=False)
    # Shoulders
    mailed_arm(m, -1, STEEL)
    lames(m, "arm_r", (0, -20, 95), 14.5, STEEL, BRASS, 3)
    bare_arm(m, 1)
    m.add(ball(8, 7.5, 6.5, 9, 6), FLESH, (-0.5, 21, 86), bone="arm_l", kind="flesh")
    tatters(m, "arm_l", ((5, 24, 84), (-5, 25, 84)), 12, times(MAIL, 1.5), 4)
    # Scrap of a cape
    cloak(m, [(-12, 90, 15), (-19, 76, 19), (-24, 58, 22), (-28, 38, 23)], CRIMSON, 9, ((0, ""),), 20, columns=9, folds=3.2, pattern=soaked(CRIMSON, WINE, 62, 36))
    m.add(limb([(-9, -16, 91), (3, -13, 91), (11, 0, 88), (5, 13, 90), (-9, 16, 90)], [4, 4.6, 4.2, 4.6, 4], 7), WINE, bone="body")
    # Sallet: open face, a long tail over the neck, a split in the dome
    m.add(limb([(-7, 0, 91), (2, 0, 90), (5, 0, 92)], [12, 13, 10], 10), MAIL, bone="head")
    helmet(m, STEEL, BRASS)
    m.add(skirt([(-1, 17.2, 17, 101), (-2, 20, 19.5, 96), (-4, 25, 21, 91)], 2, 0, 9, 0.02, math.radians(82), math.radians(278), 2.4), STEEL, bone="head", kind="metal", smooth=False, wear=1)
    m.add(limb([(-2, 9, 124.4), (3, 12.5, 121), (5, 15, 115)], [0.6, 2, 0.6], 4), VOID, bone="head", kind="void", dirt=0)
    slit_eyes(m, 18.6, 7.2, 105.5, 4.8, 2.7)
    m.add(limb([(15, 4.5, 93.5), (18, 0, 92.5), (15, -4.5, 93.5)], [2.6, 3, 2.6], 6), OLD_BONE, bone="head", kind="bone")
    # What is left of a plume
    path = [(2, 0, 127), (-7, 0, 136), (-20, 0, 134), (-29, 0, 122)]
    crest_bones(m, "plume", path[1:], 0.4)
    m.add(plume(path, 5.2, 13, 6), CRIMSON, bone=along(["head", "plume1", "plume2"], [0, -12, -24], 0))
    # Longsword
    x, y, z = flipped(m.joints["hand"], -1)
    longsword(m, (x, y, z), 74, 13)
    # Shield on the bone arm
    x, y, z = m.joints["hand"]
    outline = []
    for i in range(16):
        a = math.tau * i / 16
        r = 21 * (0.72 if i in (2, 3) else 0.86 if i in (1, 4) else 1.0)
        outline.append((r * math.cos(a), r * math.sin(a)))
    half = lambda px, py, pz, c: (IVORY if (py - y) * 0.8 + (pz - z) * 0.6 < 0 else CRIMSON) if math.hypot(py - y, pz - z) < 16.6 else None
    m.add(slab(outline, 4.5, 5, 0.84), STEEL, (x + 5, y, z), bone="palm_l", kind="metal", smooth=False, pattern=half, cell=5)
    m.add(ball(5, 6, 6, 9, 5), BRASS, (x + 12, y, z), bone="palm_l", kind="metal", smooth=False)
    m.blood((14, 9, 60), 13)
    m.blood((21, 0, 24), 17, 0.9)
    m.blood((8, 22, 82), 10)
    m.blood((16, 34, 44), 12, 0.8)
    return 1.0


def longsword(m, hand, length, width, steel=(0.34, 0.35, 0.41), guard=BRASS):
    x, y, z = hand
    m.add(limb([(x - 11, y, z), (x + 7, y, z)], [2.4, 2.4], 7), LEATHER, bone="weapon")
    m.add(ball(3.6, 3.6, 3.6, 8, 5), guard, (x - 13, y, z), bone="weapon", kind="metal")
    m.add(limb([(x + 9.5, y, z - 13), (x + 7.5, y, z), (x + 9.5, y, z + 13)], [2.6, 3.2, 2.6], 6), guard, bone="weapon", kind="metal", smooth=False)
    w = width / 2
    m.add(edge_blade([(0, -w, w), (length * 0.3, -w * 0.96, w * 0.96), (length * 0.62, -w * 0.9, w * 0.9), (length * 0.84, -w * 0.78, w * 0.78), (length, 0, 0)], 4.2,
                     notches=((length * 0.2, 1, 2.2), (length * 0.47, -1, 3), (length * 0.72, 1, 2.6))), steel, (x + 9, y, z), bone="weapon", kind="metal", smooth=False, wear=0.7, cell=6)
    m.blood((x + 9 + length * 0.82, y, z), length * 0.26, 1.3)


def great_axe(m, hand, reach=60):
    x, y, z = hand
    m.add(limb([(x - 24, y, z), (x + 10, y, z), (x + reach + 6, y, z)], [2.6, 2.5, 2.8], 7), DARK_WOOD, bone="weapon")
    for at in (-20, -4, 14):
        m.add(lathe([(0, -1.6), (3.5, -1.6), (3.5, 1.6), (0, 1.6)], 7), LEATHER, (x + at, y, z), (0, 90, 0), bone="weapon")
    c = x + reach - 8
    blade = [(-7, 4), (-13, 20), (-21, 30), (-7, 33), (8, 30), (17, 21), (9, 14), (7, 4)]
    m.add(slab([(-u, v) for u, v in blade], 3.4, 0.0, 0.72), STEEL, (c, y, z), (0, 0, -90), bone="weapon", kind="metal", smooth=False, wear=1.0, cell=7)
    m.add(limb([(c, y, z - 3), (c - 1, y, z - 11), (c - 6, y, z - 20)], [4, 3, 0], 5), DARK_STEEL, bone="weapon", kind="metal", smooth=False)
    m.add(box(13, 7, 9, 0.2), BRASS, (c, y, z), bone="weapon", kind="metal", smooth=False)
    m.blood((c, y, z + 30), 14, 1.3)


def veteran(m):
    """Broad and low: great helm with one horn left, a collar of fur, a wine cape and a shield like a door."""
    human_bones(m, hip=(0, 12, 45), knee=(5, 15, 27), ankle=(0, 15, 8), shoulder=(0, 27, 84), elbow=(-5, 40, 66), hand=(18, 38, 52), neck=91)
    for side in (1, -1):
        armoured_leg(m, side, DARK_STEEL, BRASS, 1.18)
    m.add(loft([(0, 0, 42, 16, 20), (1, 0, 50, 18, 21.5), (1.5, 0, 58, 18.5, 22), (0, 0, 70, 19, 25), (-1, 0, 82, 16, 24), (-2, 0, 90, 9, 12), (-2, 0, 92, 0, 0)], 14), DARK_STEEL, bone="body", kind="metal", smooth=False)
    # Belly torn open under the breastplate
    m.add(ball(7, 10, 7, 9, 6), MEAT, (15, 6, 58), bone="body", kind="flesh")
    for i, (gy, gz) in enumerate(((1, 55), (6, 53), (11, 55))):
        m.add(limb([(19, gy - 2, gz + 3), (22, gy, gz - 3), (20.5, gy + 1, gz - 9 - 3 * i)], [2.4, 2.8, 2], 6), FLESH, bone="body", kind="flesh")
    plates = [[(math.cos(a) * r + 0.5, math.sin(a) * r * 1.22, z) for a in (math.radians(d) for d in range(-100, 101, 20))] for z, r in ((65, 20), (72, 21.6), (80, 20), (86, 15))]
    m.add(sheet(plates, 3), STEEL, bone="body", kind="metal", smooth=False)
    m.add(skirt([(19, 23, 54), (22, 26, 42), (25, 28, 28), (25, 28, 16)], 6, 11, 16, 0.07), WINE, bone=around_legs(50, 26, 0.85), pattern=soaked(times(WINE, 1.5), WINE, 40, 20))
    for y, tilt in ((-17, 14), (17, -14), (0, 0)):
        m.add(slab([(-8, 9), (8, 9), (8.5, -6), (0, -12), (-8.5, -6)], 3, 2), DARK_STEEL, (20 if y == 0 else 15, y * 1.1, 45), (tilt, -10, y * 1.6), bone=around_legs(52, 30, 0.6), kind="metal", smooth=False, wear=1)
    m.add(lathe([(0, 51), (20.5, 51), (21, 56.5), (0, 57)], 12), LEATHER, bone="body")
    for side in (1, -1):
        mailed_arm(m, side, DARK_STEEL, 1.22)
        lames(m, "arm_l" if side > 0 else "arm_r", (0, 25 * side, 98), 17, STEEL, BRASS, 3)
    # Fur over the shoulders, matted with blood
    chance = random.Random(3)
    for ring, (r, z, long) in enumerate(((19, 90, 13), (14, 94, 12))):
        for i in range(15):
            a = math.tau * (i + 0.5 * ring) / 15
            m.add(limb([(math.cos(a) * r * 0.55 - 2, math.sin(a) * r * 0.9, z + 2), (math.cos(a) * r - 2, math.sin(a) * r * 1.4, z), (math.cos(a) * (r + long * 0.5) - 2, math.sin(a) * (r * 1.4 + long * 0.55), z - long * chance.uniform(0.7, 1.1))], [4, 5.4, 0], 5),
                  times(FUR, chance.uniform(0.8, 1.7)), bone="body", kind="bone", smooth=False, wear=0)
    cloak(m, [(-15, 90, 22), (-23, 74, 28), (-29, 52, 32), (-34, 30, 35), (-37, 10, 36)], WINE, 5, ((-13, "r"), (13, "l")), 17, columns=14, folds=3.4, pattern=soaked(times(WINE, 1.9), times(WINE, 0.9), 60, 20))
    # Great helm
    m.add(loft([(1, 0, 88, 15, 15), (1.5, 0, 98, 17.5, 17), (1.5, 0, 108, 18, 17), (0.5, 0, 120, 16.4, 15.6), (0, 0, 122.5, 14, 13.4), (0, 0, 123.5, 0, 0)], 8, 0.25, 0.5), STEEL, bone="head", kind="metal", smooth=False, wear=1)
    m.add(box(5, 30, 8, 0.1), VOID, (15.5, 0, 107.5), bone="head", kind="void", dirt=0)
    m.add(limb([(19.6, 0, 121), (20.8, 0, 107), (18.6, 0, 89)], [1.8, 2.6, 2.4], 5), BRASS, bone="head", kind="metal", smooth=False, wear=1)
    m.add(limb([(13, 16, 113), (19.6, 6, 113.6), (19.6, -6, 113.6), (13, -16, 113)], [2.2, 2.4, 2.4, 2.2], 5), BRASS, bone="head", kind="metal", smooth=False, wear=1)
    m.add(limb([(13, 15.5, 101), (19.4, 6, 101), (19.4, -6, 101), (13, -15.5, 101)], [1.6, 2, 2, 1.6], 5), DARK_STEEL, bone="head", kind="metal", smooth=False, wear=1)
    for y, z in ((6, 95), (10, 92), (-6, 95), (-10, 92)):
        m.add(ball(1.4, 1.5, 1.5, 5, 4), VOID, (18.4 - abs(y) * 0.16, y, z), bone="head", kind="void")
    slit_eyes(m, 18.4, 7.6, 107.3, 4.6, 2.7)
    m.add(limb([(0, 14, 115), (0, 27, 118), (3, 36, 129), (9, 35, 142)], [6.4, 6, 4.2, 0], 8), OLD_BONE, bone="head", kind="bone", smooth=False, pattern=lambda x, y, z, c: mix(OLD_BONE, IVORY, smooth_step(112, 140, z)))
    m.add(limb([(0, -14, 115), (0, -24, 117)], [6.4, 5.8], 8), OLD_BONE, bone="head", kind="bone", smooth=False)
    m.add(cone(4, 5, 5), BONE, (0, -25, 117.5), (70, 0, 0), bone="head", kind="bone", smooth=False)
    great_axe(m, flipped(m.joints["hand"], -1))
    # The shield, with a sun that somebody has crossed out
    x, y, z = m.joints["hand"]
    outline = [(-21, 24), (-8, 27), (2, 23), (9, 27), (21, 24), (22, 4), (15, -17), (0, -33), (-15, -17), (-22, 4)]
    def sign(px, py, pz, c):
        u, v = py - y, pz - z + 1
        if abs(u) > 17.5 - max(0, -v) * 0.42 or v > 21 or v < -24:
            return None
        if abs(u + v * 0.8) < 3.4:
            return (0.3, 0.012, 0.018)
        r, a = math.hypot(u, v), math.atan2(v, u)
        return IVORY if r < 7 or (r < 15 and math.cos(a * 8) > 0.15) else times(WINE, 1.7)
    m.add(slab(outline, 5, 6, 0.86), STEEL, (x + 8, y, z), bone="palm_l", kind="metal", smooth=False, pattern=sign, cell=4.6, wear=1)
    m.blood((x + 14, y + 4, z - 14), 13)
    m.blood((20, 5, 48), 14)
    m.blood((22, 0, 18), 18, 0.9)
    m.blood((8, 30, 92), 12, 0.8)
    return 1.0


def halberd(m, hand):
    x, y, z = hand
    m.add(limb([(x - 60, y, z), (x, y, z), (x + 66, y, z)], [2.5, 2.7, 2.5], 7), DARK_WOOD, bone="weapon")
    m.add(cone(3.4, 9, 6), GOLD, (x - 58, y, z), (0, -90, 0), bone="weapon", kind="metal", smooth=False)
    for at in (-30, 30, 42):
        m.add(lathe([(0, -2), (4, -2), (4, 2), (0, 2)], 7), GOLD, (x + at, y, z), (0, 90, 0), bone="weapon", kind="metal", smooth=False)
    c = x + 58
    blade = [(-9, 3), (-15, 15), (-22, 27), (-9, 32), (6, 31), (20, 25), (11, 14), (8, 3)]
    m.add(slab([(-u, v) for u, v in blade], 3.6, 0.0, 0.7), (0.17, 0.18, 0.23), (c, y, z), (0, 0, -90), bone="weapon", kind="metal", smooth=False, wear=1.0, cell=7)
    m.add(limb([(c, y, z - 2), (c + 3, y, z - 12), (c - 4, y, z - 24)], [5, 3.6, 0], 5), STEEL, bone="weapon", kind="metal", smooth=False, wear=1)
    m.add(edge_blade([(0, -4, 4), (6, -5.5, 5.5), (34, 0, 0)], 4.5), (0.2, 0.21, 0.26), (x + 66, y, z), bone="weapon", kind="metal", smooth=False, wear=1)
    m.add(limb([(x + 36, y, z), (x + 34, y + 2, z - 7), (x + 26, y + 1, z - 17), (x + 28, y - 1, z - 30)], [3.4, 5, 5, 0], 6, 0.5), CRIMSON, bone="weapon")
    m.blood((c, y, z + 28), 17, 1.2)
    m.blood((x + 96, y, z), 16, 1.2)


def captain(m):
    """Tall and straight: gilded plate, a fan of red horsehair across the helm, an ivory cape that has soaked up the court."""
    human_bones(m, hip=(0, 11, 54), knee=(5, 13, 31), ankle=(0, 13, 8), shoulder=(0, 26, 98), elbow=(-5, 38, 78), hand=(18, 36, 62), neck=106)
    for side in (1, -1):
        armoured_leg(m, side, STEEL, GOLD, 1.08)
    m.add(loft([(0, 0, 50, 14, 17), (0, 0, 58, 15, 17.5), (0, 0, 66, 14.5, 17), (0, 0, 80, 17.5, 22), (-1, 0, 95, 15.5, 22), (-1, 0, 103, 8, 11), (-1, 0, 106, 0, 0)], 14), MAIL, bone="body")
    gilt = lambda x, y, z, c: GOLD if abs(y) < 2.2 or z > 94.5 else None
    plates = [[(math.cos(a) * r * 1.04 + 0.5, math.sin(a) * r * 1.2, z) for a in (math.radians(d) for d in range(-110, 111, 20))] for z, r in ((68, 16.4), (76, 19.5), (86, 20.4), (97, 15))]
    m.add(sheet(plates, 3), STEEL, bone="body", kind="metal", smooth=False, pattern=gilt, cell=5, wear=1)
    m.add(lathe([(0, 61), (18, 61), (18.6, 67), (0, 67.5)], 12), LEATHER, bone="body")
    m.add(ball(5, 6, 5.6, 8, 6), BONE, (18.5, 0, 64), bone="body", kind="bone")
    m.pair(ball(1.8, 1.7, 1.9, 6, 4), VOID, (22.6, 2.4, 64.5), bone="body", kind="void")
    # Long tassets and a tabard of ivory
    sun = lambda x, y, z, c: (CRIMSON if abs(y) < 2.6 else None) if z > 30 else mix(WINE, CRIMSON, 0.5)
    m.add(skirt([(16, 19.5, 64), (19, 21.5, 50), (21, 24, 34), (22, 25, 18)], 8, 11, 16, 0.07), times(MAIL, 1.4), bone=around_legs(58, 30, 0.85))
    m.add(sheet([[(x + 0.02 * -y * y, y * w, z - (abs(y) < 2) * 0 + (3 if z < 25 and j % 2 else 0)) for j, y in enumerate((-10, -5, 0, 5, 10))] for x, z, w in ((19.5, 63, 0.9), (22, 50, 1), (24.5, 34, 1.05), (25, 17, 1.0))], 2), IVORY, bone=around_legs(58, 30, 0.6), pattern=sun)
    for y, tilt in ((-17, 14), (17, -14)):
        for i in range(2):
            m.add(slab([(-8, 7), (8, 7), (9, -6), (0, -9), (-9, -6)], 3, 2), STEEL, (12 + i, y * (1.05 + 0.12 * i), 56 - i * 11), (tilt, -8, y * 2), bone=around_legs(62, 34, 0.6), kind="metal", smooth=False, wear=1, pattern=lambda x, y, z, c, low=56 - i * 11: GOLD if z < low - 4.5 else None, cell=5)
    for side in (1, -1):
        mailed_arm(m, side, STEEL, 1.12, glove=BRASS)
        lames(m, "arm_l" if side > 0 else "arm_r", (0, 24 * side, 113), 17.5, STEEL, GOLD, 3)
    for x, out, tilt, long in ((-3, 27, 24, 17), (4, 33, 44, 20), (-7, 36, 58, 15)):
        m.add(spike(3.6, long), GOLD, (x, -out, 110 - (out - 27) * 0.7), (tilt, -8, 0), bone="arm_r", kind="metal", smooth=False)
    # Cape
    shed = soaked(IVORY, (0.27, 0.012, 0.018), 62, 34)
    cloak(m, [(-14, 107, 21), (-22, 90, 28), (-28, 66, 33), (-34, 38, 37), (-39, 10, 40)], IVORY, 12, ((-14, "r"), (14, "l")), 20, columns=16, folds=3.6, pattern=shed)
    m.add(limb([(-10, -20, 108), (4, -15, 107.5), (11, 0, 104), (4, 15, 107.5), (-10, 20, 108)], [4.6, 4.8, 4.2, 4.8, 4.6], 7), IVORY, bone="body")
    m.add(ball(3.4, 4.4, 4.4, 8, 5), GOLD, (14.5, 0, 103.5), bone="body", kind="metal")
    # Helm with a gilded brow and the crest across it
    helmet(m, STEEL, GOLD, 14.5, 0.5, 1.04)
    slit_eyes(m, 19.8, 7.4, 120, 5.0, 2.7)
    crest = []
    chance = random.Random(4)
    steps = 15
    for i in range(steps + 1):
        a = math.radians(-14 + 208 * i / steps)
        r = 36 * (chance.uniform(0.9, 1.04) if i % 2 else chance.uniform(0.78, 0.88))
        crest.append((r * math.cos(a), r * math.sin(a)))
    inner = [(15 * math.cos(math.radians(194 - 208 * i / 9)), 15 * math.sin(math.radians(194 - 208 * i / 9))) for i in range(10)]
    grid = []
    for i in range(steps + 1):
        a = math.radians(-14 + 208 * i / steps)
        r = math.hypot(*crest[i])
        grid.append([(-3 + 2.0 * k / 4, math.cos(a) * (15 + (r - 15) * k / 4), 121 + math.sin(a) * (15 + (r - 15) * k / 4)) for k in range(5)])
    m.add(sheet(grid, lambda i, k: 6.5 - k * 0.7), CRIMSON, bone="head", pattern=lambda x, y, z, c: times(CRIMSON, 0.62) if int(math.degrees(math.atan2(z - 121, y)) / 13) % 2 else (IVORY if math.hypot(y, z - 121) < 19.5 else None), cell=5.5)
    m.add(limb([(-2, 16, 117), (-2, 12, 131), (-2, 0, 138.5), (-2, -12, 131), (-2, -16, 117)], [3, 3.4, 3.4, 3.4, 3], 6), GOLD, bone="head", kind="metal", smooth=False, wear=1)
    halberd(m, flipped(m.joints["hand"], -1))
    m.blood((25, 0, 22), 17, 0.9)
    m.blood((12, 12, 88), 12, 0.9)
    m.blood((14, -36, 62), 12, 0.8)
    m.blood((18, -8, 112), 7, 0.9)
    return 1.0


# The ruler of the court

EMBER, MOLTEN = (1.0, 0.09, 0.02), (1.0, 0.24, 0.04)
BLACK_IRON = (0.05, 0.046, 0.062)


def royal_sword(m, hand):
    x, y, z = hand
    m.add(limb([(x - 26, y, z), (x - 8, y, z), (x + 10, y, z)], [2.8, 3.2, 2.8], 7), WINE, bone="weapon")
    m.add(ball(5, 5, 5, 8, 6), GOLD, (x - 30, y, z), bone="weapon", kind="metal")
    m.add(limb([(x + 18, y, z - 24), (x + 11, y, z - 13), (x + 13, y, z), (x + 11, y, z + 13), (x + 18, y, z + 24)], [0, 3.6, 5, 3.6, 0], 6), GOLD, bone="weapon", kind="metal", smooth=False, wear=1)
    profile = [(0, -8, 8), (10, -10.5, 10.5), (30, -9.6, 9.6), (58, -10, 10), (84, -12.5, 12.5), (96, -9, 9), (112, 0, 0)]
    m.add(edge_blade(profile, 5.4, 0.3, notches=((21, 1, 3), (44, -1, 4), (70, 1, 3.4), (76, -1, 2.6))), (0.17, 0.17, 0.215), (x + 14, y, z), bone="weapon", kind="metal", smooth=False, wear=1, cell=8)
    # Runes that burn along the fuller, wide enough to be seen
    for side in (3.0, -3.0):
        for i, at in enumerate((12, 24, 36, 48, 60)):
            m.add(box(7.5, 1.6, 3.4 if i % 2 else 5.2, 0), EMBER, (x + 14 + at, y + side, z), (0, 24 if i % 2 else -18, 0), bone="weapon", glow=True, smooth=False)
    m.blood((x + 112, y, z), 24, 1.2)


def malgrave(m):
    """The dead ruler: a skull under a tall crown, ermine, a crimson train, and the swords of his own knights still in his back."""
    human_bones(m, hip=(0, 14, 58), knee=(6, 17, 33), ankle=(0, 17, 9), shoulder=(0, 34, 112), elbow=(-6, 50, 88), hand=(20, 44, 70), neck=120)
    m.bone("jaw", (9, 0, 127), "head")
    for side in (1, -1):
        armoured_leg(m, side, BLACK_IRON, GOLD, 1.3)
    m.add(loft([(0, 0, 54, 18, 22), (0, 0, 64, 18.5, 22), (0, 0, 74, 18, 22), (0, 0, 92, 23, 31), (-2, 0, 108, 20, 32), (-3, 0, 117, 11, 16), (-3, 0, 121, 0, 0)], 14), BLACK_IRON, bone="body", kind="metal", smooth=False)
    # Breastplate split by a wound that still burns
    gilt = lambda x, y, z, c: GOLD if z > 108 or (abs(abs(y) - 17) < 1.8 and z > 84) else None
    for side in (1, -1):
        plates = [[(math.cos(a) * r * 1.04 + 1, math.sin(a) * r * 1.3 * side, z) for a in (math.radians(11 + 5 * math.sin(z) + 15 * k) for k in range(8))] for z, r in ((73, 20), (83, 24.5), (95, 26), (106, 23), (113, 17))]
        m.add(sheet(plates, 3.4), times(BLACK_IRON, 1.5), bone="body", kind="metal", smooth=False, pattern=gilt, cell=6, wear=1)
    m.add(loft([(20, 0, 76, 2, 2), (23.5, 1, 86, 3.6, 4.4), (24.5, -1, 97, 3.6, 4.6), (22, 0, 108, 2, 2.4)], 7), MOLTEN, bone="body", glow=True, smooth=False)
    for y, z, tilt in ((6, 100, -48), (-7, 91, 52), (6, 82, -60)):
        m.add(box(3, 2.6, 13, 0), EMBER, (25, y, z), (tilt, 0, 0), bone="body", glow=True, smooth=False)
    m.add(lathe([(0, 65), (22.5, 65), (23.5, 72), (0, 72.5)], 14), LEATHER, bone="body")
    m.add(slab([(-8, 6), (0, 9), (8, 6), (7, -5), (0, -9), (-7, -5)], 4, 2), GOLD, (23.5, 0, 69), bone="body", kind="metal", smooth=False, wear=1)
    m.add(ball(3, 3.4, 3.8, 7, 5), EMBER, (27, 0, 69), bone="body", glow=True)
    # Skirts, tassets and trophies
    m.add(skirt([(20, 24, 68), (23, 27, 54), (26, 31, 36), (27, 33, 14)], 10, 14, 18, 0.07), times(MAIL, 1.2), bone=around_legs(64, 34, 0.85))
    m.add(sheet([[(x, y * w, z + (4 if z < 20 and j % 2 else 0)) for j, y in enumerate((-13, -6.5, 0, 6.5, 13))] for x, z, w in ((24, 66, 0.9), (27.5, 52, 1), (30, 34, 1.05), (30.5, 11, 1.0))], 2.2), CRIMSON, bone=around_legs(64, 34, 0.6),
          pattern=lambda x, y, z, c: GOLD if abs(abs(y) - 10.6) < 1.9 else (WINE if z < 24 + 4 * math.sin(y) else None), cell=6)
    for y, tilt in ((-22, 16), (22, -16)):
        for i in range(2):
            m.add(slab([(-10, 9), (10, 9), (11, -8), (0, -12), (-11, -8)], 3.4, 2.6), times(BLACK_IRON, 1.5), (14 + i, y * (1.05 + 0.12 * i), 60 - i * 14), (tilt, -8, y * 1.8), bone=around_legs(66, 38, 0.6), kind="metal", smooth=False, wear=1,
                  pattern=lambda x, y, z, c, low=60 - i * 14: GOLD if z < low - 6 else None, cell=6)
    for y, z, x in ((-17, 55, 26), (17, 55, 26)):
        small_skull(m, "hips", (x, y, z), 5.6, y * 1.5)
    # Arms and shoulders
    for side in (1, -1):
        name = "arm_l" if side > 0 else "arm_r"
        mailed_arm(m, side, times(BLACK_IRON, 1.4), 1.5, sleeve=BLACK_IRON, glove=times(BLACK_IRON, 1.5))
        lames(m, name, (0, 32 * side, 129), 20, times(BLACK_IRON, 1.05), GOLD, 3)
        for x, out, tilt, long in ((-6, 36, 30, 22), (5, 40, 48, 26), (-4, 50, 66, 19)):
            m.add(spike(5.2, long, 4), times(BLACK_IRON, 1.5), (x, out * side, 126 - (out - 36) * 0.55), (side * -tilt, 0, 0), bone=name, kind="metal", smooth=False, wear=1)
        hx, hy, hz = flipped(m.joints["hand"], side)
        ex, ey, ez = flipped(m.joints["elbow"], side)
        m.add(spike(5, 19, -4), GOLD, (ex - 4, ey + 4 * side, ez + 2), (side * -50, -50, 0), bone=f"fore_{'l' if side > 0 else 'r'}", kind="metal", smooth=False)
    for i in range(4):
        m.add(limb([(24, 38 + i * 4, 72 - i), (31, 39 + i * 4, 70 - i), (35, 39 + i * 3.6, 63 - i)], [2.6, 2.4, 0.4], 5), times(BLACK_IRON, 1.8), bone="palm_l", kind="metal", smooth=False)
    # Ermine, white with black tails, bloody where the crown dripped
    chance = random.Random(5)
    m.add(loft([(-3, 0, 108, 27, 41), (-2, 0, 113, 28, 42), (-3, 0, 120, 22, 32), (-4, 0, 126, 13, 17), (-4, 0, 127, 0, 0)], 18), IVORY, bone="body", kind="bone", wear=0, pattern=lambda x, y, z, c: VOID if (int(math.degrees(math.atan2(y, x)) + 180) // 12) % 3 == 0 and 111 < z < 117 else None, cell=5)
    for i in range(18):
        a = math.tau * i / 18
        r = 1.0 + 0.05 * (i % 2)
        m.add(limb([(-3 + 22 * math.cos(a), 34 * math.sin(a), 114), (-3 + 28 * r * math.cos(a), 43 * r * math.sin(a), 109), (-3 + 30 * r * math.cos(a), 46 * r * math.sin(a), 109 - chance.uniform(8, 15))], [5, 6.4, 0], 5),
              times(IVORY, chance.uniform(0.75, 1.05)), bone="body", kind="bone", smooth=False, wear=0)
    # The train, in three lengths of cloth
    trim = soaked(CRIMSON, times(WINE, 0.8), 74, 18)
    def train(x, y, z, c):
        return GOLD if abs(abs(y) - (32 + (110 - z) * 0.17)) < 1.9 else trim(x, y, z, c)
    cloak(m, [(-22, 113, 31), (-32, 92, 38), (-39, 66, 44), (-46, 38, 50), (-54, 14, 54), (-68, 5, 56)], CRIMSON, 21, ((-18, "r"), (18, "l")), 13, columns=18, folds=4.4, wrap=0.26, pattern=train, stiff=0.12)
    # Swords in his back, spread like the rays of a crown
    for i, (angle, long, lean) in enumerate(((-62, 50, -30), (-34, 60, -24), (-6, 66, -20), (22, 58, -24), (54, 52, -30))):
        a = math.radians(angle)
        base = (-14, math.sin(a) * 15, 112 + math.cos(a) * 4)
        out = lambda d, k=a, b=base, l=lean: (b[0] + d * math.sin(math.radians(l)), b[1] + d * math.sin(k) * math.cos(math.radians(l)), b[2] + d * math.cos(k) * math.cos(math.radians(l)))
        hilt = [STEEL, BRASS, GOLD, BRASS, STEEL][i]
        m.add(limb([out(0), out(long * 0.62)], [4.2, 4.6], 4, 0.4), (0.2, 0.205, 0.25), bone="body", kind="metal", smooth=False, wear=1)
        side = (0, math.cos(a), -math.sin(a))
        cross = out(long * 0.64)
        m.add(limb([tuple(cross[k] - side[k] * 10 for k in range(3)), cross, tuple(cross[k] + side[k] * 10 for k in range(3))], [2.6, 3, 2.6], 5), hilt, bone="body", kind="metal", smooth=False, wear=1)
        m.add(limb([cross, out(long * 0.9)], [2.4, 2.2], 6), LEATHER, bone="body")
        m.add(ball(4, 4, 4, 7, 5), hilt, out(long * 0.95), bone="body", kind="metal")
        m.blood(out(6), 13, 1.0)
    # Skull
    m.add(ball(17, 16.5, 17, 12, 8), BONE, (2, 0, 143), bone="head", kind="bone")
    m.add(loft([(9, 0, 125, 6, 7), (11, 0, 130, 8.5, 9.5), (10.5, 0, 136, 10, 12.6), (8, 0, 141, 11, 14)], 9), BONE, bone="head", kind="bone", smooth=False)
    m.pair(limb([(8, 14.5, 137), (16, 11, 134.5), (19.5, 6, 133)], [3, 3.2, 2], 6), BONE, bone="head", kind="bone")
    for side in (1, -1):
        m.add(ball(4.4, 5.6, 4.8, 9, 6), VOID, (15.6, 7 * side, 140.5), (side * 14, 0, 0), bone="head", kind="void", dirt=0)
        m.add(ball(2.8, 4.4, 3.2, 8, 5), EMBER, (18.6, 7 * side, 140.5), (side * 20, 0, 0), bone="head", glow=True)
        m.add(limb([(18.5, 1.5 * side, 143), (18, 8 * side, 146.5), (12, 14 * side, 146)], [2, 2.8, 2], 6), BONE, bone="head", kind="bone")
    m.add(slab([(0, 4), (3, -2), (-3, -2)], 2.5), VOID, (19.6, 0, 134.5), bone="head", kind="void", dirt=0)
    for y in (-6, -3, 0, 3, 6):
        m.add(box(3, 2.5, 5, 0.2), IVORY, (18.4 - abs(y) * 0.35, y, 128), bone="head", kind="bone", smooth=False)
    m.add(limb([(4, 12, 133), (9, 10.5, 123), (18.5, 0, 118.5), (9, -10.5, 123), (4, -12, 133)], [2.6, 3.4, 4.2, 3.4, 2.6], 7), BONE, bone="jaw", kind="bone")
    for y in (-6, -3, 0, 3, 6):
        m.add(cone(1.6, 5.5, 4), IVORY, (17.4 - abs(y) * 0.5, y, 120.5), bone="jaw", kind="bone", smooth=False)
    # White hair, to the shoulders
    for y in (-15, -11, 11, 15):
        m.add(limb([(-4, y * 0.95, 146), (-3, y * 1.25, 132), (4 if abs(y) > 12 else 8, y * 1.2, 112 + abs(y) * 0.4)], [5, 4.6, 0], 5, 0.7), (0.4, 0.38, 0.36), bone="head", smooth=False)
    m.add(limb([(-10, 0, 150), (-17, 0, 138), (-18, 0, 122)], [12, 13, 6], 9, 0.9), (0.34, 0.32, 0.31), bone="head", smooth=False)
    # Crown: gold, tall, one point broken, nailed into the bone
    for i in range(10):
        a = math.tau * i / 10
        high = (30, 19, 25, 19, 25, 8, 25, 19, 25, 19)[i]
        c, s = math.cos(a), math.sin(a)
        base = [(18.6 * math.cos(a - 0.3), 18.2 * math.sin(a - 0.3)), (18.6 * math.cos(a + 0.3), 18.2 * math.sin(a + 0.3))]
        tip = (c * (19 + high * 0.24), s * (19 + high * 0.24))
        m.add(sheet([[(base[0][0], base[0][1], 153), (18.9 * c, 18.5 * s, 152), (base[1][0], base[1][1], 153)], [((base[0][0] + tip[0]) / 2, (base[0][1] + tip[1]) / 2, 153 + high * 0.4), (19.6 * c, 19.4 * s, 153 + high * 0.45), ((base[1][0] + tip[0]) / 2, (base[1][1] + tip[1]) / 2, 153 + high * 0.4)],
                     [(tip[0] - s * 0.4, tip[1] - c * 0.4, 153 + high), (tip[0], tip[1], 153 + high + 1), (tip[0] + s * 0.4, tip[1] + c * 0.4, 153 + high)]], 3.2), GOLD, (2, 0, 0), (0, -5, 0), bone="head", kind="metal", smooth=False, wear=1)
    m.add(hoop(16, 20, 146, 154, 14), GOLD, (2, 0, 0), (0, -5, 0), bone="head", kind="metal", smooth=False, wear=1)
    m.add(ball(3, 4, 4.6, 8, 6), CRIMSON, (22.5, 0, 153), bone="head", kind="flesh")
    royal_sword(m, flipped(m.joints["hand"], -1))
    m.blood((12, 9, 156), 8, 0.9)
    m.blood((14, 0, 112), 20, 1.0)
    m.blood((-10, -30, 112), 17, 0.9)
    m.blood((30, 0, 18), 24, 0.9)
    m.blood((26, 44, 66), 14, 1.0)
    return 1.0


def small_skull(m, bone, at, size, yaw=0.0, tint=BONE):
    a = math.radians(yaw)
    put = lambda x, y, z: (at[0] + (x * math.cos(a) - y * math.sin(a)) * size, at[1] + (x * math.sin(a) + y * math.cos(a)) * size, at[2] + z * size)
    m.add(ball(size, size * 0.95, size * 0.92, 8, 6), tint, put(0, 0, 0.15), (0, 0, yaw), bone=bone, kind="bone")
    m.add(box(size * 0.8, size * 1.05, size * 0.7, 0.2), tint, put(0.5, 0, -0.65), (0, 0, yaw), bone=bone, kind="bone", smooth=False)
    for side in (-0.42, 0.42):
        m.add(ball(size * 0.3, size * 0.34, size * 0.36, 6, 4), VOID, put(0.84, side, 0.08), (0, 0, yaw), bone=bone, kind="void")


# The mage

VIOLET, LILAC, NIGHT = (0.15, 0.055, 0.30), (0.27, 0.12, 0.46), (0.07, 0.03, 0.14)
CRYSTAL, WITCH_EYE = (0.5, 0.12, 1.0), (0.45, 1.0, 0.08)


def mage(m):
    """The purple silhouette everyone knows: crooked hat, small body. New: lilac mantle, cape with a golden moon, satchel, live staff."""
    human_bones(m, hip=(0, 7, 27), knee=(4, 8, 17), ankle=(0, 8, 6), shoulder=(0, 14, 56), elbow=(-3, 24, 45), hand=(14, 25, 38), neck=62)
    for side in (1, -1):
        name = "l" if side > 0 else "r"
        hip, knee, ankle = (flipped(m.joints[k], side) for k in ("hip", "knee", "ankle"))
        m.add(limb([hip, knee], [6, 5.4], 7), NIGHT, bone=f"leg_{name}")
        m.add(limb([knee, mix(knee, ankle, 0.5), ankle], [5.6, 5.4, 5.4], 7), LEATHER, bone=f"shin_{name}")
        m.add(hoop(4.6, 7, 0, 3.4, 8), times(LEATHER, 1.9), (knee[0] - 1, knee[1], knee[2] - 3.5), bone=f"shin_{name}")
        foot(m, side, times(LEATHER, 1.25), 0.86, "cloth")
    # Robe in three layers: pale tunic, dark robe that is open in front, belt
    hem = lambda x, y, z, c: BRASS if z < 13.5 else None
    m.add(skirt([(12, 13.5, 38), (15, 16, 26), (17, 18, 12)], 3, 0, 14, 0.05), (0.36, 0.30, 0.34), bone=around_legs(34, 14, 0.7))
    m.add(loft([(0, 0, 32, 13, 14.5), (0, 0, 44, 12, 14.5), (-1, 0, 55, 10.5, 14), (-1, 0, 62, 6, 7), (-1, 0, 64, 0, 0)], 12), VIOLET, bone="body", pattern=lambda x, y, z, c: (0.36, 0.30, 0.34) if x > 3 and abs(y) < 4.5 else None, cell=4)
    m.add(skirt([(13.2, 15, 39), (18, 19, 26), (22, 23, 9)], 7, 7, 17, 0.08, math.radians(30), math.radians(330), 2.2), VIOLET, bone=around_legs(34, 12, 0.75), pattern=hem, cell=5)
    m.add(hoop(10, 15.6, 34, 39, 12), LEATHER, bone="body")
    m.add(box(4, 8, 7, 0.2), GOLD, (15, 0, 36.5), bone="body", kind="metal", smooth=False)
    for y, color in ((-8, (0.25, 1.0, 0.2)), (-12, (0.1, 0.45, 1.0))):
        m.add(ball(2.6, 2.6, 3, 7, 5), color, (14 - abs(y) * 0.45, y, 31), bone="hips", glow=True)
        m.add(cylinder(1.6, 3, 1.6, 6), WOOD, (14 - abs(y) * 0.45, y, 33.5), bone="hips")
    # Satchel on the left hip with scrolls, and its strap
    m.add(box(17, 9, 14, 0.25), times(LEATHER, 1.6), (-3, 20, 29), (0, 0, 6), bone=around_legs(40, 12, 0.35), smooth=False)
    m.add(box(18, 10, 6, 0.25), times(LEATHER, 1.1), (-3, 20.5, 34.5), (0, 0, 6), bone=around_legs(40, 12, 0.35), smooth=False)
    m.add(box(4, 2.5, 5, 0.2), GOLD, (-3, 26, 32), bone=around_legs(40, 12, 0.35), kind="metal", smooth=False)
    for x, tilt in ((-8, -14), (-2, 6)):
        m.add(cylinder(2.8, 17, 2.8, 7), IVORY, (x, 20, 32), (tilt, -14, 0), bone="hips", smooth=False)
        m.add(hoop(2, 3.5, 7, 10, 7), CRIMSON, (x, 20, 32), (tilt, -14, 0), bone="hips")
    m.add(limb([(4, 20, 36), (13, 6, 48), (8, -9, 58), (-6, -11, 59), (-13, 4, 46), (-8, 19, 36)], [1.9] * 6, 5), times(LEATHER, 1.5), bone="body")
    # Sleeves, wide at the hand
    for side in (1, -1):
        name = "l" if side > 0 else "r"
        shoulder, elbow, hand = (flipped(m.joints[k], side) for k in ("shoulder", "elbow", "hand"))
        m.add(limb([shoulder, elbow], [7, 6.4], 8), VIOLET, bone=f"arm_{name}")
        m.add(limb([elbow, mix(elbow, hand, 0.5), mix(elbow, hand, 0.86)], [6.4, 7.8, 9.6], 9), VIOLET, bone=f"fore_{name}")
        m.add(limb([mix(elbow, hand, 0.78), mix(elbow, hand, 0.92)], [9.9, 10.2], 9), GOLD, bone=f"fore_{name}", kind="metal", smooth=False)
        m.add(ball(5.4, 5.2, 5, 8, 5), times(LEATHER, 1.7), hand, bone=f"fore_{name}")
    for i in (-3.4, 0, 3.4):
        m.add(limb([(17, 25 + i, 38), (23, 25.5 + i * 1.3, 37.5)], [2, 1.5], 5), times(LEATHER, 1.7), bone="palm_l")
    # Mantle and cape
    m.add(skirt([(-1, 9, 11, 64), (-1, 17, 21, 57), (-1, 20, 24, 46)], 11, 5, 16, 0.07), LILAC, bone="body", pattern=lambda x, y, z, c: GOLD if z < 48.5 else None, cell=4.5)
    m.add(limb([(-8, -8, 63), (3, -10, 62), (10, 0, 59), (3, 10, 62), (-8, 8, 63)], [4, 4.6, 4.6, 4.6, 4], 7), times(LILAC, 1.1), bone="body")
    m.add(ball(3, 4, 4, 8, 5), GOLD, (14, 0, 58), bone="body", kind="metal")
    def moon(x, y, z, c):
        u, v = y, z - 33
        if math.hypot(u, v) < 9.5 and math.hypot(u - 4, v - 2) > 7.6:
            return GOLD
        return GOLD if abs(abs(y) - (18 + (60 - z) * 0.12)) < 1.5 else soaked(VIOLET, NIGHT, 26, 6)(x, y, z, c)
    cloak(m, [(-12, 60, 13), (-17, 50, 17), (-22, 35, 21), (-26, 19, 24), (-30, 5, 26)], VIOLET, 5, ((-8, "r"), (8, "l")), 10, columns=14, folds=2.0, pattern=moon, stiff=0.12, behind=4, cell=5)
    # Nothing but darkness and two eyes under the hat
    m.add(ball(17.5, 18, 17, 12, 8), VOID, (2, 0, 78), bone="head", kind="void", dirt=0)
    m.add(skirt([(-4, 18, 18.5, 88), (-4, 20.5, 21, 76), (-3, 19, 20, 63)], 4, 3, 13, 0.05, math.radians(58), math.radians(302), 2.4), LILAC, bone="head")
    m.pair(ball(2.8, 5.0, 4.0, 9, 6), WITCH_EYE, (18.8, 8, 77), (16, 0, 0), bone="head", glow=True)
    # Hat
    chance = random.Random(12)
    n = 20
    rim, crown = [], []
    for i in range(n):
        a = math.tau * i / n
        r = 41 + 3.5 * math.sin(3 * a + 1) + chance.uniform(-2.2, 2.2) - (6 if i == 7 else 0) - 6 * max(0, math.cos(a)) ** 2
        rim.append((r * math.cos(a), r * math.sin(a), 3.0 * math.sin(2 * a + 0.6) + chance.uniform(-1, 1) - 1.5))
        crown.append((21 * math.cos(a), 21 * math.sin(a), 4))
    grid = [[tuple(p + (q - p) * t for p, q in zip(crown[i % n], rim[i % n])) for i in range(n + 1)] for t in (0.0, 0.45, 0.86, 1.0)]
    m.add(sheet(grid, 2.8), VIOLET, (-4, 0, 92), (0, -19, 0), bone="head", pattern=lambda x, y, z, c: LILAC if math.hypot(x + 3, y) > 35.5 - 5 * max(0, x / 40) else times(VIOLET, 1.25), cell=6.5)
    m.add(ball(20, 20, 3, 12, 4), NIGHT, (-4, 0, 92), (0, -19, 0), bone="head", kind="void", dirt=0)
    path = [(-4, 0, 90), (-8, 0, 100), (-13, -1, 112), (-22, -3, 123), (-34, -6, 127), (-45, -8, 119), (-50, -8, 110)]
    crest_bones(m, "hat", [path[3], path[4], path[6]], 0.4)
    m.add(limb(path, [22, 18.5, 13.5, 9.5, 6.6, 4, 1], 11), VIOLET, bone=along(["head", "head", "hat1", "hat2"], [-13, -17, -27, -42], 0), smooth=False, pattern=lambda x, y, z, c: times(VIOLET, 1.55) if (z > 104 and int((x + z) / 9) % 2) else times(VIOLET, 1.2), cell=6)
    m.add(ball(3.6, 3.6, 3.6, 8, 5), GOLD, path[6], bone="hat2", kind="metal")
    m.add(hoop(17, 22.6, 0, 7, 14), LEATHER, (-6, 0, 94), (0, -19, 0), bone="head")
    m.add(slab([(-6, -5), (6, -5), (6, 5), (-6, 5)], 3.5), GOLD, (14.6, 0, 105), (0, -19, 0), bone="head", kind="metal", smooth=False, wear=1)
    m.add(slab([(-2.6, -2), (2.6, -2), (2.6, 2), (-2.6, 2)], 3.5), NIGHT, (15.8, 0, 105.4), (0, -19, 0), bone="head", kind="void")
    # A crow feather and a darned patch
    m.add(sheet([[(-12, 20, 96), (-9, 21, 97)], [(-20, 25, 106), (-13, 26, 109)], [(-28, 29, 113), (-24, 30, 117)], [(-37, 32, 116), (-36.5, 32, 117)]], 1.8), IVORY, bone="head", pattern=lambda x, y, z, c: VOID if x < -29 else None, cell=5)
    m.add(box(9, 3, 8, 0.1), (0.13, 0.2, 0.2), (-6, -17.4, 104), (28, -10, 0), bone="head", smooth=False)
    # Staff: grown wood that grips a crystal
    x, y, z = flipped(m.joints["hand"], -1)
    wood = times(WOOD, 1.35)
    m.add(limb([(x - 38, y, z), (x - 18, y + 1.5, z + 1), (x + 4, y - 1, z - 1), (x + 28, y + 1.5, z), (x + 46, y, z)], [2.6, 3, 3, 3.2, 4.6], 7), wood, bone="weapon", smooth=False)
    m.add(hoop(2, 4.6, 0, 3, 8), GOLD, (x + 40, y, z), (0, 90, 0), bone="weapon", kind="metal", smooth=False)
    for a in (20, 140, 260):
        c, k = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.add(limb([(x + 45, y + 2 * c, z + 2 * k), (x + 53, y + 10 * c, z + 10 * k), (x + 63, y + 11 * c, z + 11 * k), (x + 73, y + 5 * c, z + 5 * k)], [3.2, 2.9, 2.4, 0], 6), wood, bone="weapon", smooth=False)
    m.add(gem(7, 26, 5), CRYSTAL, (x + 48, y, z), (0, 90, 0), bone="weapon", glow=True, smooth=False)
    m.add(gem(3.4, 13, 4), (0.75, 0.45, 1.0), (x + 55, y + 5, z + 4), (20, 74, 0), bone="weapon", glow=True, smooth=False)
    m.blood((16, 4, 12), 11, 0.8)
    m.blood((-20, -12, 10), 11, 0.7)
    return 1.0


# The archer

SHROUD, MOSS = (0.10, 0.115, 0.10), (0.23, 0.235, 0.155)


def grave_archer(m):
    """Gaunt: a skull in a pointed hood, bare ribs, a torn shroud to the ankles, a bow as tall as itself."""
    human_bones(m, hip=(0, 6, 50), knee=(5, 7, 29), ankle=(0, 7, 6), shoulder=(0, 15, 88), elbow=(-3, 25, 71), hand=(16, 26, 58), neck=95, weapon=False)
    m.bone("string", (4, 26, 58), "palm_l")
    m.bone("arrow", (-16, -8, 92), "body")
    for side in (1, -1):
        name = "l" if side > 0 else "r"
        hip, knee, ankle = (flipped(m.joints[k], side) for k in ("hip", "knee", "ankle"))
        m.add(bone_shaft(hip, knee, 3.6), OLD_BONE, bone=f"leg_{name}", kind="bone")
        m.add(limb([hip, mix(hip, knee, 0.75)], [6.2, 5.2], 7), SHROUD, bone=f"leg_{name}")
        m.add(bone_shaft(knee, ankle, 3.3), BONE, bone=f"shin_{name}", kind="bone")
        for i in range(3):
            q = mix(knee, ankle, 0.35 + 0.2 * i)
            m.add(hoop(2, 4.8, -1.6, 1.6, 7), times(IVORY, 0.7), q, (8 * (-1) ** i, 10, 0), bone=f"shin_{name}")
        foot(m, side, times(LEATHER, 1.1), 0.72, "cloth")
        shoulder, elbow, hand = (flipped(m.joints[k], side) for k in ("shoulder", "elbow", "hand"))
        m.add(bone_shaft(shoulder, elbow, 3.2), BONE, bone=f"arm_{name}", kind="bone")
        m.add(bone_shaft(elbow, hand, 2.9), BONE, bone=f"fore_{name}", kind="bone")
        m.add(limb([mix(elbow, hand, 0.25), mix(elbow, hand, 0.8)], [4.4, 5], 7), LEATHER, bone=f"fore_{name}")
        m.add(ball(4.2, 4.2, 4, 8, 5), BONE, hand, bone=f"fore_{name}", kind="bone")
    # Chest: spine, ribs, and what the crows left
    m.add(limb([(-3, 0, 48), (-6, 0, 64), (-4, 0, 80), (-1, 0, 94)], [4, 3.6, 4, 4], 7), OLD_BONE, bone="body", kind="bone")
    m.add(ball(8, 10.5, 13, 9, 6), MEAT, (-1, 0, 76), bone="body", kind="flesh")
    ribs(m, 0, 85, 13, 11, 4, 5.6)
    m.add(ball(5, 4, 5, 7, 5), (0.55, 0.03, 0.03), (6, 4, 75), bone="body", kind="flesh")
    m.add(skirt([(9, 10.5, 60), (11, 12, 50), (13.5, 15, 34), (14.5, 16, 20)], 5, 15, 13, 0.1), SHROUD, bone=around_legs(52, 26, 0.8), pattern=soaked(times(SHROUD, 1.2), times(SHROUD, 0.7), 44, 22))
    m.add(hoop(8, 12, 56, 60, 10), LEATHER, bone="body")
    m.add(box(3, 6, 5, 0.2), RUST, (11.5, 0, 58), bone="body", kind="metal", smooth=False)
    # Shroud over the shoulders and down the back
    m.add(skirt([(-2, 9, 10, 98), (-1, 14, 20, 90), (-1, 17, 24, 76)], 14, 12, 14, 0.1), MOSS, bone="body", pattern=soaked(times(MOSS, 1.15), SHROUD, 88, 74))
    cloak(m, [(-10, 95, 13), (-16, 82, 19), (-21, 62, 23), (-25, 38, 25), (-29, 16, 26)], MOSS, 18, ((-8, "r"), (8, "l")), 26, columns=13, folds=3.0, pattern=soaked(MOSS, times(SHROUD, 0.75), 70, 28), stiff=0.12)
    # Hood with a long tip
    m.add(loft([(-6, 0, 95, 12, 14), (-7, 0, 103, 13.5, 16), (-7, 0, 113, 13.5, 15), (-9, 0, 122, 10.5, 10), (-12, 0, 128, 5.5, 5), (-14, 0, 130, 0, 0)], 12), MOSS, bone="head")
    m.add(limb([(5, 12, 93), (7, 15.5, 103), (4, 14, 115), (0, 7, 123.5), (-1, 0, 126), (0, -7, 123.5), (4, -14, 115), (7, -15.5, 103), (5, -12, 93)], [3.4, 4, 4.2, 4, 3.8, 4, 4.2, 4, 3.4], 7), times(MOSS, 1.25), bone="head")
    tip = [(-10, 0, 126), (-20, 0, 127), (-30, 1, 119), (-35, 2, 106)]
    crest_bones(m, "hood", tip[1:], 0.3)
    m.add(limb(tip, [8, 6, 3.6, 0], 8), MOSS, bone=along(["head", "hood1", "hood2"], [-12, -21, -31], 0))
    # Skull: long, chinless, pale enough to be the first thing seen
    m.add(ball(12.6, 11.8, 12, 11, 7), VOID, (2, 0, 109), bone="head", kind="void", dirt=0)
    m.add(ball(11.5, 11, 11, 11, 7), IVORY, (4.5, 0, 109), bone="head", kind="bone")
    m.add(loft([(8, 0, 94, 4.4, 5), (9.4, 0, 99, 6, 6.8), (8, 0, 105, 7.6, 9.4)], 8), IVORY, bone="head", kind="bone", smooth=False)
    for side in (1, -1):
        m.add(ball(4, 4.4, 4.2, 8, 5), VOID, (12.6, 5 * side, 107.5), bone="head", kind="void", dirt=0)
        m.add(ball(2.2, 2.9, 2.7, 8, 5), (1.0, 0.62, 0.06), (15.6, 5 * side, 107.5), bone="head", glow=True)
    for y in (-3.4, 0, 3.4):
        m.add(box(2.4, 1.2, 5.5, 0), VOID, (15, y, 98), bone="head", kind="void", smooth=False)
    # Quiver across the back, red fletching over the right shoulder
    a, b = (-20, 6, 62), (-15, -14, 98)
    m.add(limb([a, b], [5.6, 6.8], 8), LEATHER, bone="body", smooth=False)
    m.add(limb([mix(a, b, 0.86), mix(a, b, 1.0)], [7.3, 7.6], 8), RUST, bone="body", kind="metal", smooth=False)
    for i, (dx, dy) in enumerate(((-3, 0), (2.6, -2), (0, 3))):
        top = (b[0] + dx * 1.7 - 1, b[1] + dy * 1.6 - 5, b[2] + 15 + 2 * i)
        m.add(limb([(b[0] + dx, b[1] + dy, b[2] - 3), top], [1.3, 1.3], 5), WOOD, bone="body")
        for turn in (0, 90):
            m.add(box(1.2, 6.4, 9, 0), CRIMSON if i != 1 else IVORY, mix((b[0] + dx, b[1] + dy, b[2] - 3), top, 0.84), (14, 0, turn), bone="body", smooth=False)
    # Bow of horn and sinew in the left hand
    x, y, z = m.joints["hand"]
    curve = [(-15, 68), (-3, 60), (6, 43), (6, 22), (1.5, 6), (1.5, -6), (6, -22), (6, -43), (-3, -60), (-15, -68)]
    m.add(limb([(x + u, y, z + v) for u, v in curve], [1.8, 3, 3.9, 3.8, 3.6, 3.6, 3.8, 3.9, 3, 1.8], 7, 0.8), IVORY, bone="palm_l", kind="bone", pattern=lambda px, py, pz, c: (0.1, 0.07, 0.06) if 24 < abs(pz - z) < 31 or 46 < abs(pz - z) < 50 else None, cell=6)
    m.add(limb([(x + 1.5, y, z - 7), (x + 1.5, y, z + 7)], [4, 4], 7), LEATHER, bone="palm_l")
    tips = [(x - 15, y, z + 67), (x - 12, y, z), (x - 15, y, z - 67)]
    nock = lambda p: (("string", 1.0),) if abs(p[2] - z) < 10 else (("palm_l", 1.0),)
    m.add(limb([tips[0], tips[1], tips[2]], [1.1, 1.1, 1.1], 4), IVORY, bone=nock, kind="bone", cell=200)
    # The arrow that is nocked. It rests in the quiver, along +X of its bone.
    ax, ay, az = (-16, -8, 92)
    m.add(limb([(ax, ay, az), (ax + 40, ay, az)], [1.9, 1.9], 5), times(WOOD, 1.5), bone="arrow")
    m.add(cone(3.4, 10, 5), STEEL, (ax + 39, ay, az), (0, 90, 0), bone="arrow", kind="metal", smooth=False, wear=1)
    for turn in (0, 90):
        m.add(box(10, 1.2, 6.5, 0), CRIMSON, (ax + 6, ay, az), (turn, 0, 0), bone="arrow", smooth=False)
    m.blood((12, 0, 78), 9, 0.8)
    m.blood((14, 0, 28), 11, 0.7)
    m.extra = draw_bow
    return 1.0


def draw_bow(stage, world, pose):
    """The string follows the right hand, and the arrow lies between that hand and the bow."""
    turn, at = world["palm_l"]
    size = stage.model.unit
    loose = at + turn @ (np.array([-12.0, 0.0, 0.0]) * size)
    hand = world["palm_r"][1]
    pull = pose["draw"][0]
    nock = loose * (1 - pull) + hand * pull
    world["string"] = (turn, nock + turn @ (stage.rest["string"] - (stage.rest["palm_l"] + np.array([-12.0, 0.0, 0.0]) * size)))
    chest, middle = world["body"]
    away = middle + chest @ (stage.rest["arrow"] - stage.rest["body"])
    k = pose["arrow"][0]
    ready = frame(unit(at + turn @ (np.array([4.0, 0, 3.0]) * size) - nock), turn @ np.array([0.0, 0.0, 1.0]))
    stored = chest @ frame(np.array([-0.12, 0.45, -0.88]), np.array([1.0, 0.0, 0.0]))
    world["arrow"] = (ready, nock) if k > 0.5 else (stored, away + chest @ (np.array([1.0, -6.0, 6.0]) * size))


# The hound

def carrion_hound(m):
    """Flayed: raw muscle, ribs and a bare skull, some hide left on the haunches, a spiked collar with a broken chain."""
    raw, sinew, hide = (0.40, 0.045, 0.05), (0.62, 0.36, 0.28), (0.085, 0.065, 0.075)
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 44), "root")
    m.bone("body", (0, 0, 46), "hips")
    m.bone("head", (31, 0, 62), "body")
    m.bone("tail", (-36, 0, 50), "body")
    legs = {"fl": ((22, 11, 46), (15, 15, 26), (22, 15, 6)), "bl": ((-27, 11, 44), (-20, 15, 26), (-31, 15, 6))}
    legs.update({k.replace("l", "r"): tuple((x, -y, z) for x, y, z in v) for k, v in list(legs.items())})
    for k in ("fl", "fr", "bl", "br"):
        m.bone(f"leg_{k}", legs[k][0], "hips")
    for k in ("fl", "fr", "bl", "br"):
        m.bone(f"shin_{k}", legs[k][1], f"leg_{k}")
        m.bone(f"foot_{k}", legs[k][2], f"shin_{k}")
    m.bone("jaw", (40, 0, 58), "head")
    m.bone("tail2", (-52, 0, 47), "tail")
    m.bone("tail3", (-66, 0, 46), "tail2")
    m.chain(["tail2", "tail3"], (-82, 0, 50), 0.4, 0.6)

    # Muscle runs along the body in bands of red and pale tendon.
    def muscle(x, y, z, c):
        band = math.sin(x * 0.42 + z * 0.5 + 1.2 * math.sin(y * 0.35))
        return sinew if band > 0.86 else (0.27, 0.018, 0.026) if band < -0.55 else None
    spine = along(["body", "body"], [0, 1], 0)
    m.add(loft_x([(33, 60, 8, 9), (24, 56, 13.5, 16.5), (10, 53, 15, 18), (-6, 52, 12.5, 14), (-18, 51, 9.5, 10.5), (-30, 49, 12, 13), (-39, 47, 7.5, 8)], 12), raw, bone=spine, kind="flesh", pattern=muscle, cell=6.5)
    # Open flank
    m.add(ball(13, 12.8, 9.5, 10, 6), MEAT, (3, 0, 47), bone="body", kind="flesh")
    for i in range(5):
        x = 21 - i * 6.6
        w = 15.6 - 0.75 * i
        m.pair(limb([(x + 1, 2, 70 - i * 0.9), (x, w * 0.75, 66 - i), (x - 1.5, w * 1.06, 55 - i * 0.3), (x + 0.5, w * 0.86, 44 + i * 0.9), (x + 3, w * 0.4, 39 + i * 1.6)], [1.7, 2.2, 2.4, 2.1, 1.3], 6), IVORY, bone="body", kind="bone")
    # Spine
    for i in range(11):
        x = 30 - i * 6.4
        high = (13, 15, 15, 13, 12, 10, 9, 9, 8, 7, 6)[i]
        top = 66 + 4 * math.sin((x + 30) / 60 * math.pi * 0.8) - (30 - x) * 0.14
        m.add(spike(3.8, high, -high * 0.45, 5), BONE, (x, 0, top), bone="body", kind="bone", smooth=False)
    # Hide that is left: haunches and a flap that drags along
    rag = soaked(times(hide, 1.5), times(hide, 0.8), 52, 34)
    m.add(sheet([[(x, y, z) for x in (-14, -21, -28, -35, -41)] for y, z in ((-14.5, 40), (-13, 52), (-7, 61), (0, 63), (7, 61), (13, 52), (15, 38))], 2), hide, bone="body", pattern=rag, cell=7.5)
    for side, long in ((1, 20), (-1, 13)):
        tatters(m, "body", ((-16, 14 * side, 46), (-24, 14.5 * side, 42), (6, 15 * side, 44)), long, (0.42, 0.2, 0.2), 7 + side, 4)
    # Legs
    for k, (hip, knee, ankle) in legs.items():
        front, side = k[0] == "f", 1 if k[1] == "l" else -1
        thick = 1.0 if front else 1.2
        m.add(limb([hip, mix(hip, knee, 0.5), knee], [10 * thick, 8 * thick, 5], 8), raw if front else hide, bone=f"leg_{k}", kind="flesh" if front else "cloth", pattern=muscle if front else None, cell=7.5)
        if front:
            m.add(limb([knee, mix(knee, ankle, 0.5), ankle], [5, 4, 3.8], 7), raw, bone=f"shin_{k}", kind="flesh", pattern=muscle, cell=7.5)
        else:
            m.add(bone_shaft(knee, ankle, 3.2), BONE, bone=f"shin_{k}", kind="bone")
            m.add(limb([knee, mix(knee, ankle, 0.4)], [5.6, 3], 7), raw, bone=f"shin_{k}", kind="flesh")
        x, y, _ = ankle
        m.add(loft([(x + 3, y, 0, 8, 6), (x + 3, y, 3.5, 8.4, 6.2), (x, y, 7.5, 4.4, 4.2)], 8), hide, bone=f"foot_{k}", smooth=False)
        for toe in (-4, 0, 4):
            m.add(limb([(x + 9, y + toe, 4), (x + 14, y + toe * 1.2, 3.4), (x + 18, y + toe * 1.25, 0.6)], [2, 1.7, 0], 5), IVORY, bone=f"foot_{k}", kind="bone")
    # Neck and collar
    m.add(limb([(24, 0, 60), (33, 0, 64), (41, 0, 66)], [13.5, 11.5, 9.5], 10), raw, bone=along(["body", "head"], [26, 37], 0), kind="flesh", pattern=muscle, cell=6.5)
    m.add(hoop(9, 14, -3, 3.4, 12), DARK_STEEL, (31, 0, 63), (0, 68, 0), bone="body", kind="metal", smooth=False, wear=1)
    for i in range(7):
        a = math.radians(-90 + 30 * i)
        m.add(cone(2.6, 9, 4), STEEL, (31 - 13 * 0.37 * math.cos(a), 13 * math.sin(a), 63 + 13 * 0.93 * math.cos(a)), (-math.degrees(a) * 0.95, -22 * math.cos(a), 0), bone="body", kind="metal", smooth=False, wear=1)
    links = [(37, 5, 49), (39, 7, 41), (39, 8, 33), (39, 8, 25)]
    crest_bones(m, "chain", links, 0.15, "body")
    for i in range(3):
        a, b = links[i], links[i + 1]
        m.add(limb([a, mix(a, b, 0.5), b], [1.6, 3.2, 1.6], 6, 0.5), STEEL, bone=f"chain{i + 1}", kind="metal", smooth=False, wear=1)
    # Skull with a long muzzle
    m.add(ball(12.5, 11, 10.5, 11, 7), IVORY, (45, 0, 69), bone="head", kind="bone")
    m.add(limb([(50, 0, 69), (61, 0, 66), (74, 0, 62.5)], [8.6, 6.6, 5.2], 9), IVORY, bone="head", kind="bone")
    m.add(ball(4, 3.6, 3, 7, 5), VOID, (77.5, 0, 64), bone="head", kind="void")
    m.pair(limb([(43, 10.5, 64), (52, 9.6, 63), (60, 6.4, 63)], [2.4, 2.6, 1.8], 6), BONE, bone="head", kind="bone")
    m.pair(limb([(38, 7, 76), (33, 12, 84), (27, 14, 87)], [4.6, 3, 0], 5, 0.6), raw, bone="head", kind="flesh")
    m.add(ball(7, 9, 5, 8, 5), raw, (36, 0, 73), bone="head", kind="flesh")
    for side in (1, -1):
        m.add(ball(4, 3.4, 4, 8, 5), VOID, (52.5, 7.2 * side, 70.5), (0, 0, side * 30), bone="head", kind="void", dirt=0)
        m.add(ball(2.6, 2.4, 2.7, 8, 5), (1.0, 0.72, 0.08), (54.4, 8 * side, 71.4), (0, 0, side * 30), bone="head", glow=True)
        for i, x in enumerate((75, 69, 63, 57)):
            m.add(cone(1.9, 10 if i == 0 else 6, 4), IVORY, (x, side * (4.2 + i * 0.7), 60.5 + i * 0.6), (180, 0, 0), bone="head", kind="bone", smooth=False)
            m.add(cone(1.7, 9 if i == 0 else 5.5, 4), IVORY, (x - 3, side * (3.6 + i * 0.7), 53.5 + i * 0.8), bone="jaw", kind="bone", smooth=False)
    m.add(limb([(42, 0, 58), (56, 0, 53.5), (73, 0, 52)], [6.6, 5.6, 4.2], 8, 0.9), BONE, bone="jaw", kind="bone")
    m.add(limb([(46, 0, 60), (60, 0, 57), (72, 0, 57.5), (78, 2, 54)], [4, 4.4, 3.6, 1.6], 7), (0.5, 0.05, 0.07), bone="jaw", kind="flesh")
    # Tail: vertebrae and a last tuft
    m.add(limb([(-35, 0, 50), (-44, 0, 48), (-53, 0, 47)], [6, 4, 3], 7), raw, bone="tail", kind="flesh")
    for i, (x, z, bone) in enumerate(((-57, 46.6, "tail2"), (-63, 46.2, "tail2"), (-69, 46.4, "tail3"), (-75, 48, "tail3"), (-80, 50, "tail3"))):
        m.add(ball(4.4 - i * 0.35, 3.4 - i * 0.3, 3.6 - i * 0.3, 7, 5), BONE, (x, 0, z), bone=bone, kind="bone")
    m.blood((74, 0, 58), 15, 1.0)
    m.blood((40, 0, 6), 13, 0.7)
    m.blood((50, 0, 70), 7, 0.5)
    return 1.0


def loft_x(sections, sides):
    """Like figures.loft, but along X: (x, z, radius along y, radius along z)."""
    verts, faces = loft([(0, 0, x, rz, ry) for x, z, ry, rz in sections], sides)
    count = len(sections)
    return [(p[2], p[1], sections[i // sides][1] + p[0]) for i, p in enumerate(verts)], faces


COURTIERS = {
    # Id: (builder, rig in acting.py, height in the game from the soles to the top of the head, the same in its own units)
    "CursedKnight": (oathbroken, "hollow", 137.5, 127),
    "OathKnightVeteran": (veteran, "veteran", 154, 124),
    "OathKnightCaptain": (captain, "captain", 181.5, 142),
    "IronRevenant": (malgrave, "ruler", 264, 162),
    "Mage": (mage, "mage", 140, 131),
    "CryptArcher": (grave_archer, "archer", 110, 126),
    "CarrionHound": (carrion_hound, "hound", 104.5, 92),
}


def build(name):
    from figures import Figure
    builder, rig, height, own = COURTIERS[name]
    m = Figure(name)
    builder(m)
    m.finish(height / own)
    m.paint(CELLS.get(name, 9.5) * height / own, seed=len(name))
    m.outline(height * 0.006 + 0.4 if height < 200 else 1.7)
    m.validate()
    return m, rig


# Larger figures get larger faces: what counts is the size on the screen.
CELLS = {"IronRevenant": 17.0}
