"""The Ranger, one of the eight the player can be. Made like the four of heroes.py and with their means."""

import math
import random

import numpy as np

from acting import unit
from anatomy import DRESS, HEADGEAR, arm_bones, cowl, crumple, drape, face, grip, lerp, lock, sheet, skirt_bones, tube, worn
from brood import frame_at, moved, on_body, put
from figures import along, loft, share, smooth_step
from heroes import AMBER, high_boot, little_skull, looked_at, mirrored, ring_on, sides, skeleton, strap, trousers, wraps
from oathbound import rim, rivets
from rpg_mesh import ball, box
from sculpted import path_points

# Width of a feather along its length, from the root to the tip
VANE = ((0, 0.16, 0.30, 0.62, 0.84, 0.95, 1.0), (0.22, 0.66, 0.90, 1.0, 0.86, 0.52, 0.10))


def feather(m, root, way, out, long, wide, bone, droop=0.16, curl=0.22, rows=9, columns=5, twist=0.0, thick=0.5, paint="quill", **look):
    """One feather. way: where it points, out: where its upper side looks. droop: how far the tip bends away from out, as a share of the length."""
    root, way = np.array(root, float), unit(np.array(way, float))
    out = unit(np.array(out, float) - way * (way @ np.array(out, float)))
    side = np.cross(out, way)
    side, out = side * math.cos(twist) + out * math.sin(twist), out * math.cos(twist) - side * math.sin(twist)
    middle = lambda t: root + way * long * t + out * long * droop * (0.9 * t - 1.5 * t * t)
    grid = []
    for i in range(rows):
        t = i / (rows - 1)
        half = wide / 2 * float(np.interp(t, *VANE))
        grid.append([tuple(middle(t) + side * u * half - out * curl * u * u * half) for u in np.linspace(-1, 1, columns)])
    m.add(sheet(grid, thick), paint, bone=bone, path=[tuple(middle(t)) for t in (0, 0.25, 0.5, 0.75, 1)], **{**dict(sub=1, share=0.55), **look})


def plumage(m, sections, layers, bone, seed, lean=0.10, **look):
    """Feathers in rows around a body, each row over the one below. layers are (height, first angle, last angle, number, length, width, how far they stand out, look)."""
    chance = random.Random(seed)
    for z, start, end, count, long, wide, off, more in layers:
        for i in range(count):
            a = start + (end - start) * (i + 0.5) / count + chance.uniform(-1.5, 1.5)
            p = np.array(on_body(sections, a, z + chance.uniform(-1, 1), off))
            q = np.array(on_body(sections, a, z - long, off))
            around = np.array((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0.0))
            away = np.array((math.cos(math.radians(a)), math.sin(math.radians(a)), 0.25))
            way = unit(q - p) + around * chance.uniform(-lean, lean) + away * 0.03
            shade = chance.uniform(0.86, 1.12)
            feather(m, tuple(p), tuple(way), tuple(away), long * chance.uniform(0.90, 1.10), wide, bone, twist=chance.uniform(-0.14, 0.14), **{**look, **more, "phase": chance.uniform(-0.35, 0.35), "tint": tuple(shade * c for c in more.get("tint", (1, 1, 1)))})


def ranger(m):
    """A poacher. The owl was the better hunter, so he waited until it slept, and now he wears it. It has not forgiven him, and it never closes its eyes."""
    skeleton(m, hip=(0, 7.8, 73), knee=(3.5, 9.2, 41.5), ankle=(-1, 10, 8), shoulder=(0, 15, 111), elbow=(-3.5, 23.5, 88), hand=(13, 29.5, 65.5), neck=117)
    looked_at(m)
    for name, at, parent in (("cloak1", (-15, 0, 104), "body"), ("cloak2", (-20, 0, 74), "cloak1"), ("tail1", (-9, 0, 77), "hips"), ("tail2", (-14, 0, 52), "tail1"), ("hare1", (-3, -15, 75), "hips"), ("hare2", (-4, -18, 56), "hare1")):
        m.bone(name, at, parent)
    m.chain(["cloak1", "cloak2"], (-26, 0, 36), 0.22, 0.9, behind=5)
    m.chain(["tail1", "tail2"], (-18, 0, 28), 0.25, 0.9, behind=5)
    m.chain(["hare1", "hare2"], (-4, -19, 38), 0.18, 0.6)
    loden, bracken = dict(colors="LODENS", tint=(0.76, 0.72, 0.68)), dict(colors="LEATHERS", tint=(0.84, 0.70, 0.56))
    strapped = dict(colors="STRAPS", tint=(0.72, 0.62, 0.54))

    for side, s in sides():
        f = mirrored(side)
        trousers(m, side, "wool", (7.8, 6.5, 4.9, 4.8), 24, 14 + side, 0.9, colors="PELTS", tint=(0.86, 0.80, 0.72))
        high_boot(m, side, 32, 0.92, 5.2, tint=(0.80, 0.68, 0.58), straps=2, seed=17 + side, mouth=1.12)
        wraps(m, f(1.6, 9.4, 27), f(-0.9, 9.9, 12), 5.7, 4.5, 4.5, f"shin_{s}", 0.75, colors="HEMPS", tint=(0.84, 0.80, 0.62), flat=0.55)
        # Straw and leaves, against the cold and against being heard
        for i in range(7):
            a = math.tau * i / 7 + 0.3 * side
            feather(m, f(2.8 + 5.4 * math.cos(a), 9.3 + 5.4 * math.sin(a), 30.5), (0.45 * math.cos(a), 0.45 * math.sin(a), 1), (math.cos(a), math.sin(a), 0), 6.5 + 1.8 * (i % 3), 2.2, f"shin_{s}", paint="cured", rows=6, columns=3, colors="OCHRES", tint=(0.66, 0.62, 0.5), share=0.35)
        m.add(ball(3.0, 4.2, 5.2, 16, 11), "cured", f(7.0, 9.3, 42), bone=f"shin_{s}", sub=1, **bracken)

    # A thin man in a loden coat that was made for a fat one
    spine = along(["hips", "body"], [69, 85])
    trunk = [(0, 0, 63, 8.8, 11.2), (0, 0, 72, 9.4, 11.8), (0.3, 0, 82, 8.2, 10.2), (0.5, 0, 93, 9.6, 12.2), (0.3, 0, 102, 10.0, 13.6), (-1, 0, 109, 8.2, 12.2), (-1, 0, 114, 5.6, 6.4), (-0.5, 0, 118, 0, 0)]
    m.add(loft(trunk, 22), "wool", bone=spine, sub=2, share=0.6, colors="HEMPS", tint=(0.66, 0.58, 0.48))
    with worn(m, DRESS):
        m.add(drape([(-0.6, 8.0, 10.6, 114), (0, 11.0, 14.6, 108), (0.5, 12.0, 15.2, 99), (0.5, 11.0, 13.4, 89), (0.2, 10.2, 12.2, 80)], 15, 9, 0.9, 64, 14, math.radians(13), math.radians(347), gathers=22, gather=0.5, early=0.4), "wool", bone=spine, sub=1, share=0.9, **loden)
        for z in (104, 97.5, 91, 84.5):
            # Toggles of bone and the loops that they go through
            x, _, zz = on_body([(0, 0, 80, 11.0, 13), (0, 0, 100, 13.0, 15), (0, 0, 110, 11.2, 14)], 0, z)
            put(m, [(x, -2.6, zz + 0.4), (x + 0.9, 0, zz), (x, 2.6, zz - 0.4)], [0.55, 0.9, 0.55], "bone", spine, count=6, sides=7, sub=0, share=0.45, colors="IVORIES")
            put(m, [(x - 1.0, -4.6, zz), (x + 0.3, 0, zz + 0.9), (x - 1.0, 4.6, zz)], [0.4] * 3, "rope", spine, count=8, sides=5, sub=0, thick=0.5, share=0.35)
        tails, legs = along(["hips", "tail1", "tail2"], [78, 62, 40]), skirt_bones(m.joints)
        def hem(p):
            back = 0.5 * smooth_step(0, -9, p[0])
            return share(*[(b, w * (1 - back)) for b, w in legs(p)], *[(b, w * back) for b, w in tails(p)])
        m.add(drape([(0.1, 10.4, 12.4, 80), (-0.2, 12.6, 15.0, 68), (-1.2, 14.8, 17.2, 52), (-3.0, 17.0, 19.2, 33)], 17, 9, 2.6, 70, 16, math.radians(26), math.radians(334), gathers=22, gather=0.6, tear=10, thick=1.3), "wool", bone=hem, sub=1, share=1.1, fade=(56, 24), **loden)
        for dz, lean, out in ((78, 1.6, 2.6), (73.5, -3.0, 3.8)):
            ring = [on_body(trunk, a, dz + lean * math.sin(math.radians(a)), 0) for a in range(0, 361, 15)]
            m.add(sheet([[(x + (out + k) * math.cos(math.radians(i * 15)), y + (out + k) * math.sin(math.radians(i * 15)), z + h) for i, (x, y, z) in enumerate(ring)] for h, k in ((1.6, -0.2), (0.5, 0.2), (-0.5, 0.2), (-1.6, -0.2))], 1.0), "cured", bone="hips", sub=1, **strapped)
        m.add(moved(frame_at((13.0, 0.5, 78), (1, 0, 0), (0, 0, 1), 1.0), box(1.2, 5.4, 5.0, 0.3)), "plate", bone="hips", sub=0, bevel=0.4, colors="BRASSES", rust=0.15)
        m.add(moved(frame_at((13.7, 0.5, 78), (1, 0, 0), (0, 0, 1), 1.0), box(1.0, 3.0, 2.6, 0.3)), "void", bone="hips", sub=0, share=0.3)
        for a in (-34, 30):
            x, y, z = on_body(trunk, a, 70, 5.2)
            m.add(box(4.6, 6.4, 7.2, 0.35), "cured", (x, y, z), (0, 0, a), bone="hips", sub=1, share=0.8, **strapped)
            m.add(box(5.0, 6.8, 2.6, 0.35), "cured", (x, y, z + 2.6), (0, 0, a), bone="hips", sub=1, share=0.6, **bracken)
        # The strap of the quiver
        line = [on_body(trunk, a, z, 3.6) for a, z in ((-128, 88), (-92, 84), (-52, 88), (-16, 95), (20, 102), (48, 107.5))]
        put(m, [*line, (-1, 11.0, 114.6)], [1.9] * 3, "cured", spine, count=26, sides=6, flat=0.4, sub=0, **strapped)

    # What he lives from: a trap on the left, and the last one that stepped into it on the right
    place = frame_at((1.5, 17.8, 66), (0.10, 1, 0.16), (0, 0, 1), 1.0)
    iron = dict(colors="IRONS", rust=0.9)
    for way in (1, -1):
        arc = [place((0.8 * way, 8.2 * math.cos(a), way * 0.8 + way * 8.0 * math.sin(a))) for a in (math.pi * k / 10 for k in range(11))]
        put(m, arc, [1.0] * 3, "plate", "hips", count=20, sides=7, sub=0, **iron)
        for k in range(1, 10, 2 if way < 0 else 1):
            a = math.pi * k / 10
            x, z = 8.2 * math.cos(a), way * 0.8 + way * 8.0 * math.sin(a)
            put(m, [place((0.8 * way, x, z)), place((1.0 * way, x * 0.86, z * 0.84)), place((1.4 * way, x * 0.66, z * 0.64))], [0.95, 0.7, 0.06], "plate", "hips", count=4, sides=5, sub=0, share=0.5, colors="STEELS", rust=0.3)
    m.add(moved(place, ball(1.0, 3.2, 3.2, 12, 7)), "plate", bone="hips", sub=1, share=0.6, **iron)
    put(m, [place((0, -8, 0)), place((1.5, -9.5, 0)), place((0, -8.2, 4)), place((-1, -4, 11))], [0.7] * 3, "plate", "hips", count=10, sides=6, sub=0, share=0.5, **iron)
    hang = along(["hips", "hare1", "hare2"], [77, 69, 53])
    fur = dict(colors="PELTS", tint=(1.18, 1.08, 1.0), fuse="hare", sub=1)
    m.fine = {**getattr(m, "fine", {}), "hare": 0.7}
    put(m, [(-3, -15.5, 76), (-3.6, -17.4, 70), (-3.6, -18.6, 63), (-3.0, -18.8, 55), (-2.6, -18.4, 50)], [1.3, 3.0, 3.9, 3.7, 2.4], "locks", hang, count=14, sides=11, **fur)
    m.add(ball(3.2, 2.7, 3.4, 12, 9), "locks", (-1.8, -18.6, 46.2), (0, 30, 0), bone=hang, **fur)
    for y, x in ((-17.2, -3.4), (-20.2, -4.2)):
        put(m, [(-3.0, y, 45), (x, y - 0.3, 39), (x + 1.0, y - 0.6, 31.5)], [1.0, 1.5, 0.5], "locks", hang, count=8, sides=8, flat=0.45, **fur)
        put(m, [(-1.5, y, 57), (1.6, y, 53), (3.6, y, 48.5)], [1.1, 0.9, 0.7], "locks", hang, count=6, sides=7, **fur)
    m.add(ball(0.9, 0.5, 0.9, 8, 6), "white", (0.4, -21.0, 45.6), bone=hang, sub=1, share=0.4)
    put(m, [(-3.6, -15, 78), (-3.2, -16, 74.5), (-4.6, -17.6, 73)], [0.55] * 3, "rope", hang, count=6, sides=6, sub=0, thick=0.6, share=0.4)

    for side, s in sides():
        f = mirrored(side)
        a, b = np.array(f(*m.joints["elbow"])), np.array(f(*m.joints["hand"]))
        way = unit(b - a)
        with worn(m, DRESS):
            shape, path = tube([f(-0.8, 9.5, 111.5), f(-0.2, 15, 110.5), f(-1.8, 19.4, 99), tuple(a), tuple(a + way * 10)], [5.0, 5.9, 5.2, 4.8, 5.4], crumple([(0.72, 0.14, 1.0), (0.25, 0.12, 0.5)], 31 + side, 0.35, 3.0), rows=34, columns=20, thick=1.2)
            m.add(shape, "wool", bone=arm_bones(m, s), path=path, sub=1, **loden)
            rim(m, ring_on(tuple(a), tuple(b), 0.36, 5.7, 14), 1.0, f"fore_{s}", "wool", closed=True, colors="HEMPS", tint=(0.8, 0.74, 0.6))
        shape, path = tube([tuple(a - way * 3), tuple(a + way * 10), tuple(a + way * 23)], [3.9, 3.5, 2.7], crumple([(0.2, 0.2, 0.3)], 6, 0.2, 2.4), rows=16, columns=16)
        m.add(shape, "wool", bone=f"fore_{s}", path=path, sub=1, share=0.5, colors="HEMPS", tint=(0.66, 0.58, 0.48))
        grip(m, side, "living", 1.02, tight=0.75, colors="SKINS", tint=(0.90, 0.84, 0.80), rosy=[(f(15, 33, 66), 6.0, 0.3)])
        wraps(m, f(12.8, 29.2, 70.5), f(13.1, 31.0, 65.5), 3.5, 4.1, 2.2, f"fist_{s}", 0.65, colors="STRAPS", tint=(0.8, 0.66, 0.56), flat=0.5)
    # The arm with the bow has a plate of horn where the string would take the skin off, and it did once
    a, b = np.array(mirrored(-1)(*m.joints["elbow"])), np.array(mirrored(-1)(*m.joints["hand"]))
    way = unit(b - a)
    put(m, [tuple(a + way * 11.5), tuple(a + way * 16), tuple(a + way * 22.5)], [4.9, 4.7, 3.7], "cured", "fore_r", count=9, sides=16, sub=1, **bracken)
    for t in (13, 17, 21):
        strap(m, tuple(a + way * (t - 1)), tuple(a + way * (t + 1)), 0.5, float(np.interp(t, [11, 16, 22], [5.3, 5.1, 4.2])), "fore_r", -1, 0.7, tint=(0.66, 0.56, 0.5))

    # The quiver is a dead man's boot
    top, low = np.array((-20.5, 9.5, 117.0)), np.array((-21.0, -7.5, 83.0))
    down = unit(low - top)
    shape, path = tube([tuple(top), tuple(lerp(top, low, 0.5)), tuple(lerp(top, low, 0.86))], [6.0, 5.1, 4.8], crumple([(0.72, 0.16, 1.0), (0.2, 0.1, 0.3)], 8, 0.25, 2.8), rows=26, columns=18, thick=1.3)
    m.add(shape, "cured", bone="body", path=path, sub=1, colors="LEATHERS", tint=(0.74, 0.56, 0.46))
    sole_at = lerp(top, low, 0.90)
    put(m, [tuple(np.array(sole_at) + (1.5, 0, 1.5)), tuple(np.array(sole_at) + (-2, -1, -2.5)), tuple(np.array(sole_at) + (-9, -1.5, -3.5)), tuple(np.array(sole_at) + (-13.5, -1.5, -2.0))], [4.6, 4.8, 4.2, 2.8], "cured", "body", count=12, sides=11, sub=1, fuse="bootleg", colors="LEATHERS", tint=(0.74, 0.56, 0.46))
    for k in range(4):
        # And he has not moved out completely: toes
        put(m, [tuple(np.array(sole_at) + (-13.0, -4.0 + 1.9 * k, -2.0)), tuple(np.array(sole_at) + (-16.0 + 0.5 * abs(k - 1), -4.2 + 2.0 * k, -1.2))], [1.2, 1.05 - 0.1 * k], "living", "body", count=5, sides=8, sub=1, colors="LIVID", share=0.5)
    rim(m, ring_on(tuple(top), tuple(low), 0.03, 6.5, 16), 1.1, "body", "cured", closed=True, **strapped)
    for t in (0.34, 0.62):
        strap(m, tuple(lerp(top, low, t - 0.03)), tuple(lerp(top, low, t + 0.03)), 0.5, 5.9 - 0.9 * t, "body", 1, 0.9, buckle=False)
    chance = random.Random(5)
    for i in range(9):
        a, r = math.tau * i / 8, 3.6 if i < 8 else 0
        start = top + np.array((r * math.cos(a), r * math.sin(a), 0))
        go = unit(-down + np.array((0.10 * math.cos(a) - 0.06, 0.13 * math.sin(a), 0)))
        long = chance.uniform(15, 23)
        end = start + go * long
        put(m, [tuple(start - go * 4), tuple(end)], [0.55, 0.5], "wood", "body", count=4, sides=6, sub=0, share=0.4, colors="HEMPS")
        cut = ("LODENS", "CRIMSONS", "DOWNS")[i % 3]
        for k in range(3):
            c = math.tau * k / 3 + i
            x, y = unit(np.cross(go, (0.0, 0.3, 1.0))), None
            y = np.cross(go, x)
            v = x * math.cos(c) + y * math.sin(c)
            m.add(sheet([[tuple(end - go * d + v * w) for d in (0.5, 4.0, 10.5)] for w in (0.3, 1.9, 3.5)], 0.4), "quill", bone="body", path=[tuple(end - go * 9), tuple(end)], sub=0, colors=cut, barred=0.4, tint=(1.25, 1.25, 1.2), share=0.45)

    # The cloak: both its wings, over both his shoulders
    wings = [(-1, 0, 118.5, 8.6, 9.6), (-1.4, 0, 114, 13.4, 19.6), (-2, 0, 107, 16.2, 24.2), (-3, 0, 97, 17.8, 26.2), (-4, 0, 84, 19.4, 27.2), (-5.5, 0, 64, 22.4, 29.4), (-7.5, 0, 42, 26.0, 31.5), (-9, 0, 20, 29.0, 33.5)]
    behind = along(["body", "cloak1", "cloak2"], [108, 92, 62])
    def wing(p):
        """Like wings they open when the arms go up, and the back of it swings."""
        arm = 0.62 * smooth_step(11, 25, abs(p[1])) * smooth_step(-19, -7, p[0])
        return share((("arm_l" if p[1] > 0 else "arm_r"), arm), *[(b, w * (1 - arm)) for b, w in behind(p)])
    with worn(m, DRESS):
        m.add(drape([(x, rx - 1.6, ry - 1.6, z) for x, _, z, rx, ry in wings[1:6]], 21, 9, 1.2, 60, 14, math.radians(98), math.radians(262), early=0.1, thick=1.1, tear=6), "wool", bone=wing, sub=1, share=0.7, colors="PELTS", tint=(0.52, 0.44, 0.40))
        dark, mid, pale = dict(tint=(0.80, 0.74, 0.70), bars=5.0), dict(tint=(0.94, 0.90, 0.84), bars=3.0), dict(colors="DOWNS", tint=(0.92, 0.84, 0.72), bars=2.0, barred=0.6)
        plumage(m, wings, [(68, 100, 260, 13, 42, 12.0, 0.6, {**dark, "droop": 0.10, "share": 0.7}), (83, 97, 263, 14, 34, 11.5, 1.3, {**dark, "tint": (0.90, 0.84, 0.78)}), (95, 90, 270, 15, 26, 11.0, 2.0, mid),
                           (104.5, 66, 294, 18, 19, 9.6, 2.5, mid), (111, 46, 314, 18, 14, 8.4, 3.0, pale), (115.5, 38, 322, 16, 10, 7.4, 3.4, pale), (118.6, 40, 320, 13, 8, 6.4, 2.4, {**pale, "bars": 1.0})], wing, 9)
        # Its feet are knotted under his chin, and still hold on
        for side in (1, -1):
            f = mirrored(side)
            put(m, [f(5.0, 9.5, 117), f(9.6, 5.6, 114), f(12.2, 1.2, 111.2)], [2.6, 2.1, 1.5], "locks", "body", count=8, sides=9, sub=1, colors="DOWNS", tint=(0.9, 0.82, 0.7))
            for k in range(3):
                x, y, z = f(12.6, 0.2, 110.6)
                go = np.array((0.5, -side * (0.75 - 0.55 * k), -0.35 - 0.38 * k))
                p = np.array((x, y, z))
                put(m, [tuple(p), tuple(p + go * 2.6 + (0.5, 0, 0)), tuple(p + go * 4.6)], [0.95, 0.85, 0.75], "chitin", "body", count=6, sides=7, sub=0, colors="OCHRES", tint=(0.8, 0.74, 0.6), share=0.6)
                put(m, [tuple(p + go * 4.4), tuple(p + go * 6.2 + (0.6, 0, -0.4)), tuple(p + go * 7.0 + (0.1, 0, -2.0))], [0.8, 0.55, 0.06], "horn", "body", count=5, sides=6, sub=0, colors="SOOTS", share=0.5)

    # His face: nobody has looked at it for a long time, and it has gone its own way
    place = frame_at((1.0, 0, 131.0), (1, 0, -0.05), (0.05, 0, 1), 0.92)
    skin = dict(colors="SKINS", tint=(1.08, 0.98, 0.90), rosy=[(place((11.8, 0, -6)), 3.2, 0.75), (place((8, 5, -4.5)), 3.0, 0.35), (place((8, -5, -4.5)), 3.0, 0.35), (place((-1, 8.5, -1)), 4, 0.4), (place((-1, -8.5, -1)), 4, 0.4)])
    face(m, place, nose=-0.5, heavy=0.85, eyes=(0.92, 1.0, 0.45), glow=0.45, scowl=0.7, **skin)
    put(m, [place((11.0, -0.3, -4.6)), place((13.6, -0.5, -6.4)), place((13.0, -0.5, -7.6))], [1.3, 1.5, 0.9], "living", "head", count=7, sides=9, fuse="head", sub=1, **skin)
    put(m, [(-1, 0, 112), (0.2, 0, 117), (1.0, 0, 123)], [5.6, 5.0, 5.0], "living", along(["body", "head"], [113, 120]), count=6, sides=12, fuse="head", sub=1, **skin)
    grey = dict(colors="HEMPS", tint=(0.90, 0.84, 0.78))
    for side in (1, -1):
        g = lambda x, y, z: place((x, y * side, z))
        for k in range(3):
            # A moustache that has seen better soup
            lock(m, [g(11.5, 0.4 + 0.3 * k, -7.6 - 0.3 * k), g(11.5, 2.9, -8.2 - 0.5 * k), g(10.2, 5.2, -12.0 - 1.6 * k), g(10.6, 5.8 + 0.4 * k, -19.0 - 2.2 * k)], 1.45, "locks", "head", 50 + k, 0.3, 0.75, **grey)
        for k in range(2):
            lock(m, [g(9.6, 1.4 + 1.9 * k, 0.6 + 0.4 * k), g(11.4, 2.6 + 1.9 * k, 1.9), g(11.2 - k, 4.4 + 1.9 * k, 1.5)], 0.95, "locks", "head", 60 + k, 0.1, 0.7, **grey)
        for k in range(5):
            lock(m, [g(-1.5 - 2.0 * k, 6.9 - 0.7 * k, 1.5), g(-2.5 - 2.2 * k, 8.4 - 0.9 * k, -5), g(-2.0 - 2.2 * k, 8.2 - 0.9 * k, -14 - 1.2 * (k % 2))], 1.7, "locks", "head", 70 + k, 0.4, 0.5, **grey)
    for i in range(5):
        y = (i - 2) * 1.5
        lock(m, [place((9.4, y, -11.8)), place((11.0, y * 1.1, -14.5)), place((10.4, y * 0.6, -19.5 + 1.2 * abs(i - 2)))], 1.2, "locks", "head", 80 + i, 0.3, 0.7, **grey)

    with worn(m, HEADGEAR):
        # The owl. What is left of its head fits over his like a hood, and looks where he looks.
        neck = along(["body", "head"], [111, 120])
        brown = dict(colors="TAWNYS", tint=(0.80, 0.74, 0.68))
        cowl(m, [(-1.8, 14.0, 16.5, 109.5, 54), (-1.3, 12.4, 13.8, 114, 52), (-0.6, 11.2, 11.6, 119, 50), (0.0, 11.8, 11.2, 124, 46), (0.5, 12.6, 11.8, 130, 42), (0.3, 13.0, 12.2, 136, 35), (-0.8, 12.0, 11.2, 142, 20)], "wool", neck, 44, 1.8, 12, 0.5, fuse="owl", share=0.9, **brown)
        m.add(ball(13.2, 14.2, 10.6, 20, 14), "wool", (-1.2, 0, 145.0), (0, 8, 0), bone="head", sub=1, fuse="owl", share=0.9, **brown)
        bulb = [(-1.8, 0, 110, 15.0, 17.0), (-1.2, 0, 118, 12.6, 13.2), (0.0, 0, 126, 13.2, 12.8), (0.0, 0, 134, 14.4, 14.2), (-0.8, 0, 141, 15.0, 15.8), (-1.2, 0, 147, 14.0, 15.0), (-1.4, 0, 152, 10.8, 11.6), (-1.6, 0, 156, 5.0, 5.6), (-1.6, 0, 157.5, 0.8, 0.9)]
        plumage(m, bulb, [(124, 62, 298, 15, 13, 7.6, 0.4, mid), (132, 58, 302, 15, 12, 7.4, 0.7, mid), (140, 62, 298, 15, 11, 7.2, 0.8, mid), (147, 62, 298, 15, 11, 7.2, 1.1, mid), (152, 50, 310, 13, 10, 7.0, 1.3, {**mid, "bars": 2.0}), (155.4, 30, 330, 10, 9.5, 6.4, 1.3, {**mid, "bars": 2.0}), (157.0, 0, 360, 6, 9, 6.0, 0.8, {**mid, "bars": 1.5})], neck, 23, 0.16, share=0.34, rows=7)
        for side in (1, -1):
            f = mirrored(side)
            disc = frame_at(f(10.2, 6.9, 146.2), (0.86, 0.26 * side, 0.34), (-0.3, 0.16 * side, 1), 1.0)
            # Feathers around each eye like rays around a saint
            m.add(moved(disc, ball(2.0, 7.0, 7.4, 18, 9)), "wool", bone="head", sub=1, fuse="owl", colors="DOWNS", tint=(0.9, 0.82, 0.7))
            for k in range(17):
                c = math.tau * k / 17
                go = np.array((-0.16, math.cos(c), math.sin(c)))
                long = 6.0 + 1.1 * math.sin(c) + 0.8 * math.cos(c) * side
                feather(m, disc((2.4, 2.6 * math.cos(c), 2.6 * math.sin(c))), tuple(disc.axes @ go), tuple(disc.axes[:, 0]), long, 3.0, "head", droop=0.20, rows=6, columns=3, share=0.34, colors="DOWNS", bars=1.0, barred=0.7 if k % 2 else 0.3, tint=(1.0, 0.95, 0.86))
            rim(m, [disc((2.9, 3.55 * math.cos(c), 3.55 * math.sin(c))) for c in (math.tau * k / 18 for k in range(18))], 0.7, "head", "cured", closed=True, colors="SOOTS", share=0.6)
            m.add(moved(disc, ([(x + 1.9, y, z) for x, y, z in ball(2.3, 3.2, 3.2, 18, 11)[0]], ball(2.3, 3.2, 3.2, 18, 11)[1])), "eye", bone="head", sub=1, color=AMBER, glow=0.85, share=1.2)
            look = np.array((0.1, -0.25 * side, -0.2))
            m.add(moved(disc, ([(x + 3.95, y + look[1], z + look[2]) for x, y, z in ball(0.5, 1.35 + 0.25 * side, 1.35 + 0.25 * side, 12, 7)[0]], ball(0.5, 1, 1, 12, 7)[1])), "void", bone="head", sub=1, share=0.5)
            # Brows that end in horns
            for k in range(4):
                feather(m, f(8.6 - 1.0 * k, 3.6 + 1.3 * k, 152.0 + 0.3 * k), (-0.38 - 0.10 * k, (0.66 + 0.05 * k) * side, 0.74), (0.75, -0.3 * side, 0.5), 17.0 - 2.4 * k, 4.6, "head", droop=-0.16, rows=8, columns=3, share=0.5, **{**dark, "bars": 3.0, "tint": (0.86, 0.78, 0.70)})
        beak = dict(colors="SOOTS", tint=(1.25, 1.15, 1.05), sub=1)
        put(m, [(11.4, 0, 146.5), (15.2, 0, 144.8), (17.2, 0, 141.0), (15.9, 0, 136.8)], [2.0, 2.5, 1.7, 0.10], "horn", "head", count=12, sides=12, flat=0.85, **beak)
        for side in (1, -1):
            put(m, [mirrored(side)(11.6, 1.2, 149.5), mirrored(side)(14.4, 1.3, 146.0), mirrored(side)(14.2, 2.4, 142.5)], [1.2, 1.5, 0.4], "locks", "head", count=7, sides=8, sub=1, colors="DOWNS")

    m.blood((13, 0, 109), 9, 0.7)
    m.blood((15, -29, 64), 6.5, 0.6)
    m.blood((-2, -19, 48), 9, 0.9)
    m.blood((9, 7, 44), 10, 0.6)
    m.blood((4, 18, 64), 8, 0.6)
    m.blood((-22, 8, 32), 15, 0.6)
    m.blood((17, 0, 137), 5, 0.9)
    m.mud = 13
