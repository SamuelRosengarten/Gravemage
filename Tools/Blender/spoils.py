"""The pieces of monsters and the hearts as models: SM_Piece_<Id> and SM_Heart_<Id>. The drawings are those of the interface, Tools/UI/pieces.py and trophies.py.

A drawing looks at the eye. The model lies on its back instead: +Z is the way out of the weapon or the wall, +X is the upper end of the picture.
The origin is where it goes into the blade. Every piece has the same claws of iron underneath, which the hammer drives in. armoury.py bakes
the sets Pieces and Hearts.
"""

import math
import sys
from pathlib import Path

import numpy as np

# At the end: Tools/UI has an arms.py of its own
sys.path.append(str(Path(__file__).resolve().parents[1] / "UI"))
import pieces
from heroes import little_skull
from rpg_mesh import ball

WIDE = 20.0
TOOLS = pieces.tools_with(little_skull)
# From the axes of the drawing to those of the model, a rotation
TURN = np.array([[0, 0, 1], [0, -1, 0], [1, 0, 0]], np.float32)


def laid(drawing, scale, middle):
    """Everything of a drawing at its place in the model. middle is the point of the drawing that becomes the origin."""
    middle = np.array(middle, np.float32)
    go = lambda p: tuple(float(v) for v in TURN @ (np.array(p, np.float32) - middle) * scale)
    back = lambda f: (lambda q: f(((q / scale) @ TURN + middle).astype(np.float32)))

    def rule(key, value):
        if key in ("carve", "marks"):
            return [(back(f), *((amount[0] * scale, *amount[1:]) if key == "carve" else amount)) for f, *amount in value]
        if callable(value):
            return back(value)
        # The material of the game makes light much stronger than the picture does
        return value * scale if key in ("thick", "bevel") else value * 0.55 if key == "glow" and value > 0.3 else value
    parts = [{**part, "verts": [go(v) for v in part["verts"]], "path": [go(v) for v in part["path"]] if part["path"] else None, "rules": {k: rule(k, v) for k, v in part["rules"].items()}} for part in drawing.parts]
    for part, old in zip(parts, drawing.parts):
        # A large ball of plain light is good enough for a small picture only
        if part["paint"] == "eye" and old["rules"]["color"][0] > 0.9 and np.ptp(np.array(old["verts"]), axis=0).max() > 20:
            part["paint"], part["rules"] = "lit", dict(colors="HOTS", glow=0.8, heat=lambda q: 0.85)
    presses = [(go(at), tuple(r * scale for r in (radius[2], radius[1], radius[0])), depth * scale, None if way is None else tuple(TURN @ np.array(way, np.float32)), only) for at, radius, depth, way, only in drawing.presses]
    return parts, presses


def claws(m, low):
    """Crushed meat under it, and four claws of iron that close over the edge."""
    iron = dict(colors="IRONS", rust=0.9)
    m.add(ball(4.6, 4.0, 0.9, 12, 6), "raw", (0, 0, low), sub=1, share=0.5, tint=(0.6, 0.5, 0.55))
    for i in range(4):
        a = math.radians(45 + 90 * i)
        c, s = math.cos(a), math.sin(a)
        line = [(2.6 * c, 2.6 * s, low + 0.4), (4.6 * c, 4.6 * s, low + 0.7), (5.3 * c, 5.3 * s, low + 2.2), (4.4 * c, 4.4 * s, low + 3.6)]
        pieces.put(m, line, [0.95, 0.9, 0.75, 0.1], "metal", None, count=9, sides=6, sub=0, share=0.5, **iron)


def spoil(builder, mounted):
    def build(m):
        drawing = pieces.Drawing(m.name)
        builder(drawing, 0.0, 0.0, TOOLS)
        v = np.concatenate([np.array(part["verts"]) for part in drawing.parts])
        low, high = v.min(axis=0), v.max(axis=0)
        scale = WIDE / max(high[1] - low[1], high[2] - low[2])
        middle = [0.0, (low[1] + high[1]) / 2, (low[2] + high[2]) / 2]
        # Pieces sink in a little, a heart floats in its cage around the origin
        middle[0] = max(np.percentile(v[:, 0], 4), low[0] * 0.6) + 0.5 / scale if mounted else (low[0] + high[0]) / 2
        parts, presses = laid(drawing, scale, middle)
        m.parts += parts
        m.presses += presses
        if mounted:
            claws(m, 0.0)
    return build


PIECES = {f"SM_Piece_{name}": (spoil(builder, True), 1100, False) for name, builder in {**pieces.PIECES, **pieces.TROPHIES}.items()}
HEARTS = {f"SM_Heart_{name}": (spoil(builder, False), 1600, False) for name, builder in pieces.HEARTS.items()}
