"""The Alchemist, one of the eight the player can be. Made like the four of heroes.py and with their means."""

import math
import random

import numpy as np

from acting import unit
from anatomy import DRESS, HEADGEAR, arm_bones, crumple, drape, face, grip, lock, reach, sheet, tube, worn
from brood import frame_at, moved, on_body, put
from figures import along, loft
from heroes import FLAME, high_boot, looked_at, mirrored, ring_on, sides, skeleton, strap, trousers, yoke
from oathbound import rim
from rpg_mesh import ball, box, cylinder, lathe
from sculpted import path_points

ACID = (0.52, 1.0, 0.12)


def pipe(m, points, radius, bone, count=24, **look):
    """Copper, with a collar where two pieces were soldered together."""
    line = path_points(points, count)
    put(m, line, [radius] * 3, "patina", bone, count=count, sides=10, **{**dict(sub=1, share=0.9), **look})
    for k in range(3, count - 2, max(5, count // 4)):
        a, b = line[k], line[k + 1]
        rim(m, ring_on(a, b, 0.5, radius * 1.12, 10), radius * 0.34, bone, "patina", closed=True, share=0.4, green=0.3)


def vial(m, at, way, size, bone, colors, glow=0.22, **look):
    """Small, round below, with a cork."""
    place = frame_at(at, (1, 0.02, 0), way, size)
    shape = lathe([(0, -2.6), (1.3, -2.3), (1.75, -1.0), (1.6, 0.6), (0.85, 1.5), (0.8, 2.6), (1.05, 2.8), (0, 2.9)], 12)
    up = place.axes[:, 2]
    level = float(np.array(at) @ up + 0.9 * size)
    m.add(moved(place, shape), "vessel", bone=bone, sub=1, share=0.7, colors=colors, up=tuple(up), level=level, depth=4.0 * size, glow=glow, **look)
    m.add(moved(place, ([(x, y, z + 2.5) for x, y, z in cylinder(0.75, 1.7, 0.9, 9)[0]], cylinder(0.75, 1.7, 0.9, 9)[1])), "wood", bone=bone, sub=0, share=0.4)


def alchemist(m):
    """He has been looking for what makes gold, for what makes young, and lately for his eyebrows. The last assistant who asked about the kettle is in it."""
    skeleton(m, open_left=True, hip=(0, 9.6, 62), knee=(3.8, 11.4, 35.5), ankle=(-1, 12, 8), shoulder=(1.0, 18.5, 101.5), elbow=(-3, 28.5, 79.5), hand=(14, 35.5, 58), neck=107)
    looked_at(m)
    m.elbows = (-0.75, 0.50, -0.40)
    for name, at, parent in (("apron1", (13, 0, 62), "hips"), ("apron2", (17, 0, 42), "apron1"), ("kettle", (-19, 0, 86), "body"), ("ladle", (-4, 18, 66), "hips")):
        m.bone(name, at, parent)
    m.chain(["apron1", "apron2"], (20, 0, 16), 0.35, 0.9)
    m.chain(["kettle"], (-34, 0, 104), 0.92, 0.25)
    m.chain(["ladle"], (-5, 20, 42), 0.3, 0.6)
    shirt, hide_ = dict(colors="BANDAGES", tint=(1.02, 0.95, 0.76)), dict(colors="APRONS", tint=(0.78, 0.58, 0.48))
    strapped, glove = dict(colors="STRAPS", tint=(0.62, 0.50, 0.46)), dict(colors="LEATHERS", tint=(0.74, 0.62, 0.56))
    skin = dict(colors="PICKLED", tint=(1.20, 1.14, 0.92))

    # Legs: one of his own, and one of his table
    trousers(m, 1, "wool", (10.6, 9.4, 7.0, 6.6), 22, 24, 1.1, colors="SHROUDS", tint=(0.86, 0.80, 0.74))
    high_boot(m, 1, 27, 1.12, 6.8, tint=(0.66, 0.60, 0.56), straps=2, seed=27, mouth=1.1)
    trousers(m, -1, "wool", (10.6, 9.4, 7.2, 6.4), 29, 25, 1.1, colors="SHROUDS", tint=(0.86, 0.80, 0.74))
    f = mirrored(-1)
    (kx, ky, _), (ax, ay, _) = m.joints["knee"], m.joints["ankle"]
    foot, shin = "foot_r", "shin_r"
    shape, path = tube([f(kx - 0.4, ky, 36), f(kx - 1.0, ky, 27)], [7.6, 6.6], crumple([(0.5, 0.3, 0.3)], 4, 0.2, 2.4), rows=10, columns=18, thick=1.3)
    m.add(shape, "cured", bone=shin, path=path, sub=1, **glove)
    strap(m, f(kx - 0.6, ky, 33), f(kx - 0.6, ky, 30), 0.5, 7.9, shin, -1, 1.0)
    bone_ = along([shin, foot], [12, 6])
    turned = [(3.0, 30), (3.4, 27), (4.5, 25.4), (4.5, 24.2), (2.9, 22.8), (2.7, 21.4), (3.9, 19.6), (4.1, 17.4), (3.1, 14.6), (2.2, 11.4), (2.0, 9.6), (3.0, 8.6), (3.0, 7.4), (2.1, 6.4), (3.4, 4.4), (4.2, 2.4), (3.9, 0.8), (3.0, 0.0), (0, 0)]
    x0, y0, _ = f(kx * 0.4 + ax * 0.6, (ky + ay) / 2, 0)
    m.add(([(x + x0, y + y0, z) for x, y, z in lathe([(0, 30.2), *turned][::-1], 18)[0]], lathe([(0, 30.2), *turned][::-1], 18)[1]), "wood", bone=bone_, sub=1, share=1.3, tint=(0.82, 0.62, 0.52), path=[(x0, y0, 30), (x0, y0, 0)])
    rim(m, [(x0 + 3.5 * math.cos(a), y0 + 3.5 * math.sin(a), 5.2) for a in (math.tau * k / 14 for k in range(14))], 0.9, foot, "plate", closed=True, colors="BRASSES", rust=0.2)

    # Belly first. He tastes what he makes.
    spine = along(["hips", "body"], [58, 76])
    trunk = [(0, 0, 51, 9.5, 12.6), (0.6, 0, 58, 13.2, 15.8), (3.4, 0, 66, 17.4, 18.4), (4.4, 0, 74, 18.0, 18.8), (2.8, 0, 83, 15.4, 17.4), (1.0, 0, 92, 12.6, 17.2), (-0.4, 0, 99, 10.6, 16.0), (-1.2, 0, 104.5, 7.6, 9.0), (-0.6, 0, 108, 0, 0)]
    m.add(loft(trunk, 26), "wool", bone=spine, sub=2, share=0.9, colors="BANDAGES", tint=(0.66, 0.62, 0.50))
    with worn(m, DRESS):
        # A shirt that was white before the thing with the sulphur
        m.add(drape([(-1.0, 8.6, 10.6, 105.5), (-0.4, 12.4, 17.4, 99), (1.4, 14.6, 18.6, 91), (3.2, 17.0, 19.0, 82), (4.4, 19.2, 20.2, 73), (3.4, 18.4, 19.4, 64), (1.8, 16.4, 19.2, 56), (1.4, 16.6, 20.4, 49)], 31, 11, 0.9, 72, 20, gathers=26, gather=0.5, early=0.4, tear=3), "wool", bone=along(["hips", "body"], [60, 78]), sub=1, share=1.0, **shirt)
        # The apron: horse, and the horse was the lucky one
        hang = along(["hips", "apron1", "apron2"], [66, 56, 36])
        front = lambda p: hang(p) if p[2] < 68 else spine(p)
        rows = []
        chance = random.Random(6)
        for i in range(24):
            t = i / 23
            z = 99 - 80 * t
            half = float(np.interp(z, (19, 40, 60, 70, 80, 92, 99), (60, 62, 68, 66, 48, 34, 30)))
            out = float(np.interp(z, (19, 40, 60, 74, 99), (6.4, 5.8, 5.2, 4.4, 3.0)))
            body = trunk if z > 58 else [(1.8, 0, 58, 14.8, 17.0), (2.6, 0, 40, 15.4, 18.4), (3.2, 0, 19, 16.0, 19.6)]
            line = []
            for j in range(33):
                u = -1 + j / 16
                x, y, zz = on_body(body, half * u, z, out + (0.9 * (1 - min(1, z / 62)) + 0.1) * (1 + math.sin(u * 8 + 0.8)))
                line.append((x, y, zz + (5.0 * chance.random() ** 2 if i == 23 else 0)))
            rows.append(line)
        burnt = lambda q: np.where((np.hypot(q[:, 1] - 5.5, q[:, 2] - 48) < 4.6) | (np.hypot(q[:, 1] + 7, q[:, 2] - 33) < 3.4) | (np.hypot(q[:, 1] + 4, q[:, 2] - 77) < 2.6), 1.0, 0.0)
        m.add(sheet(rows, lambda i, j: 1.3 + (0.7 if j in (0, 32) or i == 23 else 0)), "cured", bone=front, sub=1, share=1.5, pattern=burnt, second="SOOTS", detail=0.3, **hide_)
        for (x, y, z), r in (((21.2, 5.5, 48), 4.6), ((20.4, -7, 33), 3.4), ((24.6, -4, 77), 2.6)):
            # What was spilt is still at work
            put(m, [(x + 2.4, y + 1.0, z - r * 0.4), (x + 2.8, y + 0.6, z - r - 2), (x + 2.6, y + 0.3, z - r - 7)], [1.1, 0.8, 0.9], "vessel", front, count=7, sides=7, sub=1, colors="ACIDS", glow=0.24, share=0.5)
            for k in range(4):
                a = 1.7 * k + r
                m.add(ball(0.7, 0.7, 0.7, 8, 6), "vessel", (x + 2.6, y + r * 0.62 * math.cos(a), z + r * 0.62 * math.sin(a)), bone=front, sub=1, share=0.3, colors="ACIDS", glow=0.24)
        for side in (1, -1):
            line = [on_body(trunk, side * 29, 98.5, 2.4), (6.5, side * 9.4, 104), (-2, side * 11.0, 105.5), on_body(trunk, side * 150, 99, 2.2)]
            put(m, line, [1.9] * 3, "cured", spine, count=14, sides=6, flat=0.4, sub=0, **strapped)
            m.add(ball(1.2, 1.5, 1.5, 10, 6), "plate", on_body(trunk, side * 28, 97, 3.2), bone=spine, sub=1, share=0.5, colors="BRASSES", rust=0.15)
        ring = [on_body(trunk, a, 66 + 1.5 * math.sin(math.radians(a)) - 2.2 * math.cos(math.radians(a)), 3.2 + 3.2 * max(0.0, math.cos(math.radians(a))) ** 0.5) for a in range(0, 360, 15)]
        m.add(sheet([[(x * k, y * k, z + h) for x, y, z in [*ring, ring[0]]] for h, k in ((2.0, 0.985), (0.7, 1.02), (-0.7, 1.02), (-2.0, 0.985))], 1.1), "cured", bone=spine, sub=1, **strapped)
        # Across the chest: today's, yesterday's, and one that nobody should have opened
        sling = [on_body(trunk, a, z, 5.6) for a, z in ((62, 99), (38, 93), (12, 86.5), (-16, 80.5), (-44, 75.5), (-74, 72))]
        put(m, sling, [2.4] * 3, "cured", spine, count=26, sides=6, flat=0.4, sub=0, **strapped)
        line = path_points(sling, 21)
        for i, (k, colors) in enumerate(((3, "ACIDS"), (7, "CRIMSONS"), (11, "GASLIGHTS"), (15, "OCHRES"), (18, "VIOLETS"))):
            x, y, z = line[k]
            out = unit(np.array((x - 2, y, 0)))
            vial(m, tuple(np.array((x, y, z + 0.8)) + out * 2.2), (0.05, 0.25, 1), 1.55, spine, colors)
            put(m, [tuple(np.array((x, y, z)) + out * 1.2 + (0, 2.8, -0.6)), tuple(np.array((x, y, z)) + out * 4.8), tuple(np.array((x, y, z)) + out * 1.2 + (0, -2.8, 0.6))], [0.9] * 3, "cured", spine, count=8, sides=6, flat=0.5, sub=0, share=0.4, **strapped)
    # A ladle and a pair of tongs, and a book of recipes that bleeds
    swing_ = along(["hips", "ladle"], [70, 64])
    put(m, [(-4, 21.5, 67), (-4.5, 22.5, 54), (-4.5, 22.6, 44)], [0.9, 0.8, 0.9], "patina", swing_, count=9, sides=8, sub=1, green=0.3)
    m.add(ball(3.8, 3.8, 3.2, 14, 9), "patina", (-3.5, 23.2, 41), bone=swing_, sub=1, share=0.7, green=0.5)
    m.add(ball(3.0, 3.0, 1.2, 12, 7), "vessel", (-2.9, 23.8, 43.4), bone=swing_, sub=1, share=0.4, colors="ACIDS", glow=0.24)
    place = frame_at((1.5, -24.0, 58), (0.15, -1, 0.05), (0.05, 0, 1), 0.78)
    part = lambda size, at, paint, **more: m.add(moved(place, ([tuple(a + b for a, b in zip(v, at)) for v in box(*size, 0.12)[0]], box(*size, 0.12)[1])), paint, bone="hips", sub=0, **more)
    part((1.3, 13, 17), (2.6, 0, 0), "cured", bevel=0.4, **glove)
    part((1.3, 13, 17), (-2.6, 0, 0), "cured", bevel=0.4, **glove)
    part((4.4, 11.6, 15.6), (0, 0.4, 0), "bone", colors="IVORIES", bevel=0.3)
    part((6.4, 1.6, 17), (0, -6.4, 0), "cured", bevel=0.5, **glove)
    for y in (-3.4, 3.4):
        put(m, [place((3.6, y, 8)), place((3.8, y, 0)), place((3.6, y, -8))], [0.7] * 3, "patina", "hips", count=6, sides=6, sub=0, share=0.4)

    # Arms: shirt to the elbow, then gauntlets that were made for a bigger man or a worse accident
    for side, s in sides():
        f = mirrored(side)
        a, b = np.array(f(*m.joints["elbow"])), np.array(f(*m.joints["hand"]))
        way, long = unit(b - a), float(np.linalg.norm(b - a))
        with worn(m, DRESS):
            shape, path = tube([f(0.2, 11.5, 102), f(0.8, 18.5, 101), f(-1.0, 24, 90.5), tuple(a), tuple(a + way * 5)], [6.4, 7.6, 7.0, 6.6, 6.0], crumple([(0.80, 0.16, 1.2), (0.3, 0.14, 0.6)], 41 + side, 0.4, 3.2), rows=32, columns=22, thick=1.2)
            m.add(shape, "wool", bone=arm_bones(m, s), path=path, sub=1, **shirt)
        put(m, [f(0.2, 13, 101), f(-1, 23.5, 90), tuple(a), tuple(a + way * 12), tuple(a + way * long * 0.84)], [5.2, 4.6, 4.3, 3.9, 3.0], "living", arm_bones(m, s), count=18, sides=12, sub=1, fuse=f"arm_{s}", share=0.7, **skin)
        shape, path = tube([tuple(a + way * 3.5), tuple(a + way * 8), tuple(a + way * 15), tuple(a + way * (long - 1.5))], [8.4, 6.6, 5.4, 4.3], crumple([(0.55, 0.25, 0.7), (0.9, 0.1, 0.5)], 9, 0.25, 2.8), rows=22, columns=20, thick=1.4)
        m.add(shape, "cured", bone=f"fore_{s}", path=path, sub=1, share=1.0, **glove)
        rim(m, ring_on(tuple(a), tuple(b), 3.3 / long, 8.5, 16), 1.0, f"fore_{s}", "cured", closed=True, **hide_)
        strap(m, tuple(a + way * (long - 9)), tuple(a + way * (long - 6)), 0.5, 5.5, f"fore_{s}", side, 1.0)
    grip(m, -1, "cured", 1.16, tight=0.75, nails=False, **glove)
    reach(m, 1, "cured", (0.62, 0.10, -0.60), (0.7, 0, 0.7), 1.08, curl=0.5, nails=False, **glove)

    # The kettle: as much glass as a man can carry, and a head in it that still has an opinion
    hold = along(["body", "kettle"], [-14, -24], 0)
    c, r = np.array((-31.0, 0, 96.0)), 17.5
    brew = dict(colors="ACIDS", up=(0, 0, 1), level=float(c[2]) + 8.5, depth=26.0, glow=0.26)
    m.add(ball(r, r, r, 30, 20), "vessel", tuple(c), bone=hold, sub=1, share=2.0, **brew)
    # He leans against the glass from inside
    look = frame_at((-43.2, 1.0, 96.0), (-1, 0.06, 0.10), (0.10, 0.12, 1), 0.88)
    drowned = dict(colors="PICKLED", tint=(0.96, 1.06, 0.66))
    m.fine = {**getattr(m, "fine", {}), "guest": 0.6}
    line = lambda points, radii, **more: put(m, [look(p) for p in points], [v * look.size for v in radii], "living", hold, **{**dict(count=8, sides=9, sub=1, fuse="guest"), **drowned, **more})
    m.add(moved(look, ball(6.6, 8.6, 11.0, 18, 13)), "living", bone=hold, sub=1, fuse="guest", share=1.1, **drowned)
    line([(5.0, 0, 1.0), (8.0, 0, -2.0), (7.0, 0, -3.6)], [1.4, 2.0, 1.9])
    line([(5.6, -6.4, 2.4), (7.0, -3.0, 4.2), (6.4, 0, 2.6), (7.0, 3.0, 4.2), (5.6, 6.4, 2.4)], [1.0, 1.4, 1.1, 1.4, 1.0], count=14)
    line([(5.0, -3.4, -6.4), (6.8, 0, -5.0), (5.0, 3.4, -6.4), (5.8, 0, -8.2), (5.0, -3.4, -6.4)], [1.0, 1.1, 1.0, 1.1, 1.0], count=16)
    m.add(moved(look, ([(x + 6.2, y, z - 6.6) for x, y, z in ball(0.9, 2.4, 1.3, 12, 7)[0]], ball(0.9, 2.4, 1.3, 12, 7)[1])), "void", bone=hold, sub=1, share=0.4)
    for y, size in ((3.3, 2.1), (-3.3, 2.5)):
        m.add(moved(look, ([(x + 5.6, y + b, z + 1.2) for x, b, z in ball(size, size, size, 12, 9)[0]], ball(size, size, size, 12, 9)[1])), "white", bone=hold, sub=1, share=0.6)
        m.add(moved(look, ([(x + 5.6 + size * 0.86, y * 0.96 + b, z + 1.6) for x, b, z in ball(0.5, 0.95, 0.95, 10, 7)[0]], ball(0.5, 0.95, 0.95, 10, 7)[1])), "void", bone=hold, sub=1, share=0.4)
    for side in (1, -1):
        # And both his hands
        at = np.array((-45.0, side * 11.5, 91.0))
        out = unit(at - c)
        across = unit(np.cross((0, 0, 1.0), out))
        m.add(moved(frame_at(tuple(c + out * (r + 0.1)), tuple(out), (0, 0, 1), 1.0), ball(0.9, 2.9, 3.1, 12, 8)), "living", bone=hold, sub=1, fuse="guest", share=0.6, **drowned)
        for k in range(5):
            go = unit(np.array((0, 0, 1.0)) * (1.0 if k < 4 else 0.2) + across * (0.32 * (k - 1.5) if k < 4 else -side * 1.1))
            tip = c + unit(out * r + go * 7.0) * (r + 0.25)
            mid = c + unit(out * r + go * 4.0) * (r + 0.5)
            put(m, [tuple(c + unit(out * r + go * 2.0) * (r + 0.3)), tuple(mid), tuple(tip)], [1.0, 0.95, 1.05], "living", hold, count=6, sides=8, sub=1, fuse="guest", share=0.5, **drowned)
    # Hoops, a neck, a cork, and the pipe that goes to work
    copper = dict(green=0.9)
    for z, out in ((-11.5, 0.5), (11.0, 0.5)):
        q = math.sqrt(r * r - z * z) + out
        m.add(sheet([[(c[0] + (q + k) * math.cos(a), c[1] + (q + k) * math.sin(a), c[2] + z + h) for a in (math.tau * i / 36 for i in range(36))] + [(c[0] + q + k, c[1], c[2] + z + h)] for h, k in ((1.5, -0.9 if z > 0 else 0.5), (0.5, 0.15), (-0.5, 0.15), (-1.5, 0.5 if z > 0 else -0.9))], 1.1), "patina", bone=hold, sub=1, share=0.9, **copper)
    for a in (40, 140, 220, 320):
        k, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        arc = [(c[0] + (r + 0.7) * math.cos(t) * k, c[1] + (r + 0.7) * math.cos(t) * v, c[2] + (r + 0.7) * math.sin(t)) for t in (math.radians(d) for d in range(-78, 79, 13))]
        put(m, arc, [1.35] * 3, "patina", hold, count=22, sides=6, flat=0.45, sub=0, share=0.8, **copper)
    m.add(([(x + c[0], y + c[1], z + c[2] + r - 2.2) for x, y, z in lathe([(0, 0), (7.5, 0), (7.8, 1.4), (5.0, 2.6), (4.2, 5.0), (4.3, 7.4), (5.4, 8.0), (5.4, 9.4), (0, 9.6)], 20)[0]], lathe([(0, 0), (7.5, 0), (7.8, 1.4), (5.0, 2.6), (4.2, 5.0), (4.3, 7.4), (5.4, 8.0), (5.4, 9.4), (0, 9.6)], 20)[1]), "patina", bone=hold, sub=1, share=0.9, **copper)
    rise = c + (0, 0, r + 6)
    # The worm turns beside his right ear and ends in a tap
    coil = [tuple(rise), tuple(rise + (0, 0, 6)), tuple(rise + (4, -4, 10))]
    for i in range(1, 25):
        a = math.tau * i / 8
        coil.append((-22.0 + 5.0 * math.cos(a), -15.5 + 5.0 * math.sin(a), rise[2] + 9.5 - 1.05 * i))
    coil += [(-15, -17, 101), (-6, -20, 105.5), (3, -21.0, 105), (9.5, -21.5, 101.5)]
    top = yoke(13, 24, 0.35)
    pipe(m, coil, 1.5, lambda p: hold(p) if p[0] < -15 else top(p), 110, share=1.6)
    put(m, [(9.5, -21.5, 102.5), (11.8, -21.8, 99.5), (11.8, -21.9, 97)], [2.1, 1.9, 1.5], "plate", top, count=7, sides=10, sub=1, colors="BRASSES", rust=0.1)
    put(m, [(10, -21.5, 103.5), (10.2, -21.5, 106.5)], [0.7, 0.7], "plate", top, count=3, sides=7, sub=0, colors="BRASSES", rust=0.1, share=0.4)
    put(m, [(10.2, -24.0, 106.8), (10.2, -19.0, 106.8)], [0.9, 0.9], "plate", top, count=4, sides=7, sub=0, colors="BRASSES", rust=0.1, share=0.5)
    m.add(ball(0.9, 0.9, 1.4, 9, 7), "vessel", (11.8, -21.9, 94.6), bone=top, sub=1, colors="ACIDS", glow=0.3, share=0.4)
    # It has to be kept warm
    base = c - (0, 0, r + 7.5)
    m.add(([(x + base[0], y + base[1], z + base[2]) for x, y, z in lathe([(0, 0), (6.4, 0), (6.8, 1.6), (5.2, 3.4), (2.6, 4.2), (2.2, 5.6), (0, 5.8)], 18)[0]], lathe([(0, 0), (6.4, 0), (6.8, 1.6), (5.2, 3.4), (2.6, 4.2), (2.2, 5.6), (0, 5.8)], 18)[1]), "plate", bone=hold, sub=1, share=0.7, colors="BRASSES", rust=0.25)
    for k in range(5):
        a, tall = math.tau * k / 5, 4.6 if k else 6.0
        x, y = base[0] + 1.9 * math.cos(a), base[1] + 1.9 * math.sin(a)
        put(m, [(x, y, base[2] + 5.2), (x * 1.0 + 0.5 * math.cos(a), y + 0.5 * math.sin(a), base[2] + 7.0), (x + 1.6 * math.cos(a), y + 1.6 * math.sin(a), base[2] + 5.4 + tall)], [0.7, 1.4, 0.1], "eye", hold, count=6, sides=7, sub=1, color=FLAME, glow=0.9, share=0.4)
    for side in (1, -1):
        # A frame of wood on his shoulders
        put(m, [(-15.5, side * 9, 110), (-16.5, side * 9.5, 92), (-17, side * 9.5, 70)], [1.9, 1.9, 2.0], "wood", hold, count=10, sides=8, sub=1, tint=(0.8, 0.64, 0.54))
        put(m, [(-17, side * 9.5, 71), (-30, side * 7.0, 72.5), (-41, side * 5.0, 73.0)], [1.9, 1.8, 1.6], "wood", hold, count=8, sides=8, sub=1, tint=(0.8, 0.64, 0.54))
        line = [(-15.5, side * 10, 106), (-6, side * 13.5, 108.0), (5, side * 13.5, 104.5), on_body(trunk, side * 52, 96, 2.6), on_body(trunk, side * 66, 86, 2.6), on_body(trunk, side * 106, 76, 2.6), (-15.5, side * 11, 74)]
        with worn(m, DRESS):
            put(m, line, [1.9] * 3, "cured", spine, count=30, sides=6, flat=0.45, sub=0, **strapped)
    for z in (106, 84, 72):
        put(m, [(-16, -12.5, z), (-16.8, 0, z + 0.5), (-16, 12.5, z)], [1.6, 1.8, 1.6], "wood", hold, count=8, sides=8, sub=1, tint=(0.8, 0.64, 0.54), share=0.7)
    for side in (1, -1):
        put(m, [(-13.4, side * 7.4, 107.5), (-18.8, side * 11.4, 104.5), (-13.4, side * 11.4, 105.5), (-18.8, side * 7.4, 107), (-13.4, side * 7.4, 107.5)], [0.75] * 3, "rope", hold, count=18, sides=6, sub=0, thick=0.75, share=0.4)

    # The head: no hair on top since the phosphorus, and a smile since the mercury
    place = frame_at((1.6, 0, 120.0), (1, 0, -0.02), (0.02, 0, 1), 0.98)
    look = dict(**skin, rosy=[(place((12, 0, -6.5)), 4.2, 0.95), (place((8, 5.5, -4.8)), 3.4, 0.5), (place((8, -5.5, -4.8)), 3.4, 0.5), (place((-1, 8.5, -1)), 4, 0.5), (place((-1, -8.5, -1)), 4, 0.5)])
    face(m, place, nose=0.25, heavy=1.05, eyes=(0.9, 1.0, 0.6), glow=0.2, scowl=-0.4, **look)
    put(m, [(-1, 0, 103), (0.4, 0, 108), (1.4, 0, 113)], [7.8, 7.2, 6.8], "living", along(["body", "head"], [104, 111]), count=6, sides=12, fuse="head", sub=1, **look)
    put(m, [place((11.0, 0, -4.4)), place((14.2, 0.5, -6.4)), place((13.6, 0.5, -7.8))], [1.5, 2.3, 1.6], "living", "head", count=7, sides=10, fuse="head", sub=1, **look)
    for side in (1, -1):
        put(m, [place((8.6, side * 2.0, -12.4)), place((7.6, side * 5.2, -11.2)), place((3.0, side * 7.0, -9.0))], [2.4, 2.9, 2.2], "living", "head", count=8, sides=10, fuse="head", sub=1, **look)
    # Teeth, all of them his, not all of them at home
    grin = lambda u, z: place((11.1 - 3.6 * abs(u) ** 2.1, 4.9 * u, z + 1.9 * abs(u) ** 1.8))
    put(m, [grin(u, -9.2) for u in (-1, -0.6, 0, 0.6, 1)], [0.5, 1.35, 1.6, 1.35, 0.5], "void", "head", count=16, sides=8, sub=0, dull=1, share=0.6)
    for row, z in enumerate((-8.3, -10.2)):
        for k in range(7):
            if (row, k) in ((0, 2), (1, 4), (1, 5)):
                continue
            u = -0.72 + 0.24 * k
            x, y, zz = grin(u, z)
            m.add(box(0.9, 1.05, 1.5, 0.25), "bone", (x + 0.75, y, zz), (0, 0, 20 * u), bone="head", sub=1, share=0.3, colors="OCHRES" if (k + row) % 4 == 0 else "IVORIES")
    for u_z, r_ in ((-7.3, 0.55), (-11.3, 0.7)):
        put(m, [grin(u, u_z) for u in (-1.08, -0.6, 0, 0.6, 1.08)], [0.3, r_, r_ * 1.15, r_, 0.3], "living", "head", count=16, sides=7, sub=1, fuse="head", **look)
    # Goggles as thick as the bottoms of bottles, because that is what they are
    for side in (1, -1):
        out = unit(np.array((0.96, 0.20 * side, 0.04)))
        lens = frame_at(place((8.6, 3.9 * side, -1.3)), tuple(out), (0, 0, 1), 1.0)
        big = 4.3 if side > 0 else 3.9
        m.add(moved(lens, ([(z - 1.0, x, y) for x, y, z in lathe([(0, 0), (big, 0), (big * 1.04, 1.0), (big, 3.6), (big * 0.78, 4.0), (big * 0.74, 2.6), (0, 2.6)], 22)[0]], lathe([(0, 0), (big, 0), (big * 1.04, 1.0), (big, 3.6), (big * 0.78, 4.0), (big * 0.74, 2.6), (0, 2.6)], 22)[1])), "patina", bone="head", sub=1, share=1.0, green=0.35)
        m.add(moved(lens, ([(x + 1.9, y, z) for x, y, z in ball(1.3, big * 0.78, big * 0.78, 18, 10)[0]], ball(1.3, big * 0.78, big * 0.78, 18, 10)[1])), "eye", bone="head", sub=1, share=1.0, color=ACID, glow=0.95)
        m.add(moved(lens, ([(x + 3.0, y - 0.9 * side, z - 0.4) for x, y, z in ball(0.45, 0.85, 0.85, 10, 7)[0]], ball(0.45, 0.85, 0.85, 10, 7)[1])), "void", bone="head", sub=1, share=0.4)
        for k in range(6):
            a = math.tau * k / 6
            m.add(ball(0.45, 0.45, 0.45, 7, 5), "plate", lens((2.8, big * 0.9 * math.cos(a), big * 0.9 * math.sin(a))), bone="head", sub=0, share=0.25, colors="BRASSES", rust=0.05)
    put(m, [place((10.6, 1.4, -1.0)), place((11.4, 0, -0.6)), place((10.6, -1.4, -1.0))], [0.8] * 3, "patina", "head", count=6, sides=7, sub=0, share=0.4)
    band_ = [place((9.6 * math.cos(a) - 1.2, 8.6 * math.sin(a), -1.0 + 1.6 * (1 - math.cos(a)))) for a in (math.radians(d) for d in range(44, 318, 21))]
    put(m, band_, [1.5] * 3, "cured", "head", count=34, sides=6, flat=0.45, sub=0, **strapped)
    # What the fire left him stands out on both sides and will not lie down
    white_ = dict(colors="SILKS", tint=(0.92, 0.92, 0.84))
    chance = random.Random(12)
    for side in (1, -1):
        for k in range(15):
            row, col = divmod(k, 5)
            x, z = 2.4 - 2.3 * col, 1.4 - 2.6 * row
            root = place((x, side * (7.6 - 0.16 * col ** 2), z))
            go = np.array((-0.30 - 0.12 * col + chance.uniform(-0.15, 0.15), side * 1.0, 0.62 - 0.42 * row + chance.uniform(-0.15, 0.15)))
            long = (12.5 - 1.6 * row) * chance.uniform(0.8, 1.15)
            p = np.array(root)
            lock(m, [tuple(p), tuple(p + go * long * 0.4), tuple(p + go * long * 0.75 + (0, 0, 1.2)), tuple(p + go * long + (-0.6, 0, 3.4))], 2.0, "locks", "head", 300 + k + 20 * side, 0.9, 0.7, **white_)
    for k in range(4):
        lock(m, [place((1.0 - 3 * k, 0.6 * (-1) ** k, 11.0 - 0.5 * k)), place((0.0 - 3 * k, 1.2 * (-1) ** k, 15.5)), place((-3.0 - 3 * k, 2.4 * (-1) ** k, 17.5 + k % 2))], 0.55, "locks", "head", 340 + k, 0.9, 0.7, share=0.4, **white_)
    with worn(m, HEADGEAR):
        # A funnel. It keeps the thoughts from splashing.
        tip = frame_at(place((-2.0, 0, 7.6)), (1, 0.06, 0.16), (-0.16, 0.16, 1), 1.0)
        cone_ = [(13.6, -0.6), (14.2, 0.0), (13.8, 1.0), (12.4, 2.4), (9.4, 6.6), (6.2, 11.4), (3.4, 15.6), (2.5, 17.6), (2.3, 21.0), (2.1, 25.0), (1.8, 28.0), (1.2, 28.0), (1.2, 17.0), (5.0, 11.0), (11.8, 1.6), (12.6, 0.0)]
        grid = [[tip((q * (1 + 0.05 * math.sin(3 * a + z * 0.3)) * math.cos(a), q * math.sin(a), z + 0.5 * math.sin(2 * a) * (q > 9))) for a in (math.tau * i / 30 for i in range(30))] for q, z in cone_[:11]]
        m.add(sheet([[*row, row[0]] for row in grid], 1.1), "patina", bone="head", sub=1, share=1.7, green=0.7, tint=(1.25, 1.16, 1.1))
        rim(m, [tip((14.1 * math.cos(a), 14.1 * math.sin(a), 0.0 + 0.5 * math.sin(2 * a))) for a in (math.tau * i / 28 for i in range(28))], 0.9, "head", "patina", closed=True, green=0.4)
        rim(m, [tip((3.3 * math.cos(a), 3.3 * math.sin(a), 16.0)) for a in (math.tau * i / 14 for i in range(14))], 0.8, "head", "patina", closed=True, green=0.4)
        put(m, [tip((12.0, 3, 1.6)), tip((16.0, 5.4, 2.6)), tip((14.6, 7.0, -0.4)), tip((11.6, 7.4, 1.8))], [0.85] * 3, "patina", "head", count=12, sides=7, sub=0, green=0.5, share=0.5)
        # Something has boiled over in it
        for a, long in ((0.55, 4), (-1.2, 0.5), (2.6, 3), (-2.5, 0)):
            k, v = math.cos(a), math.sin(a)
            put(m, [tip((3.0 * k, 3.0 * v, 16.6)), tip((5.2 * k, 5.2 * v, 13.6)), tip((8.0 * k, 8.0 * v, 9.6)), tip(((8.0 + 0.45 * long) * k, (8.0 + 0.45 * long) * v, 9.6 - 0.62 * long))], [1.7, 1.5, 0.9, 1.7], "vessel", "head", count=12, sides=9, sub=1, colors="ACIDS", glow=0.24, share=0.5)
        m.add(ball(2.4, 2.4, 1.6, 12, 8), "vessel", tip((0, 0, 28.2)), bone="head", sub=1, colors="ACIDS", glow=0.3, share=0.5)
        for side in (1, -1):
            put(m, [tip((3, side * 13.2, 0)), place((4.0, side * 8.6, -3.5)), place((6.0, side * 5.6, -12.6)), place((7.2, side * 0.6, -15.0))], [0.5] * 3, "rope", "head", count=14, sides=6, sub=0, thick=0.55, share=0.5)
        put(m, [place((7.4, -0.6, -14.8)), (11.5, -6, 102), (11.8, -7, 96)], [0.5, 0.5, 0.5], "rope", "head", count=8, sides=6, sub=0, thick=0.55, share=0.35)

    m.blood((20, 8, 66), 9, 0.7)
    m.blood((19, -10, 42), 12, 0.8)
    m.blood((15, 36, 56), 7, 0.6)
    m.blood((14, -36, 57), 7, 0.6)
    m.blood((6, 12, 28), 10, 0.6)
    m.mud = 11
