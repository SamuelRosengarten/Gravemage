"""What several monsters are made of since their third sculpture: brambles with roses of meat on them, mangy fur, bared teeth, and
wounds that are still open. Parts for sculpted.py. No Blender here."""

import math
import random

import numpy as np

from acting import unit
from brood import put
from rpg_mesh import ball
from sculpted import path_points, spread


def near_to(m, cluster=0.62, palette=104):
    """They stand beside the heroes, so they are painted like them: smaller clusters, chosen colours, and blood that runs."""
    m.near, m.cluster, m.palette, m.means = True, cluster, palette, 4


def prick(m, at, way, long, radius, bone, bend=(0, 0, 0), **look):
    """A thorn: broad where it grows out of the wood, and bent like a claw."""
    at, way, bend = np.array(at, float), unit(np.array(way, float)), np.array(bend, float)
    look = {**dict(colors="IVORIES", share=0.8, sub=0), **look}
    put(m, [tuple(at - way * radius * 0.6), tuple(at + way * long * 0.3 + bend * 0.15), tuple(at + way * long * 0.72 + bend * 0.5), tuple(at + way * long + bend)], [radius * 1.25, radius * 0.8, radius * 0.42, 0.08], "horn", bone, count=6, sides=6, **look)


def cane(m, points, radii, bone, seed, thorns=8, long=8.0, lean=(0, 0, 0), sides=8, count=26, skip=0.0, **look):
    """A bramble. radii along it, thorns on all sides of it that point a little along `lean`. skip: share of its beginning without any."""
    chance, path = random.Random(seed), path_points(points, count)
    sizes = spread(radii, count)
    look = {**dict(tint=(0.86, 0.50, 0.54), sub=0), **look}
    put(m, points, radii, "bark", bone, count=count, sides=sides, **look)
    turn = chance.uniform(0, math.tau)
    for i in range(thorns):
        t = skip + (1 - skip) * (i + 0.5) / thorns
        k = min(count - 2, max(1, int(t * (count - 1))))
        way = unit(np.array(path[k + 1]) - np.array(path[k - 1]))
        side = unit(np.cross(way, (0.13, 0.31, 0.94) if abs(way[2]) < 0.8 else (0.94, 0.31, 0.1)))
        turn += 2.4
        out = side * math.cos(turn) + np.cross(way, side) * math.sin(turn)
        prick(m, np.array(path[k]) + out * sizes[k] * 0.7, out + np.array(lean, float), long * chance.uniform(0.7, 1.25) * (0.55 + 0.45 * sizes[k] / max(sizes)), 0.42 * sizes[k] + 0.35, bone, tuple(np.array(lean, float) * long * 0.2))
    return path


def rose(m, at, way, size, bone, seed=0):
    """It flowers, but there is only meat to make petals of."""
    at, way = np.array(at, float), unit(np.array(way, float))
    side = unit(np.cross(way, (0.2, 0.3, 0.93) if abs(way[2]) < 0.85 else (1.0, 0.2, 0.0)))
    up = np.cross(way, side)
    for ring, (count, out, high, wide) in enumerate(((5, 0.72, 0.10, 0.62), (4, 0.36, 0.42, 0.46))):
        for i in range(count):
            a = math.tau * (i + 0.5 * ring) / count + seed
            r = side * math.cos(a) + up * math.sin(a)
            base = at + r * size * 0.2
            put(m, [tuple(base), tuple(at + (r * out + way * high) * size), tuple(at + (r * out * 1.35 + way * (high + 0.55)) * size)], [size * 0.28, size * wide * 0.75, size * 0.20], "flesh", bone, count=6, sides=7, flat=0.45, sub=0, tint=(0.92, 0.42, 0.46), share=0.8)
    m.add(ball(size * 0.24, size * 0.24, size * 0.24, 7, 5), "gore", tuple(at + way * size * 0.6), bone=bone, sub=0)


def clump(m, root, out, back, long, width, bone, flat=0.55, count=7, **look):
    """Fur that sticks together with blood and rain: a broad lock that ends in a point."""
    root, out, back = np.array(root, float), unit(np.array(out, float)), unit(np.array(back, float))
    look = {**dict(sub=1, sides=8), **look}
    put(m, [tuple(root - out * width * 0.45), tuple(root + out * long * 0.20 + back * long * 0.24), tuple(root + out * long * 0.25 + back * long * 0.64), tuple(root + out * long * 0.13 + back * long)], [width * 0.9, width, width * 0.62, 0.15], "fur", bone, count=count, flat=flat, **look)


def tooth(m, at, way, long, radius, bone, bend=(0, 0, 0), **look):
    at, way, bend = np.array(at, float), unit(np.array(way, float)), np.array(bend, float)
    put(m, [tuple(at - way * long * 0.15), tuple(at + way * long * 0.45 + bend * 0.4), tuple(at + way * long + bend)], [radius, radius * 0.85, 0.1], "bone", bone, count=5, sides=6, sub=0, **{**dict(colors="IVORIES", share=1.6), **look})


def drip(m, at, long, radius, bone, seed=0, **look):
    """Blood that has not decided yet to fall."""
    x, y, z = at
    w = 0.6 * math.sin(seed * 2.3)
    put(m, [(x, y, z + radius), (x + w, y, z - long * 0.45), (x + w * 0.5, y, z - long * 0.85), (x + w * 0.5, y, z - long)], [radius, radius * 0.55, radius * 0.8, radius * 0.25], "gore", bone, count=9, sides=6, **{**dict(sub=0, share=0.8), **look})


def skull(m, place, bone, jaw=None, fuse="skull", gape=0.25, eyes=None, glow=0.9, one=None, colors="BONES", teeth=True, seed=3, lower=True, **look):
    """A human skull of 24 cm from the chin to the crown. Its origin lies between the brows, +X forward. one: the side of its only eye."""
    size, jaw, chance = place.size, jaw or bone, random.Random(seed)
    look = {**dict(colors=colors, fuse=fuse, sub=1), **look}
    line = lambda points, radii, where=bone, own=fuse, **more: put(m, [place(p) for p in points], [r * size for r in radii], "bone", where, **{**look, "fuse": own, **more})
    add = lambda shape, at, paint="bone", **more: m.add(([place(tuple(a + b for a, b in zip(v, at))) for v in shape[0]], shape[1]), paint, bone=bone, **{**look, "sub": 2, **more})
    add(ball(10.0, 7.9, 8.8, 18, 13), (-2.2, 0, 3.8))
    add(ball(6.0, 6.5, 6.2, 14, 10), (3.4, 0, 3.0))
    add(ball(4.6, 4.3, 4.9, 12, 10), (5.6, 0, -6.2))
    m.fine = {**getattr(m, "fine", {}), fuse: 0.75}
    line([(9.0, 0, 0.0), (10.6, 0, -2.0), (10.9, 0, -3.0)], [1.2, 1.0, 0.6], count=5, sides=7)
    for side in (1, -1):
        f = lambda x, y, z: (x, y * side, z)
        line([f(9.5, 0.6, 0.5), f(9.4, 3.3, 1.5), f(7.3, 6.3, 0.9), f(5.0, 7.5, -2.2), f(5.2, 7.3, -4.2)], [1.0, 1.45, 1.25, 0.95, 1.0], count=11, sides=8)
        line([f(8.6, 3.2, -5.0), f(7.0, 6.1, -4.7), f(2.5, 8.0, -3.9), f(-2.5, 7.9, -3.2)], [1.6, 1.65, 1.0, 0.9], count=10, sides=8)
        m.press(place(f(10.4, 3.7, -1.9)), (5.4 * size, 2.9 * size, 2.6 * size), 5.4 * size, tuple(-place.axes[:, 0]), fuse)
        m.press(place(f(2.5, 8.8, 0.4)), (5.5 * size, 3.0 * size, 4.6 * size), 1.7 * size, tuple(-side * place.axes[:, 1]), fuse)
        m.press(place(f(3.5, 7.6, -7.4)), (5.0 * size, 3.6 * size, 3.0 * size), 2.4 * size, tuple(-side * place.axes[:, 1]), fuse)
        if eyes and one in (None, side):
            m.add(([place((x + 7.2, y + 3.65 * side, z - 1.9)) for x, y, z in ball(1.3, 1.55, 1.45, 10, 8)[0]], ball(1.3, 1.55, 1.45, 10, 8)[1]), "eye", bone=bone, sub=1, share=0.7, color=eyes, glow=glow)
        m.add(([place((x + 5.0, y + 3.65 * side, z - 1.9)) for x, y, z in ball(1.4, 2.3, 2.1, 8, 6)[0]], ball(1.4, 2.3, 2.1, 8, 6)[1]), "void", bone=bone, sub=1, share=0.4, dull=True)
    m.press(place((11.2, 0, -5.0)), (3.4 * size, 1.55 * size, 2.3 * size), 3.6 * size, tuple(-place.axes[:, 0]), fuse)
    bite = lambda at, way, long, r, where: put(m, [place(at), place(tuple(a + b * long * 0.5 for a, b in zip(at, way))), place(tuple(a + b * long for a, b in zip(at, way)))], [r * size, r * 1.05 * size, r * 0.45 * size], "bone", where, count=4, sides=6, sub=0, colors="IVORIES", share=1.1)
    for i in range(8 if teeth else 0):
        a = math.radians(-66 + i * 132 / 7)
        if chance.random() < 0.86:
            bite((5.0 + 5.3 * math.cos(a), 4.4 * math.sin(a), -9.6), (0.05, 0, -1), chance.uniform(2.3, 3.2), 0.95, bone)
    if lower:
        turn = math.radians(34 * gape)
        c, s = math.cos(turn), math.sin(turn)
        g = lambda x, y, z: (0.5 + (x - 0.5) * c + (z + 4.5) * s, y, -4.5 - (x - 0.5) * s + (z + 4.5) * c)
        line([g(-0.5, 7.0, -4.6), g(0.6, 7.1, -10.4), g(5.0, 5.4, -13.8), g(9.0, 2.4, -15.0), g(9.8, 0, -15.1), g(9.0, -2.4, -15.0), g(5.0, -5.4, -13.8), g(0.6, -7.1, -10.4), g(-0.5, -7.0, -4.6)], [1.2, 1.7, 1.7, 1.8, 2.1, 1.8, 1.7, 1.7, 1.2], jaw, f"{fuse}jaw", count=27, sides=9)
        for i in range(7 if teeth else 0):
            a = math.radians(-62 + i * 124 / 6)
            if chance.random() < 0.86:
                bite(g(4.6 + 5.1 * math.cos(a), 4.1 * math.sin(a), -13.3), (0.05, 0, 1), chance.uniform(2.0, 2.9), 0.9, jaw)


def drowned_face(m, place, bone, fuse, paint="gore", gape=1.0, **look):
    """A face below a skin that it cannot break: no eyes, no teeth, only where they press against it."""
    size = place.size
    look = {**dict(fuse=fuse, sub=1), **look}
    line = lambda points, radii, **more: put(m, [place(p) for p in points], [r * size for r in radii], paint, bone, **{**look, **more})
    m.add(moved_to(place, ball(8.0, 7.4, 10.0, 14, 11)), paint, bone=bone, **{**look, "sub": 2})
    line([(8.0, 0, 1.5), (10.2, 0, -2.2), (9.6, 0, -3.6)], [0.9, 1.2, 1.4], count=6, sides=7)
    for side in (1, -1):
        f = lambda x, y, z: (x, y * side, z)
        line([f(8.0, 1.0, 2.0), f(7.6, 4.0, 2.8), f(4.5, 6.6, 1.0)], [1.0, 1.4, 1.0], count=7, sides=7)
        line([f(7.6, 3.4, -3.2), f(5.6, 5.8, -2.6), f(1.5, 7.2, -2.0)], [1.0, 1.5, 1.0], count=7, sides=7)
        m.press(place(f(8.8, 3.3, -0.2)), (3.6 * size, 2.5 * size, 2.0 * size), 3.0 * size, tuple(-place.axes[:, 0]), fuse)
    m.press(place((8.8, 0, -7.0)), (4.5 * size, 2.9 * size, 3.4 * size * gape), 5.0 * size, tuple(-place.axes[:, 0]), fuse)
    line([(8.3, 0, -4.6), (7.8, 2.8, -6.0), (7.2, 2.9, -9.0), (7.4, 0, -11.2), (7.2, -2.9, -9.0), (7.8, -2.8, -6.0), (8.3, 0, -4.6)], [0.9] * 3, count=16, sides=6)


def moved_to(place, shape):
    return [place(v) for v in shape[0]], shape[1]
