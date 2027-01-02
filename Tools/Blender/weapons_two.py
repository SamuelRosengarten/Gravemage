"""The bows of bows.py and the flasks of flasks.py as sets for armoury.py, whole and in halves for the forge.

A bow is cut above the hand: the head is the upper limb with the string, the grip is the handle with the lower limb. A flask is cut below the
neck. A part may say for itself where it goes: half="head" or half="grip".
"""

import numpy as np

import bows
import flasks
import flying_two
from arms import BRASS, DARK
from halves import Joint, clipped, collar, ending, named
from sculpted import Sculpted

JOINT = Joint(2.6, 2.8, 4.0, 1.6, 2.8, 99.0)
KINDS = {**{name: (bows.AT, kind) for name, kind in bows.JOINTS.items()}, **{name: (flasks.AT, kind) for name, kind in flasks.JOINTS.items()}}


def split(whole, at):
    """The parts of the head and those of the grip."""
    head, grip = [], []
    for part in whole.parts:
        x = np.array(part["verts"])[:, 0]
        goes = part["rules"].get("half")
        if goes:
            (head if goes == "head" else grip).append(part)
        elif x.min() < at - 1.2 and x.max() > at + 1.2:
            grip.append(clipped(part, at - JOINT.back - 0.3, -1))
            head.append(clipped(part, at + 0.4, 1))
        else:
            (head if (x.min() + x.max()) / 2 > at else grip).append(part)
    return [p for p in head if p], [p for p in grip if p]


def half(name, builder, which):
    """A builder for one half, moved so that the joint is the origin. As half() of halves.py."""
    at, kind = KINDS[name]

    def build(m):
        from armoury import shifted
        whole = Sculpted(name)
        builder(whole)
        move = lambda p: (p[0] - at, p[1], p[2])
        mine = split(whole, at)[0 if which == "Head" else 1]
        m.parts += [{**shifted(part, (-at, 0.0, 0.0)), "bone": None} for part in mine]
        own = {p["fuse"] for p in mine} | {p["group"] for p in mine}
        beyond = lambda p: (p[0] > at) == (which == "Head")
        m.presses += [(move(p), *rest) for p, *rest in whole.presses if (rest[-1] is None or rest[-1] in own) and beyond(p)]
        m.stains += [(move(p), *rest) for p, *rest in whole.stains if beyond(p)]
        if which == "Head":
            collar(m, kind, JOINT)
        else:
            ending(m, JOINT, DARK if kind == "brass" else {**BRASS, "rust": 0.3} if kind == "iron" else dict(colors="STEELS", rust=0.6))
    return build


def whole(things, triangles):
    return {f"SM_Weapon_{name}": (builder, triangles, True) for name, builder in things.items()}


def halved(things, head, grip):
    """Heads first, then the grips in the same order."""
    return {named(f"SM_Weapon_{name}", which): (half(name, builder, which), count, True) for which, count in (("Head", head), ("Grip", grip)) for name, builder in things.items()}


def sets(Set):
    """In the hand the halves are seen, so those of the bosses have the larger texture."""
    path, looks = "/Game/Weapons", dict(grain=0.85, cluster=0.42, palette=256)
    bow = lambda things: {name: b for name, (b, _) in things.items()}
    arrows = {f"SM_Weapon_{name}_Off": (arrow, 260, True) for name, (_, arrow) in {**bows.COMMON, **bows.BOSSES}.items()}
    make = lambda things, texels, spacing, columns, pairs=False: Set(path, things, texels, 0.30, spacing, columns, looks["grain"], looks["cluster"], looks["palette"], pairs)
    return {
        "Flying": make(flying_two.THINGS, 512, (90, 60), 2),
        "Bows": make({**whole(bow(bows.COMMON), 2300), **arrows}, 1024, (46, 112), 4),
        "BossBows": make(whole(bow(bows.BOSSES), 2900), 1024, (46, 112), 2),
        "BowHalves": make(halved(bow(bows.COMMON), 1700, 1000), 1024, (46, 112), 4, True),
        "BossBowHalves": make(halved(bow(bows.BOSSES), 2100, 1200), 2048, (46, 112), 2, True),
        "Flasks": make(whole(flasks.COMMON, 1800), 1024, (52, 60), 4),
        "BossFlasks": make(whole(flasks.BOSSES, 2300), 1024, (52, 60), 2),
        "FlaskHalves": make(halved(flasks.COMMON, 1600, 500), 1024, (52, 60), 4, True),
        "BossFlaskHalves": make(halved(flasks.BOSSES, 2100, 600), 2048, (52, 60), 2, True),
    }
