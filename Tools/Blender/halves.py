"""Every weapon in two halves, for the forge: any head fits any grip of its class. Design: docs/FORGE.md.

A half is cut out of the builder of the whole weapon (arms.py, staffs.py), so there is one drawing for both. The joint lies at x = AT of the
weapon, behind the guard or under the head, and is the origin of both halves. Every grip of a class ends in the same ring and every head
begins with a collar of the same size, which the ring slips into: an iron band, a rope or bones. armoury.py bakes the sets *Halves.
No bpy here. Centimetres, +X to the tip, as in arms.py.

A shield and its blade are not cut: the shield is the head and the blade in the other hand the grip, and both keep their origin in the hand.
"""

import math

import numpy as np

import arms
import bells
import scythes
import staffs
from arms import BRASS, DARK, RUSTY, band, disc, knob
from brood import put
from oathbound import long_bone, rim
from rpg_mesh import ball, box
from sculpted import Sculpted, step


class Joint:
    """ring: radius of the end of every grip. inner, outer: of the collar. back, front: how far it reaches from the joint. far: what is further from the axis hangs on the head."""

    def __init__(self, ring, inner, outer, back, front, far):
        self.ring, self.inner, self.outer, self.back, self.front, self.far = ring, inner, outer, back, front, far


SWORD, DAGGER, STAFF = Joint(3.1, 3.3, 4.5, 1.8, 3.0, 6.0), Joint(2.0, 2.15, 3.0, 1.2, 1.8, 5.0), Joint(3.5, 3.7, 5.1, 2.2, 3.4, 9.0)

# Where the joint is, from the hand, and what covers it
AT = {"SwordDoorstop": (5.9, "iron"), "SwordHeadstone": (5.4, "rope"), "SwordWeathervane": (6.2, "brass"), "SwordPlough": (4.8, "rope"), "SwordHeirloom": (5.0, "bone"), "SwordHeadsman": (5.4, "iron"),
      "SwordPoker": (5.2, "brass"), "SwordVerdict": (6.2, "brass"), "SwordGrandfather": (6.4, "rope"), "SwordForeleg": (6.2, "bone"), "SwordToll": (6.4, "iron"),
      "DaggerSpoons": (6.0, "rope"), "DaggerLetters": (1.2, "brass"), "DaggerNeedles": (1.0, "bone"), "DaggerCenser": (1.4, "brass"), "DaggerRegret": (0.6, "iron"), "DaggerObituary": (1.2, "iron"),
      "DaggerIcicles": (0.0, "iron"), "DaggerBothSides": (1.0, "brass"), "DaggerBothSides_Off": (1.0, "brass"), "DaggerSplinters": (0.4, "rope"), "DaggerWidow": (-0.4, "bone"), "DaggerTrapdoor": (-0.6, "rope"),
      "StaffTwig": (12.5, "rope"), "StaffButcher": (9.0, "iron"), "StaffIcicle": (9.5, "rope"), "StaffBroom": (16.5, "rope"), "StaffSpine": (9.0, "iron"), "StaffLantern": (15.5, "brass"), "StaffMeatHook": (14.0, "iron"),
      "StaffRotroot": (13.0, "bone"), "StaffTyrantFemur": (14.5, "iron"), "StaffCradle": (11.0, "bone"), "StaffNoose": (16.5, "iron"),
      "WandCandle": (9.5, "brass"), "WandNail": (13.5, "rope"), "WandFlies": (10.5, "iron"), "WandFork": (12.5, "bone"), "WandStraw": (10.0, "rope"), "WandSpade": (13.5, "iron"), "WandThurible": (12.5, "brass"), "WandRedVow": (14.5, "bone")}
AT.update({**scythes.AT, **bells.AT})
# Parts by number that go elsewhere than the rule says: to the head, to the grip, or nowhere
GOES = {"SwordHeirloom": {13: "head"}, "WandStraw": {20: "head"}, "DaggerNeedles": {4: -2.5}}
GOES.update(bells.GOES)
# The middle of a weapon that does not run straight through its joint
WAY = {"StaffSpine": lambda x: 5.0 * math.sin(x * 0.055)}


def clipped(part, x, side):
    """The part above (1) or below (-1) of a plane across X, closed again. None if nothing is left."""
    verts, kept, places, faces, follows = part["verts"], [], {}, [], {}
    d = [(v[0] - x - 1e-4) * side for v in verts]

    def place(key, point):
        if key not in places:
            places[key] = len(kept)
            kept.append(tuple(point))
        return places[key]
    for face in part["faces"]:
        line, gone = [], None
        first = None
        for a, b in zip(face, face[1:] + face[:1]):
            if d[a] >= 0:
                line.append(place(a, verts[a]))
            if (d[a] >= 0) != (d[b] >= 0):
                t = d[a] / (d[a] - d[b])
                spot = place((min(a, b), max(a, b)), [p + (q - p) * t for p, q in zip(verts[a], verts[b])])
                line.append(spot)
                if d[a] >= 0:
                    gone = spot
                elif gone is not None:
                    follows[spot], gone = gone, None
                else:
                    first = spot
        if first is not None and gone is not None:
            follows[first] = gone
        if len(line) > 2:
            faces.append(tuple(line))
    if not faces:
        return None
    while follows:
        start, at = next(iter(follows.items()))
        loop = [start]
        del follows[start]
        while at != start and at in follows:
            loop.append(at)
            at = follows.pop(at)
        if len(loop) > 2:
            faces.append(tuple(loop))
    return {**part, "verts": kept, "faces": faces}


def sides(name, whole, at, joint):
    """The parts of the head and those of the grip."""
    head, grip = [], []
    for index, part in enumerate(whole.parts):
        v = np.array(part["verts"])
        low, high, away = v[:, 0].min(), v[:, 0].max(), np.hypot(v[:, 1], v[:, 2])
        near = away[np.abs(v[:, 0] - at) < 5]
        goes = GOES.get(name, {}).get(index)
        if isinstance(goes, float):
            grip.append(clipped(part, goes, -1))
        elif goes == "head" or (goes is None and away.min() > joint.far):
            head.append(part)
        elif low < at - 3.4 and high > at + 1.2 and (not len(near) or near.min() < joint.outer):
            grip.append(clipped(part, at - joint.back - 0.3, -1))
            # A strap around the handle ends under the collar
            if not (part["paint"] in ("leather", "robe") and part["sub"] == 0):
                head.append(clipped(part, at + 0.4, 1))
        elif (low + high) / 2 > at:
            head.append(part)
        else:
            grip.append(clipped(part, at - joint.back - 0.3, -1) if high > at - joint.back else part)
    return [p for p in head if p], [p for p in grip if p]


def collar(m, kind, j):
    """What covers the joint. Open at the back, where the ring of the grip goes in."""
    shell = [(0, 0.3), (j.inner, 0.3), (j.inner, -j.back), (j.outer * 0.93, -j.back), (j.outer, -j.back * 0.7), (j.outer, j.front * 0.75), (j.outer * 0.9, j.front), (0, j.front)]
    k, middle = j.outer / 4.5, (j.front - j.back) / 2
    around = lambda count, turn=0.0: [(math.cos(a), math.sin(a)) for a in (math.tau * (i + turn) / count for i in range(count))]
    if kind in ("iron", "brass"):
        metal = {**RUSTY, "rust": 0.9} if kind == "iron" else {**BRASS, "rust": 0.25}
        dents = lambda q: step(0.72, 0.95, np.sin(3 * np.arctan2(q[:, 2], q[:, 1]) + 1.1 * q[:, 0] / k)) * step(j.outer * 0.9, j.outer * 0.97, np.hypot(q[:, 1], q[:, 2]))
        m.add(disc(shell, 20), "metal", sub=0, bevel=0.2 * k, share=1.1, carve=[(dents, -0.28 * k)], **metal)
        for x in (-j.back + 0.5 * k, j.front - 0.6 * k):
            band(m, x, j.outer * 0.99, 0.62 * k, share=0.6, **metal)
        for c, s in around(6, 0.5):
            m.add(ball(0.85 * k, 0.85 * k, 0.85 * k, 8, 5), "metal", (middle, j.outer * c, j.outer * s), sub=0, share=0.4, **(DARK if kind == "brass" else BRASS))
        # The wedge that keeps it tight
        m.add(box(1.5 * k, 2.0 * k, 1.8 * k, 0.25), "metal", (middle, 0, j.outer + 0.5 * k), (0, 0, 8), sub=0, bevel=0.2 * k, share=0.5, **DARK)
    elif kind == "rope":
        m.add(disc(shell, 18), "leather", sub=0, bevel=0.2 * k, share=0.5, colors="SOOTS")
        turns, thick = 4, (j.front + j.back) / 8.2
        for i in range(turns):
            x = -j.back + thick * 1.05 + i * thick * 2.0
            lean = 0.22 * k * (1 if i % 2 else -1)
            rim(m, [(x + lean * c, (j.outer + 0.15 * k) * c, (j.outer + 0.15 * k) * s) for c, s in around(14)], thick * 1.08, None, "rope", closed=True, count=22, thick=thick, share=0.75)
        r = j.outer + thick
        put(m, [(-0.4 * k, -1.6 * k, r - 0.2 * k), (1.2 * k, 0, r + 0.9 * k), (0.2 * k, 1.5 * k, r), (-0.9 * k, 0.2 * k, r + 1.0 * k), (-0.4 * k, -1.6 * k, r - 0.2 * k)], [thick] * 3, "rope", None, count=16, sides=7, sub=0, thick=thick, share=0.7)
        for y, x in ((3.6, 2.6), (2.6, -2.2)):
            put(m, [(0, 0.6 * k, r + 0.2 * k), (x * 0.5 * k, y * 0.7 * k, r + 0.3 * k), (x * k, y * k * 1.15, r - 1.1 * k)], [thick * 0.9, thick * 0.85, thick * 1.1], "rope", None, count=8, sides=7, sub=0, thick=thick, share=0.5)
    else:
        m.add(disc(shell, 18), "leather", sub=0, bevel=0.2 * k, share=0.5, colors="SOOTS")
        for i, (c, s) in enumerate(around(8)):
            r, a = j.outer + 0.25 * k, 0.35 * k * (1 if i % 2 else -1)
            long_bone(m, (-j.back + 0.1, r * c, r * s), (j.front + 0.2 + a, r * c, r * s), 1.16 * k, None)
        cord = dict(paint="robe", colors="CRIMSONS")
        for x in (middle - 0.45 * k, middle + 0.55 * k):
            rim(m, [(x, (j.outer + 1.1 * k) * c, (j.outer + 1.1 * k) * s) for c, s in around(14)], 0.5 * k, None, closed=True, count=20, share=0.5, **cord)
        put(m, [(middle, 0.3 * k, j.outer + 1.2 * k), (middle + 1.6 * k, 2.4 * k, j.outer + 0.8 * k), (middle + 2.8 * k, 3.4 * k, j.outer - 0.8 * k)], [0.55 * k, 0.5 * k, 0.35 * k], bone=None, count=7, sides=6, sub=0, share=0.4, **cord)


def ending(m, j, metal):
    """The same end for every grip of a class: a ring, and the tongue that goes into the head."""
    k = j.outer / 4.5
    m.add(disc([(0, -j.back - 1.9 * k), (j.ring * 0.8, -j.back - 1.9 * k), (j.ring * 1.08, -j.back - 1.2 * k), (j.ring * 1.08, -j.back - 0.3 * k), (j.ring, -j.back), (j.ring, 0), (j.ring * 0.55, 0.1), (j.ring * 0.42, j.front * 0.9), (0, j.front * 0.95)], 18), "metal", sub=0, bevel=0.15 * k, share=1.0, **metal)


def half(name, builder, joint, which):
    """A builder for one half. Everything is as in the whole weapon, moved so that the joint is the origin."""
    at, kind = AT[name]

    def build(m):
        from armoury import shifted
        whole = Sculpted(name)
        builder(whole)
        way = WAY.get(name)
        if way:
            bend = lambda v: (v[0], v[1] - (way(at) if v[0] > at else way(v[0]) * float(step(1.0, at - 3, np.float32(v[0])))), v[2])
            whole.parts = [{**p, "verts": [bend(v) for v in p["verts"]], "path": [bend(v) for v in p["path"]] if p["path"] else None} for p in whole.parts]
        origin = (-at, 0.0, 0.0)
        put_ = lambda p: (p[0] - at, p[1], p[2])
        mine = sides(name, whole, at, joint)[0 if which == "Head" else 1]
        m.parts += [{**shifted(part, origin), "bone": None} for part in mine]
        own = {p["fuse"] for p in mine} | {p["group"] for p in mine}
        beyond = lambda p: (p[0] > at) == (which == "Head")
        m.presses += [(put_(p), *rest) for p, *rest in whole.presses if rest[-1] is None or rest[-1] in own]
        m.gashes += [{**cut, "points": [put_(p) for p in cut["points"]]} for cut in whole.gashes if beyond(cut["points"][0])]
        m.stains += [(put_(p), *rest) for p, *rest in whole.stains if beyond(p)]
        if which == "Head":
            collar(m, kind, joint)
        else:
            ending(m, joint, DARK if kind == "brass" else {**BRASS, "rust": 0.3} if kind == "iron" else dict(colors="STEELS", rust=0.6))
    return build


def named(thing, which):
    """SM_Weapon_X and SM_Weapon_X_Off become SM_Weapon_X_Head and SM_Weapon_X_Head_Off."""
    return thing[:-4] + f"_{which}_Off" if thing.endswith("_Off") else f"{thing}_{which}"


def halves(things, joint, head, grip):
    """Heads first, then the grips in the same order. The second dagger of a pair has the grip of the first."""
    short = lambda thing: thing.replace("SM_Weapon_", "")
    return {**{named(t, "Head"): (half(short(t), b, joint, "Head"), head, flat) for t, (b, _, flat) in things.items()},
            **{named(t, "Grip"): (half(short(t), b, joint, "Grip"), grip, flat) for t, (b, _, flat) in things.items() if not t.endswith("_Off")}}


GREATSWORDS = halves(arms.GREATSWORDS, SWORD, 2330, 500)
DAGGERS = halves(arms.DAGGERS, DAGGER, 1200, 420)
STAFFS = halves(staffs.STAFFS, STAFF, 2350, 750)
WANDS = halves(staffs.WANDS, STAFF, 2350, 600)
SCYTHES = halves(scythes.SCYTHES, STAFF, 2700, 600)
BELLS = halves(bells.BELLS, STAFF, 2800, 500)
# Same builders in the same order as arms.SHIELDS, so they share its bake
SHIELDS = {f"{thing[:-4]}_Head" if thing.endswith("_Off") else f"{thing}_Grip": value for thing, value in arms.SHIELDS.items()}
