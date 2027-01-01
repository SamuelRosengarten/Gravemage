"""What lives in the Blackwood, rebuilt to the standard of sculpted.py. The Hollow Grandfather himself is in grandfather.py.

Bones keep the names and the order of characters.py, so that the clips, the gore and the code go on working. Everything is built in
the size of its predecessor and brought to the height in the game by grown.scaled().
"""

import math
import random

import numpy as np

from acting import unit
from brood import both, face, frame_at, hand, moved, on_body, put, strands, sunk
from figures import along, edge_blade, limb, loft, skirt
from grown import arc, scaled
from heroes import mirrored
from monstrous import cane, clump, drip, drowned_face, near_to, prick, rose, skull, tooth
from oathbound import rim
from rpg_mesh import ball
from sculpted import path_points, spread

EMBER = dict(color=(1.0, 0.16, 0.04), glow=0.9)


def on_roots(stage, world, pose):
    """The knees of the oak point up and outwards, like those of a crab."""
    for side in ("fl", "fr", "bl", "br"):
        stage.leg(world, pose, side, np.array([0.35 if side[0] == "f" else -0.35, 0.3 if side[1] == "l" else -0.3, 1.0]))


def gnarled(m, points, radii, bone, seed, cords=4, turns=0.6, count=14, sides=10, **look):
    """A limb of old wood: a core with cords that wind around it and grow into it."""
    look = {**dict(fuse="bark", sub=1), **look}
    chance = random.Random(seed)
    path, sizes = np.array(path_points(points, count)), spread(radii, count)
    put(m, points, [r * 0.84 for r in radii], "bark", bone, count=count, sides=sides, **look)
    u = None
    frames = []
    for i in range(count):
        way = unit(path[min(count - 1, i + 1)] - path[max(0, i - 1)])
        u = unit(np.cross(way, (0.31, 0.93, 0.2))) if u is None else unit(u - way * (u @ way))
        frames.append((u, np.cross(way, u)))
    for k in range(cords):
        start, wind = math.tau * k / cords + chance.uniform(-0.3, 0.3), turns * math.tau * chance.uniform(0.6, 1.2)
        first, last = (0, count) if k % 2 else (chance.randint(0, 2), count - chance.randint(0, 2))
        line, thick = [], []
        for i in range(first, last):
            a = start + wind * i / (count - 1)
            line.append(tuple(path[i] + (frames[i][0] * math.cos(a) + frames[i][1] * math.sin(a)) * sizes[i] * 0.66))
            thick.append(sizes[i] * chance.uniform(0.34, 0.50))
        put(m, line, thick, "bark", bone, count=len(line) + 4, sides=7, **look)


def bough(m, bone, path, radius, seed, twigs=4):
    """A branch that forks until nothing is left of it."""
    chance, count = random.Random(seed), len(path)
    radii = [radius * (1 - 0.74 * i / (count - 1)) for i in range(count)]
    gnarled(m, path, [*radii[:-1], radius * 0.10], bone, seed, 3, 0.5, 13, 8)
    for i in range(twigs):
        k = 1 + i % max(1, count - 2)
        a, b = np.array(path[k], float), np.array(path[min(count - 1, k + 1)], float)
        start, long = a + (b - a) * chance.uniform(0.0, 0.7), radius * chance.uniform(2.8, 4.8)
        way, side = unit(b - a), 1 if (i + seed) % 2 else -1
        out = unit(np.cross(way, (0.0, 0.0, 1.0)) * side + np.array((0, 0, chance.uniform(0.1, 0.8))) + way * 0.5)
        line = [start - out * radii[k] * 0.3, start + out * long * 0.35, start + (out + np.array((0, 0, 0.16))) * long * 0.7, start + (out + np.array((chance.uniform(-0.3, 0.3), 0, 0.5))) * long]
        put(m, [tuple(p) for p in line], [radii[k] * 0.55, radii[k] * 0.42, radii[k] * 0.28, 0.2], "bark", bone, count=9, sides=7, fuse="bark", sub=1)
        for j in (1, 2):
            fork = unit(out + np.array((chance.uniform(-0.8, 0.8), chance.uniform(-0.8, 0.8), chance.uniform(-0.1, 0.8))))
            put(m, [tuple(line[j]), tuple(line[j] + fork * long * 0.24), tuple(line[j] + (fork + np.array((0, 0, 0.3))) * long * 0.44)], [radii[k] * 0.28, radii[k] * 0.18, 0.1], "bark", bone, count=6, sides=6, sub=0, share=0.8)


def thorn(m, at, way, long, radius, bone, bend=(0, 0, 0), paint="bark", **look):
    at, way, bend = np.array(at, float), unit(np.array(way, float)), np.array(bend, float)
    put(m, [tuple(at - way * radius), tuple(at + way * long * 0.4 + bend * 0.25), tuple(at + way * long * 0.75 + bend * 0.6), tuple(at + way * long + bend)], [radius, radius * 0.8, radius * 0.42, 0.1], paint, bone, count=8, sides=7, sub=0, **look)


def corpse(m, neck, size, seed, bones, own, colors="LIVID", shirt="LINEN", hooded=False):
    """Somebody who has hung for a long time, limp below the neck. bones: (body, head, arm_l, arm_r, leg_l, leg_r)."""
    body, skull, arm_l, arm_r, leg_l, leg_r = bones
    rng, lean = random.Random(seed), 1 if seed % 2 else -1
    p = lambda a, b, c: (neck[0] + a * size, neck[1] + b * size, neck[2] + c * size)
    look = dict(fuse=own, colors=colors)
    line = lambda points, radii, bone, paint="skin", **options: put(m, [p(*q) for q in points], [r * size for r in radii], paint, bone, **options)
    sections = [(0, 0, -50, 6, 7), (0, 0, -43, 8.6, 10), (0.4, 0, -31, 6.8, 8.6), (0, 0, -17, 8.4, 11.6), (-0.6, 0, -7, 6.8, 11.4), (0, 0, -1, 3.6, 4.6), (1, lean * 1.4, 5, 3.0, 3.2), (1, lean * 1.4, 6, 0, 0)]
    m.add(loft([(*p(x, y, z), rx * size, ry * size) for x, y, z, rx, ry in sections], 12), "skin", bone=body, sub=2, **look)
    for i in range(4):
        for side in (1, -1):
            line([(8.0, 1.5 * side, -13 - i * 4.4), (6.4, 7.5 * side, -11.5 - i * 4.4), (0, 11.0 * side, -10 - i * 4.2)], [0.7, 1.2, 0.8], body, count=7, sides=6, sub=1, **look)
    for side, arm, leg in ((1, arm_l, leg_l), (-1, arm_r, leg_r)):
        # One skin over two bones that move apart would stretch between them like a wing
        upper, lower = {**look, "fuse": own if arm == body else own + arm}, {**look, "fuse": own if leg == body else own + leg}
        line([(-0.6, 10.2 * side, -7), (-0.6, 13 * side, -16), (1, 12.8 * side, -29), (3, 12 * side, -42), (3.6, 11.4 * side, -49)], [4.0, 3.3, 2.7, 2.0, 2.5], arm, count=13, sub=1, **upper)
        for k in range(3):
            line([(3.4 + k * 0.9 - 1, 11.4 * side, -49), (4.2 + k * 1.3 - 1, 11.2 * side, -54), (4.4 + k * 1.3 - 1, 10.6 * side, -58 + k)], [0.95, 0.85, 0.3], arm, count=6, sides=6, sub=0, **upper)
        line([(0, 4.6 * side, -45), (2, 5.4 * side, -59), (0, 5.4 * side, -74), (0, 5.0 * side, -83), (4, 5.4 * side, -89), (7.5, 5.8 * side, -93)], [5.4, 4.4, 3.6, 2.5, 2.4, 1.4], leg, count=16, sub=1, **lower)
    head = frame_at(p(4.4, lean * 5.2, 11), (1, lean * 0.15, -0.36), (0.3, lean * 0.60, 0.8), size * 0.80)
    if hooded:
        m.add(moved(head, loft([(0, 0, -13, 7, 7), (1, 0, -8, 10.6, 9.6), (0, 0, 0, 11.6, 10.4), (-1, 0, 7, 10, 9.4), (-1.5, 0, 12, 5, 5), (-1.5, 0, 13, 0, 0)], 14)), "robe", bone=skull, sub=2, colors="BANDAGES", detail=0.8)
        m.blood(head((11, 0, -4)), 10 * size, 1.0)
    else:
        face(m, head, skull, gape=0.9, seed=seed, **look)
        strands(m, [(head((6 * math.cos(a) - 2, 7 * math.sin(a), 7.4)), tuple(head.axes @ np.array([math.cos(a), math.sin(a), 0.1]))) for a in (math.radians(d) for d in range(60, 301, 30))], seed, skull, 17 * size, width=2.0 * size)
    noose = [(p(0, 0, 0)[0] + 4.4 * size * math.cos(a), neck[1] + lean * size + 4.4 * size * math.sin(a), neck[2] + (1.0 + 1.0 * math.cos(a)) * size) for a in arc(11)]
    put(m, noose, [1.5 * size] * 3, "rope", skull, count=18, sides=7, thick=1.5 * size)
    top, hem = -9, -60 - 8 * (seed % 2)
    cloth, faces = skirt([(0.3, 9.2, 12.4, top), (0.3, 8.8, 10.8, -24), (0.3, 9.6, 11.2, -38), (0.8, 10.6, 12, hem)], seed, 13, 20, 0.07, thick=1.2)
    m.add(([p(*v) for v in cloth], faces), "robe", bone=body, sub=2, colors=shirt, detail=0.9, share=0.7)
    for dy, long in ((-2, 17), (1.6, 27), (4, 12)):
        line([(7.4, dy, -33), (11, dy * 1.2, -38), (10.4, dy * 1.4, -35 - long)], [1.5, 2.0, 0.6], body, "gore", count=8, sides=7)
    m.blood(p(9, 0, -32), 17 * size, 0.95)
    m.blood(p(4, 0, -86), 12 * size, 0.9)
    return head


def felling_axe(m, bone, at, way, up, size=1.0):
    """Stuck in the wood by its blade. way points from the wound along the handle."""
    place = frame_at(at, way, up, size)
    put(m, [place(p) for p in ((-4, 0, 0), (16, 0, 0.8), (34, 0, 0.2), (46, 0, -2))], [1.9 * size, 1.5 * size, 1.5 * size, 2.3 * size], "wood", bone, count=10, sides=8, sub=1, tint=(1.35, 1.2, 1.1))
    rows = [(-10, -4.5, 4.5), (-4, -3.0, 3.0), (3, -2.6, 2.6)]
    shape = edge_blade([(0, -8, 8), (7, -6, 5), (13, -4, 3.4), (18, -4, 3.4)], 4.6)
    m.add(([place((v[2] * 0.9 + 1, v[1], v[0] - 15)) for v in shape[0]], shape[1]), "metal", bone=bone, sub=0, rust=0.8, share=1.4)
    m.blood(at, 13 * size, 1.0)


def hanged_man(m):
    """What the Grandfather throws. The rope is still around the neck."""
    for name, at, parent in (("hips", (0, 0, 44), "root"), ("body", (0, 0, 48), "hips"), ("head", (0, 0, 86), "body"), ("arm_l", (0, 10, 79), "body"), ("arm_r", (0, -10, 79), "body"), ("leg_l", (1, 5, 42), "hips"), ("leg_r", (1, -5, 42), "hips")):
        if name == "hips":
            m.bone("root", (0, 0, 0))
        m.bone(name, at, parent)
    corpse(m, (0, 0, 86), 0.93, 9, ("body", "head", "arm_l", "arm_r", "leg_l", "leg_r"), "skin", "STRANGLED", "BANDAGES")
    put(m, [(-4, 0, 87), (-10, 1, 91), (-14, 2, 99), (-11, -2, 109), (-17, 0, 118)], [1.7, 1.6, 1.6, 1.6, 1.3], "rope", "head", count=18, sides=8, thick=1.6)
    for k in range(5):
        a = math.tau * k / 5
        put(m, [(-16, 0, 116), (-18 + 2 * math.cos(a), 2 * math.sin(a), 121), (-19 + 4 * math.cos(a), 4 * math.sin(a), 125)], [0.8, 0.6, 0.15], "rope", "head", count=5, sides=5, thick=0.6, sub=0)
    scaled(m, 1.058)


def blood_slime(m):
    """A battlefield drained into a hollow. What lay deepest in it still crawls, and drags along everybody who ran into it."""
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 1), "root")
    m.bone("head", (14, 0, 44), "hips")
    m.bone("cage", (-22, 0, 24), "hips")
    m.bone("arm", (8, -22, 42), "cage")
    m.bone("jaw", (32, 0, 36), "head")
    m.bone("fore", (30, -40, 45), "arm")
    m.bone("arm_b", (8, 22, 42), "cage")
    m.bone("fore_b", (26, 42, 38), "arm_b")
    # What swells and bursts, without bending those who are in it
    m.bone("pool", (0, 0, 1), "hips")
    chance = random.Random(4)
    pool = dict(bone="pool", fuse="pool")

    # Blood that climbs up at its back and runs out in front
    lumps = [chance.uniform(0.88, 1.10) for _ in range(20)]
    verts, faces = loft([(0, 0, 0, 0, 0), (0, 0, 0.4, 47, 43), (0, 0, 4, 48, 45), (-4, 0, 11, 40, 38), (-9, 0, 20, 33, 31), (-14, 0, 30, 25, 24), (-17, 0, 38, 17, 17), (-19, 0, 43, 9, 10), (-19, 0, 45, 0, 0)], 20)
    m.add(([(x * lumps[i % 20], y * lumps[(i * 7) % 20], z) for i, (x, y, z) in enumerate(verts)], faces), "gore", sub=2, dark=0.50, **pool)
    for i in range(15):
        # Long tongues that feel their way, and the drops they have lost
        a = math.tau * (i + chance.uniform(-0.3, 0.3)) / 15
        far, wide, bent = chance.uniform(50, 64), chance.uniform(5, 9), a + chance.uniform(-0.2, 0.2)
        put(m, [(30 * math.cos(a), 29 * math.sin(a), 3.5), (43 * math.cos(a), 41 * math.sin(a), 2.0), (far * 0.9 * math.cos(bent), far * 0.85 * math.sin(bent), 1.4), (far * math.cos(bent), far * 0.94 * math.sin(bent), 0.8)], [wide, wide * 0.85, wide * 0.62, wide * 0.22], "gore", "pool", count=12, sides=9, flat=0.34, fuse="pool", sub=1, dark=0.50)
        if i % 2:
            r = chance.uniform(1.8, 3.4)
            m.add(ball(r, r * 0.85, r * 0.45, 8, 6), "gore", ((far + 7) * math.cos(bent), (far + 7) * 0.94 * math.sin(bent), 0.6), bone="pool", sub=1, dark=0.72)
    for i in range(13):
        # Folds, as of a cloth that is pulled over something
        a = math.tau * (i + 0.4) / 13
        c, v, r, top = math.cos(a), math.sin(a), chance.uniform(2.0, 3.6), chance.uniform(32, 42)
        put(m, [(10 * c - 18, 11 * v, top), (24 * c - 13, 24 * v, top * 0.66), (35 * c - 6, 34 * v, top * 0.28), (45 * c, 43 * v, 4)], [r * 0.5, r, r * 1.2, r * 1.4], "gore", "pool", count=13, sides=8, fuse="pool", sub=1, dark=0.62)
    for i in range(34):
        # Clots
        a, high = chance.uniform(0, math.tau), chance.uniform(0.02, 0.75)
        r, size = 45 - 31 * high ** 0.8, chance.uniform(2.6, 6.5)
        m.add(ball(size * 1.3, size, size * 0.6, 9, 7), "gore" if i % 3 else "flesh", (r * math.cos(a) - 17 * high, r * 0.95 * math.sin(a), 3 + 42 * high), (0, 50 * high * math.cos(a), math.degrees(a)), sub=1, fuse="pool", bone="pool", **(dict(dark=0.66) if i % 3 else dict(tint=(0.62, 0.34, 0.38))))
    # Those who are in it
    for angle, r, z, size, lean in ((118, 31, 22, 1.06, 0.5), (-148, 32, 20, 1.0, 0.45), (-88, 33, 15, 0.86, 0.3), (165, 27, 33, 0.9, 0.8)):
        a = math.radians(angle)
        c, v = math.cos(a), math.sin(a)
        drowned_face(m, frame_at((r * c - 8, r * v, z), (c, v, lean), (-lean * c, -lean * v + 0.12 * (-1) ** int(z), 1), size), "pool", "pool", dark=0.95)
    for angle, z, size, side, way in ((142, 26, 0.95, 1, 0.9), (-118, 28, 0.9, -1, 1.0), (-170, 34, 0.9, 1, 1.2)):
        a = math.radians(angle)
        c, v = math.cos(a), math.sin(a)
        at, out = np.array((26 * c - 12, 25 * v, z)), unit(np.array((c, v, way)))
        put(m, [tuple(at - out * 8), tuple(at + out * 4), tuple(at + out * 12)], [4.0, 2.9, 2.3], "gore", "pool", count=7, sides=9, fuse="pool", sub=1, dark=0.9)
        hand(m, side, tuple(at + out * 12), tuple(out), paint="gore", size=size * 1.25, bone="pool", fuse="pool", claws=None, seed=int(angle) + 300, curl=0.45, spread_out=1.5, front=(-v, c, 0.2), dark=0.95)

    # The one who crawls. His spine rises out of the pool like a bridge
    spine = along(["cage", "head"], [8, 20], 0)
    back = [(-52, 0, 6), (-45, 0, 24), (-33, 0, 43), (-17, 0, 56), (0, 0, 60), (12, 0, 57), (22, 0, 53)]
    path = path_points(back, 20)
    for i, p in enumerate(path):
        a, b = np.array(path[max(0, i - 1)]), np.array(path[min(19, i + 1)])
        way, big = unit(b - a), 0.75 + 0.35 * math.sin(math.pi * min(1, i / 14))
        up = unit(np.cross(way, (0, 1, 0)))
        up = up if up[2] > 0 else -up
        where = "cage" if p[0] < 13 else "head"
        m.add(moved(frame_at(p, way, up, big), ball(2.3, 3.1, 2.9, 9, 7)), "bone", bone=where, sub=1, share=0.8)
        put(m, [p, tuple(np.array(p) + up * 4.5 * big - way * 1.5), tuple(np.array(p) + up * 8.6 * big - way * 4.2)], [1.9 * big, 1.25 * big, 0.45], "bone", where, count=6, sides=6, flat=0.6, sub=0)
    put(m, back, [1.5, 2.0, 2.2, 2.2, 2.0], "flesh", spine, count=24, sides=8, sub=0, share=0.7)
    for i in range(7):
        x = 9 - i * 7.2
        top = float(np.interp(x, [p[0] for p in path], [p[2] for p in path])) - 1
        wide, deep = (13, 17.5, 20, 20.5, 19, 15.5, 11)[i], (21, 29, 33, 32, 27, 20, 13)[i]
        for side in (1, -1):
            line = [(x, 2.0 * side, top), (x - 2, wide * 0.72 * side, top - deep * 0.06), (x - 2.5, wide * 1.04 * side, top - deep * 0.36), (x - 0.5, wide * 1.0 * side, top - deep * 0.72), (x + 4, wide * 0.66 * side, top - deep)]
            broken = (i, side) in ((2, -1), (4, 1))
            put(m, line[:3] if broken else line, [1.7, 2.2, 0.4] if broken else [1.7, 2.3, 2.2, 1.9, 1.2], "bone", "cage", count=10 if broken else 17, sides=8, sub=0, share=1.1)
            if i % 2 == 0 and not broken:
                # Skin of blood that has not torn yet
                for t in (0.35, 0.62):
                    y = wide * 1.03 * side
                    put(m, [(x - 2, y, top - deep * t), (x - 5.5, y * 1.0, top - deep * t - 2.5), (x - 9.5, y * 1.0, top - deep * t + 0.5)], [1.0, 0.45, 1.0], "gore", "cage", count=7, sides=6, sub=0, share=0.6)
        for side in (1, -1) if i in (1, 3, 5) else ():
            drip(m, (x - 2.5, wide * 1.02 * side, top - deep * 0.45), chance.uniform(8, 15), 1.3, "cage", i + side)
    m.add(ball(17, 11, 11, 12, 9), "gore", (-12, 0, 41), bone="cage", sub=2, dark=0.5, share=0.6)

    # His skull hangs out in front, and blood that is not his runs over it
    head = frame_at((35, 0, 46), (1, 0.10, -0.24), (0.24, -0.16, 1), 1.34)
    skull(m, head, "head", "jaw", gape=1.25, eyes=(1.0, 0.56, 0.06), seed=6)
    for points, radii in (([(13, 6, 56), (23, 9, 62), (34, 9.5, 58), (40, 9, 50), (40, 8.8, 36)], [3.4, 3.2, 2.5, 1.8, 0.9]), ([(12, -4, 57), (24, -6, 64), (36, -5, 60), (43, -5.5, 53)], [3.6, 3.4, 2.4, 1.0]), ([(10, 0, 55), (20, 1, 62), (28, 1.5, 63)], [3.6, 3.8, 2.2])):
        put(m, points, radii, "gore", "head", count=14, sides=9, sub=1, fuse="veil", flat=0.8)
    put(m, [(28, 0, 38), (38, 1, 30), (44, 2, 22), (45, 2, 13)], [3.4, 2.8, 2.0, 0.6], "flesh", "jaw", count=12, sides=9, flat=0.6, sub=0, tint=(1.0, 0.6, 0.72))
    for p, long in (((46, 2, 27), 13), ((43, 6, 29), 9), ((43, -5, 28), 11)):
        drip(m, p, long, 1.1, "jaw", long)

    # Two arms, and enough sinew on them
    for side, upper, lower, far, size in ((-1, "arm", "fore", (56, -36, 26), 1.35), (1, "arm_b", "fore_b", (48, 36, 7), 1.25)):
        s, e, h = (np.array(p, float) for p in ((8, 20 * side, 45), next(at for n, at, _ in m.bones if n == lower), far))
        m.add(ball(5.2, 5.2, 5.0, 12, 9), "flesh", tuple(s), bone=upper, sub=1, fuse=f"sinew{side}")
        for a, b, r, bone in ((s, e, 2.2, upper), (e, h, 1.5, lower)):
            put(m, [tuple(a + (b - a) * t) for t in (0, 0.08, 0.2, 0.5, 0.8, 0.92, 1)], [r * k for k in (1.3, 1.75, 1.0, 0.82, 1.0, 1.65, 1.2)], "bone", bone, count=15, sides=8, sub=0, share=1.1)
        m.add(ball(3.2, 3.2, 3.2, 10, 7), "bone", tuple(e), bone=lower, sub=1)
        put(m, [tuple(s), tuple((s + e) / 2 + (-2.5, 0, -2.2)), tuple(e + (-1, 0, -2))], [4.6, 3.8, 1.3], "flesh", upper, count=11, sides=9, fuse=f"sinew{side}", sub=1)
        put(m, [tuple(e + (0, 0, -1.5)), tuple((e * 2 + h) / 3 + (0, 0, -2.0)), tuple((e + 3 * h) / 4 + (0, 0, -0.5))], [2.4, 2.9, 0.8], "flesh", lower, count=10, sides=8, sub=1)
        way = unit(h - e) * (1, 1, 0.25) + np.array((0.25, 0, -0.1))
        hand(m, side, tuple(h), tuple(way), paint="bone", size=size, fuse=None, claws="horn", bone=lower, seed=6 + side, curl=0.55, spread_out=1.45, sub=0, front=(0, -side * 1.0, 0.25))
        for t, long in ((0.3, 11), (0.7, 15)):
            p = s + (e - s) * t
            drip(m, (p[0] - 2, p[1], p[2] - 4), long, 1.2, upper, long)
        m.blood(tuple(h), 11, 0.9)

    for x, y, z, way in ((-34, 32, 9, (0.3, 0.8, 0.5)), (20, 40, 6, (0.9, 0.4, 0.4)), (-44, -20, 11, (-0.7, -0.3, 0.6))):
        way = unit(np.array(way))
        a, b = np.array((x, y, z), float) - way * 8, np.array((x, y, z), float) + way * 12
        put(m, [tuple(a + (b - a) * t) for t in (0, 0.08, 0.2, 0.5, 0.8, 0.92, 1)], [1.9 * k for k in (1.3, 1.75, 1.0, 0.82, 1.0, 1.65, 1.2)], "bone", "hips", count=14, sides=8, sub=0, share=0.8)
    # A sword that did not help
    place = frame_at((-20, -9, 38), (-0.35, -0.35, 0.87), (0.5, -0.85, 0.0), 1.0)
    m.add(moved(place, edge_blade([(0, -2.8, 2.8), (16, -2.7, 2.7), (25, -2.6, 2.6)], 1.8)), "plate", bone="cage", sub=0, rust=0.9)
    put(m, [place((25, 0, -7.5)), place((25.6, 0, 0)), place((25, 0, 7.5))], [1.5, 1.8, 1.5], "plate", "cage", count=7, sides=7, sub=0, colors="BRASSES", rust=0.4)
    put(m, [place((25, 0, 0)), place((31, 0, 0)), place((35, 0, 0))], [1.3, 1.4, 2.1], "cured", "cage", count=6, sides=8, colors="STRAPS")
    m.blood(head((8, 0, 7)), 14, 1.0)
    m.blood(head((8, 0, -14)), 9, 0.9)
    m.blood((-14, 0, 58), 15, 0.7)
    m.blood((-45, 0, 22), 20, 1.0)
    for side in (1, -1):
        m.blood((-12, 19 * side, 30), 15, 0.95)
    m.melt = 3
    near_to(m)
    scaled(m, 1.051, 1.0)


def thorn_wolf(m):
    """It starved with its teeth in something that had roots. The bramble has sewn it up again, put a bridle on it, and does the running now."""
    from gravefolk import beast_bones
    from courtiers import loft_x

    joints = beast_bones(m, (0, 0, 46), (0, 0, 50), (31, 0, 64), (-40, 0, 57), {"fl": ((21, 9.5, 54), (12, 12.5, 32), (21, 13.5, 6)), "bl": ((-28, 8.5, 54), (-17, 12.5, 33), (-32, 13, 6))}, (47, 0, 62), ((-56, 0, 54), (-72, 0, 55)))
    m.chain(["tail2", "tail3"], (-93, 0, 62), 0.45, 0.6)
    chance = random.Random(21)
    coat = dict(fuse="fur", colors="TRESSES", tint=(1.20, 1.10, 1.14))
    bald = dict(fuse="fur", colors="SALLOW", tint=(0.70, 0.61, 0.68))
    neck = along(["body", "head"], [26, 40], 0)

    # A chest like a boat, and nothing behind it: one can count what it has not eaten
    rows = [(-45, 57, 0, 0), (-42, 57.5, 4.5, 5), (-34, 58, 7.5, 8), (-24, 59, 5.8, 7), (-12, 59.5, 6.2, 7.2), (2, 58, 8.6, 11), (14, 56.5, 10, 14.5), (24, 58.5, 9, 13.5), (32, 62, 7, 9.5), (37, 64, 0, 0)]
    at = lambda x: [float(np.interp(x, [r[0] for r in rows], [r[k] for r in rows])) for k in (1, 2, 3)]
    def skin_at(x, angle, out=0.0):
        """0 is the spine, 90 the left flank."""
        z, ry, rz = at(x)
        a = math.radians(angle)
        return x, (ry + out) * math.sin(a), z + (rz + out) * math.cos(a)
    m.add(loft_x(rows, 18), "fur", bone="body", sub=2, path=[(36, 0, 62), (-45, 0, 58)], detail=0.55, **coat)
    for i in range(8):
        x = 23 - i * 4.6
        for side in (1, -1):
            if side > 0 and 1 <= i <= 4:
                continue
            put(m, [skin_at(x + 1, 22 * side, -0.2), skin_at(x, 58 * side, 0.5), skin_at(x - 1.5, 98 * side, 0.6), skin_at(x + 1.5, 138 * side, 0.1)], [0.7, 1.25, 1.35, 0.7], "hide", "body", count=12, sides=6, sub=1, **bald)
    for i in range(15):
        x = 27 - i * 4.8
        z, _, rz = at(x)
        put(m, [(x + 1.6, 0, z + rz - 1), (x, 0, z + rz + 1.9), (x - 2.0, 0, z + rz + 0.6)], [1.3, 1.5, 0.6], "hide", "body", count=5, sides=7, sub=1, **bald)
    for side in (1, -1):
        f = mirrored(side)
        put(m, [f(20, 5.5, 72), f(17, 9.4, 64), f(18, 10.4, 55)], [1.6, 2.6, 2.2], "hide", "body", count=8, sides=8, sub=1, **bald)
        put(m, [f(-26, 4, 66), f(-32, 6.8, 66.5), f(-38, 6.0, 62)], [1.5, 2.3, 1.4], "hide", "body", count=7, sides=8, sub=1, **bald)

    # One flank has burst. The ribs are still there, and something has made its nest behind them
    m.press((9, 13, 56), (12, 9, 11), 7.5, (0, -1, -0.1), "fur")
    m.add(ball(11.5, 2.6, 9.4, 12, 9), "gore", (9, 4.2, 56), bone="body", sub=1, tint=(0.42, 0.34, 0.38))
    for i in range(5):
        x = 19 - i * 5
        line = [skin_at(x + 1, 24, 0.0), skin_at(x, 55, 1.0), skin_at(x - 1.5, 92, 1.3), skin_at(x + 1.5, 128, 0.8)]
        put(m, line if i != 2 else line[:3], [0.9, 1.4, 1.35, 0.8] if i != 2 else [0.9, 1.4, 0.3], "bone", "body", count=12, sides=7, sub=0, share=1.2)
    cane(m, [(20, 5, 50), (13, 8.5, 62), (6, 6.5, 50), (0, 8.5, 60), (-6, 6, 52)], [1.5, 1.7, 1.6, 1.3], "body", 7, 7, 4.5)
    edge = [(9 + 12.5 * math.cos(a), 9.2 + 1.0 * math.sin(a), 56 + 11.5 * math.sin(a)) for a in (math.tau * i / 12 for i in range(13))]
    put(m, edge, [1.4, 1.1, 1.7, 1.2, 1.5], "flesh", "body", count=30, sides=7, sub=0, fuse="lips")
    for x, long in ((4, 11), (11, 16), (16, 8)):
        drip(m, (x, 9.4, 45), long, 1.1, "body", x)

    # Its ruff, and the little fur it has left behind it
    for x0, count, long, size, span in ((36, 9, 20, 4.3, 128), (29, 10, 24, 4.9, 124), (21, 9, 24, 4.9, 104), (12, 6, 18, 4.0, 62), (-26, 6, 13, 3.3, 84), (-35, 7, 14, 3.4, 110)):
        for i in range(count):
            a = math.radians(-span + 2 * span * i / (count - 1) + chance.uniform(-6, 6))
            z, ry, rz = at(min(x0, 33))
            c, v = math.cos(a), math.sin(a)
            clump(m, (x0 + chance.uniform(-2, 2), ry * 0.95 * v, z + rz * 0.95 * c + (2 if x0 > 33 else 0)), (0.15, v, c), (-1, v * 0.35, c * 0.22 - 0.28), long * chance.uniform(0.8, 1.2), size, neck if x0 > 28 else "body", **coat)

    # The stitches: canes that come out of its back, bow and go in again, and those that have reached the light
    for k, (points, r) in enumerate((([(24, 3, 66), (20, 9, 84), (6, 10, 95), (-8, 5, 84), (-12, 2, 62)], 2.3), ([(8, -3, 66), (4, -11, 80), (-12, -11, 91), (-27, -6, 82), (-32, -3, 62)], 2.1))):
        cane(m, points, [r, r * 0.95, r * 0.85, r * 0.8, r * 0.75], "body", 11 + k, 7, 8.5, (-0.25, 0, 0.3))
    sail = (([(27, -2, 70), (28, -5, 90), (19, -9, 108), (3, -12, 120)], 2.7), ([(13, 2, 68), (11, 3, 92), (0, 8, 112), (-17, 11, 121)], 2.9), ([(-4, -1, 66), (-9, -3, 88), (-20, -2, 103), (-35, 1, 108)], 2.5), ([(-20, 1, 64), (-27, 4, 80), (-38, 8, 90), (-50, 10, 92)], 2.1))
    for k, (points, r) in enumerate(sail):
        path = cane(m, points, [r, r * 0.9, r * 0.62, 0.15], "body", 31 + k, 8, 11.5, (-0.4, 0, 0.35), count=24)
        x, y, z = points[0]
        m.add(ball(r * 1.9, r * 1.7, r * 0.9, 10, 7), "flesh", (x, y, z + 0.5), bone="body", sub=1, share=0.7)
        drip(m, (x + 1, y * 1.2 + (4 if y > 0 else -4), z - 1), 9, 1.0, "body", k)
        if k in (0, 1, 2):
            p, q = np.array(path[17]), np.array(path[16])
            rose(m, tuple(p + (0, 0, 1.0)), (-0.3, 0.2 * (-1) ** k, 1), 4.3 if k != 2 else 3.6, "body", k)

    # Legs of a runner, skin over cords
    for k, (hip, knee, ankle) in joints.items():
        front, side = k[0] == "f", 1 if k[1] == "l" else -1
        (hx, hy, hz), (kx, ky, kz), (ax, ay, az) = hip, knee, ankle
        leg = along([f"leg_{k}", f"shin_{k}"], [kz + 4, kz - 4])
        if front:
            put(m, [(hx - 1, hy * 0.7, hz + 9), (hx, hy, hz), (hx - 4, hy + 1.6 * side, (hz + kz) / 2 + 1), (kx, ky, kz)], [5.4, 6.6, 5.2, 3.4], "fur", leg, count=13, sides=11, sub=1, detail=0.30, **coat)
            put(m, [(kx, ky, kz + 1), (kx + 3.4, ky + 0.3 * side, kz - 8), (kx + 7.6, ay, az + 9), (ax, ay, az + 1)], [3.5, 3.0, 2.3, 2.5], "hide", leg, count=14, sides=10, sub=1, **bald)
            put(m, [(kx + 2, ky, kz - 2), (kx + 1.6, ky, kz - 10), (ax - 2.6, ay, az + 8)], [0.9, 1.1, 0.7], "hide", leg, count=8, sides=6, sub=1, **bald)
            put(m, [(kx - 2, ky, kz + 3), (kx - 3.8, ky, kz + 0.5), (kx - 1.5, ky, kz - 3)], [1.8, 2.1, 1.2], "hide", leg, count=5, sides=8, sub=1, **bald)
            heel = (kx, ky, kz)
        else:
            hock = (ax - 5.5, ay, az + 15)
            put(m, [(hx - 1, hy * 0.75, hz + 7), (hx + 1, hy, hz - 1), ((hx + kx) / 2 + 1, (hy + ky) / 2 + 1.2 * side, (hz + kz) / 2), (kx, ky, kz)], [6.2, 7.6, 6.2, 3.6], "fur", leg, count=13, sides=11, sub=1, detail=0.30, **coat)
            put(m, [(kx, ky, kz + 1), ((kx + hock[0]) / 2 - 1, ky, (kz + hock[2]) / 2), hock, (ax - 1.5, ay, az + 6), (ax, ay, az)], [3.8, 3.3, 2.2, 2.2, 2.5], "hide", leg, count=17, sides=10, sub=1, **bald)
            put(m, [(kx - 6, ky, kz - 1), (hock[0] + 0.5, ay, hock[2] + 5), (hock[0] - 1.6, ay, hock[2] + 0.6), (hock[0] + 0.6, ay, hock[2] - 3)], [1.2, 0.9, 1.5, 0.9], "hide", leg, count=9, sides=7, sub=1, **bald)
            heel = hock
        for i in range(8):
            # Outside and behind, one lock over the other
            t, out = (0.02, 0.30, 0.58, 0.86)[i // 2], i % 2
            p = np.array(hip) * (1 - t) + np.array(knee) * t
            big = (6.6 if front else 7.6) * (1 - 0.5 * t)
            clump(m, p + np.array((1.5 if out else -big * 0.85, side * big * (0.85 if out else 0.3), 1)), (0.1 if out else -0.9, side * (1 if out else 0.3), 0), (-0.45, side * 0.05, -0.9), 14 - 4 * t, 3.9 - 1.2 * t, leg, **coat)
        put(m, [(ax - 2.5, ay, 4.2), (ax + 1.5, ay, 5.4), (ax + 5.5, ay, 4.4)], [3.0, 3.9, 3.5], "hide", f"foot_{k}", count=6, sides=10, sub=1, **bald)
        for i in range(4):
            y, far = ay + (i - 1.5) * 2.7 * side, 1.5 - abs(i - 1.5)
            put(m, [(ax + 4, y, 4.4), (ax + 7 + far, y + (i - 1.5) * 0.5 * side, 4.9), (ax + 9.5 + far, y + (i - 1.5) * 0.7 * side, 2.6)], [1.9, 2.1, 1.8], "hide", f"foot_{k}", count=6, sides=7, sub=1, **bald)
            prick(m, (ax + 10.5 + far, y + (i - 1.5) * 0.8 * side, 3.0), (1, 0, -0.1), 5.2, 1.25, f"foot_{k}", (0.5, 0, -2.6), colors="HORNS", share=1.1)
        for i, (x, y, z, long) in enumerate(((heel[0] - 2, heel[1] + side, heel[2] + 1, 11), ((kx + ax) / 2 - 2, ay + 2 * side, (kz + az) / 2, 8))):
            prick(m, (x, y, z), (-0.9, 0.35 * side, 0.45), long, 1.5, f"shin_{k}", (0, 0, 2))
        if k in ("fr", "bl"):
            # Wound around the leg that it broke
            turn = [(float(np.interp(t, (0, 1), (kx, ax))) + 3.8 * math.cos(2.2 * math.tau * t), float(np.interp(t, (0, 1), (ky, ay))) + 3.8 * math.sin(2.2 * math.tau * t), float(np.interp(t, (0, 1), (kz - 2, az + 5)))) for t in (i / 14 for i in range(15))]
            if k == "bl":
                turn = [(x - 4.5 * math.sin(math.pi * i / 14), y, z) for i, (x, y, z) in enumerate(turn)]
            cane(m, turn, [0.9, 1.1, 0.9], leg, 51 + hx, 5, 4.0, sides=6, count=28)
        m.blood((ax + 8, ay, 2), 9, 0.95 if front else 0.35)

    # A long head, all jaw
    put(m, [(25, 0, 61), (33, 0, 65), (42, 0, 69)], [9.5, 8.6, 8.0], "fur", neck, count=9, sides=14, sub=1, **coat)
    m.add(ball(9.4, 7.6, 7.4, 16, 12), "fur", (49, 0, 70), bone="head", sub=2, detail=0.5, **coat)
    put(m, [(52, 0, 70.5), (62, 0, 67.8), (73, 0, 65.4), (82, 0, 63.6)], [6.9, 4.9, 4.0, 3.3], "hide", "head", count=13, sides=12, sub=1, **bald)
    put(m, [(53, 0, 76), (62, 0, 72.0), (73, 0, 68.8), (81, 0, 66.6)], [1.6, 1.6, 1.3, 1.1], "hide", "head", count=9, sides=7, sub=1, **bald)
    m.add(ball(2.7, 2.9, 2.3, 10, 8), "cured", (84.2, 0, 65.0), bone="head", sub=1, colors="PITCH")
    for side in (1, -1):
        f = mirrored(side)
        put(m, [f(60, 2.4, 73.6), f(56, 6.2, 76.0), f(49, 8.2, 74.4)], [1.5, 2.3, 1.4], "fur", "head", count=8, sides=8, sub=1, **coat)
        put(m, [f(64, 4.6, 65.5), f(57, 7.0, 66.2), f(49, 8.6, 67)], [1.1, 1.8, 1.4], "hide", "head", count=8, sides=8, sub=1, **bald)
        m.press(f(58.5, 6.4, 71.4), (4.4, 3.4, 3.0), 3.6, (-0.55, -0.85 * side, 0), "fur")
        # Lips drawn back to the cheek, as far as the thorns have pulled them
        put(m, [f(49, 7.4, 61.5), f(57, 5.8, 62.4), f(68, 4.0, 61.8), f(79, 2.9, 60.6), f(84, 1.0, 60.6)], [1.3, 1.5, 1.4, 1.2, 0.9], "flesh", "head", count=14, sides=7, sub=0, fuse="gum")
        for i, (x, y, long, r) in enumerate(((82.5, 1.4, 4.5, 0.95), (78.5, 3.0, 11.5, 1.6), (74, 3.6, 5.5, 1.1), (69.5, 4.1, 7.0, 1.3), (64.5, 4.8, 6.0, 1.4), (59.5, 5.5, 6.5, 1.5))):
            tooth(m, f(x, y, 61.2), (0.06, 0.10 * side, -1), long, r, "head", (-1.0, 0, 0))
        # The lower jaw hangs in two halves
        put(m, [f(46, 6.6, 62), f(52, 7.2, 53.5), f(62, 6.2, 48.2), f(73, 4.0, 45.6), f(79, 2.2, 46.0)], [2.4, 2.9, 2.3, 2.0, 1.7], "hide", "jaw", count=16, sides=9, sub=1, colors="SALLOW", tint=(0.70, 0.61, 0.68), fuse=f"jaw{side}")
        put(m, [f(55, 6.2, 54.0), f(64, 5.2, 50.4), f(73, 3.6, 48.0), f(79, 2.2, 47.8)], [1.0, 1.4, 1.3, 0.9], "flesh", "jaw", count=10, sides=7, sub=0, fuse=f"gum{side}")
        for i, (x, y, z, long, r) in enumerate(((79, 2.4, 47.6, 9.5, 1.45), (74, 3.8, 48.0, 5.0, 1.1), (69, 4.8, 49.2, 6.5, 1.25), (63.5, 5.6, 50.6, 5.0, 1.3), (58, 6.2, 52.6, 5.5, 1.4))):
            tooth(m, f(x, y, z), (0.05, 0.16 * side, 1), long, r, "jaw", (-0.8, 0, 0))
        put(m, [f(50, 6.4, 62), f(54.5, 6.8, 57.5), f(55, 6.3, 53)], [1.2, 1.7, 1.2], "flesh", along(["head", "jaw"], [61, 55]), count=7, sides=7, sub=0)
        # Ears, and one of them in rags
        tip = [f(42, 6.0, 75), f(36, 9.6, 83), f(28, 12.5, 90), f(21, 13.5, 93)] if side > 0 else [f(42, 6.0, 75), f(36, 9.8, 81), f(29, 13, 84)]
        put(m, tip, [3.2, 4.0, 2.6, 0.2], "fur", "head", count=10, sides=9, flat=0.36, sub=1, **{**coat, "fuse": None})
    m.add(ball(10, 4.4, 2.2, 12, 8), "gore", (60, 0, 62.5), (0, 8, 0), bone="head", sub=1, tint=(0.6, 0.5, 0.5))
    put(m, [(50, 0, 58), (58, 1, 53), (66, 2.5, 51.6), (72, 6.5, 48.5), (74, 9.6, 41), (73, 10, 33)], [2.4, 3.0, 2.8, 2.5, 2.0, 0.6], "flesh", "jaw", count=18, sides=9, flat=0.55, sub=0, tint=(1.0, 0.60, 0.74))
    for p, long in (((79, 1.6, 45), 11), ((66, -5.8, 46.5), 8), ((73, 10, 34), 6)):
        drip(m, p, long, 0.95, "jaw", long)
    m.add(ball(2.3, 2.3, 1.7, 10, 8), "eye", (57.3, 5.6, 71.2), (20, 0, 24), bone="head", sub=1, share=0.8, color=(1.0, 0.13, 0.03), glow=0.95)
    # Through the other eye it came to the light
    m.add(ball(2.8, 1.8, 2.5, 9, 7), "flesh", (57.2, -6.0, 71.0), bone="head", sub=1)
    cane(m, [(52, -3.5, 68), (59, -8.0, 72.5), (60, -13.5, 81), (52, -17, 92), (39, -17, 99), (26, -13, 101)], [1.9, 1.8, 1.7, 1.4, 1.0, 0.12], "head", 61, 9, 7.0, (-0.2, 0, 0.3), skip=0.2)
    rose(m, (60.5, -13.8, 82), (0.7, -0.6, 0.4), 3.8, "head", 2)

    # The bridle
    for side in (1, -1):
        f = mirrored(side)
        cane(m, [f(62, 0, 55.5), f(61, 6.5, 56.6), f(56, 9.6, 62), f(46, 10.6, 69), (34, 9.6 * side, 75), (24, 5.0 * side, 75), (17, 2.5 * side, 69)], [1.25, 1.35, 1.3, 1.25, 1.1], neck, 71 + side, 10, 5.0, (-0.1, 0, 0.2), skip=0.15, sides=7, count=28)

    # The tail was the first thing it took
    tail = along(["body", "tail", "tail2", "tail3"], [-38, -44, -62, -78], 0)
    put(m, [(-38, 0, 58), (-47, 0, 56), (-56, 0, 53)], [3.6, 3.4, 1.4], "fur", tail, count=8, sides=9, sub=1, **coat)
    for i, x in enumerate((-41, -46, -50)):
        clump(m, (x, 0, 57 - i), (0, (-1) ** i, 0.1), (-0.8, 0.1 * (-1) ** i, -0.5), 12, 2.8, tail, **coat)
    cane(m, [(-44, 0, 56), (-56, 0, 53.5), (-68, 1, 54), (-80, 0, 57), (-93, -2, 66)], [2.0, 2.2, 1.9, 1.4, 0.12], tail, 81, 9, 9.5, (-0.3, 0, 0))

    m.blood((76, 0, 52), 15, 1.0)
    m.blood((8, 12, 48), 13, 1.0)
    m.blood((36, 0, 58), 12, 0.7)
    for x, y, z in ((26, -2, 70), (13, 2, 70), (-4, -1, 67), (-20, 1, 65)):
        m.blood((x, y, z), 9, 0.85)
    m.melt, m.mud = 3, 7
    near_to(m)
    scaled(m, 1.136, 1.0)


def spore_shroom(m):
    """He lay down in the wet leaves for one night. It grew up through him, needed the place where his head was, and wears the rest of him to walk in."""
    from courtiers import human_bones
    from anatomy import drape
    from anatomy import face as living_face

    human_bones(m, hip=(0, 7.5, 37), knee=(6, 10, 21), ankle=(-1, 11, 6), shoulder=(-4, 15, 61), elbow=(-7, 24, 45), hand=(8, 27, 30), neck=66, weapon=False)
    m.bone("jaw", (13, 2, 44), "body")
    chance = random.Random(8)
    dead = dict(fuse="skin", colors="LIVID", tint=(1.02, 0.95, 0.90), sub=1)
    fungus = dict(tint=(1.0, 0.92, 0.80))
    spine = along(["hips", "body"], [36, 46])
    for side, s in ((1, "l"), (-1, "r")):
        f = mirrored(side)
        leg = along([f"leg_{s}", f"shin_{s}"], [25, 17])
        put(m, [f(-1, 6, 39), f(1.5, 8.6, 31), f(6, 10, 21), f(1.6, 10.6, 14), f(-1, 11, 6)], [6.2, 5.2, 3.7, 3.4, 2.5], "living", leg, count=18, sides=11, **dead)
        m.add(ball(2.5, 2.9, 3.0, 9, 7), "living", f(8.6, 10, 21.5), bone=f"shin_{s}", **dead)
        put(m, [f(-4, 11, 3.6), f(1, 11.2, 4.8), f(7, 12, 3.2), f(11, 12.6, 2.2)], [2.7, 3.2, 3.2, 2.2], "living", f"foot_{s}", count=8, sides=9, **dead)
        for i in range(5):
            y = 9.4 + i * 1.6
            put(m, [f(9, y, 2.4), f(13.6 - abs(i - 1) * 0.8, y * 1.04, 1.3)], [1.35, 0.8], "living", f"foot_{s}", count=5, sides=7, **dead)
        # Roots have found the ground through his soles and his shins
        for i in range(4):
            a = math.radians(50 + 75 * i + 20 * side)
            put(m, [f(-1 + 2 * math.cos(a), 11 + 2 * math.sin(a), 9), f(1 + 6.5 * math.cos(a), 11.5 + 6 * math.sin(a), 4), f(1 + 11 * math.cos(a + 0.3), 11.5 + 9.5 * math.sin(a + 0.3), 1.0)], [1.3, 1.1, 0.25], "silk", f"foot_{s}", count=8, sides=6, sub=0, **fungus)
    trunk = [(-0.5, 0, 31, 6.0, 8.5), (0, 0, 36, 8.0, 10.6), (1.5, 0, 43, 6.8, 8.6), (0.5, 0, 50, 8.6, 11.0), (-2, 0, 57, 9.4, 13.4), (-4.5, 0, 63, 7.6, 12.4), (-5.5, 0, 67, 5.0, 6.0), (-5.5, 0, 68, 0, 0)]
    m.add(loft(trunk, 20), "living", bone=spine, path=[(0, 0, 31), (-4, 0, 68)], **{**dead, "sub": 2})
    for i in range(6):
        z = 62 - i * 3.5
        both(m, [on_body(trunk, a, z - 4.5 * math.sin(math.radians(a)) * (a < 110) + 1, 0.1) for a in (34, 60, 95, 135, 165)], [0.5, 1.15, 1.25, 1.1, 0.6], "living", lambda s: "body", count=12, sides=6, **dead)
    for i in range(9):
        x, _, rx, _ = (float(np.interp(36 + i * 3.6, [r[2] for r in trunk[:-1]], [r[k] for r in trunk[:-1]])) for k in (0, 1, 3, 4))
        m.add(ball(1.8, 1.7, 1.9, 8, 6), "living", (x - rx - 0.3, 0, 36 + i * 3.6), bone=spine, **dead)
    both(m, [(-10, 5, 64), (-12.5, 9.5, 58), (-10, 7.5, 52)], [1.4, 3.0, 1.0], "living", lambda s: "body", count=8, sides=8, **dead)
    for side, s in ((1, "l"), (-1, "r")):
        f = mirrored(side)
        arm = along([f"arm_{s}", f"fore_{s}"], [49, 41])
        put(m, [f(-4, 10, 62), f(-4, 15.5, 61), f(-5.6, 20, 53), f(-7, 24, 45), f(-1, 25.6, 38), f(7, 27, 31)], [4.2, 4.3, 3.1, 2.8, 2.9, 1.9], "living", arm, count=20, sides=10, **dead)
        m.add(ball(2.2, 2.1, 2.4, 8, 6), "living", f(-9, 24, 44.5), bone=f"fore_{s}", **dead)
        hand(m, side, f(7.5, 27, 30.6), f(0.55, 0.05, -0.85), paint="living", size=1.12, seed=8 + side, curl=0.5, spread_out=1.5, fuse=f"hand_{s}", bone=f"palm_{s}", front=(0.8, 0, 0.5), colors="LIVID", tint=(0.72, 0.56, 0.58), claws="horn")
        m.blood(f(13, 27, 22), 8, 0.9)
    m.add(drape([(0, 8.8, 11.4, 39), (0.4, 10.4, 13.2, 33), (1.2, 12.5, 15.6, 24), (1.0, 13.6, 17, 16)], 7, 8, 1.4, 56, 12, tear=9, gathers=14, gather=0.4, lining=1.5), "wool", bone=along(["hips", "hips"], [40, 20]), sub=1, colors="SHROUDS", tint=(0.72, 0.64, 0.66), share=0.7)
    put(m, [on_body(trunk, a, 38.5, 1.0) for a in range(0, 361, 24)], [0.9] * 3, "rope", "hips", count=34, sides=7, thick=0.9, sub=0)

    # Split from the throat to the navel, and the stalk stands in him like a spine
    m.press((9, 0, 52), (9, 6.5, 13), 9.5, (-1, 0, 0), "skin")
    for side in (1, -1):
        f = mirrored(side)
        put(m, [f(8.2, 1.0, 40.5), f(7.8, 5.6, 46), f(7.6, 6.8, 53), f(5.0, 5.6, 61), f(0.5, 4.5, 66.5)], [0.8, 1.7, 1.9, 1.7, 1.2], "flesh", "body", count=16, sides=8, sub=1, fuse="lips")
        for i, z in enumerate((45, 50, 55, 60)):
            put(m, [f(7.2 - 0.5 * i, 9.0, z + 1.5), f(9.4 - 0.7 * i, 6.0, z + 0.4), f(9.8 - 0.8 * i, 2.8 + (i % 2), z - 1.5)], [0.9, 1.25, 0.5], "bone", "body", count=8, sides=7, sub=0)
    stalk = along(["body", "head"], [58, 72])
    put(m, [(0, 0, 38), (1.5, 0, 48), (-1.5, 0, 59), (-6, 0, 69), (-9.5, 0, 82), (-12, 0, 92)], [2.6, 5.0, 5.0, 5.0, 5.8, 8.5], "silk", stalk, count=22, sides=14, sub=1, fuse="stalk", **fungus)
    for i in range(9):
        a = math.tau * i / 9
        put(m, [(0.5 + 4.6 * math.cos(a), 4.6 * math.sin(a), 50), (-5.5 + 5.0 * math.cos(a + 0.2), 5.0 * math.sin(a + 0.2), 69), (-11 + 7 * math.cos(a + 0.4), 7 * math.sin(a + 0.4), 88)], [0.6, 0.95, 0.6], "silk", stalk, count=14, sides=6, sub=0, fuse="stalk", **fungus)
    for i in range(14):
        # A collar of torn skin where his neck was, and the veil that hangs from the stalk
        a = math.tau * i / 14
        c, v = math.cos(a), math.sin(a)
        put(m, [(-4.8 + 4.6 * c, 5.4 * v, 65.5), (-5.6 + 6.8 * c, 7.4 * v, 68.6), (-5.6 + 9 * c, 9.5 * v, 66.5 - 3.5 * (i % 3))], [1.6, 1.6, 0.4], "flesh", "body", count=7, sides=7, flat=0.6, sub=0)
        put(m, [(-8 + 5.5 * c, 5.6 * v, 78), (-8 + 10 * c, 10 * v, 75.5), (-7.6 + 12 * c, 12 * v, 69 - 4 * ((i * 5) % 3))], [1.6, 2.5, 0.5], "silk", "head", count=8, sides=7, flat=0.35, sub=0, **fungus)

    # His head. It hangs by the skin of his neck in front of his heart, and it has not been told
    place = frame_at((15.5, 2.0, 50.5), (1, 0.12, -0.16), (0.10, 0.30, 1), 0.80)
    living_face(m, place, bone="body", fuse="face", nose=0.4, heavy=0.8, eyes=(1.0, 0.56, 0.08), glow=0.85, scowl=-0.6, colors="LIVID", tint=(1.05, 0.93, 0.88))
    m.press(place((10.6, 0, -9.4)), (4.2, 2.3, 3.0), 4.6, tuple(-place.axes[:, 0]), "face")
    put(m, [place((4, 5.6, -8)), place((7.8, 4.2, -14.5)), place((10.0, 0, -17.2)), place((7.8, -4.2, -14.5)), place((4, -5.6, -8))], [1.4, 1.5, 1.7, 1.5, 1.4], "living", "jaw", count=17, sides=9, sub=1, fuse="chin", colors="LIVID", tint=(1.05, 0.93, 0.88))
    m.add(moved(place, ([(x + 5.6, y, z - 12) for x, y, z in ball(4.4, 3.6, 4.6, 10, 8)[0]], ball(4.4, 3.6, 4.6, 10, 8)[1])), "gore", bone="jaw", sub=1, dark=0.35)
    for i in range(6):
        y = -2.9 + i * 1.16
        tooth(m, place((10.3 - 0.2 * abs(y), y, -9.0)), tuple(-place.axes[:, 2]), 1.9, 0.5, "body")
        tooth(m, place((9.3 - 0.25 * abs(y), y, -15.2)), tuple(place.axes[:, 2]), 1.7, 0.48, "jaw")
    put(m, [place((-5, 0, -3)), (6, 1, 58), (1, 1.5, 65)], [4.6, 2.6, 2.4], "living", "body", count=9, sides=9, flat=0.6, **{**dead, "fuse": "face"})
    strands(m, [(place((4 * math.cos(a) - 2, 7.4 * math.sin(a), 9.0)), tuple(place.axes @ np.array([0.5 * math.cos(a), math.sin(a), 0.3]))) for a in (math.radians(d) for d in range(50, 311, 29))], 44, "body", 17, width=1.7, wild=1.4)
    for p, long in (((9.6, 1.5, -17), 11), ((9.6, -2, -16.6), 16), ((7, 3.5, -15), 7)):
        drip(m, place(p), long, 0.85, "jaw", long)

    # The cap. What he would have been proud of is that it is beautiful
    cap = frame_at((-11, 0, 82), (0.88, 0.05, 0.47), (-0.47, 0.13, 0.87), 1.0)
    wave = [chance.uniform(0.94, 1.06) for _ in range(28)]
    verts, faces = loft([(0, 0, 9, 0, 0), (0, 0, 8.5, 10, 10), (0, 0, 4, 29, 31), (0, 0, -1.5, 39, 42), (0, 0, -1, 42, 45.5), (0, 0, 4, 42.5, 46), (0, 0, 12, 37.5, 40.5), (0, 0, 20.5, 27, 29), (0, 0, 26.5, 14, 15), (0, 0, 28.5, 0, 0)], 28)
    def streaks(q):
        """Dark lines that run in from the rim."""
        u, v, _ = ((q - np.array(cap((0, 0, 0)))) @ cap.axes).T
        a, r = np.arctan2(v, u), np.hypot(u / 42, v / 45)
        return np.clip((r - 0.42) * 2.4, 0, 0.9) * np.clip(0.25 + 0.9 * np.sin(23 * a + 3 * np.sin(5 * a)) + 1.6 * np.clip(r - 0.86, 0, 1) * 4, 0, 1)
    shape = lambda x, y, z, i: (x * wave[i % 28], y * wave[(i * 5) % 28], z - (2.6 * math.sin(4 * math.atan2(y, x) + 0.6) + 1.6 * math.sin(7 * math.atan2(y, x))) * min(1, math.hypot(x, y) / 42) ** 3)
    m.add(moved(cap, ([shape(*v, i) for i, v in enumerate(verts)], faces)), "cured", bone="head", fuse="cap", sub=2, colors="CRIMSONS", tint=(0.84, 0.66, 0.72), detail=0.7, pattern=streaks, second="CHITINS")
    m.add(moved(cap, loft([(0, 0, 7, 0, 0), (0, 0, 5.6, 14, 15), (0, 0, 1.2, 31, 33), (0, 0, 1.0, 31, 33), (0, 0, 9, 0, 0)], 24)), "egg", bone="head", sub=1, lit=0.42, middle=cap((4, 0, 3)), wide=34, tint=(1.0, 0.62, 0.34), share=0.6)
    for i in range(34):
        a = math.tau * i / 34
        c, v, k = math.cos(a), math.sin(a), 1 if i % 2 else 0.55
        sag = 2.4 * math.sin(4 * a + 0.6) + 1.4 * math.sin(7 * a)
        put(m, [cap(((38 - 27 * k) * c, (41 - 29 * k) * v, 5.0 * k + 0.6)), cap((28 * c, 30 * v, 0.2)), cap((39.5 * c, 42.5 * v, -2.0 - sag))], [0.5, 2.9, 0.9], "silk", "head", count=9, sides=6, flat=0.32, sub=0, tint=(1.05, 0.72, 0.56), share=0.75)
    dome = lambda a, r: cap((42 * r * math.cos(a), 45 * r * math.sin(a), 28.5 - 24.5 * r ** 2.3))
    spots = [(chance.uniform(0, math.tau), math.sqrt(chance.uniform(0.02, 0.86))) for _ in range(90)]
    kept = []
    for a, r in spots:
        p = np.array(dome(a, r))
        if len(kept) < 24 and all(np.linalg.norm(p - q) > 9.5 for q in kept):
            kept.append(p)
            size, out = chance.uniform(2.2, 4.4), unit(p - np.array(cap((0, 0, -14))))
            near = frame_at(tuple(p - out * 0.4), (out[2], 0.2, -out[0]), tuple(out), size)
            if len(kept) in (4, 9, 15, 20):
                # Ripe
                m.add(moved(near, ball(1.35, 1.35, 1.25, 12, 9)), "egg", bone="head", sub=1, lit=0.62, middle=tuple(p + out * size * 0.5), wide=size * 2.2, tint=(1.0, 0.50, 0.20))
            else:
                m.add(moved(near, ([(x * (1 + 0.22 * math.sin(k * 2.1)), y * (1 + 0.2 * math.cos(k * 1.7)), z) for k, (x, y, z) in enumerate(ball(1, 1, 0.55, 9, 6)[0])], ball(1, 1, 0.55, 9, 6)[1])), "wax", bone="head", sub=1, fuse="warts", tint=(0.94, 0.86, 0.76))
    for i in range(17):
        a = math.tau * (i + chance.uniform(-0.3, 0.3)) / 17
        sag = 2.4 * math.sin(4 * a + 0.6) + 1.4 * math.sin(7 * a)
        p = cap((41 * math.cos(a), 44.5 * math.sin(a), -1.5 - sag))
        drip(m, p, chance.uniform(6, 15), chance.uniform(0.9, 1.5), "head", i)
        m.blood(p, 7, 0.7)
    for line in (((20, 26), (27, 12), (40, 6)), ((-34, -22), (-22, -24), (-10, -14))):
        m.gash([cap((x, y, 28.5 - 24.5 * (math.hypot(x / 42, y / 45)) ** 2.3)) for x, y in line], 2.6, 3.4, only="cap")

    # Its children sit on him wherever he cannot reach
    for x, y, z, way, size, bone in ((-9, 9, 62, (-0.5, 0.5, 1), 5.4, "body"), (-12, 3, 56, (-1, 0.1, 0.6), 4.2, "body"), (-11, -7, 60, (-0.8, -0.5, 0.8), 6.4, "body"), (-5, -15, 64, (-0.1, -0.6, 1), 5.0, "arm_r"), (-10, -2, 48, (-1, -0.2, 0.4), 3.4, "body"), (-7, 23, 48, (-0.5, 0.7, 0.8), 3.8, "arm_l"), (7, 6, 27, (0.7, 0.6, 0.5), 3.4, "leg_l"), (4, -5, 43, (1, -0.5, 0.6), 3.6, "body"), (7, -5.5, 46, (1, -0.3, 0.4), 2.6, "body")):
        way = unit(np.array(way, float))
        top = np.array((x, y, z)) + way * size * 1.15 + np.array((0, 0, size * 0.35))
        put(m, [(x, y, z), tuple(np.array((x, y, z)) + way * size * 0.6), tuple(top)], [size * 0.30, size * 0.24, size * 0.30], "silk", bone, count=6, sides=8, sub=0, **fungus)
        near = frame_at(tuple(top), (way[2], 0.1, -way[0]), (way[0] * 0.5, way[1] * 0.5, 1), size)
        m.add(moved(near, loft([(0, 0, 0.16, 0, 0), (0, 0, -0.12, 0.80, 0.80), (0, 0, 0.0, 1.0, 1.0), (0, 0, 0.35, 0.8, 0.8), (0, 0, 0.56, 0.4, 0.4), (0, 0, 0.6, 0, 0)], 12)), "cured", bone=bone, sub=2, colors="CRIMSONS", tint=(1.05, 0.84, 0.86))
    m.blood((8, 0, 44), 13, 0.9)
    m.blood((4, 3, 24), 13, 0.7)
    m.melt, m.mud = 3, 9
    near_to(m, 0.58)
