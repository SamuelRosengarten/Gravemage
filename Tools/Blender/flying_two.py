"""What leaves the hands of the Ranger and the Alchemist: the vial in the air and the hawk of bones. +X is where they fly, +Z is up. Centimetres."""

import math

from arms import BRASS
from brood import frame_at, moved, put
from flasks import blown, spilt
from heroes_ranger import feather
from oathbound import long_bone, rim
from rpg_mesh import ball


def vial(m):
    """Neck first and already half out of its cork. Coloured by the game, so its light is white and green only."""
    blown(m, [(0, 11), (2.4, 11), (2.5, 9.6), (1.8, 8.6), (1.9, 5.5), (3.4, 3.4), (7.0, 0), (8.2, -4.5), (7.2, -9.5), (4, -12.2), (0, -12.8)], colors="ACIDS", fill=lambda q: 4.0 - q[:, 0] + 0.25 * q[:, 2], depth=18, glow=0.34, lighter=-0.05)
    put(m, [(9.5, 0, 0), (13.6, 0.3, 0.4)], [1.7, 2.1], "wood", None, count=4, sides=11, sub=1, share=0.5)
    rim(m, [(7.0, 2.2 * math.cos(a), 2.2 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 0.6, None, closed=True, count=18, share=0.3, **BRASS)
    for y, z, long in ((3.0, 2.0, 15), (-3.4, -1.0, 19), (0.5, -3.6, 12)):
        # What it loses on the way
        spilt(m, (-10, y, z), (-1, 0, 0), long, radius=1.3)


def bone_hawk(m):
    """He called it back. Not all of it came."""
    bone = dict(paint="bone", bone=None, colors="IVORIES")
    put(m, [(13, 0, 1), (6, 0, 2), (-4, 0, 1.4), (-15, 0, 0)], [1.2, 1.5, 1.4, 0.8], count=16, sides=8, sub=1, share=0.6, **bone)
    for i in range(5):
        x, r = 8 - 3.6 * i, 4.6 - 0.35 * i
        for s in (1, -1):
            put(m, [(x, 0.4 * s, 1.8), (x - 1, r * s, 0), (x - 0.4, r * 0.7 * s, -4), (x + 1.2, 0.3 * s, -5.4)], [0.55, 0.7, 0.6, 0.4], count=10, sides=6, sub=0, share=0.3, **bone)
    put(m, [(11, 0, -3), (3, 0, -6.6), (-7, 0, -5)], [0.6, 1.3, 0.5], count=9, sides=7, flat=1.8, sub=0, share=0.4, **bone)
    # The skull, all beak
    place = frame_at((18, 0, 3), (1, 0, -0.15), (0, 0, 1), 1.0)
    m.add(moved(place, ball(4.2, 3.2, 3.3, 14, 10)), "bone", sub=1, fuse="skull", share=0.7, colors="IVORIES")
    put(m, [place((2.5, 0, 0.4)), place((7, 0, 0.4)), place((9.6, 0, -1.4)), place((9.4, 0, -4.2))], [2.4, 1.7, 1.2, 0.1], "horn", None, count=12, sides=9, sub=1, share=0.5, colors="SOOTS")
    for s in (1, -1):
        m.press(place((1.2, 3.4 * s, 0.5)), 1.8, 1.5, (0, -s, 0), "skull")
        m.add(ball(1.15, 0.9, 1.15, 10, 7), "lit", place((1.2, 2.3 * s, 0.5)), sub=1, share=0.3, colors="HOTS", glow=0.8)
        # Arm, hand, and the feathers that were worth keeping
        a, b, c, d = (6, 2.5 * s, 2), (1, 15 * s, 7), (9, 27 * s, 6), (4, 37 * s, 3)
        long_bone(m, a, b, 0.95, None), long_bone(m, b, c, 0.8, None), long_bone(m, c, d, 0.6, None)
        for k in range(12):
            t = k / 11
            bone_of = int(min(2, t * 3))
            p = tuple(u + (v - u) * (t * 3 - bone_of) for u, v in zip(*((a, b), (b, c), (c, d))[bone_of]))
            if k in (3, 8):
                continue
            feather(m, p, (-1.0 + 0.55 * t, s * (0.10 + 0.95 * t), -0.10), (0, 0, 1), 15 + 9 * t, 4.8, None, droop=0.12, rows=6, columns=3, share=0.45, tint=(0.8, 0.76, 0.74), bars=3.0)
        for k in range(3):
            put(m, [(-4, 1.6 * s, -4), (-9, (1.8 + k) * s, -7.5), (-11.5 + k, (1.6 + 1.3 * k) * s, -10)], [0.6, 0.55, 0.08], "horn", None, count=7, sides=6, sub=0, share=0.25, colors="SOOTS")
    for k in range(5):
        y = (k - 2) * 0.35
        feather(m, (-14, y * 2, 0), (-1, y * 0.8, -0.05), (0, 0, 1), 19 - abs(y) * 5, 4.8, None, rows=6, columns=3, share=0.45, tint=(0.8, 0.76, 0.74), bars=4.0)


THINGS = {"SM_Vial": (vial, 500, True), "SM_BoneHawk": (bone_hawk, 1500, True)}
