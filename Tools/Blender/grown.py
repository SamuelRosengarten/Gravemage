"""Tools for rebuilding old characters to the standard of sculpted.py without touching their performances or the game.

A builder works in a size that is handy, such as that of a man or that of its predecessor, and scaled() brings it to its height in
the game. The unit of the model follows, so that the keys of acting.py, which are written in that size, go on working.
No bpy.
"""

import math

import numpy as np

import acting
from figures import along, cape, share, smooth_step

# Rules of a part that are places or lengths. pattern is a function of places.
PLACES = ("dead", "fade", "bloodied", "middle", "wide", "bevel")


def scaled(m, size, grain=None):
    """Brings a finished builder to the size of the game."""
    point = lambda p: tuple(c * size for c in p)
    for part in m.parts:
        part["verts"] = [point(v) for v in part["verts"]]
        part["path"] = [point(p) for p in part["path"]] if part["path"] else None
        if callable(part["bone"]):
            part["bone"] = (lambda weigh: lambda p: weigh(tuple(c / size for c in p)))(part["bone"])
        rules = dict(part["rules"])
        for name in PLACES:
            if name in rules:
                rules[name] = point(rules[name]) if isinstance(rules[name], tuple) else rules[name] * size
        # lift ends with an amount, and the strands of a rope have a width of their own
        if "lift" in rules:
            rules["lift"] = (rules["lift"][0] * size, rules["lift"][1] * size, rules["lift"][2])
        if "flush" in rules:
            rules["flush"] = (point(rules["flush"][0]), rules["flush"][1] * size, rules["flush"][2] * size)
        if part["paint"] == "rope":
            rules["thick"] = rules.get("thick", 1.6) * size
        if "pattern" in rules:
            rules["pattern"] = (lambda f: lambda q: f(q / size))(rules["pattern"])
        part["rules"] = rules
    m.presses = [(point(at), point(radius), depth * size, way, only) for at, radius, depth, way, only in m.presses]
    m.gashes = [{**cut, "points": [point(p) for p in cut["points"]], "width": cut["width"] * size, "depth": cut["depth"] * size, "stitches": cut["stitches"] * size} for cut in m.gashes]
    m.stains = [(point(at), radius * size, amount) for at, radius, amount in m.stains]
    m.bones = [(name, point(head), parent) for name, head, parent in m.bones]
    for chain in m.chains:
        chain["tip"] = point(chain["tip"])
        chain["behind"] = None if chain["behind"] is None else chain["behind"]
    m.unit, m.grain = size, grain or max(0.85, size)
    m.mud = getattr(m, "mud", 0) * size


def two_chains(m, rows, sides, stiff=0.16, behind=5, top="body"):
    """The bones of a cloak, cape1r to cape3r and then those on the left, and the weights of whatever hangs on them.

    rows are (x, z, half width) as in figures.cape, sides how far from the middle the first bones are.
    """
    zs, xs = [r[1] for r in rows], [r[0] for r in rows]
    at = lambda z: float(np.interp(z, zs[::-1], xs[::-1]))
    long = zs[0] - zs[-1]
    stops = [zs[0] - long * k for k in (0.06, 0.38, 0.70, 1.0)]
    lines = []
    for sign, suffix in ((-1, "r"), (1, "l")):
        bones, parent = [f"cape{i + 1}{suffix}" for i in range(3)], top
        for i, bone in enumerate(bones):
            m.bone(bone, (at(stops[i]), sign * sides * (1 + 0.35 * i), stops[i]), parent)
            parent = bone
        m.chain(bones, (at(stops[3]), sign * sides * 2.05, stops[3]), stiff, 1.0, behind)
        lines.append(along([top] + bones, [zs[0], stops[0] - long * 0.10, stops[1] - long * 0.14, stops[2] - long * 0.12]))

    def weigh(p):
        t, total = smooth_step(-sides * 1.2, sides * 1.2, p[1]), {}
        for part, amount in ((lines[0](p), 1 - t), (lines[1](p), t)):
            for bone, w in part:
                total[bone] = total.get(bone, 0) + w * amount
        return share(*sorted(total.items(), key=lambda q: -q[1])[:4])
    return weigh


def hanging(rows, seed, tear, columns=22, folds=2.2, wrap=0.28, thick=1.0):
    """The cloth for two_chains(), with enough rows to bend."""
    rows = [r for a, b in zip(rows, rows[1:]) for r in (a, tuple((p + q) / 2 for p, q in zip(a, b)))] + [rows[-1]]
    return cape(rows, seed, tear, columns=columns, folds=folds, wrap=wrap, thick=thick)


def grown(actor, old, new, reach=(1.08, 1.02), step=1.3, sink=(1.3, 1.2, 1.42)):
    """An old performance in a body with the proportions of a man. old and new are the same heights on both bodies."""

    class Grown(actor):
        def pose(self, action, t):
            pose = super().pose(action, t)
            for name in ("hand_r", "hand_l"):
                x, y, z = pose[name]
                pose[name] = (x * reach[0], y * reach[1], float(np.interp(z, old, new)))
            for name in ("foot_l", "foot_r"):
                x, y, z, pitch = pose[name]
                pose[name] = (x * step, y, z * 1.25, pitch)
            pose["hips"] = tuple(a * b for a, b in zip(pose["hips"], sink))
            return pose

    Grown.__name__, Grown.__doc__ = actor.__name__, actor.__doc__
    return Grown


def arc(count, start=0.0, end=360.0):
    """Angles in radians, both ends included."""
    return [math.radians(start + (end - start) * i / (count - 1)) for i in range(count)]
