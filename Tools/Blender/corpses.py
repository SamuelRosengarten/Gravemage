"""The dead of the scenery: four bodies that the builders of the stages can lay, hang, seat and tear as they like, and the pieces
that go with them. All of them share one painting of 1024 texels. deadkit.py poses them.

    blender --background --python Tools/Blender/corpses.py -- [--draft]     sculpts them, and bakes what the painter needs
    python Tools/Blender/corpses.py                                         paints them

Made with the tools of sculpted.py, sculpt.py and paintwork.py. They stand in a row with their arms held out, in the size of the
stages: about 176 tall, soles at Z = 0, +X is where they look, +Y is their left. Bones are called <body>.<bone>, and what is worn
has a mark behind it: ~s for the shirt and ~b for the breeches, which deadkit.py dyes.
"""

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import numpy as np

from brood import by_path, face, frame_at, moved, on_body, put
from figures import along, loft, skirt
from rpg_mesh import ball, rock
from sculpted import BAKED, Sculpted

NAME = "TheDead"
BODIES, PIECES = ("fresh", "rotten", "bones", "soldier"), ("hood", "stump", "waist", "hanging", "lying")
# Triangles of a body that is near, of one in a heap, and of one of the hundreds at the horizon
LODS = (1000, 600, 260)
BUDGET, TEXELS, VOXEL = 4900, 1024, 0.55

# Where the joints are before anybody is posed. The left side, the other one is its mirror image.
REST = {"hip": (0, 0, 89), "neck": (0, 0, 147), "head": (4, 0, 162), "shoulder": (-1, 20, 137), "elbow": (-2, 37, 115), "hand": (4, 53, 92), "thigh": (0, 9, 88), "knee": (2, 12, 47), "foot": (-1, 14, 8)}


class Body:
    """One of them, on a Sculpted of its own around the origin."""

    def __init__(self, name, skin, seed):
        self.name, self.m, self.rng = name, Sculpted(name), random.Random(seed)
        self.look = dict(colors=skin, fuse="skin", sub=1)

    def bone(self, name, mark=""):
        """Weights for a part of the body. Worn things move with what is under them."""
        full = lambda b: f"{self.name}.{b}{mark}"
        side = name[-1]
        if name == "torso":
            weigh = along([full("pelvis"), full("chest")], [101, 107])
        elif name == "skirt":
            def weigh(p):
                t, left = float(np.clip((92 - p[2]) / 22, 0, 0.8)), float(np.clip((p[1] + 7) / 14, 0, 1))
                return ((full("pelvis"), 1 - t), (full("legL"), t * left), (full("legR"), t * (1 - left)))
        elif name[:3] == "arm":
            sign = 1 if side == "L" else -1
            line = [(x, y * sign, z) for x, y, z in ((0, 9, 139), REST["shoulder"], REST["elbow"], REST["hand"], (11, 63, 76))]
            weigh = by_path(line, [full("chest"), full(f"arm{side}"), full(f"fore{side}"), full(f"hand{side}")], [0.10, 0.46, 0.80])
        elif name[:3] == "leg":
            leg, shin, foot = (full(f"{b}{side}") for b in ("leg", "shin", "foot"))
            weigh = along([full("pelvis"), leg, leg, shin, shin, foot], [93, 79, 53, 42, 13, 6])
        elif name == "neck":
            weigh = along([full("chest"), full("head")], [145, 151])
        else:
            weigh = full(name)
        return weigh

    def line(self, points, radii, paint="skin", bone="torso", mark="", count=10, sides=8, **options):
        put(self.m, points, radii, paint, self.bone(bone, mark), count=count, sides=sides, **{**self.look, **options})

    def add(self, shape, paint, at=(0, 0, 0), rot=(0, 0, 0), bone="torso", mark="", **options):
        self.m.add(shape, paint, at, rot, bone=self.bone(bone, mark), **{**self.look, **options})

    # What several of them have

    def trunk(self, rows, paint="skin", **options):
        self.rows = rows
        self.add(loft(rows, 16), paint, path=[(0, 0, 78), (0, 0, 150)], **{"sub": 2, **options})

    def ribs(self, sides=(1, -1), paint="skin", thick=1.0, count=6, out=0.2, start=20, **options):
        for side in sides:
            for i in range(count):
                z, drop = 132 - i * 4.6, 5 + i * 1.3
                self.line([on_body(self.rows, a * side, z - drop * (1 - a / 150) + 2, out) for a in (start, 50, 82, 118, 152)], [0.9 * thick, 1.6 * thick, 1.7 * thick, 1.5 * thick, 0.9 * thick], paint, count=10, sides=6, **options)

    def arm(self, side, radii=(5.0, 6.4, 5.0, 4.5, 4.6, 3.3), paint="skin", grip=0.5, hand=True, dead=(118, 84), **options):
        f = lambda *p: (p[0], p[1] * side, p[2])
        s = "L" if side > 0 else "R"
        self.line([f(0, 13, 139), f(-1, 20, 137), f(-2, 29, 126), f(-2, 37, 115), f(1, 45.5, 104), f(4, 53, 92)], radii, paint, f"arm{s}", count=16, dead=dead, **options)
        if hand:
            self.claw(side, grip, paint, dead=dead, **options)

    def claw(self, side, grip, paint="skin", thick=1.0, **options):
        """A palm, three fingers and a thumb: what one can still count from above."""
        s, place = "L" if side > 0 else "R", frame_at((4, 53 * side, 92), (0.28, 0.5 * side, -0.82), (0.9, 0, 0.3), 1.0)
        line = lambda points, radii, **more: self.line([place(p) for p in points], [r * thick for r in radii], paint, f"arm{s}", **{**options, **more})
        line([(-2, 0, 0), (4, 0, 0), (9, 0, 0)], [3.2, 4.3, 4.2], count=5)
        for k in (-1, 0, 1):
            y, long = k * 3.0, 9.5 - abs(k) * 1.6
            line([(7, y, 0), (11, y * 1.25, 0.4 * grip), (11 + long * 0.55, y * 1.4, -2 * grip), (11 + long * (1 - 0.35 * grip), y * 1.45, -6.5 * grip)], [1.9, 1.75, 1.55, 1.0], count=7, sides=6)
        line([(3, 3 * side, 1), (7, 6.5 * side, -1), (11, 7.4 * side, -3 * grip)], [1.9, 1.7, 1.1], count=5, sides=6)

    def leg(self, side, radii=(8.4, 7.6, 5.9, 5.5, 5.6, 4.0, 3.4), paint="skin", foot=True, **options):
        f = lambda *p: (p[0], p[1] * side, p[2])
        s = "L" if side > 0 else "R"
        self.line([f(0, 8.6, 90), f(1.2, 10, 76), f(2.4, 11.4, 60), f(3, 12, 48), f(0, 12.8, 35), f(-1.6, 13.6, 20), f(-1, 14, 9)], radii, paint, f"leg{s}", count=18, dead=(46, 6), **options)
        if foot:
            self.line([f(-5, 14, 4.6), f(0, 14.2, 5.6), f(8, 15.4, 4.0), f(17, 17, 2.6)], [3.6, 4.3, 4.4, 2.6], paint, f"leg{s}", count=9, dead=(46, 6), **options)

    def breeches(self, side, hem, seed, radii=(9.8, 9.0, 7.6, 7.4), colors="SACKS", **options):
        """Cloth around a leg down to the height hem, with torn ends."""
        rng = random.Random(seed)
        f = lambda *p: (p[0], p[1] * side, p[2])
        s, heights = "L" if side > 0 else "R", np.linspace(91, hem, 4)
        middle = lambda z: (float(np.interp(z, (9, 20, 35, 48, 60, 90), (-1, -1.6, 0, 3, 2.4, 0))), float(np.interp(z, (9, 48, 76, 90), (14, 12, 10, 8.6))), z)
        self.line([f(*middle(z)) for z in heights], radii, "rag", f"leg{s}", "~b", count=12, sides=10, colors=colors, detail=0.8, **options)
        for k in range(6):
            a, (x, y, z) = math.tau * k / 6 + rng.uniform(-0.3, 0.3), middle(hem)
            r, long = radii[-1] * 0.86, rng.uniform(3, 11)
            self.line([f(x + r * math.cos(a), y + r * math.sin(a), z + 3), f(x + r * 1.08 * math.cos(a), y + r * 1.08 * math.sin(a), z - long)], [3.2, 1.3], "rag", f"leg{s}", "~b", count=4, sides=6, flat=0.7, colors=colors, detail=0.5)

    def tatters(self, rows, seed, count=9, long=14, colors="SACKS", start=40, end=320):
        """Torn ends around a hem. rows is the loft that they hang from, and its first row the hem."""
        rng, (x, y, z, rx, ry) = random.Random(seed), rows[0]
        for k in range(count):
            a = math.radians(start + (end - start) * (k + rng.uniform(0.2, 0.8)) / count)
            c, s, drop = math.cos(a), math.sin(a), long * rng.uniform(0.3, 1.0)
            self.line([(x + rx * 0.95 * c, y + ry * 0.95 * s, z + 4), (x + rx * 1.05 * c, y + ry * 1.05 * s, z - drop * 0.5), (x + rx * 1.08 * c, y + ry * 1.1 * s, z - drop)], [4.2, 3.2, 1.2], "rag", "skirt", "~s", count=5, sides=6, flat=0.6, colors=colors, detail=0.5)

    def head(self, gape, seed, colors=None, hair=True, size=1.24, tresses="TRESSES", long=16):
        colors = colors or self.look["colors"]
        self.line([(-0.5, 0, 143), (1, 0, 149), (3, 0, 155)], [6.4, 5.2, 5.4], "skin", "neck", count=7, sides=10, colors=colors)
        place = frame_at(REST["head"], (1, 0, -0.05), (0, 0, 1), size)
        # The face is set back a little, so that the head turns around its middle
        place = frame_at(place((-2, 0, 2)), (1, 0, -0.05), (0, 0, 1), size)
        bone = self.bone("head")
        face(self.m, place, bone, gape=gape, seed=seed, colors=colors, teeth=False, fuse="skin")
        for side in (1, -1):
            # Nobody closed their eyes, and then somebody took them
            self.add(ball(3.1, 3.0, 2.9, 9, 7), "gore", place((7.4, 3.9 * side, -0.4)), bone="head", tint=(0.2, 0.16, 0.2))
        for z, r in ((-7.2, 0.0), (-8.4 - 9.5 * gape, 0.6)):
            arc = [place((4.6 + (7.0 - r) * math.cos(a), (5.9 - r) * math.sin(a), z)) for a in (math.radians(d) for d in (-60, -30, 0, 30, 60))]
            self.line(arc, [1.2, 1.4, 1.5, 1.4, 1.2], "bone", "head", count=9, sides=6)
        if hair:
            self.add(moved(place, ([(x - 1.6, y, z + 2.4) for x, y, z in ball(10.6, 9.2, 8.6, 14, 9)[0]], ball(10.6, 9.2, 8.6, 14, 9)[1])), "hair", bone="head", colors=tresses, path=[place((10, 0, 8)), place((-3, 0, 11)), place((-12, 0, 2))])
            roots = [(place((5.6 * math.cos(a) - 3, 8.0 * math.sin(a), 4)), tuple(place.axes @ np.array([math.cos(a), math.sin(a), 0.1]))) for a in (math.radians(d) for d in range(70, 291, 32))]
            self.locks(roots, seed, long, tresses)
        return place

    def locks(self, roots, seed, long, colors):
        rng = random.Random(seed)
        for (x, y, z), (a, b, _) in roots:
            drop = long * rng.uniform(0.6, 1.1)
            self.line([(x, y, z), (x + a * 3, y + b * 3, z - drop * 0.4), (x + a * 2 + rng.uniform(-2, 2), y + b * 3 + rng.uniform(-2, 2), z - drop)], [2.8, 2.9, 1.0], "hair", "head", count=7, sides=6, flat=0.6, colors=colors)

    def tangle(self, at, size, seed, thick=2.4, turns=1.0, tint=(1, 1, 1)):
        """Entrails that swell out of an opening."""
        self.add(ball(*(s * 0.95 for s in size), 12, 9), "gore", at, tint=(0.5, 0.42, 0.46))
        self.line(loops(at, size, seed, turns), [thick * k for k in (0.8, 1.0, 1.12, 0.95, 1.1, 1.0, 0.8)], "entrail", count=int(64 * turns), sides=8, tint=tint)


def loops(at, size, seed, turns=1.0, count=26):
    """A line that winds over an egg shape without an order that one could see."""
    rng = random.Random(seed)
    a, b, c = (rng.uniform(0, math.tau) for _ in range(3))
    points = []
    for i in range(int(count * turns)):
        t = i * 0.55
        points.append((at[0] + size[0] * (0.62 + 0.42 * math.sin(1.9 * t + c)), at[1] + size[1] * 0.92 * math.sin(1.27 * t + a), at[2] + size[2] * 0.92 * math.sin(0.83 * t + b)))
    return points


STARVED = [(0, 0, 79, 7.5, 11), (0, 0, 85, 10, 14), (0.5, 0, 93, 9.6, 13.6), (0.5, 0, 102, 8.2, 11.6), (0.8, 0, 112, 9.6, 13.6), (0.6, 0, 122, 11.4, 16.6), (-0.4, 0, 132, 10.6, 18.4), (-0.6, 0, 139, 7.8, 13.4), (0, 0, 145, 5.2, 6.4), (0, 0, 148, 0, 0)]


def fresh():
    """Yesterday he still had a shirt. They opened it, and then him."""
    b = Body("fresh", "CADAVERS", 3)
    b.trunk(STARVED)
    b.ribs(out=-0.7)
    b.add(ball(4, 7, 4, 9, 7), "skin", (7.5, 7, 126))
    b.add(ball(4, 7, 4, 9, 7), "skin", (7.5, -7, 126))
    b.m.press((11, 1, 103), (9, 8.5, 13), 8, (-1, 0, 0))
    b.tangle((6.0, 0.5, 102), (6.2, 7.6, 11), 5)
    # The lips of the cut
    for side in (1, -1):
        b.line([(9.5, 2.5 * side, 116), (9.6, 7.8 * side, 110), (8.6, 9.4 * side, 101), (9.4, 5.5 * side, 91)], [0.9, 1.9, 2.0, 1.0], "flesh", count=12, sides=6)
    shirt = [(0.6, 0, 82, 13.8, 17.4), (0.6, 0, 94, 11.8, 15.4), (0.6, 0, 104, 10.6, 14.2), (0.8, 0, 114, 11.6, 15.6), (0.4, 0, 124, 13.0, 18.4), (-0.4, 0, 133, 12.0, 19.6), (-0.6, 0, 140, 9.0, 14.4)]
    b.add(skirt([(r[0], r[3], r[4], r[2]) for r in reversed(shirt)], 6, 0, 22, 0.035, math.radians(36), math.radians(324), 2.4), "rag", bone="torso", mark="~s", colors="SACKS", sub=1)
    b.tatters(shirt, 4, 10, 15, start=50, end=310)
    for side, hem in ((1, 50), (-1, 57)):
        b.arm(side, grip=0.35 if side > 0 else 0.8)
        f = lambda *p: (p[0], p[1] * side, p[2])
        cut = [f(0, 13, 139), f(-1, 21, 137), f(-2, 29, 126), f(-2, 35, 118)] if side > 0 else [f(0, 13, 139), f(-1, 21, 137), f(-2, 27, 129)]
        b.line(cut, [7.4, 8.0, 7.2, 7.6][:len(cut)], "rag", "armL" if side > 0 else "armR", "~s", count=9, sides=10, colors="SACKS")
        b.leg(side)
        b.breeches(side, 44 if side > 0 else 55, 9 + side)
    b.head(0.75, 14)
    b.m.blood((12, 0, 100), 19, 1.0)
    b.m.blood((8, 0, 84), 17, 0.9)
    b.m.blood((14, 0, 150), 11, 0.9)
    b.m.blood((4, -12, 62), 12, 0.7)
    return b


def rotten():
    """Three weeks in the rain. What was soft in him has moved on."""
    b = Body("rotten", "ROTTINGS", 7)
    rows = [(0, 0, 79, 8, 11.5), (0.5, 0, 85, 11, 15), (2.4, 0, 93, 14, 16.6), (3.4, 0, 101, 15.2, 16.8), (2.4, 0, 110, 13, 15.4), (0.8, 0, 120, 11.6, 16.4), (-0.4, 0, 131, 10.8, 18.2), (-0.6, 0, 139, 7.8, 13.2), (0, 0, 145, 5.2, 6.2), (0, 0, 148, 0, 0)]
    b.trunk(rows, "bloated")
    b.ribs((-1,), out=-0.7)
    # On the left the ribs have come through
    b.add(ball(9.6, 10.5, 12, 12, 9), "gore", (2.6, 8.6, 123), tint=(0.42, 0.34, 0.36))
    b.ribs((1,), "bone", 1.15, 5, 0.6, 12)
    b.m.press((18, -3, 97), (8, 9, 8), 6, (-1, 0, 0))
    b.tangle((11, -3, 95), (6.4, 8.4, 8), 11, 2.3, tint=(0.82, 0.86, 0.72))
    for k, (y, long) in enumerate(((-8, 13), (-3, 21), (2, 15))):
        b.line([(16, y, 92), (17.6, y, 86), (15, y * 1.1, 90 - long)], [2.3, 2.0, 0.8], "gore", "torso", count=8, sides=6)
    for side in (1, -1):
        b.arm(side, (4.8, 6.0, 4.4, 4.2, 4.0, 3.0), grip=0.9 if side > 0 else 0.3)
        b.leg(side, (8.2, 7.2, 5.4, 5.4, 5.0, 3.7, 3.3))
    # Bone at an elbow and a shin, where it was thinnest
    long_bone_of(b, (-4.6, 32, 120), (-1.8, 44, 104), 2.0, "armL")
    long_bone_of(b, (4.6, -12.8, 42), (2.2, -13.8, 15), 2.0, "legR")
    b.breeches(1, 36, 5, (10.6, 9.0, 7.6, 7.6))
    b.breeches(-1, 70, 6, (10.6, 10.0, 9.4, 9.0))
    belt = [(1.4, 0, 82, 13.0, 16.6), (1.8, 0, 90, 14.2, 17.2), (1.8, 0, 93, 13.6, 16.8), (1.8, 0, 94, 0, 0)]
    b.add(loft(belt, 16), "rag", bone="skirt", mark="~b", colors="SACKS", sub=1)
    b.tatters(belt, 8, 9, 20, start=-60, end=250)
    # One sleeve and the shoulder that it hangs from
    b.line([(-4, -4, 143), (-3, -13, 142), (-1, -21, 138), (-2, -29, 127), (-2, -35, 118)], [5.5, 7.4, 8.0, 7.0, 7.4], "rag", "armR", "~s", count=12, sides=10, colors="SACKS")
    b.head(1.05, 22, tresses="TRESSES", long=22)
    b.m.blood((17, -3, 92), 17, 1.0)
    b.m.blood((8, 11, 118), 11, 0.7)
    b.m.blood((14, 0, 148), 9, 0.6)
    b.m.blood((6, 0, 74), 14, 0.7)
    return b


def long_bone_of(b, p, q, radius, bone):
    """A bone with its two heads, as part of the skin."""
    p, q = np.array(p, float), np.array(q, float)
    b.line([tuple(p + (q - p) * t) for t in (0, 0.1, 0.24, 0.5, 0.76, 0.9, 1)], [radius * k for k in (1.3, 1.75, 1.05, 0.9, 1.05, 1.65, 1.2)], "bone", bone, count=13, sides=8)


def skeletal():
    """Crows, foxes and a winter. The sinews still hold him together."""
    b = Body("bones", "ROTTINGS", 11)
    b.rows = [(0, 0, 104, 7, 8), (0.4, 0, 110, 9.4, 13), (0.6, 0, 120, 11.2, 16), (0, 0, 130, 10.4, 16.6), (-0.6, 0, 138, 7.6, 12.4), (0, 0, 143, 4, 5)]
    b.add(loft([(0, 0, 106, 4, 5), (0.2, 0, 112, 7.6, 11), (0.2, 0, 121, 9.0, 13.6), (-0.4, 0, 131, 8.4, 14), (-0.6, 0, 138, 5.6, 9.6), (0, 0, 142, 0, 0)], 14), "gore", sub=2, tint=(0.34, 0.27, 0.3))
    b.ribs((1, -1), "bone", 1.35, 6, 0.4, 12)
    b.line([(10.6, 0, 134), (11.8, 0, 126), (11, 0, 116)], [1.8, 2.4, 1.5], "bone", count=8)
    for side in (1, -1):
        b.line([(6, 1.5 * side, 137), (4.5, 9 * side, 140), (-1, 19 * side, 139)], [1.6, 1.8, 2.3], "bone", count=8)
        b.line([(-7, 7 * side, 138), (-9, 11 * side, 130), (-8, 8 * side, 122)], [2.0, 4.2, 1.5], "bone", count=7)
    for i in range(11):
        z = 88 + i * 5.2
        b.add(ball(3.1, 3.4, 2.5, 9, 7), "bone", (-4.5 + 3.0 * math.sin((z - 88) / 20), 0, z))
    # The basin, and rags of skin that hang in it
    b.add(loft([(0, 0, 80, 5, 8), (0, 0, 86, 7.4, 12), (-0.6, 0, 92, 7.8, 13.6), (-1, 0, 96, 6, 12), (-1, 0, 97, 0, 0)], 14), "bone", sub=2)
    b.add(ball(6.4, 9, 6.4, 11, 8), "gore", (0.6, 0, 93), tint=(0.45, 0.36, 0.38))
    for k, (y, top, low) in enumerate(((-6, 112, 86), (3, 110, 92), (8, 114, 97), (-1, 108, 80))):
        b.line([(6.5, y, top), (8.6, y * 0.9, (top + low) / 2), (7.4, y * 1.05, low)], [1.7, 2.2, 0.9], "flesh" if k % 2 else "skin", count=8, sides=6)
    # His left side is bare, and the right one only half
    long_bone_of(b, (-1, 20, 138), (-2, 37, 116), 2.5, "armL")
    long_bone_of(b, (-2.4, 36.6, 114), (4, 53, 93), 2.0, "armL")
    b.line([(0.4, 38.6, 113), (4, 46, 103), (6, 54.5, 94)], [1.3, 1.1, 1.3], "bone", "armL", count=8, sides=6)
    b.claw(1, 0.5, "bone", 0.72)
    b.arm(-1, (4.6, 5.6, 4.0, 3.9, 3.8, 2.9), grip=0.6)
    long_bone_of(b, (0, 9, 88), (2, 12, 49), 3.0, "legL")
    long_bone_of(b, (2, 12, 46), (-1, 14, 9), 2.6, "legL")
    b.line([(-5, 14, 4.4), (1, 14.2, 5), (9, 15.6, 3.4), (16, 17, 2)], [2.6, 3.0, 3.0, 1.8], "bone", "legL", count=8)
    b.leg(-1, (7.2, 6.2, 4.6, 4.8, 4.2, 3.3, 3.0))
    for k in range(4):
        a = math.tau * k / 4
        b.line([(1 + 3.4 * math.cos(a), 10 + 3.4 * math.sin(a), 84), (1.4 + 4 * math.cos(a), 10.6 + 4 * math.sin(a), 74), (2 + 2.6 * math.cos(a), 11 + 2.6 * math.sin(a), 66 - 5 * (k % 2))], [2.6, 2.2, 0.8], "flesh", "legL", count=6, sides=6)
    b.breeches(-1, 58, 15, (9.4, 8.6, 7.6, 7.6))
    wrap = [(0, 0, 80, 11.4, 15.2), (0, 0, 88, 10.4, 15.0), (-0.6, 0, 93, 9.6, 14.8), (-0.6, 0, 94, 0, 0)]
    b.add(loft(wrap, 16), "rag", bone="skirt", mark="~b", colors="SACKS", sub=1)
    b.tatters(wrap, 12, 9, 24, start=-20, end=300)
    # A shawl of what was a coat, over one shoulder
    shawl = [(-0.8, 13.6, 20.4, 141), (0, 14.0, 20.4, 131), (0.4, 13.4, 18.4, 120), (0.6, 12.6, 16.4, 108)]
    b.add(skirt(shawl, 9, 9, 16, 0.06, math.radians(168), math.radians(318), 2.4), "rag", bone="torso", mark="~s", colors="SACKS", sub=1)
    skull = b.head(0.9, 31, colors="ROTTINGS", hair=False)
    b.add(moved(skull, ([(x - 0.6, y, z + 1.2) for x, y, z in ball(10.9, 9.2, 10.2, 14, 10)[0]], ball(10.9, 9.2, 10.2, 14, 10)[1])), "bone", bone="head", sub=2)
    for side in (1, -1):
        b.line([skull((9.6, 1.6 * side, 2.8)), skull((9.4, 5.4 * side, 3.0)), skull((4, 8.6 * side, 0.6))], [1.5, 1.8, 1.4], "bone", "head", count=7, sides=6)
        b.line([skull((10.8, 3.0 * side, -4.6)), skull((8.2, 7.0 * side, -3.8)), skull((2, 8.8 * side, -3))], [1.5, 2.0, 1.3], "bone", "head", count=7, sides=6)
        b.add(ball(3.3, 3.1, 3.0, 9, 7), "gore", skull((9.0, 4.0 * side, -0.6)), bone="head", tint=(0.1, 0.08, 0.1))
    b.add(ball(1.8, 1.5, 2.4, 8, 6), "gore", skull((12.0, 0, -3.2)), bone="head", tint=(0.1, 0.08, 0.1))
    b.locks([(skull((-7, y, 5)), (-1, y / 9, 0)) for y in (-6, 0, 5)], 3, 20, "TRESSES")
    b.m.blood((9, 0, 110), 15, 0.8)
    b.m.blood((2, -10, 86), 14, 0.7)
    return b


def soldier():
    """He came with an army. The quilted coat was good against rain."""
    b = Body("soldier", "CADAVERS", 17)
    b.trunk(STARVED)
    coat = [(0.6, 0, 70, 15.0, 19.4), (0.6, 0, 80, 14.0, 18.0), (0.6, 0, 90, 12.4, 16.2), (0.6, 0, 99, 11.2, 14.6), (0.8, 0, 110, 12.2, 16.2), (0.6, 0, 122, 13.8, 19.2), (-0.4, 0, 132, 12.8, 20.6), (-0.6, 0, 140, 9.4, 15.0), (0, 0, 146, 6.6, 7.8), (0, 0, 147, 0, 0)]
    b.add(loft(coat, 18), "rag", bone="torso", mark="~s", colors="SACKS", sub=2, path=[(0, 0, 70), (0, 0, 147)])
    b.rows = coat
    b.add(loft([(0.6, 0, 69, 15.6, 20.0), (0.6, 0, 80, 14.6, 18.6), (0.6, 0, 88, 13.0, 16.8), (0.6, 0, 89, 0, 0)], 18), "rag", bone="skirt", mark="~s", colors="SACKS", sub=1)
    b.tatters([(0.6, 0, 69, 15.6, 20.0)], 21, 12, 13, start=0, end=360)
    # Seams of the quilt, a belt, and a strap for a sword that is gone
    for a in (28, 62, 96, 130, 164, 196, 230, 264, 298, 332):
        b.line([on_body(coat, a, z, 0.3) for z in (92, 104, 116, 128, 136)], [1.3, 1.7, 1.9, 1.8, 1.0], "rag", "torso", "~s", count=9, sides=6, colors="SACKS")
    b.line([on_body(coat, a, 96, 0.9) for a in range(0, 361, 30)], [2.0] * 3, "leather", "torso", count=26, sides=6)
    b.line([on_body(coat, a, z, 1.0) for a, z in ((150, 137), (100, 138), (56, 130), (20, 120), (-20, 108), (-60, 98))], [2.0] * 3, "leather", "torso", count=18, sides=6)
    b.add(ball(2.2, 3.4, 3.2, 8, 6), "metal", (13, 0, 96))
    # The hole in it, what was behind, and three shafts that somebody broke off
    b.m.press((14, -5, 110), (8, 7, 8), 6, (-1, 0, 0))
    b.tangle((8.6, -5, 109), (5.0, 6.6, 7), 13, 2.1, 0.8)
    for y, z, lean in ((8, 126, 5), (-3, 133, -4), (11, 104, 8)):
        b.line([(8, y, z), (16, y + lean * 0.3, z + 2), (25, y + lean * 0.6, z + 3.5)], [1.5, 1.35, 1.3], "wood", "torso", count=5, sides=6)
    for side in (1, -1):
        f = lambda *p: (p[0], p[1] * side, p[2])
        s = "L" if side > 0 else "R"
        b.arm(side, grip=0.7 if side > 0 else 0.4)
        sleeve = [f(0, 13, 139), f(-1, 21, 137), f(-2, 29, 126), f(-2, 37, 115), f(0, 42, 108)][:5 if side < 0 else 4]
        b.line(sleeve, [8.0, 8.8, 7.6, 7.2, 7.4][:len(sleeve)], "rag", f"arm{s}", "~s", count=12, sides=10, colors="SACKS")
        b.leg(side, foot=False)
        b.breeches(side, 34, 30 + side, (10.2, 8.8, 7.2, 6.8))
    b.line([(1, 45, 105), (3.6, 51.6, 94.6)], [5.6, 4.9], "leather", "armL", count=5, sides=9)
    # One boot. Somebody had use for the other.
    b.line([(0.4, 12.6, 38), (-1.6, 13.6, 22), (-1, 14, 9)], [7.4, 5.8, 5.2], "leather", "legL", count=9, sides=10)
    b.line([(-5.5, 14, 4.8), (1, 14.2, 5.6), (9, 15.4, 4.4), (18, 17, 3.4)], [4.4, 5.0, 4.8, 3.2], "leather", "legL", count=9, sides=9)
    b.line([(-5, -14, 4.6), (0, -14.2, 5.6), (8, -15.4, 4.0), (17, -17, 2.6)], [3.6, 4.3, 4.4, 2.6], "skin", "legR", count=9, dead=(46, 6))
    # Mail over the head, with the face bare
    head = b.head(0.6, 44, hair=False)
    hood = ball(11.6, 10.4, 11.4, 16, 11)
    b.add(moved(head, ([(x - 3.0, y, z + 1.4) for x, y, z in hood[0]], hood[1])), "mail", bone="head", sub=1)
    b.add(loft([(-0.6, 0, 137, 11.6, 17), (-0.2, 0, 142, 9.6, 12.4), (0.4, 0, 148, 8, 9.2), (1.2, 0, 154, 7.6, 8.8), (1.2, 0, 155, 0, 0)], 16), "mail", bone="neck", sub=1)
    b.m.blood((14, -5, 106), 17, 1.0)
    b.m.blood((14, 8, 126), 9, 0.9)
    b.m.blood((14, -3, 133), 8, 0.8)
    b.m.blood((16, 0, 152), 9, 0.8)
    b.m.blood((8, -12, 74), 14, 0.8)
    return b


# The pieces. Each stands around its own origin.

def hood():
    """A sack over a head, and the mouth that breathed through it. Its origin is the middle of the head."""
    b = Body("hood", "CADAVERS", 1)
    b.bone = lambda name, mark="": "hood.all"
    place = frame_at((0, 0, 0), (1, 0, 0), (0, 0, 1), 1.26)
    b.add(moved(place, loft([(-1, 0, -14, 7.4, 7.4), (0.4, 0, -10, 8.8, 8.8), (1, 0, -4, 11.2, 10.2), (0, 0, 3, 11.8, 10.6), (-1, 0, 8, 9.8, 9.0), (-1.8, 0, 12, 5, 5), (-1.8, 0, 13, 0, 0)], 14)), "rag", colors="SACKS", sub=2, detail=1.5, tint=(1.0, 0.94, 0.86))
    b.m.press(place((12, 0, -5)), (4, 5, 5), 3.0, (-1, 0, 0))
    b.line([place((-1 + 9.0 * math.cos(a), 9.0 * math.sin(a), -11.5)) for a in (math.tau * k / 10 for k in range(11))], [1.5] * 3, "rope", count=20, sides=6, thick=1.5)
    b.m.blood(place((12, 0, -5)), 12, 1.0)
    return b


def stump():
    """Where a limb was torn off. The limb comes from below and ends at the origin."""
    b = Body("stump", "CADAVERS", 2)
    b.bone = lambda name, mark="": "stump.all"
    b.add(rock(6.2, 6.2, 4.6, 5, 0.16, 11, 8), "flesh", (0, 0, -0.5), sub=1)
    b.line([(0, 0, -2), (0.4, 0, 5), (0.2, 0.2, 10)], [2.3, 2.1, 2.4], "bone", count=6)
    for k, (dx, dy) in enumerate(((1, 0.2), (-0.4, 1.3), (-0.6, -1.2))):
        b.line([(0.3 + dx * 0.8, dy * 0.8, 8), (0.3 + dx * 1.3, dy * 1.2, 13.5 - k)], [1.3, 0.3], "bone", count=4, sides=5)
    for k in range(6):
        a, long = math.tau * k / 6 + 0.3, (9, 5, 12, 6, 8, 4)[k]
        c, s = math.cos(a), math.sin(a)
        b.line([(4.6 * c, 4.6 * s, -2), (5.0 * c, 5.0 * s, long * 0.4), (3.6 * c, 3.6 * s, long)], [2.2, 1.8, 0.5], "flesh" if k % 2 else "gore", count=6, sides=6)
    b.m.blood((0, 0, 0), 12, 0.7)
    return b


def waist():
    """Where a body was torn in two, seen from the half that comes from above and ends at the origin."""
    b = Body("waist", "CADAVERS", 3)
    b.bone = lambda name, mark="": "waist.all"
    b.add(loft([(0, 0, -5, 6, 9), (0, 0, -3, 9, 12.4), (0, 0, 2, 10, 13.6), (0, 0, 5, 7, 10), (0, 0, 6, 0, 0)], 16), "flesh", sub=2)
    for i in range(4):
        b.add(ball(3.3, 3.8, 2.7, 9, 7), "bone", (-4.5 - i * 0.7, 0.4 * i, -4 - i * 5.0))
    for k in range(9):
        a, long = math.tau * k / 9, (11, 6, 15, 7, 12, 5, 9, 14, 8)[k]
        c, s = math.cos(a), math.sin(a)
        b.line([(8.0 * c, 11.0 * s, 1), (8.8 * c, 12.2 * s, -long * 0.5), (7.0 * c, 10.0 * s, -long)], [3.0, 2.6, 0.6], ("flesh", "skin", "gore")[k % 3], count=6, sides=6)
    b.line([(3, 4, -1), (6, 7, -9), (3, 2, -16), (5, -5, -10), (2, -4, -2)], [2.3] * 3, "entrail", count=18, sides=7)
    b.m.blood((0, 0, -4), 17, 0.8)
    return b


def hanging():
    """Entrails that hang from an opening at the origin, about 76 long. They hang in loops, as they lay in the belly."""
    b = Body("hanging", "CADAVERS", 4)
    b.bone = lambda name, mark="": "hanging.all"
    b.add(rock(5, 7.6, 6, 7, 0.14, 11, 8), "gore", (-1, 0, 0), tint=(0.6, 0.5, 0.55))
    for k, (y0, y1, long, x) in enumerate(((-5.4, 1.2, 73, 3.4), (0.6, 5.8, 47, 5.6), (-2.6, 3.4, 29, 7.4))):
        low = (y0 + y1) / 2 + 1.6 * (-1) ** k
        b.line([(x - 4, y0 * 0.7, 2), (x + 1.4, y0, -3), (x + 0.6, y0 - 1.6, -long * 0.34), (x - 0.6, y0 + 1.0, -long * 0.68), (x - 1, low, -long), (x - 1.6, y1 + 1.2, -long * 0.64), (x - 0.4, y1 - 0.8, -long * 0.3), (x + 0.8, y1, -3), (x - 4, y1 * 0.7, 2)],
               [2.2, 2.5, 2.2, 2.6, 2.9, 2.5, 2.2, 2.4, 2.2], "entrail", count=44, sides=8)
    b.line([(4, 6, -2), (6, 8, -14), (4.6, 8.8, -32), (5, 8, -56)], [1.8, 1.5, 1.8, 0.6], "gore", count=14, sides=6)
    b.m.blood((2, 0, -4), 18, 0.7)
    return b


def lying():
    """The same on the ground, where something pulled at them: a heap at the origin, and a trail along +X of about 70."""
    b = Body("lying", "CADAVERS", 5)
    b.bone = lambda name, mark="": "lying.all"
    b.add(ball(13, 15, 3.4, 14, 8), "gore", (0, 0, 1.2), tint=(0.5, 0.4, 0.44))
    rng, heap = random.Random(8), []
    for i in range(24):
        t = i * 0.62
        heap.append((11 * math.sin(1.31 * t + 0.4), 13 * math.sin(0.91 * t), 3.4 + 2.6 * (0.5 + 0.5 * math.sin(2.2 * t))))
    b.line(heap, [2.2, 2.7, 2.4, 2.8, 2.3, 2.6], "entrail", count=70, sides=8)
    b.line([(8, 3, 4), (18, 8, 2.6), (27, 0, 2.4), (34, -7, 2.4), (43, -2, 2.4), (49, 6, 2.2), (58, 5, 2.2), (69, -4, 1.6)], [2.5, 2.6, 2.2, 2.7, 2.3, 2.6, 2.1, 0.8], "entrail", count=34, sides=8)
    b.line([(6, -6, 3), (17, -10, 2), (27, -14, 1.8), (36, -11, 1.4)], [2.2, 1.9, 1.6, 0.6], "gore", count=14, sides=6)
    b.m.blood((0, 0, 2), 20, 0.7)
    return b


def gather(m):
    """Everybody in one figure, a step apart."""
    for k, make in enumerate((fresh, rotten, skeletal, soldier, hood, stump, waist, hanging, lying)):
        b = make()
        place(m, b, (76 * k, 0, 0) if k < 4 else ((285, -52, 150), (285, -12, 150), (285, 36, 150), (285, 30, 92), (265, -36, 20))[k - 4])
    m.palette = 72
    m.melt = 3


def place(m, b, offset):
    o = np.array(offset, float)
    to = lambda p: tuple(float(v) for v in np.array(p, float) + o)
    for part in b.m.parts:
        bone = part["bone"]
        m.parts.append({**part, "verts": [to(v) for v in part["verts"]], "path": [to(v) for v in part["path"]] if part["path"] else None, "fuse": b.name if part["fuse"] else None,
                        "bone": (lambda p, bone=bone: bone(tuple(np.array(p) - o))) if callable(bone) else bone})
        if part["rules"].get("dead"):
            m.parts[-1]["rules"] = {**part["rules"], "dead": tuple(z + offset[2] for z in part["rules"]["dead"])}
    for at, radius, depth, way, _ in b.m.presses:
        m.presses.append((to(at), radius, depth, way, b.name))
    for spot, radius, amount in b.m.stains:
        m.stains.append((to(spot), radius, amount))
    m.offsets = {**getattr(m, "offsets", {}), b.name: to((0, 0, 0))}


def figure():
    m = Sculpted(NAME)
    gather(m)
    names = []
    for part in m.parts:
        for p in part["verts"][::3] + part["verts"][-1:] if callable(part["bone"]) else part["verts"][:1]:
            names += [n for n, _ in (part["bone"](p) if callable(part["bone"]) else ((part["bone"], 1.0),))]
    for name in sorted(set(names)):
        m.bone(name, (0, 0, 0))
    return m


# Colours that only the dead have

def dyes(paintwork):
    ramp, at, step, fbm, ridge = paintwork.ramp, paintwork.at, paintwork.step, paintwork.fbm, paintwork.ridge
    paintwork.CADAVERS = ramp("0c0b15", "20202e", "3b3e4c", "5e636c", "81868a", "a3a59f", "c4c2b2")
    paintwork.ROTTINGS = ramp("0a0c0c", "1a1e18", "33372a", "52543f", "736e55", "948a6d", "b6aa88")
    paintwork.SACKS = ramp("121017", "28252b", "423d41", "5f5856", "7a726d", "948b83", "aea598")
    # What is on them has been drying for days
    paintwork.GORE = ramp("0e0207", "220409", "3c070c", "5c0b10", "7e1516", "a8402f", "d48a72")
    paintwork.ENTRAILS = ramp("10040a", "290a13", "4b1822", "742f35", "965050", "b87b6c", "dbb295")

    def rag(s):
        """Cloth in long folds. Its colour comes from the corners of the model, so there is almost none in the painting."""
        q = s.fibres(7)
        s.color = at(paintwork.SACKS, s.light + 0.02 + 0.11 * fbm(q, 4.5, 2, 511) + 0.03 * fbm(s.p, 1.2, 2, 512))
        s.over(at(paintwork.SACKS, s.light - 0.24), 0.55 * step(0.66, 0.96, ridge(q, 9, 513, 1)))
        s.over(at(paintwork.MUDS, s.light - 0.06), 0.5 * step(0.14, 0.34, fbm(s.p, 13, 2, 514)))
        s.over(at(paintwork.SACKS, s.light + 0.12), 0.4 * s.worn)
        threads = np.maximum(np.sin(s.p[:, 2] * 7.5), np.sin((s.p[:, 0] + s.p[:, 1]) * 7.5))
        s.relief, s.rough = 0.03 * threads, np.full(len(s.p), 0.86, np.float32)
        s.thin[:] = 0.12

    def entrail(s):
        """Wet, grey and red, with fat on it and the blue of old blood."""
        s.color = at(paintwork.ENTRAILS, s.light - 0.03 + 0.16 * fbm(s.p, 3.2, 2, 501) + 0.05 * np.sin(s.along * 2.1))
        s.over(at(paintwork.BRUISED, s.light - 0.08), 0.55 * step(0.05, 0.35, fbm(s.p, 6, 2, 502)))
        s.over(at(paintwork.EGGS, s.light + 0.05), 0.35 * step(0.7, 0.95, ridge(s.p, 3.4, 503)))
        s.over(at(paintwork.GORE, s.light * 0.5), 0.75 * s.deep)
        s.rough = 0.17 + 0.08 * fbm(s.p, 1.5, 2, 504)
        s.relief = 0.05 * np.sin(s.along * 2.1)
        s.thin[:] = 0.2
    paintwork.PAINTS |= {"entrail": entrail, "rag": rag}


def register():
    import characters
    characters.SCULPTED[NAME] = (gather, "", 176, BUDGET, TEXELS, VOXEL)
    characters.sculpture = lambda name: (figure(), BUDGET, TEXELS, VOXEL)


def thin_out():
    """Turns the low model of sculpt.py into what deadkit.py reads: every body and piece on its own, the bodies in three steps."""
    import bpy
    with np.load(BAKED / f"{NAME}.npz") as data:
        verts, faces, uvs = data["verts"], data["faces"], data["uvs"]
        bones, index, share = [str(n) for n in data["bones"]], data["weight_bones"], data["weight_shares"] / 255.0
    offsets, owner = figure().offsets, np.array([bones[i[0]].split(".")[0] for i in index])
    result = {"bones": np.array(bones)}
    for name in (*BODIES, *PIECES):
        mine = np.nonzero(owner[faces[:, 0]] == name)[0]
        used, flat = np.unique(faces[mine], return_inverse=True)
        v, f = verts[used] - np.array(offsets[name], np.float32), flat.reshape(-1, 3)
        weight_bones, weight_shares = index[used], share[used]
        for lod, wanted in enumerate(LODS if name in BODIES else (0,)):
            mesh = bpy.data.meshes.new("lod")
            mesh.from_pydata(v.tolist(), [], f.tolist())
            mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", uvs[mine].ravel())
            item = bpy.data.objects.new("lod", mesh)
            bpy.context.collection.objects.link(item)
            if wanted and wanted < len(f):
                modifier = item.modifiers.new("d", "DECIMATE")
                modifier.ratio, modifier.use_collapse_triangulate = wanted / len(f), True
            low = bpy.data.meshes.new_from_object(item.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            low.calc_loop_triangles()
            p = np.empty(len(low.vertices) * 3, np.float32)
            low.vertices.foreach_get("co", p)
            p = p.reshape(-1, 3)
            loops_of, corners = np.empty(len(low.loop_triangles) * 3, np.int32), np.empty(len(low.loop_triangles) * 3, np.int32)
            low.loop_triangles.foreach_get("loops", loops_of)
            low.loop_triangles.foreach_get("vertices", corners)
            uv = np.empty(len(low.loops) * 2, np.float32)
            low.uv_layers[0].data.foreach_get("uv", uv)
            near = np.array([int(np.argmin(((v - q) ** 2).sum(axis=1))) for q in p])
            key = f"{name}{lod}"
            result |= {f"{key}_v": p, f"{key}_f": corners.reshape(-1, 3).astype(np.uint16), f"{key}_uv": uv.reshape(-1, 2)[loops_of].reshape(-1, 3, 2), f"{key}_b": weight_bones[near].astype(np.uint8), f"{key}_s": weight_shares[near].astype(np.float32)}
            print(key, len(corners) // 3)
    np.savez_compressed(BAKED / f"{NAME}.npz", **result)


if __name__ == "__main__":
    if "bpy" in sys.modules or "--" in sys.argv:
        import sculpt
        register()
        sculpt.SURFACES["entrail"] = lambda part, p, n: 0.35 * sculpt.fbm(p, 4, 2, 505)
        sculpt.SURFACES["rag"] = sculpt.robe
        sculpt.sculpt(NAME, 0, "--draft" in sys.argv)
        thin_out()
    else:
        import paintwork
        register()
        dyes(paintwork)
        print(paintwork.paint(NAME))
