"""What only the five great ones are made of: leaves, old bark, bare wood, and the paint for them. Registered by sculpt.py and paintwork.py.

Builders: grandfather.py and those beside it. Performances: boss_acting.py. No bpy here.
"""

import math
import random

import numpy as np

from acting import unit
from brood import put
from sculpted import fbm, path_points, ridge, step


def giant(m, palette=112, cluster=0.9, mud=0):
    """Painted as the heroes are, in clusters that suit somebody who is four times as high."""
    m.near, m.cluster, m.palette, m.means, m.mud = True, cluster, palette, 4, mud


def joined(shapes):
    """Several closed shapes as one part."""
    verts, faces = [], []
    for v, f in shapes:
        faces += [tuple(i + len(verts) for i in face) for face in f]
        verts += v
    return verts, faces


def leaf(at, way, up, long, wide):
    """Folded along its middle: four triangles."""
    at, way = np.array(at, float), unit(np.array(way, float))
    side = np.cross(up, way)
    side = unit(side) if np.linalg.norm(side) > 1e-3 else unit(np.cross((0.3, 0.9, 0.1), way))
    top = np.cross(way, side)
    middle = at + way * long * 0.45 - top * wide * 0.30
    verts = [tuple(p) for p in (at, at + way * long - top * wide * 0.25, middle + side * wide * 0.5, middle - side * wide * 0.5, )]
    # The fold stands out a little
    verts[0] = tuple(at + top * wide * 0.12)
    faces = [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)]
    a, b, c, d = (np.array(p) for p in verts)
    if np.dot(np.cross(c - a, b - a), a - d) < 0:
        faces = [f[::-1] for f in faces]
    return verts, faces


def foliage(at, radius, seed, count=40, long=15.0, flat=0.72, core=True):
    """A cushion of leaves, closed below, with a broken rim."""
    chance, at, shapes = random.Random(seed), np.array(at, float), []
    for i in range(count):
        # Evenly over a ball, a little denser above
        z = 1 - 1.75 * (i + 0.5) / count
        a = i * 2.39996 + chance.uniform(-0.3, 0.3)
        r = math.sqrt(max(0.0, 1 - z * z))
        out = np.array((r * math.cos(a), r * math.sin(a), z))
        root = at + out * (radius * chance.uniform(0.62, 0.95)) * (1, 1, flat)
        way = out * 0.75 + np.array((chance.uniform(-0.6, 0.6), chance.uniform(-0.6, 0.6), -0.45 if z > -0.2 else -0.9))
        size = long * chance.uniform(0.75, 1.3)
        shapes.append(leaf(root, way, out + np.array((0, 0, 0.4)), size, size * 0.62))
    if core:
        from rpg_mesh import ball
        v, f = ball(radius * 0.72, radius * 0.72, radius * 0.72 * flat, 9, 6)
        shapes.append(([tuple(at + np.array(p) * chance.uniform(0.88, 1.1)) for p in v], f))
    return joined(shapes)


def noose_end(m, at, radius, thick, bone, turn=0.0, **look):
    """An empty loop that hangs from `at`, with the knot above it."""
    x, y, z = at
    c, s = math.cos(turn), math.sin(turn)
    ring = [(x + radius * math.sin(a) * s, y + radius * math.sin(a) * c, z - thick * 2.4 - radius * 1.15 + radius * 1.15 * math.cos(a)) for a in (math.tau * k / 10 for k in range(11))]
    put(m, ring, [thick] * 3, "rope", bone, count=15, sides=6, thick=thick, sub=0, **look)
    put(m, [(x, y, z + thick * 2), (x, y, z - thick * 2.6)], [thick * 1.75, thick * 2.0], "rope", bone, count=4, sides=7, thick=thick * 1.4, sub=0, **look)


def surfaces(sculpt):
    """How far things stand out, for sculpt.py."""
    return dict(oakbark=sculpt.bark, bare=sculpt.wood, leaves=sculpt.smooth, womb=sculpt.bloated, honed=sculpt.plate)


def paints(w):
    """Colours, for paintwork.py. w is that module."""
    w.LEAVES = w.ramp("16040a", "3a0810", "6a0f16", "9a1d1c", "c83a24", "e56a34", "f7b066")
    w.OAKS = w.ramp("06060c", "0e0d15", "1a171f", "2a242b", "40373a", "60534e", "8e7d6e")
    w.WINES = w.ramp("0c050c", "1e0b18", "381426", "5a2334", "844044", "b8746a", "e6b89e")
    w.DRIFTS = w.ramp("1c1414", "3c2c28", "664e42", "937660", "b99c7e", "d8c2a0", "f1e4c8")

    def oakbark(s):
        """Near black, with furrows that are blacker. Edges are worn grey, and moss lies on whatever looks up."""
        q = s.fibres(6)
        furrow = w.step(0.42, 0.95, w.ridge(q, 4.2, 151))
        s.color = w.at(s.ramp("OAKS"), s.light + 0.04 + 0.10 * w.fbm(s.p, 12, 2, 462) + 0.10 * w.fbm(q, 2.2, 2, 461) + 0.16 * np.clip(s.height, -0.8, 0.5))
        s.over(w.at(s.ramp("OAKS"), s.light - 0.30), 0.7 * furrow)
        s.over(w.at(w.OAKS, s.light + 0.34), 0.55 * s.worn)
        green = w.step(0.10, 0.34, w.fbm(s.p, 9, 2, 465) + 0.42 * s.n[:, 2] - 0.18) * s.rules.get("moss", 0.8) * (1 - 0.7 * furrow)
        s.over(w.at(w.MOSSES, s.light + 0.10), green)
        s.rough = 0.80 - 0.12 * furrow
        s.relief = 0.10 * w.fbm(q, 0.8, 2, 467) - 0.10 * furrow

    def bare(s):
        """Wood without its bark, polished by two hundred winters."""
        q = s.fibres(9)
        s.color = w.at(s.ramp("DRIFTS"), s.light + 0.02 + 0.16 * w.fbm(q, 1.7, 2, 351) + 0.06 * w.fbm(s.p, 8, 2, 352))
        s.over(w.at(w.OAKS, s.light + 0.02), 0.75 * s.deep + 0.45 * w.step(0.66, 0.97, w.ridge(q, 3.4, 116)))
        s.over(w.at(s.ramp("DRIFTS"), s.light + 0.28), 0.6 * s.worn)
        s.rough[:] = 0.62
        s.relief = 0.07 * w.fbm(q, 0.8, 2, 353)

    def leaves(s):
        """Each cushion is dark below and burns where the light comes from."""
        up = s.q[:, 2] - s.rules.get("base", 0.0)
        near, _, name = w.cells(s.p, 5.0, 71)
        light = 0.26 + 0.24 * s.n[:, 2] + 0.40 * (s.sky - 0.5) + 0.34 * (name - 0.5) + 0.16 * w.fbm(s.p, 16, 2, 72) + s.rules.get("lighter", 0.0)
        s.color = w.at(s.ramp("LEAVES"), light)
        s.rough[:] = 0.60
        s.thin[:] = 0.35

    def womb(s):
        """Stretched until it shines: the colour of old wine, pale where it is about to tear, and veins as thick as ropes."""
        p = s.p
        s.color = w.at(s.ramp("WINES"), s.light - 0.02 + 0.12 * w.fbm(p, 12, 2, 211) + 0.10 * np.clip(s.height, -0.6, 0.6))
        vein = w.step(0.62, 0.98, w.ridge(p + 5 * w.fbm(p, 14, 2, 8)[:, None], 17, 21))
        s.over(w.at(w.BRUISED, s.light + 0.02), 0.8 * vein)
        s.over(w.at(w.SWOLLEN, s.light + 0.10), 0.75 * s.worn + 0.25 * w.step(0.1, 0.4, w.fbm(p, 9, 2, 212)))
        s.rough = 0.26 + 0.12 * w.fbm(p, 3, 2, 213) + 0.1 * vein
        s.relief = 0.08 * vein + 0.04 * w.fbm(p, 1.2, 2, 214)
        s.thin[:] = 0.30

    def honed(s):
        """An edge that somebody whets every evening. Half of its light is painted, so that it is bright under any sky."""
        s.color = w.at(w.STEELS, 0.62 + 0.5 * (s.light - 0.5) + 0.10 * w.fbm(s.p * np.array([0.3, 1.5, 1.1], np.float32), 2.4, 2, 492))
        s.over(w.at(w.WEATHERED, s.light), 0.5 * w.step(0.15, 0.45, w.fbm(s.p, 6, 3, 493)) + 0.5 * s.deep)
        s.metal[:] = 0.45
        s.rough[:] = 0.30

    return dict(oakbark=oakbark, bare=bare, leaves=leaves, womb=womb, honed=honed)
