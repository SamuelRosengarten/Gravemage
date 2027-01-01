"""What lives in the Blackwood, rebuilt to the standard of sculpted.py: the Hollow Grandfather and those he throws.

Bones keep the names and the order of characters.py, so that the clips, the gore and the code go on working. Everything is built in
the size of its predecessor and brought to the height in the game by grown.scaled().
"""

import math
import random

import numpy as np

from acting import unit
from brood import face, frame_at, hand, moved, on_body, put, strands, sunk
from figures import along, edge_blade, limb, loft, skirt
from grown import arc, scaled
from heroes import mirrored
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


def hollow_grandfather(m):
    """They hanged their thieves on him for two hundred years, and buried them between his roots. He drank what ran down. Now he has
    their hands, their faces and their hunger, and where his heart rotted away they have made room for more."""
    flip = lambda p: (p[0], -p[1], p[2])
    for name, at, parent in (("hips", (0, 0, 66), "root"), ("body", (0, 0, 100), "hips"), ("head", (-2, 0, 186), "body")):
        if name == "hips":
            m.bone("root", (0, 0, 0))
        m.bone(name, at, parent)
    shoulder, elbow, fist = (-2, -44, 196), (8, -104, 134), (40, -116, 40)
    m.bone("arm_l", (-2, 40, 182), "body")
    m.bone("arm_r", shoulder, "body")
    legs = {"fl": ((22, 22, 62), (56, 46, 58), (72, 58, 6)), "bl": ((-24, 22, 62), (-52, 50, 56), (-70, 64, 6))}
    legs = {"fl": legs["fl"], "fr": tuple(flip(p) for p in legs["fl"]), "bl": legs["bl"], "br": tuple(flip(p) for p in legs["bl"])}
    for k in legs:
        m.bone(f"leg_{k}", legs[k][0], "hips")
    m.bone("fore_l", (4, 74, 172), "arm_l")
    m.bone("fore_r", elbow, "arm_r")
    m.bone("palm_l", (24, 92, 152), "fore_l")
    m.bone("palm_r", fist, "fore_r")
    for k in legs:
        m.bone(f"shin_{k}", legs[k][1], f"leg_{k}")
        m.bone(f"foot_{k}", legs[k][2], f"shin_{k}")
    m.bone("jaw", (30, 0, 118), "body")
    m.bone("crown", (-6, 0, 226), "head")
    fruit = (((12, -100, 278), 46, 0.86), ((14, 98, 262), 38, 0.80), ((-74, 46, 292), 52, 0.80), ((-88, -38, 296), 44, 0.72))
    for i, (knot, long, size) in enumerate(fruit, 1):
        m.bone(f"rope{i}", knot, "crown")
        m.bone(f"hanged{i}", (knot[0], knot[1], knot[2] - long), f"rope{i}")
        m.chain([f"rope{i}", f"hanged{i}"], (knot[0], knot[1], knot[2] - long - 80 * size), 0.04, 0.35)
    m.extra = on_roots

    # The trunk, out of cords as thick as men
    stem = along(["hips", "body", "head"], [66, 116, 200])
    trunk = [(0, 0, 32, 24, 24), (0, 0, 44, 40, 42), (0, 0, 62, 42, 45), (1, 0, 86, 36, 39), (1, 0, 112, 35, 38), (0, 0, 142, 37, 42), (-3, 0, 172, 41, 45), (-4, 0, 200, 41, 45), (-7, 0, 226, 35, 38), (-10, 0, 244, 25, 27), (-12, 0, 250, 0, 0)]
    m.add(loft(trunk, 20), "bark", bone=stem, sub=2, fuse="bark", path=[(0, 0, 30), (0, 0, 250)])
    chance = random.Random(12)
    for i in range(15):
        a0 = 40 + i * 280 / 14
        wind = (0.34, -0.26, 0.2)[i % 3]
        line, radii = [], []
        for j, z in enumerate((36, 60, 90, 122, 154, 184, 212, 238)):
            a = a0 + wind * (z - 130) * 0.6 + 5 * math.sin(j * 2.3 + i)
            # The mouth stays open
            a = max(44 if 84 < z < 176 else 24, min(360 - (44 if 84 < z < 176 else 24), a))
            line.append(on_body(trunk, a, z, 1.5 + 1.5 * math.sin(j + i * 2)))
            radii.append(chance.uniform(7.5, 12.5) * (1.1 if z < 70 else 0.8 if z > 205 else 1.0))
        put(m, line, radii, "bark", stem, count=22, sides=9, fuse="bark", sub=1)
    for x, y, z, r in ((-34, 24, 128, 14), (-32, -30, 160, 15), (-8, 44, 158, 13), (8, -42, 112, 12), (30, 26, 74, 11)):
        # Burls, each with a hole that closes around something
        out = unit(np.array((x, y, 0.0)))
        m.add(ball(r, r, r * 1.15, 12, 9), "bark", (x, y, z), bone=stem, sub=2, fuse="bark")
        m.press(tuple(np.array((x, y, z)) + out * r), r * 0.7, r * 0.55, tuple(-out), "bark")
    for i in range(16):
        # What drips from under it is not water
        a = math.tau * (i + 0.3) / 16
        r = chance.uniform(30, 42)
        c, v = math.cos(a), math.sin(a)
        put(m, [(r * c, r * v, 52), (r * 1.2 * c, r * 1.2 * v, 36), (r * math.cos(a + 0.2), r * math.sin(a + 0.2), chance.uniform(8, 20))], [5.5, 3.8, 0.4], "bark" if i % 3 else "flesh", "hips", count=8, sides=7, sub=1)

    # The hollow. It goes all the way down.
    m.press((44, 0, 128), (34, 25, 48), 34, (-1, 0, 0), "bark")
    m.add(ball(13, 20, 38, 16, 12), "egg", (13, 0, 128), bone=stem, sub=2, lit=0.55, middle=(28, 0, 124), wide=34, tint=(1.0, 0.44, 0.32), detail=1.4)
    for side in (1, -1):
        lip = [(38, 3 * side, 82), (42, 14 * side, 92), (42, 22 * side, 110), (41, 25 * side, 130), (42, 22 * side, 150), (43, 13 * side, 166), (43, 3 * side, 173)]
        put(m, lip, [6, 8, 9, 9.5, 9, 8, 6], "bark", stem, count=22, sides=10, fuse="bark", sub=1)
        put(m, [(x - 5, y * 0.80, 128 + (z - 128) * 0.86) for x, y, z in lip], [3.4, 4.2, 4.6, 4.8, 4.6, 4.2, 3.4], "flesh", stem, count=20, sides=8, sub=1)
        for i, z in enumerate((104, 120, 136, 150)):
            # Ribs of those who were the first
            put(m, [(30, side * 24, z + 5), (43, side * (19 - i), z + 3), (47, side * (9 + 2 * (i % 2)), z - 2), (46, side * (4 + 4 * (i % 2)), z - 7)], [2.4, 2.8, 2.2, 0.5], "bone", "body", count=12, sides=8, sub=1)
    for y, z, long in ((-15, 161, 25), (-9, 167, 33), (-2, 169, 24), (5, 168, 35), (12, 163, 27), (18, 156, 18)):
        thorn(m, (45, y, z), (0.18, -y * 0.008, -1), long, 3.7, "body", (2, 0, 0), "wood", tint=(1.6, 1.4, 1.25), share=1.3)
    put(m, [(36, 24, 106), (46, 14, 95), (50, 0, 91), (46, -14, 95), (36, -24, 106)], [5, 7.5, 8.5, 7.5, 5], "bark", "jaw", count=18, sides=10, fuse="chin", sub=1)
    for y, z, long in ((-16, 100, 21), (-9, 95, 30), (-2, 94, 21), (5, 94, 32), (13, 98, 24)):
        thorn(m, (47, y, z), (0.12, 0, 1), long, 3.5, "jaw", (1, 0, 0), "wood", tint=(1.6, 1.4, 1.25), share=1.3)
    for i, y in enumerate((-21, -14, -7, 0, 7, 14, 21)):
        put(m, [(46 - abs(y) * 0.35, y, 94), (52 - abs(y) * 0.35, y * 1.15, 76), (49, y * 1.25, 58), (51 + 3 * (i % 2), y * 1.3, 38 + 9 * (i % 3))], [4.4, 3.8, 2.6, 0.5], ("bark", "flesh", "gore")[i % 3], "jaw", count=12, sides=8, sub=1)

    # Those who have not been swallowed yet, and those who grew out again
    sunk(m, (34, 2, 100), (1, 0.06, 0.1), (0, 0, 1), 0.84, "body", 51, lean=1.2, colors="SWOLLEN")
    sunk(m, (28, 40, 80), (0.76, 0.66, 0.05), (-0.1, 0.2, 1), 0.98, "hips", 52, lean=0.8, colors="SWOLLEN")
    sunk(m, (18, -42, 124), (0.80, -0.60, -0.1), (0.2, -0.1, 1), 0.92, "body", 53, arms=(1,), lean=0.6, colors="DROWNED")
    sunk(m, (-34, 30, 146), (-0.72, 0.66, 0.1), (0, 0, 1), 0.96, "body", 54, lean=0.7, colors="SWOLLEN")
    sunk(m, (-40, -20, 100), (-0.9, -0.42, 0.0), (0, 0, 1), 0.96, stem, 55, lean=0.9, colors="DROWNED")
    for at, out, size, bone, seed, shade in (((42, 27, 176), (0.9, 0.42, -0.1), 0.90, "head", 61, "SWOLLEN"), ((40, -31, 172), (0.85, -0.5, -0.1), 0.84, "head", 62, "DROWNED"), ((-6, 48, 204), (0.0, 1, 0.1), 0.92, "head", 63, "SWOLLEN"), ((30, -40, 62), (0.75, -0.65, 0.1), 0.95, "hips", 64, "SWOLLEN")):
        face(m, frame_at(at, out, (0.1, 0.2, 1), size), bone, fuse=f"kept{seed}", gape=1.1, seed=seed, colors=shade)
    for at, way, size, side, bone in (((34, 38, 122), (0.8, 0.5, 0.4), 1.25, 1, "body"), ((-20, 46, 104), (-0.2, 0.9, 0.4), 1.25, 1, "body"), ((-44, 4, 180), (-0.9, 0.1, 0.5), 1.3, -1, "head"), ((10, -46, 84), (0.4, -0.9, 0.2), 1.25, -1, "hips"), ((38, -26, 214), (0.7, -0.4, 0.7), 1.2, -1, "head"), ((30, 36, 222), (0.6, 0.6, 0.7), 1.2, 1, "head")):
        at, way = np.array(at, float), unit(np.array(way, float))
        put(m, [tuple(at - way * 10), tuple(at + way * 8), tuple(at + way * 24)], [4.4, 3.7, 2.6], "skin", bone, count=8, sides=8, fuse=f"arm{at[0]:.0f}", colors="SWOLLEN", sub=1)
        hand(m, side, tuple(at + way * 24), tuple(way), size=size, bone=bone, fuse=f"arm{at[0]:.0f}", colors="SWOLLEN", claws=None, seed=int(at[2]), curl=0.5, spread_out=1.5, front=(0, 0, 1.0))

    # It looks out of two holes that a woodpecker began
    for side in (1, -1):
        f = mirrored(side)
        m.press((44, 17 * side, 199), (18, 13, 10), 15, (-1, -0.1 * side, 0), "bark")
        m.add(ball(7, 9.5, 6, 12, 9), "gore", (27, 16 * side, 199), bone="head", sub=1, tint=(0.35, 0.3, 0.34))
        m.add(ball(4.2, 6.8, 4.0, 12, 8), "eye", (34, 17 * side, 198.5), (side * 20, 0, side * 16), bone="head", sub=1, share=0.9, **EMBER)
        put(m, [f(41, 2, 204), f(44, 15, 211), f(33, 34, 217), f(24, 47, 226), f(20, 56, 240)], [5.5, 8.0, 7.0, 4.6, 0.4], "bark", "head", count=16, sides=9, fuse="bark", sub=1)
        put(m, [f(40, 6, 188), f(39, 20, 187), f(30, 33, 194)], [4, 5.5, 3], "bark", "head", count=9, sides=8, fuse="bark", sub=1)
        for i, (y, long) in enumerate(((13, 24), (19, 40))):
            put(m, [f(38, y, 194), f(43, y * 1.02, 186), f(43, y * 1.05, 192 - long)], [1.5, 1.8, 0.5], "gore", "head", count=9, sides=7)
    gnarled(m, [(38, 0, 207), (50, 1, 196), (60, -1, 184), (66, 2, 176)], [7.5, 6.6, 4.2, 1.0], "head", 7, 3, 0.5, 10, 8)
    for angle, low, high, wind in ((66, 96, 150, 0.3), (-72, 122, 176, -0.35), (118, 128, 196, -0.3), (172, 78, 142, 0.35), (214, 140, 206, 0.3), (-128, 70, 116, -0.3)):
        line = [on_body(trunk, angle + math.degrees(wind * (t - 0.5) + 0.09 * (-1) ** k), low + (high - low) * t, 7.0) for k, t in enumerate((0, 0.25, 0.5, 0.75, 1))]
        m.gash(line, 4.2, 5.0, only="bark")
        put(m, [tuple(np.array(p) * (0.90, 0.90, 1)) for p in line], [0.4, 2.6, 3.0, 2.4, 0.4], "eye", stem, count=12, sides=7, sub=0, share=0.7, **EMBER)

    # Legs of root
    for n, (k, (hip, knee, ankle)) in enumerate(legs.items()):
        hip, knee, ankle = (np.array(p, float) for p in (hip, knee, ankle))
        weigh = along([f"leg_{k}", f"shin_{k}"], [0, 1], 0)
        # Along its own way, because this leg runs sideways first
        span = ankle - hip
        weigh = (lambda a, span, k, mid: lambda p: (lambda t: ((f"leg_{k}", 1 - t), (f"shin_{k}", t)) if 0.01 < t < 0.99 else ((f"leg_{k}" if t < 0.5 else f"shin_{k}", 1.0),))(min(1.0, max(0.0, ((np.array(p) - a) @ span / (span @ span) - mid) / 0.16 + 0.5))))(hip, span, k, float((knee - hip) @ span / (span @ span)))
        gnarled(m, [tuple(hip * (0.6, 0.6, 1)), tuple(hip), tuple((hip + knee) / 2 + (0, 0, 6)), tuple(knee + (0, 0, 3)), tuple((knee + ankle) / 2 + (knee - hip) * 0.10), tuple(ankle + (0, 0, 5))], [20, 18, 16, 15, 12, 12], weigh, 30 + n, 5, 0.7, 18, 11)
        m.add(ball(14, 13, 13, 12, 9), "bark", tuple(knee + (0, 0, 2)), bone=f"shin_{k}", fuse="bark", sub=2)
        out = unit(np.array((knee[0], knee[1], 0.0)))
        thorn(m, knee + (0, 0, 10), (out[0] * 0.4, out[1] * 0.4, 1), 26, 5.5, f"shin_{k}", tuple(out * 8))
        thorn(m, (knee + ankle) / 2 + out * 9, (out[0], out[1], 0.5), 17, 4.2, f"shin_{k}", (0, 0, 6))
        middle = math.atan2(ankle[1], ankle[0])
        for i, turn in enumerate((-1.5, -0.95, -0.4, 0.1, 0.6, 1.2)):
            a, far = middle + turn, (26, 32, 40, 42, 34, 27)[i]
            c, v = math.cos(a), math.sin(a)
            bent = a + 0.35 * (-1) ** i
            put(m, [tuple(ankle + (0, 0, 7)), tuple(ankle + (far * 0.35 * c, far * 0.35 * v, 5)), tuple(ankle + (far * 0.7 * c, far * 0.7 * v, -1.5)), tuple(ankle + (far * math.cos(bent), far * math.sin(bent), -5.4))], [8.5, 7.0, 4.6, 0.5], "bark", f"foot_{k}", count=11, sides=8, fuse="bark", sub=1)

    # The arm that he reaped them with
    s, e, h = (np.array(p, float) for p in (shoulder, elbow, fist))
    arm = lambda p: (lambda t: ((("arm_r", 1 - t), ("fore_r", t)) if 0.01 < t < 0.99 else (("arm_r" if t < 0.5 else "fore_r", 1.0),)))(min(1.0, max(0.0, (148 - p[2]) / 24)))
    m.add(ball(25, 23, 22, 14, 10), "bark", (-2, -48, 200), bone="arm_r", fuse="bark", sub=2)
    gnarled(m, [(-4, -30, 192), tuple(s), tuple((s + e) / 2 + (-2, -8, 6)), tuple(e), tuple(e + (h - e) * 0.4 + (2, -6, 0)), tuple(e + (h - e) * 0.8), tuple(h)], [22, 24, 19, 17, 17, 21, 18], arm, 41, 7, 0.9, 22, 12)
    for t, turn, long in ((0.02, 150, 36), (0.22, 205, 32), (0.4, 120, 28), (0.55, 235, 30), (0.7, 170, 22)):
        x, y, z = e + (h - e) * t
        c, v = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        thorn(m, (x + 12 * c, y + 12 * v, z + 3), (c, v, 0.55), long, 6.0, "fore_r", (0, 0, 9))
    for i, (dx, dy, out) in enumerate(((15, -13, 1.0), (20, -3, 1.15), (18, 8, 1.1), (6, 16, 0.9), (-12, -4, 0.75))):
        line = [(h[0] + dx * 0.3, h[1] + dy * 0.4, h[2]), (h[0] + dx * 1.2 * out, h[1] + dy * 1.0, h[2] - 5), (h[0] + dx * 1.9 * out, h[1] + dy * 1.5, h[2] - 13), (h[0] + dx * 2.5 * out, h[1] + dy * 1.7, h[2] - 26), (h[0] + dx * 2.5 * out, h[1] + dy * 1.6, h[2] - 38)]
        gnarled(m, line, [9.5, 9, 7.5, 5, 0.6], "palm_r", 70 + i, 2, 0.4, 13, 9)
    # Somebody is still on the thorns, or half of him
    place = frame_at((30, -126, 92), (0.5, -0.8, 0.1), (0.3, 0.3, 1), 0.72)
    face(m, place, "fore_r", fuse="speared", gape=1.1, seed=71, colors="SWOLLEN")
    strands(m, [(place((6 * math.cos(a) - 2, 7 * math.sin(a), 7.4)), tuple(place.axes @ np.array([math.cos(a), math.sin(a), 0.1]))) for a in (math.radians(d) for d in range(60, 301, 30))], 71, "fore_r", 24, width=2.2)
    for i, (dx, dy, long) in enumerate(((0, 0, 30), (4, 3, 20), (-4, 2, 38), (1, -4, 24))):
        put(m, [(26 + dx, -122 + dy, 84), (30 + dx, -126 + dy, 74), (28 + dx, -125 + dy, 80 - long)], [2.4, 2.8, 0.8], "gore" if i % 2 else "flesh", "fore_r", count=9, sides=7)
    put(m, [(24, -58, 192), (30, -72, 176), (18, -96, 156), (-4, -92, 168), (0, -66, 188), (22, -66, 184)], [1.9] * 3, "rope", "arm_r", count=26, sides=7, thick=1.8)

    # The other one came down in a storm, and bled for a year
    gnarled(m, [(-2, 28, 184), (-1, 44, 184), (3, 62, 178), (4, 74, 172)], [20, 18, 14, 13], "arm_l", 42, 5, 0.5, 12, 11)
    gnarled(m, [(3, 70, 174), (12, 82, 163), (22, 90, 154)], [13, 12, 12], "fore_l", 43, 5, 0.5, 10, 10)
    m.add(ball(9.5, 8.5, 9, 12, 9), "flesh", (26, 94, 150), bone="palm_l", sub=2)
    for i in range(11):
        a, r = math.tau * i / 11, 8.5 if i % 2 else 5.0
        way = unit(np.array((14.0, 10.0, -12.0)))
        u = unit(np.cross(way, (0, 0, 1.0)))
        v = np.cross(way, u)
        thorn(m, np.array((24.0, 92.0, 152.0)) + (u * math.cos(a) + v * math.sin(a)) * r, way + (u * math.cos(a) + v * math.sin(a)) * 0.2, 14 + 13 * ((i * 5) % 3) / 2, 3.0, "palm_l", paint="wood", tint=(1.5, 0.95, 0.85))
    for dy, long in ((0, 34), (4, 22), (-4, 15)):
        put(m, [(28, 96 + dy, 148), (32, 99 + dy, 138), (31, 99 + dy, 146 - long)], [2.2, 2.0, 0.6], "gore", "palm_l", count=9, sides=7)

    # The crown, and its fruit
    boughs = [
        ([(-6, -18, 226), (-10, -46, 250), (4, -78, 262), (14, -112, 286), (6, -132, 312)], 15, 5), ([(-6, 18, 226), (-12, 48, 254), (8, 82, 268), (20, 112, 262), (22, 136, 280)], 15, 5),
        ([(-16, 4, 236), (-44, 14, 262), (-66, 44, 284), (-92, 58, 318)], 14, 5), ([(-16, -6, 236), (-46, -22, 268), (-78, -40, 282), (-96, -34, 316)], 13, 4),
        ([(4, -4, 236), (18, -14, 266), (12, -34, 296), (26, -44, 330)], 13, 5), ([(0, 8, 238), (-4, 24, 276), (14, 34, 304), (6, 52, 338)], 13, 5), ([(6, -14, 234), (30, -34, 262), (46, -62, 282), (70, -70, 308)], 11, 4)]
    for i, (path, radius, twigs) in enumerate(boughs):
        bough(m, "crown", path, radius, 20 + i, twigs)
    for i, (knot, long, size) in enumerate(fruit, 1):
        neck = (knot[0], knot[1], knot[2] - long)
        put(m, [(knot[0], knot[1], knot[2] + 6), (knot[0], knot[1], knot[2] - long * 0.5), (neck[0] - 2, neck[1], neck[2] + 3)], [1.9] * 3, "rope", f"rope{i}", count=10, sides=7, thick=1.9)
        put(m, [(knot[0] + 8 * math.cos(a), knot[1] + 3 * math.sin(a), knot[2] + 2 + 10 * math.sin(a)) for a in arc(9)], [1.9] * 3, "rope", "crown", count=14, sides=6, thick=1.9)
        corpse(m, neck, size, 4 + i, (f"hanged{i}",) * 6, f"hanged{i}", ("LIVID", "STRANGLED", "DROWNED", "SWOLLEN")[i - 1], ("BANDAGES", "CRIMSONS", "LINEN", "BANDAGES")[i - 1], hooded=i == 3)
    for x, y, z in ((-6, -70, 256), (4, 78, 264), (44, -62, 278)):
        put(m, [(x, y, z + 4), (x + 1, y, z - 34)], [1.5, 1.5], "rope", "crown", count=5, sides=6, thick=1.5)
        put(m, [(x + 1 + 2 * math.sin(a), y + 8 * math.sin(a), z - 43 + 9 * math.cos(a)) for a in arc(11)], [1.5] * 3, "rope", "crown", count=18, sides=6, thick=1.5)

    # Those who came to fell him left their axes
    felling_axe(m, "body", (-34, -36, 140), (-0.55, -0.75, 0.35), (0, 0, 1), 1.25)
    felling_axe(m, "body", (8, 50, 124), (0.25, 0.9, 0.45), (0, 0.2, 1), 1.15)
    felling_axe(m, "hips", (-48, 14, 84), (-0.95, 0.2, 0.3), (0, 0, 1), 1.2)
    m.blood((46, 0, 88), 34, 1.0)
    m.blood((50, 0, 60), 26, 0.9)
    m.blood(fist, 34, 1.0)
    m.blood((66, -116, 8), 30, 1.0)
    m.blood((36, 0, 178), 20, 0.7)
    m.blood((24, 92, 150), 20, 1.0)
    for k in ("fl", "fr"):
        m.blood(legs[k][2], 30, 0.7)
    m.palette, m.mud, m.melt = 84, 16, 5
    scaled(m, 1.32, 2.0)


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
    """A battlefield drained into a hollow, and the hollow got up. It keeps what it has not finished yet."""
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 1), "root")
    m.bone("head", (8, 0, 30), "hips")
    m.bone("cage", (-14, 0, 34), "hips")
    m.bone("arm", (14, -30, 26), "hips")
    chance = random.Random(4)
    pool = dict(bone="hips", fuse="pool")
    clot = dict(tint=(0.50, 0.26, 0.29), detail=2.2)
    verts, faces = loft([(0, 0, 0, 0, 0), (0, 0, 0.4, 48, 45), (0, 0, 5, 50, 47), (-1, 0, 13, 44, 42), (-3, 0, 24, 38, 38), (-6, 0, 36, 31, 33), (-9, 0, 45, 22, 25), (-11, 0, 51, 11, 13), (-12, 0, 53, 0, 0)], 18)
    lumps = [chance.uniform(0.84, 1.13) for _ in range(18)]
    m.add(([(x * lumps[i % 18], y * lumps[i % 18], z) for i, (x, y, z) in enumerate(verts)], faces), "flesh", sub=2, **clot, **pool)
    for i in range(13):
        a = math.tau * (i + chance.uniform(-0.3, 0.3)) / 13
        c, s, far, wide = math.cos(a), math.sin(a), chance.uniform(50, 67), chance.uniform(6, 11)
        # Flat puddles that creep ahead of it
        long = (far - 26) / 2
        m.add(ball(long, wide * 1.25, 3.6, 14, 8), "flesh", ((far - long) * c, (far - long) * 0.95 * s, 1.6), (0, 0, math.degrees(a)), sub=1, **clot, **pool)
        m.add(ball(wide * 0.5, wide * 0.42, 2.2, 10, 7), "gore", ((far + 4) * math.cos(a + 0.08), (far + 4) * 0.95 * math.sin(a + 0.08), 1.0), sub=1, dark=0.8, **pool)
    for i in range(16):
        # It is always running down, and always climbing up again
        a = math.tau * (i + 0.4) / 16
        c, s, top, r = math.cos(a), math.sin(a), chance.uniform(22, 44), chance.uniform(1.5, 2.9)
        put(m, [(20 * c - 7, 21 * s, top + 4), (31 * c - 4, 32 * s, top * 0.78), (40 * c, 39 * s, top * 0.36), (46 * c, 44 * s, 5)], [r * 0.7, r, r * 1.2, r * 1.5], "gore", count=12, sides=8, sub=1, dark=0.85, **pool)
    for i in range(26):
        # Lumps that were somebody until recently
        a, high = chance.uniform(0, math.tau), chance.uniform(0.05, 0.85)
        r, size = 46 - 30 * high ** 1.5, chance.uniform(3.5, 7.5)
        m.add(ball(size, size * 0.8, size * 0.6, 9, 7), "flesh", (r * math.cos(a) - 9 * high, r * math.sin(a), 4 + 46 * high), (chance.uniform(-40, 40), chance.uniform(-40, 40), chance.uniform(0, 180)), sub=1, tint=(0.85, 0.55, 0.55), **pool)
    for angle, z, size, seed, shade in ((128, 24, 0.86, 81, "SWOLLEN"), (-150, 22, 0.80, 82, "LIVID"), (62, 15, 0.72, 83, "STRANGLED")):
        # Faces that press against it from within
        a = math.radians(angle)
        face(m, frame_at((36 * math.cos(a) - 3, 36 * math.sin(a), z), (math.cos(a), math.sin(a), 0.35), (-0.3 * math.cos(a), -0.3 * math.sin(a), 1), size), "hips", fuse=f"face{seed}", gape=1.1, seed=seed, colors=shade)
        m.blood((36 * math.cos(a) - 3, 36 * math.sin(a), z - 9), 13, 1.0)

    # The skull it looks out of
    skull = frame_at((32, 2, 41), (1, 0.06, -0.10), (0.12, 0.10, 1), 1.42)
    face(m, skull, "head", fuse="skull", gape=0.85, eyes=(1.0, 0.60, 0.06), seed=5, colors="BONES", tint=(1.1, 1.06, 1.0))
    for line, radii in (([(14, 22, 38), (22, 17, 52), (32, 4, 58), (31, -10, 54), (20, -20, 42)], [4.2, 3.2, 2.6, 3.2, 4.2]), ([(34, 12, 54), (42, 14, 45), (45, 14, 33), (43, 13, 20)], [1.9, 1.6, 1.5, 1.1]), ([(36, -8, 54), (44, -11, 44), (44, -11, 36)], [1.6, 1.4, 0.6])):
        put(m, line, radii, "flesh", "head", count=14, sides=9, sub=1, tint=(0.62, 0.34, 0.36))

    # A rib cage that is still closed over nothing
    for i in range(6):
        x, wide, high = 7 - i * 8.6, (14, 18, 20, 19, 16, 11)[i], (24, 30, 32, 30, 24, 17)[i]
        low = 46 - i * 2.3
        for side in (1, -1):
            keep = 3 if (i, side) in ((1, -1), (4, 1)) else 5
            line = [(x, 2.5 * side, low), (x - 1.6, wide * 0.8 * side, low + high * 0.10), (x - 3, wide * 1.1 * side, low + high * 0.42), (x - 6, wide * 0.98 * side, low + high * 0.72), (x - 9, wide * 0.72 * side, low + high * 0.92)][:keep]
            put(m, line, [2.1, 2.7, 2.6, 2.3, 0.5][:keep - 1] + [0.5], "bone", "cage", count=16, sides=8, sub=0)
        m.add(ball(3.6, 3.8, 3.2, 9, 7), "bone", (x, 0, low - 0.5), bone="cage", sub=1)
        for k, y in enumerate((-wide * 0.9, wide * 0.7)):
            long = chance.uniform(8, 17)
            put(m, [(x - 4, y, low + high * 0.5), (x - 4, y * 1.02, low + high * 0.5 - long * 0.5), (x - 4, y, low + high * 0.5 - long)], [1.6, 1.0, 1.5], "gore", "cage", count=7, sides=6, sub=0)

    # The arm is not quite dead
    put(m, [(6, -26, 12), (12, -31, 24), (19, -39, 34), (24, -45, 40)], [9, 7, 4.4, 3.4], "flesh", "arm", count=12, sides=10, sub=1)
    put(m, [(24, -45, 40), (35, -45, 39), (46, -44, 34)], [3.2, 3.0, 2.2], "flesh", "arm", count=9, sides=9, sub=1)
    for dy in (-1.5, 1.5):
        put(m, [(26, -45 + dy, 41.5), (36, -45 + dy, 40.5), (47, -44 + dy, 35)], [1.8, 1.3, 1.8], "bone", "arm", count=8, sides=7, sub=0)
    hand(m, -1, (46, -44, 34.5), (0.92, 0.0, -0.30), paint="bone", size=1.55, fuse=None, claws="horn", bone="arm", seed=6, curl=0.55, spread_out=1.5, sub=0, front=(0, 1.0, 0))
    for x, y, z, way in ((-24, 38, 14, (0.8, 0.3, 0.5)), (8, 44, 10, (-0.4, 0.6, 0.6)), (-42, -18, 12, (-0.7, -0.3, 0.6)), (-14, -42, 14, (0.3, -0.7, 0.7))):
        way = unit(np.array(way))
        a, b = np.array((x, y, z), float) - way * 8, np.array((x, y, z), float) + way * 13
        put(m, [tuple(a + (b - a) * t) for t in (0, 0.08, 0.2, 0.5, 0.8, 0.92, 1)], [2.0 * k for k in (1.3, 1.75, 1.0, 0.82, 1.0, 1.65, 1.2)], "bone", "hips", count=14, sides=8, sub=0)
    # A sword that did not help
    place = frame_at((-22, 20, 30), (-0.5, 0.45, 0.85), (0.8, 0.2, 0.3), 1.0)
    m.add(moved(place, edge_blade([(0, -2.8, 2.8), (16, -2.7, 2.7), (30, -2.6, 2.6)], 1.8)), "metal", bone="hips", sub=0, rust=0.8)
    put(m, [place((30, 0, -7)), place((30.6, 0, 0)), place((30, 0, 7))], [1.6, 1.8, 1.6], "metal", "hips", count=7, sides=7, sub=0, colors="BRASSES", rust=0.4)
    put(m, [place((30, 0, 0)), place((36, 0, 0)), place((41, 0, 0))], [1.3, 1.4, 2.0], "leather", "hips", count=6, sides=8, colors="STRAPS")
    m.blood(skull((6, 0, 9)), 17, 1.0)
    m.blood((-20, 0, 52), 20, 0.8)
    scaled(m, 1.051, 1.0)


def tuft(m, root, out, back, long, width, bone, **look):
    """A lock of fur. out is away from the body, back where the wind of its running lays it."""
    root, out, back = np.array(root, float), unit(np.array(out, float)), unit(np.array(back, float))
    put(m, [tuple(root - out * width * 0.5), tuple(root + out * long * 0.28 + back * long * 0.2), tuple(root + out * long * 0.34 + back * long * 0.62), tuple(root + out * long * 0.26 + back * long)], [width * 0.9, width, width * 0.66, 0.2], "fur", bone, count=8, sides=7, sub=1, **look)


def vine(m, points, radius, bone, seed, thorns=7, long=8.0):
    chance, path = random.Random(seed), path_points(points, 24)
    put(m, points, [radius * 0.8, radius, radius, radius * 0.7], "bark", bone, count=24, sides=8, sub=0)
    for i in range(thorns):
        k = min(22, int((i + 0.5) * 24 / thorns))
        way = unit(np.array((chance.uniform(-0.8, 0.3), chance.choice((-1, 1)) * chance.uniform(0.3, 1), chance.uniform(0.2, 1))))
        thorn(m, path[k], way, long * chance.uniform(0.7, 1.3), radius * 0.62, bone, paint="bone", share=0.7)


def thorn_wolf(m):
    """It ate something that had roots. Now the bramble does the running, and the wolf comes along."""
    from gravefolk import beast_bones

    joints = beast_bones(m, (0, 0, 46), (0, 0, 48), (32, 0, 60), (-36, 0, 52), {"fl": ((22, 13, 48), (13, 17, 27), (23, 17, 6)), "bl": ((-27, 12, 46), (-18, 16, 28), (-32, 16, 6))}, (42, 0, 56), ((-54, 0, 50), (-70, 0, 52)))
    m.chain(["tail2", "tail3"], (-90, 0, 60), 0.45, 0.6)
    coat = dict(colors="SHROUDS", fuse="fur", tint=(1.14, 1.02, 1.02))
    chance = random.Random(21)
    rows = [(-45, 48, 0, 0), (-42, 49, 6, 7), (-32, 50, 12, 12.5), (-20, 51, 10, 11), (-6, 53, 12.5, 13.5), (12, 56, 16, 18), (28, 57, 13.5, 16), (38, 60, 8, 9), (40, 60, 0, 0)]
    from courtiers import loft_x
    wide = lambda x: [float(np.interp(x, [r[0] for r in rows], [r[k] for r in rows])) for k in (1, 2, 3)]
    m.add(loft_x(rows, 16), "fur", bone="body", sub=2, path=[(40, 0, 60), (-45, 0, 48)], **coat)
    for x0, count, long, size in ((34, 13, 20, 4.6), (26, 14, 23, 5.0), (17, 15, 22, 5.0), (7, 13, 19, 4.6), (-4, 11, 15, 4.0), (-15, 9, 12, 3.6), (-25, 11, 13, 4.0), (-35, 10, 12, 3.6)):
        for i in range(count):
            a = math.radians(-140 + 280 * (i + 0.5) / count + chance.uniform(-7, 7))
            x = x0 + chance.uniform(-2, 2)
            z, ry, rz = wide(x)
            c, v = math.cos(a), math.sin(a)
            if (x0, i) in ((17, 11), (7, 9), (7, 10), (-4, 2)):
                continue
            tuft(m, (x, ry * 0.92 * v, z + rz * 0.92 * c), (0.1, v, c), (-1, v * 0.25, c * 0.15 - 0.25), long * chance.uniform(0.75, 1.15), size, "body", **coat)
    # Where the bramble comes out
    sail = ((28, 3, 32, -12, 5, 3.6), (19, -5, 46, -18, -10, 4.4), (8, 4, 50, -22, 9, 4.6), (-3, -5, 42, -22, -10, 4.2), (-14, 4, 33, -18, 7, 3.6), (-26, -2, 24, -15, -4, 3.2))
    for n, (x, y, high, back, lean, r) in enumerate(sail):
        z, ry, rz = wide(x)
        base = z + rz
        m.add(ball(r * 1.9, r * 1.7, r * 1.0, 11, 8), "flesh", (x, y, base - 0.4), bone="body", sub=1)
        line = [(x, y, base - 5), (x + 2, y + lean * 0.4, base + high * 0.34), (x + back * 0.4, y + lean, base + high * 0.72), (x + back, y + lean * 1.3, base + high)]
        put(m, line, [r * 1.1, r * 0.9, r * 0.55, 0.15], "bark", "body", count=14, sides=9, sub=1)
        for k, (t, side) in enumerate(((0.3, 1), (0.45, -1), (0.6, 1), (0.75, -1))):
            p = np.array(path_points(line, 21)[int(t * 20)])
            thorn(m, p, (-0.55, 0.7 * side * (1 if n % 2 else -1), 0.55), 13 * (1.15 - t), r * 0.5, "body", (-2, 0, 2), paint="bone")
        put(m, [(x + 2, y * 1.3, base), (x + 1, y * 1.3 + 5 * (1 if y > 0 else -1), base - 6), (x, y * 1.3 + 9 * (1 if y > 0 else -1), base - 15)], [1.8, 1.5, 0.5], "gore", "body", count=7, sides=7)
    vine(m, [(32, 15, 48), (18, 21, 62), (2, 18, 60), (-12, 14, 46), (-26, 14, 56)], 2.4, "body", 3, 9)
    vine(m, [(30, -14, 60), (14, -21, 52), (-2, -17, 62), (-16, -12, 52), (-32, -13, 50)], 2.4, "body", 5, 9)
    # An open flank
    for i in range(4):
        x = 15 - i * 5.5
        z, ry, rz = wide(x)
        put(m, [(x + 1, (ry + 1.6) * v, z + (rz + 1.4) * c) for c, v in ((math.cos(a), math.sin(a)) for a in (math.radians(d) for d in (48, 72, 98, 124)))], [0.9, 1.7, 1.7, 0.8], "bone", "body", count=10, sides=7, sub=0)
    m.add(ball(13, 3.6, 10, 12, 9), "flesh", (7, 13.5, 56), bone="body", sub=1)

    for k, (hip, knee, ankle) in joints.items():
        front, side = k[0] == "f", 1 if k[1] == "l" else -1
        (kx, ky, kz), (ax, ay, az) = knee, ankle
        leg = along([f"leg_{k}", f"shin_{k}"], [kz + 5, kz - 4])
        hx, hy, hz = hip
        put(m, [(hx, hy * 0.8, hz + 6), (hx, hy, hz - 2), ((hx + kx) / 2, (hy + ky) / 2, (hz + kz) / 2), knee, ((kx + ax) / 2, ky, (kz + az) / 2), (ax, ay, az + 1)], [8, 10.5, 8, 5.2, 4.0, 4.0], "fur", leg, count=18, sides=11, sub=1, **coat)
        for i in range(5):
            t = i / 5
            p = np.array(hip) * (1 - t) + np.array(knee) * t
            tuft(m, p + (-5 * (1 - t) - 2, side * 5 * (1 - t), 0), (-0.5, side * 0.6, 0), (-0.6, side * 0.1, -0.8), 11 * (1.1 - t * 0.5), 3.2, leg, **coat)
        put(m, [(ax - 2, ay, 5), (ax + 4, ay, 5.2), (ax + 11, ay, 3.8)], [4.0, 5.2, 4.2], "fur", f"foot_{k}", count=7, sides=10, sub=1, **coat)
        for i in range(4):
            y = ay + (i - 1.5) * 3.1
            put(m, [(ax + 8, y, 4.4), (ax + 13, y * 1.01, 4.6), (ax + 16, y * 1.02, 3.0)], [2.2, 2.3, 1.7], "fur", f"foot_{k}", count=6, sides=7, sub=0, **{**coat, "fuse": None})
            put(m, [(ax + 15, y * 1.02, 4.0), (ax + 19.5, y * 1.03, 3.8), (ax + 23, y * 1.04, 0.5)], [1.5, 1.2, 0.1], "horn", f"foot_{k}", count=6, sides=6, sub=0, colors="IVORIES")
        thorn(m, (kx - 2, ky + 2 * side, kz + 2), (-0.85, 0.3 * side, 0.45), 15, 2.2, f"shin_{k}", paint="bone")
        thorn(m, ((kx + ax) / 2, ay + 2 * side, (kz + az) / 2 + 3), (-0.5, 0.8 * side, 0.4), 9, 1.6, f"shin_{k}", paint="bone")
        m.blood((ax + 12, ay, 2), 11, 0.8 if front else 0.4)

    # A head that has been pulled open by what grows through it
    neck = along(["body", "head"], [26, 40], 0)
    put(m, [(24, 0, 59), (34, 0, 62), (44, 0, 65)], [14, 12.5, 10.5], "fur", neck, count=9, sides=14, sub=2, **coat)
    for i in range(13):
        a = math.radians(-130 + 260 * i / 12)
        tuft(m, (40, 10.5 * math.sin(a), 65 + 10 * math.cos(a)), (0.2, math.sin(a), math.cos(a)), (-1, 0.4 * math.sin(a), 0.2 * math.cos(a) - 0.2), 17 * chance.uniform(0.8, 1.15), 4.0, neck, **coat)
    m.add(ball(12, 10.6, 9.8, 14, 10), "fur", (48, 0, 68), bone="head", sub=2, **coat)
    put(m, [(52, 0, 69), (62, 0, 66.5), (72, 0, 64), (80, 0, 62.5)], [8.6, 6.6, 5.4, 4.2], "fur", "head", count=12, sides=12, sub=1, **coat)
    m.add(ball(3.2, 3.4, 2.6, 9, 7), "leech", (82.5, 0, 64.5), bone="head", sub=1)
    m.add(ball(14, 4.8, 2.6, 12, 8), "flesh", (66, 0, 60), (0, 7, 0), bone="head", sub=1)
    put(m, [(60, 3, 72), (70, 2.6, 69), (78, 2, 66)], [0.9, 2.2, 0.8], "bone", "head", count=8, sides=7, sub=0)
    for side in (1, -1):
        f = mirrored(side)
        put(m, [f(60, 2.5, 71), f(55, 7.6, 74.4), f(47, 10.4, 73.5)], [1.8, 2.8, 1.6], "fur", "head", count=8, sides=8, sub=1, **coat)
        m.press(f(58.5, 7.8, 70), (5, 4.4, 3.6), 4.5, (-0.6, -0.8 * side, 0), "fur")
        m.add(ball(2.7, 2.9, 2.1, 10, 8), "eye", f(56.2, 7.0, 70.4), (side * 20, 0, side * 24), bone="head", sub=1, share=0.7, color=(1.0, 0.10, 0.03), glow=0.95)
        put(m, [f(43, 7.5, 74), f(38, 12, 83), f(30, 15, 92), f(24, 15.5, 96)], [4.6, 5.0, 3.2, 0.3], "fur", "head", count=11, sides=9, flat=0.45, sub=1, **{**coat, "fuse": None})
        put(m, [f(49, 8.6, 62), f(52, 8, 56), f(52, 6.6, 50)], [1.0, 2.2, 1.0], "flesh", along(["head", "jaw"], [61, 53]), count=7, sides=7)
        for i, (x, y, long, r) in enumerate(((80, 2.0, 5, 1.1), (76, 3.6, 13.5, 1.9), (71, 4.3, 6, 1.4), (66, 4.9, 7.5, 1.6), (61, 5.6, 7, 1.7))):
            put(m, [f(x, y, 61), f(x + 0.8, y * 1.12, 60.5 - long * 0.5), f(x - 0.8, y * 1.08, 60.5 - long)], [r, r * 0.8, 0.12], "bone", "head", count=5, sides=6, sub=0, colors="IVORIES", share=1.7)
            put(m, [f(x - 5, y * 0.9, 44 + i * 1.7), f(x - 4.4, y * 1.05, 44 + i * 1.7 + long * 0.45), f(x - 5.6, y, 44 + i * 1.7 + long * 0.88)], [r, r * 0.8, 0.12], "bone", "jaw", count=5, sides=6, sub=0, colors="IVORIES", share=1.7)
    put(m, [(44, 0, 55), (56, 0, 47.5), (66, 0, 44), (76, 0, 41.5)], [6.4, 5.4, 4.6, 3.4], "fur", "jaw", count=12, sides=11, flat=0.95, sub=1, **{**coat, "fuse": "jaw"})
    put(m, [(48, 0, 56), (58, 0, 51), (68, 1, 49), (78, 3, 47), (84, 6, 39), (83, 7, 32)], [3.0, 3.6, 3.2, 2.8, 2.2, 0.7], "flesh", "jaw", count=16, sides=9, flat=0.6, tint=(1.0, 0.62, 0.78))
    for y, long, back in ((-7, 19, -0.9), (0, 27, -0.7), (7, 19, -0.9), (-3, 15, -0.3), (4, 14, -0.3)):
        thorn(m, (46, y, 74), (back, y * 0.05, 1), long, 2.6, "head", (-3, 0, 0))

    # Of the tail only the vine is left
    tail = along(["body", "tail", "tail2", "tail3"], [-34, -42, -60, -76], 0)
    put(m, [(-36, 0, 52), (-46, 0, 52), (-56, 0, 50)], [7, 6, 2.4], "fur", tail, count=8, sides=10, sub=1, **coat)
    put(m, [(-48, 0, 51), (-60, 0, 50), (-72, 0, 52), (-84, 0, 57), (-94, 0, 66)], [3.0, 2.9, 2.5, 1.9, 0.2], "bark", tail, count=20, sides=8, sub=1)
    for i in range(9):
        x = -52 - i * 4.4
        z = float(np.interp(-x, (48, 60, 72, 84, 94), (51, 50, 52, 57, 66)))
        a = i * 2.3
        thorn(m, (x, 0, z), (-0.4, math.cos(a), math.sin(a)), 10 - 0.5 * i, 1.6, "tail" if x > -54 else "tail2" if x > -70 else "tail3", paint="bone")
    m.blood((78, 0, 52), 16, 1.0)
    m.blood((8, 16, 56), 15, 0.8)
    m.blood((14, 0, 74), 13, 0.7)
    m.melt, m.mud = 4, 9
    scaled(m, 1.136, 1.0)


def spore_shroom(m):
    """He lay down in the wet leaves for one night. What grew out of him has kept his lungs, and has not stopped screaming with them."""
    from courtiers import human_bones

    human_bones(m, hip=(0, 12, 24), knee=(5, 15, 15), ankle=(1, 15, 6), shoulder=(-8, 25, 50), elbow=(0, 42, 40), hand=(22, 41, 38), neck=62, weapon=False)
    m.bone("jaw", (14, 0, 36), "body")
    flesh = dict(colors="SWOLLEN", tint=(1.05, 0.96, 0.92))
    lean = lambda x, y, z: (x - 0.42 * max(0.0, z - 16), y, z)
    for side, s in ((1, "l"), (-1, "r")):
        f = mirrored(side)
        put(m, [f(-1, 10, 30), f(2, 13.4, 22), f(5, 15, 15), f(1.5, 15, 8)], [11, 10.5, 9, 7.6], "bloated", along([f"leg_{s}", f"shin_{s}"], [19, 12]), count=12, sides=12, fuse="skin", sub=1, **flesh)
        put(m, [f(-4, 15, 5), f(4, 15.2, 5.6), f(13, 15.8, 4.0)], [6.5, 7.5, 6.4], "bloated", f"foot_{s}", count=8, sides=11, fuse="skin", sub=1, dead=(12, 0), **flesh)
        for i in range(5):
            y = 9.6 + i * 2.9
            put(m, [f(13, y, 3.6), f(18, y * 1.02, 3.2), f(21.5 - abs(i - 1), y * 1.03, 2.0)], [2.6, 2.5, 1.5], "bloated", f"foot_{s}", count=6, sides=8, fuse="skin", sub=1, dead=(12, 0), **flesh)
    trunk = [(0, 0, 13, 0, 0), (0, 0, 14, 15, 18), (1, 0, 20, 25, 28), (1, 0, 31, 27.5, 31), (0, 0, 43, 24, 28), (0, 0, 54, 21, 25), (0, 0, 64, 17, 20), (0, 0, 72, 12, 14), (0, 0, 78, 0, 0)]
    verts, faces = loft(trunk, 20)
    m.add(([lean(*v) for v in verts], faces), "bloated", bone=along(["body", "head"], [56, 68]), sub=2, fuse="skin", path=[lean(0, 0, 14), lean(0, 0, 78)], **flesh)
    for z, r in ((24, 29), (46, 26)):
        for side in (1, -1):
            put(m, [lean(r * 0.55, side * r * 0.95, z), lean(0, side * r * 1.1, z + 2), lean(-r * 0.7, side * r * 0.8, z + 4)], [2.5, 5, 2.5], "bloated", "body", count=9, sides=9, fuse="skin", sub=1, **flesh)

    # A mouth from the chest to the belly
    m.press(lean(28, 0, 36), (18, 14, 20), 17, (-1, 0, -0.4), "skin")
    m.add(ball(8, 13, 17, 14, 10), "gore", lean(13, 0, 35), (0, -18, 0), bone="body", sub=1, tint=(0.42, 0.34, 0.38))
    lip = [lean(27 + (-4.5 if abs(k - 7) > 5 else 0.6), 15.5 * math.sin(math.tau * k / 14), 36 + 18.5 * math.cos(math.tau * k / 14)) for k in range(15)]
    put(m, lip[3:12], [2.4, 3.6, 4.2, 4.6, 4.9, 4.6, 4.2, 3.6, 2.4], "flesh", "jaw", count=22, sides=10, sub=1)
    put(m, lip[10:14] + lip[:5], [2.4, 3.2, 3.6, 3.8, 3.8, 3.8, 3.6, 3.2, 2.4], "flesh", "body", count=22, sides=10, sub=1)
    chance = random.Random(8)
    for i in range(9):
        a = -62 + i * 15.5
        y = 13.5 * math.sin(math.radians(a))
        x, high, low = 27 - abs(y) * 0.16, 36 + 16.5 * math.cos(math.radians(a)), 36 - 16.5 * math.cos(math.radians(a))
        long = chance.uniform(6, 11)
        if i != 6:
            put(m, [lean(x, y, high + 1), lean(x + 1, y, high - long * 0.5), lean(x, y * 0.96, high - long)], [1.9, 1.6, 0.2], "bone", "body", count=6, sides=7, sub=0, share=1.5)
        if i != 2:
            put(m, [lean(x, y * 0.95, low - 1), lean(x + 1, y * 0.95, low + long * 0.4), lean(x, y * 0.92, low + long * 0.8)], [1.9, 1.5, 0.2], "bone", "jaw", count=6, sides=7, sub=0, share=1.5)
    put(m, [lean(14, 0, 28), lean(23, 1, 24), lean(30, 2, 20), lean(33, 3, 12)], [5.0, 5.6, 4.4, 1.2], "flesh", "jaw", count=12, sides=10, flat=0.6, sub=1, tint=(1.0, 0.66, 0.80))
    for y, long in ((-6, 9), (1, 15), (7, 8)):
        put(m, [lean(30, y, 18), lean(31, y, 12), lean(30, y, 17 - long)], [1.1, 0.9, 1.3], "gore", "jaw", count=6, sides=6, sub=0)

    # What is left of his face, pulled long by the weight of the cap
    for side in (1, -1):
        f = mirrored(side)
        m.press(lean(*f(20, 9.5, 62)), (9, 6, 9), 7, (-1, 0, -0.3), "skin")
        m.add(ball(4.4, 5.0, 6.4, 11, 8), "gore", lean(*f(12.0, 9.6, 61)), bone="head", sub=1, tint=(0.3, 0.26, 0.3))
        m.add(ball(2.0, 2.3, 2.7, 11, 8), "eye", lean(*f(16.4, 9.6, 60)), (side * 14, -20, side * 20), bone="head", sub=1, share=0.9, color=(1.0, 0.36, 0.05), glow=0.9)
        put(m, [lean(*f(17, 4, 68)), lean(*f(17, 11, 70)), lean(*f(10, 17, 64))], [2.2, 3.4, 2.0], "bloated", "head", count=8, sides=8, fuse="skin", sub=1, **flesh)
        for dy, long in ((9, 20), (12, 12)):
            put(m, [lean(*f(19, dy, 56)), lean(*f(23, dy * 1.05, 49)), lean(*f(25, dy * 1.1, 56 - long))], [1.5, 1.6, 0.5], "gore", "body", count=8, sides=7)
        # Arms
        s = "l" if side > 0 else "r"
        put(m, [f(-10, 18, 50), f(-8, 25, 50), f(-4, 34, 45), f(0, 42, 40), f(10, 42, 39.5), f(21, 41, 38)], [6, 5.6, 4.2, 3.9, 3.7, 2.8], "skin", (lambda s: lambda p: (lambda t: (((f"arm_{s}", 1 - t), (f"fore_{s}", t)) if 0.01 < t < 0.99 else ((f"arm_{s}" if t < 0.5 else f"fore_{s}", 1.0),)))(min(1.0, max(0.0, (p[0] + 4) / 8 if abs(p[1]) > 36 else 0.0))))(s), count=18, sides=10, fuse="skin", sub=1, **flesh)
        hand(m, side, f(21, 41, 38), f(0.92, 0.0, 0.34), size=1.3, seed=8 + side, curl=0.35, spread_out=1.7, front=(0, -side * 0.5, 1.0), **flesh)

    # The cap: wide, lopsided, hanging lower on one side
    tilt = lambda x, y, z: (x * 0.9 - 30 - 0.42 * (z - 70), y, z + 4 - 0.12 * y + 0.40 * x)
    lumps = [chance.uniform(0.91, 1.08) for _ in range(24)]
    verts, faces = loft([(0, 0, 63, 0, 0), (0, 0, 62, 22, 24), (0, 0, 57, 38, 44), (0, 0, 62, 43, 50), (0, 0, 72, 40, 46), (0, 0, 83, 31, 36), (0, 0, 92, 18, 21), (0, 0, 97, 7, 8), (0, 0, 98, 0, 0)], 24)
    verts = [tilt(x * lumps[i % 24], y * lumps[(i * 5) % 24], z) for i, (x, y, z) in enumerate(verts)]
    hat = dict(bone="head", fuse="cap", colors="BRUISED")
    m.add((verts, faces), "bloated", sub=2, path=[tilt(0, 0, 60), tilt(0, 0, 98)], detail=1.9, tint=(1.0, 0.72, 0.74), **hat)
    for i in range(30):
        a = math.tau * i / 30
        c, v = math.cos(a), math.sin(a)
        put(m, [tilt(13 * c, 15 * v, 60), tilt(26 * c, 30 * v, 54), tilt(39 * c, 45 * v, 57)], [1.0, 2.5, 1.0], "flesh", "head", count=7, sides=6, flat=0.45, sub=0, colors="SWOLLEN", share=0.6)
    for angle, r, z, size, ripe in ((8, 36, 82, 8, False), (62, 33, 86, 7, True), (118, 38, 80, 8.5, False), (175, 30, 88, 7, True), (228, 37, 82, 8, False), (290, 33, 86, 7.5, True), (330, 41, 75, 6, True), (30, 12, 97, 8, False), (205, 13, 96, 6, True), (95, 20, 93, 5, False), (262, 22, 92, 5, False), (350, 24, 91, 5, True), (145, 24, 91, 5.5, False)):
        a = math.radians(angle)
        x, y, h = tilt(r * 0.84 * math.cos(a), r * 0.93 * math.sin(a), z - 1.5)
        if ripe:
            m.add(ball(size * 0.95, size * 0.95, size * 0.85, 12, 9), "egg", (x, y, h), bone="head", sub=1, lit=0.5, middle=(x, y, h + size * 0.3), wide=size * 1.7, tint=(1.0, 0.42, 0.26))
        else:
            # Burst already
            m.add(ball(size, size, size * 0.62, 12, 8), "bloated", (x, y, h - 1), sub=1, tint=(1.1, 0.70, 0.66), **hat)
            m.press((x, y, h + size * 0.6), size * 0.72, size * 0.75, (0, 0, -1), "cap")
    for angle, long in ((-52, 20), (-20, 13), (4, 9), (24, 22), (58, 14), (110, 17), (-104, 21), (165, 16), (-76, 12), (84, 10)):
        a = math.radians(angle)
        x, y, z = tilt(40 * math.cos(a), 46 * math.sin(a), 59)
        put(m, [(x, y, z + 1), (x, y, z - long * 0.55), (x, y, z - long)], [2.2, 1.1, 1.8], "gore", "head", count=7, sides=7, sub=0)
    # His scalp went up with it
    locks = []
    for angle in range(24, 340, 11):
        a = math.radians(angle + chance.uniform(-4, 4))
        locks.append((tilt(41 * math.cos(a), 47 * math.sin(a), 62), (math.cos(a), math.sin(a), -0.6)))
    strands(m, [l for k, l in enumerate(locks) if k % 4 != 1], 44, "head", 27, width=2.1, wild=2.4)
    for i in range(5):
        # Ribs, pushed out by what fills him now
        for side in (1, -1):
            put(m, [lean(20, side * 19, 53 - i * 6), lean(10, side * 29, 52 - i * 6), lean(-6, side * 31, 54 - i * 6)], [0.6, 1.8, 1.0], "bone", "body", count=8, sides=7, sub=0)
    for p, q, r in (((8, -28, 84), (20, -14, 88), (28, 2, 82)), ((-20, 26, 90), (-6, 34, 80), (6, 38, 68))):
        m.gash([tilt(*p), tilt(*q), tilt(*r)], 3.0, 3.2, only="cap")
    for angle in range(-80, 81, 20):
        a = math.radians(angle)
        m.blood(tilt(41 * math.cos(a), 47 * math.sin(a), 62), 10, 0.75)
    # Fingers of other people's hands, used as roots and as ornaments
    for angle, r in ((20, 30), (150, 31), (-140, 29), (-50, 31)):
        a = math.radians(angle)
        x, y = r * math.cos(a), r * math.sin(a)
        hand(m, 1 if angle > 0 else -1, (x - 6, y, 22 if abs(angle) > 90 else 14), (math.cos(a), math.sin(a), 0.9), size=0.72, bone="body", fuse=f"root{angle}", colors="LIVID", claws=None, seed=angle + 200, curl=0.5, front=(-math.sin(a), math.cos(a), 0))
    m.blood(lean(30, 0, 18), 15, 1.0)
    m.blood((24, 0, 10), 14, 0.9)
    for side in (1, -1):
        m.blood((26, 41 * side, 40), 10, 0.8)
    m.mud = 12
    scaled(m, 1.016)
