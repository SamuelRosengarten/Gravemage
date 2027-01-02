"""The high moor and the ridge, in plain Python (no bpy): their ground, what only they have, and what both are planted with.

    land(s, name, field, ...)     the ground with its terraces of rock, two paintings that meet in a soft line
    water(s, name, field, ...)    black pools, each level, and the brook that runs into the lake and out of it
    scatter(...), grow(...)       stones, trees and grass over the open land, nothing high or bright where a camp may be

Then the props. Faces look to -X as everywhere. Kites fly low: the camera looks down and never sees what is higher than six metres.
"""

import functools
import math
import random

import growth
import kit
import kit_altar as holy
import kit_forest as forest
import kit_ground
import kit_river as river
import kit_siege as siege
import kit_wilds as wilds
import openwood
import rpg_mesh as shapes
import terrain
from blackwood import _clip, wobble
from kit import Part
from openwood import smooth

BOG = (0.36, 0.31, 0.33)  # Oak that lay in the peat for a thousand years
PEAT = (0.62, 0.52, 0.5)
TANNED = (0.44, 0.27, 0.18)  # What the moor makes of cloth
WATCH = (0.5, 0.5, 0.62)  # The coats of the watch
GLIMMER = (1.0, 0.6, 0.22)  # The windows of those below
PALE = (0.5, 0.8, 1.0)
HEMP = (0.9, 0.78, 0.6)


def part(s, name):
    return next((p for p in s.parts if p.name == name), None) or s.part(name)


# The ground

def land(s, name, field, mix, paintings, tone_of, step=115, area=None):
    """mix(x, y) below 0 is ground of the second painting. tone_of(x, y, second) is its tint."""
    parts = {}
    x0, y0, x1, y1 = area or openwood._box(name)

    def piece(x, y):
        key = f"Ground{int((x + 40000) // 3200)}_{int((y + 40000) // 3200)}"
        if key not in parts:
            parts[key] = s.part(key)
        return parts[key]

    flat = functools.lru_cache(maxsize=None)(lambda i, j: field.ground(i * step, j * step))
    # Only the terraces are rock. The bank of a pool is peat, however steep
    rock = openwood.Rock(name, lambda x, y: max(-20.0, field.ground(x, y)), step)

    @functools.lru_cache(maxsize=None)
    def light(x, y):
        d = field.dry(x, y)
        v = openwood.shade(name, x, y, 0.84 + 0.14 * min(1.0, -d / 260) if d < 0 else 0.76 - 0.3 * min(1.0, d / 460))
        return v * (0.94 + 0.06 * wobble(x * 0.35, y * 0.35)) * (1 - 0.3 * smooth(120, 900, field.walk(x, y)))

    for i in range(int(x0 // step), int(x1 // step) + 1):
        for j in range(int(y0 // step), int(y1 // step) + 1):
            x, y = i * step, j * step
            if not field.mine(x, y, 260) or field.walk(x + step / 2, y + step / 2) > 1700:
                continue
            quad = [(a * step, b * step, flat(a, b)) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if rock.lay(piece(x, y), i, j, lambda q, w: (light(round(q / 60) * 60, round(w / 60) * 60),) * 3):
                continue
            values = [mix(q[0], q[1]) for q in quad]
            for second, side in ((False, [-v for v in values]), (True, values)):
                shape = quad if max(side) < 0 else _clip(quad, side) if min(side) < 0 else ()
                if len(shape) > 2:
                    size = kit.TILE.get(paintings[second], 420)
                    piece(x, y).face(list(shape), [(q[1] / size, -q[0] / size) for q in shape], paintings[second],
                                     [tuple(light(round(q[0]), round(q[1])) * c for c in tone_of(q[0], q[1], second)) for q in shape], True)


def water(s, name, groups, planter):
    """groups are [[(x, y, radius)]]: pools that run into each other share one level."""
    step, black, levels = 130, s.part("BlackWater") if groups else None, []
    for rounds in groups:
        rim = [openwood.high(name, x + r * math.cos(a), y + r * math.sin(a)) for x, y, r in rounds for a in (k * math.tau / 12 for k in range(12))]
        level = min(rim) + wilds.FLOOD_Z
        levels.append(level)
        planter.taken += [(x, y, r + 40) for x, y, r in rounds]
        box = [min(x - r for x, _, r in rounds) - 200, min(y - r for _, y, r in rounds) - 200, max(x + r for x, _, r in rounds) + 200, max(y + r for _, y, r in rounds) + 200]
        for i in range(int(box[0] // step), int(box[2] // step) + 1):
            for j in range(int(box[1] // step), int(box[3] // step) + 1):
                quad = [(a * step, b * step) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                if min(math.hypot(a - x, b - y) - r for a, b in quad for x, y, r in rounds) < 90:
                    black.face([(a, b, level - openwood.high(name, a, b)) for a, b in quad], [(b / 560, -a / 560) for a, b in quad], "brook_water")
    openwood.brooks(s, name, planter)
    return levels


def glow_below(s, name, level, x, y, rng, size=1.0, yaw=0.0):
    """A window of the church below, seen down through black water."""
    c, w, quad = math.cos(yaw), math.sin(yaw), []
    for u, v in ((-95, -48), (-95, 48), (95, 48), (95, -48)):
        u, v = (u + rng.uniform(-7, 7)) * size, (v + rng.uniform(-7, 7)) * size
        q, r = x + u * c - v * w, y + u * w + v * c
        quad.append((q, r, level + 1.2 - openwood.high(name, q, r)))
    holy.facing(part(s, "SunkLights"), quad, [(0, 0), (1, 0), (1, 1), (0, 1)], "window_stained", (0, 0, 1))


def puddle(s, x, y, radius, rng):
    """Black water, ankle deep. It can be walked through."""
    holy.pool(part(s, "Puddles"), (x, y), radius, rng, 1.6, "brook_water", 0.2, 22)
    s.__dict__.setdefault("puddles", []).append((x, y, radius * 0.97))


def foot(name, x, y):
    """How far up the screen from a point the rock begins."""
    ax, ay = openwood.AT[name]
    return next((x + k * 20 for k in range(150) if terrain.rock(x + k * 20 + ax, y + ay) < 20), None)


class Place(openwood.Scene):
    """What a place is made of, in its own numbers. Says when something stands where a camp, a fire or a chest has to be."""

    def __init__(self, s, name, planter, seed):
        super().__init__(s, planter, 0, 0, random.Random(seed))
        self.name, self.calm = name, quiet(name)
        self.keep = openwood.finds(name)
        planter.taken += [(x, y, 170) for x, y in self.keep]
        # Composed things: no grass grows over their feet and no ivy on them, see grow()
        s.composed, s.cleared = [], []

    def put(self, prop, dx, dy, yaw=0.0, scale=1.0, block=0, z=0.0, clear=34):
        super().put(prop, dx, dy, yaw, scale, block, z)
        self.s.composed.append(self.s.instances[-1])
        self.s.cleared.append((dx, dy, clear))

    def stand(self, prop, x, y, yaw=0.0, scale=1.0, radius=60, block=0, z=0.0, far=False, clear=0):
        """radius stays free around it. far is for what stands where nobody walks."""
        ax, ay = openwood.AT[self.name]
        if not far and openwood.walk(x + ax, y + ay) > -20:
            print(f"PROBLEM {prop.name} at {x}, {y} stands off the open ground")
        if min(math.hypot(x - a, y - b) for a, b in self.keep) < radius + 90 or self.calm(x, y) < radius + 190 and block:
            print(f"PROBLEM {prop.name} at {x}, {y} is in the way of a camp, a fire or a chest")
        self.put(prop, x, y, yaw, scale, block, z + self.planter.field.ground(x, y) * (z == 0.0), clear or radius * 0.8)
        self.planter.taken.append((x, y, radius))

    def smoke(self, x, y, z, size=170):
        self.s.effect("smoke", (x, y, z), size, (0.42, 0.42, 0.5))


def fill(c, groups, apart, seed, lit=2, calm=430):
    """Puts a group of large things wherever a screen would be empty: about every `apart` cm on open, level ground, away from camps and from
    what was composed. groups are functions (c, x, y, light), taken in turn. Every `lit`-th of them gets a light of its own."""
    rng, (ax, ay), (x0, y0, x1, y1) = random.Random(seed), openwood.AT[c.name], openwood._box(c.name)
    done, turn = [tuple(i["at"][:2]) for i in c.s.composed], 0
    points = [(x + rng.uniform(-90, 90), y + rng.uniform(-90, 90)) for x in range(int(x0), int(x1), 180) for y in range(int(y0), int(y1), 180)]
    rng.shuffle(points)
    for x, y in points:
        X, Y = x + ax, y + ay
        if any((x - a) ** 2 + (y - b) ** 2 < apart ** 2 for a, b in done) or openwood.walk(X, Y) > -240 or not openwood.mine(c.name, x, y) or c.calm(x, y) < calm:
            continue
        if not c.planter.free(x, y, 210) or min(math.hypot(x - a, y - b) for a, b in c.keep) < 420 or terrain.rock(X, Y) < 260 or terrain.brook(X, Y) < 320 or not openwood.level(X, Y, 200):
            continue
        if c.planter.field.pools and c.planter.field.pool(x, y) < 260:
            continue
        groups[turn % len(groups)](c, x, y, turn % lit == 0)
        done.append((x, y))
        c.planter.taken.append((x, y, 210))
        turn += 1
    print(f"Filled {c.name} with {turn} groups")


def warm(s, most):
    """What lights these heights: the sun, and warm pools where things stand. The moon is there anyway, so its own lamps go, and then the
    weakest of those that have another one near, until no more than `most` are left. Call it after thin_lights()."""
    s.lights[:] = [l for l in s.lights if tuple(l["color"]) not in (openwood.MOON, wilds.MOON, PALE)]
    while len(s.lights) > most:
        rest = [l for l in s.lights if l["tag"] != "sun"]
        alone = lambda l: min(math.hypot(l["at"][0] - o["at"][0], l["at"][1] - o["at"][1]) for o in rest if o is not l)
        s.lights.remove(min(rest, key=lambda l: alone(l) * (l["candelas"] * l["radius"]) ** 0.3))
    for l in s.lights:
        if l["tag"] != "sun":
            l["candelas"], l["radius"] = round(max(l["candelas"] * 1.3, 42), 1), round(max(l["radius"], 1450))


# Planting

def quiet(name):
    """Distance to the nearest place where a camp or a watchfire may be, those of the neighbours too."""
    (ax, ay), (x0, y0, x1, y1) = openwood.AT[name], openwood._box(name)
    camps = [(x + row["At"][0] - ax, y + row["At"][1] - ay) for row in openwood._ROWS for x, y in [*zip(row.get("Spots", [])[::2], row.get("Spots", [])[1::2]), *(f["At"] for f in row["Watchfires"])]]
    camps = [(x, y) for x, y in camps if x0 - 900 < x < x1 + 900 and y0 - 900 < y < y1 + 900]
    return lambda x, y: min(math.hypot(x - a, y - b) for a, b in camps)


def scatter(s, name, planter, seed, rows, tries):
    """rows are [(share, props, radius, half of its wall, height, lowest distance to a camp, sink, turn)]. In drifts, with open ground between.
    turn None lies anyhow, a number is how far it may turn away from facing the camera."""
    rng, field, calm, counts = random.Random(seed), planter.field, quiet(name), [0] * len(rows)
    (ax, ay), (x0, y0, x1, y1) = openwood.AT[name], openwood._box(name)
    for _ in range(tries):
        x, y, dice = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.random()
        k = 0
        while k < len(rows) - 1 and dice > rows[k][0]:
            dice, k = dice - rows[k][0], k + 1
        _, props, radius, block, tall, apart, sink, turn = rows[k]
        if openwood._wave(x, y, 1500, 0.8) + 0.3 * openwood._wave(x, y, 500) < rng.uniform(-0.3, 0.8) or calm(x, y) < apart:
            continue
        if not field.mine(x, y) or field.walk(x, y) > 700 or field.pools and field.pool(x, y) < 60 or terrain.rock(x + ax, y + ay) < 150 or terrain.brook(x + ax, y + ay) < 120:
            continue
        prop, size = rng.choice(props), rng.uniform(0.75, 1.3)
        if planter.put(prop, x, y, radius * size, rng.uniform(0, 360) if turn is None else rng.uniform(-turn, turn), size, sink, tall if tall > 120 else None):
            counts[k] += 1
            if block and field.walk(x, y) < 60:
                s.block(x - block * size, x + block * size, y - block * size, y + block * size)
    print(f"Scattered over {name}: {counts}")


def grow(s, name, field, seed, accents, tone, lush, bare=lambda x, y: 0.0, step=31.0, area=None, grass="ash"):
    """One grass over all of it. lush(x, y) from 0 to 1 is how much of it, bare(x, y) 1 where there is none."""
    ax, ay = openwood.AT[name]

    def mood(x, y):
        return kit_ground.Mood(ash=float(grass == "ash"), wine=0.0, murk=float(grass == "murk"), accents=accents, tone=tone, trodden=bare(x, y), lush=lush(x, y))

    cleared = {}
    for x, y, far in getattr(s, "cleared", ()):
        for i in range(int((x - far) // 400), int((x + far) // 400) + 1):
            for j in range(int((y - far) // 400), int((y + far) // 400) + 1):
                cleared.setdefault((i, j), []).append((x, y, far))

    def height(x, y):
        if any(math.hypot(x - a, y - b) < far + 22 * wobble(x * 2.1, y * 2.1) for a, b, far in cleared.get((x // 400, y // 400), ())):
            return None
        if not field.mine(x, y) or terrain.rock(x + ax, y + ay) < 30 or terrain.brook(x + ax, y + ay) < 90 or field.pools and field.pool(x, y) < 25:
            return None
        if any((x - a) ** 2 + (y - b) ** 2 < r * r for a, b, r in getattr(s, "puddles", ())):
            return None
        return field.ground(x, y) + 1.3

    edge = lambda x, y: field.edge(x, y) if field.edge(x, y) < 200 else min(field.edge(x, y), 200 + max(0.0, field.walk(x, y)))
    composed = getattr(s, "composed", [])
    held = {id(i) for i in composed}
    s.instances = [i for i in s.instances if id(i) not in held]
    kit_ground.strew(s, seed, area or openwood._box(name), edge, height, mood, step=step, reach=650.0, camps=openwood.camps(name), finds=getattr(s, "finds", []))
    s.instances += composed


# People

def sit(p, at, rng, yaw=0.0, kind=None, hands="lap", lean=0.0, cloth=TANNED):
    """Somebody on a seat as high as a chair, looking to -X."""
    left, right = {"lap": ((-30, -12, 58), (-30, 13, 58)), "table": ((-50, -24, 84), (-50, 22, 84)), "toast": ((-50, -24, 84), (-42, 30, 142)), "scope": ((-40, -8, 122), (-22, 12, 120))}[hands]
    _body(p, {"head": (-9 - lean, 2, 126 - lean * 0.5), "neck": (-1 - lean * 0.6, 0, 108 - lean * 0.2), "hip": (4, 0, 52), "elbowL": (-12, -30, 80), "elbowR": (-16, 30, 84 if hands != "toast" else 108), "handL": left, "handR": right,
              "kneeL": (-40, -13, 54), "kneeR": (-40, 14, 52), "footL": (-46, -15, 6), "footR": (-42, 16, 6)}, at, rng, yaw, cloth, kind)


def kneel(p, at, rng, yaw=0.0, kind=None, drink=False, cloth=TANNED):
    """Somebody on both knees with the hands held out, or with the head in the water."""
    if drink:
        joints = {"head": (-66, 0, 2), "neck": (-50, 0, 14), "hip": (2, 0, 46), "elbowL": (-44, -28, 12), "elbowR": (-44, 28, 12), "handL": (-64, -32, 2), "handR": (-64, 32, 2)}
    else:
        joints = {"head": (-16, 2, 104), "neck": (-7, 0, 88), "hip": (6, 0, 36), "elbowL": (-16, -26, 58), "elbowR": (-16, 26, 58), "handL": (-42, -9, 66), "handR": (-42, 9, 66)}
    _body(p, joints | {"kneeL": (-26, -14, 7), "kneeR": (-26, 14, 7), "footL": (32, -12, 6), "footR": (32, 13, 6)}, at, rng, yaw, cloth, kind)


def stand_up(p, at, rng, yaw=0.0, kind=None, cloth=TANNED):
    """Somebody who died on their feet, and leans on a spear."""
    _body(p, {"head": (-16, -4, 152), "neck": (-7, -2, 138), "hip": (4, 0, 84), "elbowL": (-20, -25, 112), "elbowR": (-8, 30, 106), "handL": (-32, -10, 122), "handR": (-24, 24, 84),
              "kneeL": (-6, -11, 44), "kneeR": (0, 12, 44), "footL": (2, -13, 4), "footR": (10, 14, 4)}, at, rng, yaw, cloth, kind)
    to = lambda q: tuple(a + b for a, b in zip(shapes.rotate(q, (0, 0, yaw)), at))
    river.pole(p, to((-44, -12, -6)), to((-26, -7, 214)), 3.6, tint=forest.OLD_WOOD, rng=rng)
    growth.solid(p, shapes.cone(7, 30, 6), "rusted_iron", to((-26, -7, 212)), rng=rng)


def _body(p, joints, at, rng, yaw, cloth, kind):
    joints = {k: tuple(a + b for a, b in zip(shapes.rotate(tuple(c + rng.uniform(-2, 2) for c in v), (0, 0, yaw)), at)) for k, v in joints.items()}
    forest.body(p, joints, rng, cloth, kind=rng.choice((0, 1, 2, 3)) if kind is None else kind, bow=-4.0)


def cup(p, at, rng, tilt=0.0):
    growth.solid(p, shapes.lathe([(0, 0), (6, 0), (6.5, 2), (2, 5), (2, 9), (7, 13), (8, 22), (6.5, 22), (5, 14), (0, 13)], 9), "rusted_iron", at, (0, tilt, 0), (1.0, 0.78, 0.42), sharp=None, rng=rng)


def lamp(hung=True):
    """A lantern on a short rope, whose origin is its middle, or one that somebody put down."""
    p, rng = Part("HungLamp" if hung else "GroundLamp"), random.Random(2690)
    growth.lantern(p, (0, 0, 0 if hung else 22), rng, 1.0)
    if hung:
        growth.solid(p, shapes.tube([(0, 0, 24), (2, 1, 44), (0, 0, 66)], [1.7] * 3, 5), "tent_cloth", tint=HEMP, sharp=None, rng=rng)
    return p


# The moor

def up_oak():
    """A bog oak that was planted upside down, its roots in the air like a hand that holds lights. About 620 high and 1000 wide."""
    p, rng = Part("UpOak"), random.Random(2701)
    growth.bole(p, growth.path([(0, 0, -90), (6, -8, 60), (-4, 10, 190), (0, 0, 300)], 5), [70, 62, 66, 96], 20, 0.17, rng, tint=BOG, knots=((0.35, 2.9, 20), (0.6, 3.6, 16)))
    growth.solid(p, shapes.ball(104, 108, 50, 16, 8), "bark_dead", (0, 0, 300), tint=BOG, sharp=None, rng=rng)
    for i in range(11):
        a = math.tau * (i + rng.uniform(-0.2, 0.2)) / 11
        # The long ones to the sides, where the camera sees them
        far = (250 + 230 * abs(math.sin(a)) ** 1.5) * rng.uniform(0.85, 1.1)
        high = 560 + 70 * rng.uniform(-1, 1) - 60 * (math.cos(a) > 0.5)
        c, w, turn = math.cos(a), math.sin(a), rng.uniform(-60, 60)
        line = growth.path([(c * 50, w * 50, 292), (c * far * 0.42, w * far * 0.42, 352 + rng.uniform(-20, 20)), (c * far * 0.8 - w * turn * 0.5, w * far * 0.8 + c * turn * 0.5, high * 0.8),
                            (c * far - w * turn, w * far + c * turn, high), (c * far * 0.9 - w * turn * 1.7, w * far * 0.9 + c * turn * 1.7, high + 42)], 4)
        growth.bole(p, line, [44, 30, 19, 10, 2], 9, 0.15, rng, tint=BOG, cap=False)
        for k, side in ((6, 1), (9, -1), (12, 1)):
            q, b = line[k], a + side * rng.uniform(0.6, 1.1)
            long = far * rng.uniform(0.28, 0.42) * (1.2 - k / 20)
            fork = growth.path([q, (q[0] + math.cos(b) * long * 0.5, q[1] + math.sin(b) * long * 0.5, q[2] + 16), (q[0] + math.cos(b) * long, q[1] + math.sin(b) * long, q[2] + rng.uniform(40, 90))], 3)
            growth.bole(p, fork, [13 - k * 0.5, 6, 1.5], 6, 0.1, rng, tint=BOG, cap=False)
        # Turf that still hangs from it
        for k in (3, 7):
            q = line[k]
            growth.solid(p, shapes.tube([q, (q[0] + rng.uniform(-5, 5), q[1] + rng.uniform(-5, 5), q[2] - 40), (q[0], q[1], q[2] - rng.uniform(70, 120))], [6, 3, 0.5], 5), "bark_dead", tint=(0.28, 0.3, 0.26), sharp=None, rng=rng)
    # Who lies in the palm of it
    forest.corpse_into(p, (-26, -8, 342), rng, 84, kind=0, cloth=(0.9, 0.84, 0.78))
    return p


OAK_LIGHTS = ((-150, -330, 400), (-190, 210, 380), (-235, -70, 330), (-60, 395, 430), (-110, 60, 300), (-40, -440, 440))


def split_post(seed):
    """Half of a split oak, one of the ring around the tree. Stands in the water."""
    p, rng = Part(f"SplitPost{seed}"), random.Random(seed + 2710)
    growth.timber(p, (0, 0, -90), (rng.uniform(-14, 14), rng.uniform(-14, 14), (150, 210, 110)[seed % 3]), 34, rng, BOG, wear=1.6, split_end=0.9)
    return p


def bog_oak(seed, length=520):
    """A black trunk that the peat gave back, half sunk, along Y."""
    p, rng = Part(f"BogOak{seed}"), random.Random(seed + 2720)
    line = growth.path([(0, -length / 2, 22), (14, -length * 0.2, 34), (-10, length * 0.2, 26), (4, length / 2, 6)], 5)
    growth.bole(p, line, [46, 38, 30, 15], 13, 0.17, rng, tint=BOG, moss=0.25)
    for i in range(7):
        a = math.tau * i / 7
        tip = (math.cos(a) * rng.uniform(90, 130), -length / 2 - rng.uniform(20, 60), 26 + math.sin(a) * rng.uniform(80, 125))
        growth.bole(p, growth.path([(0, -length / 2 + 14, 24), (tip[0] * 0.5, -length / 2 - 12, 26 + (tip[2] - 26) * 0.5), tip], 3), [22, 12, 1.5], 7, 0.12, rng, tint=BOG, cap=False)
    for k, side in ((6, 1), (9, -1), (11, 1)):
        forest.claw(p, line[k], (side * 0.5, 0.6, 0.75), rng.uniform(90, 170), 10, rng, BOG, 1)
    return p


def chimney(seed, high=150):
    """The chimney of a house that stands below. Smoke still comes out of it."""
    p, rng = Part(f"SunkChimney{seed}"), random.Random(seed + 2730)
    rows = round(high / 27) + 1
    for k in range(rows):
        for x, y, a, b in ((-26, -13, 30, 56), (26, 13, 30, 56), (13, -26, 56, 30), (-13, 26, 56, 30)):
            growth.ashlar(p, (a - 1, b - 1, 26), (x, y if k % 2 else -y, -14 + k * 27), (rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5), rng.uniform(-2, 2)), rng, "wall_brick", (0.8, 0.74, 0.74))
    top = -14 + rows * 27
    for x, y, a, b in ((-34, 0, 24, 96), (34, 0, 24, 96), (0, -36, 46, 24), (0, 36, 46, 24)):
        growth.ashlar(p, (a, b, 16), (x, y, top - 4), (0, 0, rng.uniform(-2, 2)), rng, tint=(0.86, 0.82, 0.82))
    holy.facing(p, [(-24, -24, top - 10), (24, -24, top - 10), (24, 24, top - 10), (-24, 24, top - 10)], [(0, 0), (1, 0), (1, 1), (0, 1)], "lamp", (0, 0, 1), [(0.42, 0.14, 0.04)] * 4)
    return river.turn(p, ((3, -4, 6)[seed % 3], (-3, 4, 2)[seed % 3], 0))


def sunk_roof():
    """The thatch of a house that went down with everybody in it. Ridge along Y, a lit skylight, its chimney, and the ladder they use."""
    p, rng = Part("SunkRoof"), random.Random(2740)
    eaves, rise, span, length = -66, 262, 380, 560
    river._thatch_roof(p, length, span, eaves, rise, rng, 0.03)
    forest.merge(p, chimney(5, 270), (26, 178, 0), 4)
    slope = lambda d, y, up=0.0: (-d * span / 2 - up * 0.81, y, eaves + rise * (1 - d) + up * 0.6)
    holy.facing(p, [slope(0.28, -110, 22), slope(0.28, -10, 22), slope(0.6, -10, 22), slope(0.6, -110, 22)], [(0, 0), (1, 0), (1, 1), (0, 1)], "lamp", (-0.8, 0, 0.6), [(0.62, 0.34, 0.13)] * 4)
    for a, b in (((0.26, -116), (0.26, -4)), ((0.62, -116), (0.62, -4)), ((0.26, -113), (0.62, -113)), ((0.26, -7), (0.62, -7)), ((0.44, -112), (0.44, -8)), ((0.27, -60), (0.61, -60))):
        growth.timber(p, slope(*a, 24), slope(*b, 24), 9, rng, forest.OLD_WOOD)
    for dy in (-27, 27):
        river.pole(p, slope(0.9, 90 + dy, 26), slope(0.02, 90 + dy, 30), 4.5, tint=forest.OLD_WOOD, rng=rng)
    for k in range(6):
        river.pole(p, slope(0.1 + 0.13 * k, 60, 30), slope(0.1 + 0.13 * k, 120, 30), 3.6, tint=forest.OLD_WOOD, rng=rng)
    return p


def boots(seed):
    """A pair of boots, put down neatly. The third pair was not taken off."""
    p, rng = Part(f"Boots{seed}"), random.Random(seed + 2750)
    leather = ((0.74, 0.5, 0.38), (0.5, 0.42, 0.42), (0.8, 0.56, 0.4))[seed % 3]
    high = 30 + 7 * (seed % 2)
    for side in (-1, 1):
        y = side * 9.5
        growth.solid(p, shapes.tube([(3, y, 3), (3, y, 14), (4, y, high)], [8, 7, 8.8], 9), "tent_cloth", tint=leather, sharp=None, rng=rng)
        growth.solid(p, shapes.ball(15, 7.2, 7, 10, 6), "tent_cloth", (-6, y, 5), (0, 0, rng.uniform(-9, 9)), leather, sharp=None, rng=rng)
        if seed % 3 == 2:
            growth.solid(p, shapes.tube([(4, y, high - 2), (5, y, high + 15 + 5 * side)], [6.4, 5.4], 9), "flesh", tint=(0.9, 0.7, 0.7), sharp=None, rng=rng)
            growth.solid(p, shapes.tube([(5, y, high + 8), (6, y, high + 24 + 5 * side)], [2.2, 1.8], 6), "bone", sharp=None, rng=rng)
        else:
            growth.solid(p, shapes.cylinder(7.4, 1.2, 7.4, 9), "iron", (4, y, high - 0.6), tint=(0.02, 0.015, 0.02), sharp=None, rng=rng)
    return p


def supper():
    """They were eating when it began. Nobody got up. Along Y, 980 long, and it goes down to the right."""
    p, rng = Part("SinkingSupper"), random.Random(2760)
    dip = 9.5
    down = lambda y: -(y + 430) * math.tan(math.radians(dip)) + 6
    for x in (-34, 0, 34):
        for a, b in ((-470, -160), (-158, 150), (152, 470)):
            growth.timber(p, (x - 78, a, down(a) + 82), (x - 78, b, down(b) + 82), 30, rng, (0.62, 0.5, 0.46))
    for y in (-420, -140, 150):
        for x in (-106, -50):
            river.pole(p, (x, y, down(y) - 30), (x, y, down(y) + 80), 6.5, tint=forest.OLD_WOOD, rng=rng)
    growth.timber(p, (12, -460, down(-460) + 46), (12, 440, down(440) + 46), 26, rng, (0.56, 0.46, 0.44))
    # Each a little deeper than the one before
    for i, (y, hands) in enumerate(((-385, "table"), (-270, "toast"), (-155, "table"), (-40, "toast"), (70, "table"), (180, "toast"))):
        sit(p, (8, y, down(y)), rng, (0, -14, 16, 0, -12, 8)[i], (1, 0, 3, 1, 0, 1)[i], hands, 6 * (i % 2), (TANNED, (0.5, 0.34, 0.3), (0.34, 0.3, 0.34))[i % 3])
        cup(p, (-36, y + 28, down(y) + 140) if hands == "toast" else (-92, y + 26, down(y) + 97), rng, 10 * (hands == "toast"))
    # The last one is under. The cup is not
    wilds.hand(p, (-20, 305, -4), rng, 1.15, 0.2, (0.5, 0.36, 0.28))
    cup(p, (-16, 305, 52), rng, 6)
    for y in (-440, -330, -210, -95, 20, 130):
        growth.solid(p, shapes.lathe([(0, 0), (15, 0), (21, 3), (20, 4), (0, 2)], 13), "rusted_iron", (-84, y, down(y) + 97.5), (-dip, 0, 0), (0.9, 0.8, 0.7), sharp=None, rng=rng)
    for y, h in ((-455, 24), (-352, 17), (-240, 21), (-125, 12)):
        holy.candle(p, -62, y, down(y) + 97, h, 3.4)
    # The roast looks back
    forest.severed_head(p, (-76, -298, down(-298) + 99), rng, 0.95, 160, 20)
    return p


def peat_stack(seed):
    """Turves set up to dry, as high as a man's chest. What was cut with them dries too."""
    p, rng = Part(f"PeatStack{seed}"), random.Random(seed + 2770)
    for row in range(6):
        r = 62 - 8.5 * row
        count = max(4, round(math.tau * r / 36))
        for i in range(count):
            a, k = math.tau * (i + 0.5 * (row % 2)) / count, rng.uniform(0.7, 1.05)
            p.add(shapes.box(18, 33, 17, 0.16), "rutted_mud", (math.cos(a) * r, math.sin(a) * r, 8 + row * 17.5), (rng.uniform(-5, 5), 8, math.degrees(a) + rng.uniform(-8, 8)), tint=tuple(c * k for c in PEAT))
    growth.solid(p, shapes.ball(50, 50, 84, 10, 6), "rutted_mud", (0, 0, 14), tint=(0.3, 0.25, 0.25), sharp=None, rng=rng)
    if seed == 2:
        wilds.hand(p, (-52, -18, 54), rng, 1.0, 0.3, TANNED)
    elif seed == 3:
        # One of them has been given a hat
        forest.severed_head(p, (-4, 0, 104), rng, 1.05, 0, 8)
        growth.solid(p, shapes.lathe([(0, 27), (10, 26), (13, 10), (14, 3), (29, 0), (30, 2), (14, 6)], 13), "tent_cloth", (-2, 0, 124), (0, -8, 0), (0.3, 0.22, 0.2), sharp=None, rng=rng)
    return p


def peat_bank():
    """The face of the cutting, along Y and 1000 long. The spade went through whatever lay there."""
    p, rng = Part("PeatBank"), random.Random(2780)
    size = 300
    wave = [(-510 + 51 * k, 14 * math.sin(k * 1.3) + 10 * math.sin(k * 0.55 + 1)) for k in range(21)]
    high = lambda y: 104 * smooth(0, 130, 510 - abs(y))
    for (a, u), (b, v) in zip(wave, wave[1:]):
        # Three cuts, each with its step, and the turf over them
        for k, (z0, z1, x0, dark) in enumerate(((0, 0.36, 0, 0.42), (0.36, 0.72, 26, 0.56), (0.72, 1.0, 50, 0.72))):
            cut = rng.uniform(-3, 3)
            at = lambda y, w, z: (w + x0 + cut, y, high(y) * z - 3 * (z == 0))
            tint = [tuple(c * dark * m for c in (0.95, 0.8, 0.76)) for m in (0.7, 0.7, 1.1, 1.1)]
            holy.facing(p, [at(a, u, z0), at(b, v, z0), at(b, v, z1), at(a, u, z1)], [(q / size, z / 3) for q, z in ((a, z0), (b, z0), (b, z1), (a, z1))], "rutted_mud", (-1, 0, 0.1), tint)
            if k < 2:
                holy.facing(p, [at(a, u, z1), at(b, v, z1), (v + x0 + 30, b, high(b) * z1), (u + x0 + 30, a, high(a) * z1)], [(a / size, 0), (b / size, 0), (b / size, 0.1), (a / size, 0.1)], "rutted_mud", (0, 0, 1), [(0.6, 0.5, 0.48)] * 4)
        back = [(u + 47, a, high(a)), (v + 47, b, high(b)), (v + 230, b, high(b) * 0.8), (u + 230, a, high(a) * 0.8)]
        slope = [back[3], back[2], (v + 560, b, -4), (u + 560, a, -4)]
        for quad, shade in ((back, 0.86), (slope, 0.8)):
            holy.facing(p, quad, [(q[1] / 420, -q[0] / 420) for q in quad], "forest_floor", (0.1, 0, 1), [(shade, shade * 1.02, shade * 0.94)] * 4)
    # A whole one lies in the lowest layer, as they laid him
    forest.corpse_into(p, (6, -230, 20), rng, 92, kind=0, cloth=TANNED, narrow=True)
    forest.corpse_into(p, (34, 60, 52), rng, 266, lost=("legs",), kind=1, cloth=TANNED, narrow=True)
    wilds.hand(p, (34, 210, 72), rng, 1.0, 0.0, TANNED)
    forest.severed_head(p, (22, 290, 42), rng, 1.0, 10, 10)
    for y in (-40, 330, -380):
        wilds.hand(p, (30, y, 66), rng, 0.8, rng.uniform(-0.6, 0.6), TANNED)
    return p


def washing(seed=1):
    """What came out of the peat is hung over a line until it is dry. 420 along Y."""
    p, rng = Part(f"Washing{seed}"), random.Random(seed + 2790)
    for y in (-210, 210):
        river.pole(p, (0, y, -20), (4, y, 206), 8, tint=forest.OLD_WOOD, rng=rng)
        river.pole(p, (-70, y, -10), (2, y, 150), 5, tint=forest.OLD_WOOD, rng=rng)
    river.pole(p, (0, -238, 186), (0, 238, 190), 5.5, tint=forest.OLD_WOOD, rng=rng)
    for y, kind in ((-120, 0), (96, 1)):
        forest.corpse_into(p, (-4, y, 180), rng, rng.uniform(-6, 6), drape=True, kind=kind, cloth=TANNED)
    for y, wide, long, tint in ((-18, 62, 96, (0.9, 0.86, 0.8)), (168, 40, 74, (0.6, 0.3, 0.26))):
        forest.sheet(p, [(-7, y - wide / 2, 189), (-7, y + wide / 2, 189), (-16, y + wide * 0.42, 189 - long), (-16, y - wide * 0.42, 189 - long)], rng, 4, 3, 6, 0.06, tint, 6)
    return p


def back_door():
    """A door in the foot of the rock, with a lantern, a mat, and somebody's boots. About 250 wide and 300 high."""
    p, rng = Part("BackDoor"), random.Random(2800)
    for side in (-1, 1):
        for k in range(6):
            growth.ashlar(p, (150, 52 + 8 * (k % 2), 38), (60, side * 84, 14 + 39 * k), (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-2, 2)), rng, tint=(0.8, 0.78, 0.82))
    growth.ashlar(p, (170, 250, 44), (58, 0, 250), (2, 0, 1), rng, tint=(0.88, 0.85, 0.88), chips=4)
    growth.ashlar(p, (150, 170, 34), (70, 0, 288), (0, -2, -3), rng, tint=(0.74, 0.74, 0.78), chips=4)
    p.card("door_wood", (20, 0, 4), 118, 222)
    p.add(shapes.box(6, 34, 26, 0.0), "lamp", (15, 0, 172), tint=(0.6, 0.33, 0.13))
    for z in (160, 172, 184):
        river.pole(p, (11, -18, z), (11, 18, z), 1.6, tint=(0.3, 0.3, 0.34), rng=rng)
    growth.ashlar(p, (70, 150, 16), (-34, 0, 4), (0, 0, 1), rng, tint=(0.78, 0.76, 0.8))
    p.add(shapes.box(44, 84, 5, 0.1), "thatch", (-88, 0, 2), (0, 0, 3), tint=(0.9, 0.8, 0.7))
    growth.lantern(p, (-24, -92, 168), rng, 1.1)
    river.pole(p, (-10, -92, 214), (-32, -92, 210), 2.4, tint=(0.3, 0.3, 0.34), rng=rng)
    forest.merge(p, boots(0), (-66, 62, 0), 10)
    forest.merge(p, boots(1), (-62, 92, 0), -14)
    return p


def burrow():
    """Somebody came out of the ground here, with a spoon."""
    p, rng = Part("Burrow"), random.Random(2810)
    holy.pool(p, (0, 0), 96, rng, 2.2, "iron", 0.1, 18)
    p.colors[:] = [[(0.012, 0.01, 0.012)] * 3 for _ in p.faces]
    for i in range(15):
        a, r, k = math.tau * i / 15 + rng.uniform(-0.1, 0.1), rng.uniform(92, 128), rng.uniform(0.6, 1.0)
        growth.solid(p, shapes.rock(rng.uniform(34, 54), rng.uniform(34, 50), rng.uniform(20, 42) * (0.6 if math.cos(a) < -0.3 else 1.1), i + 40, 0.14, 11, 7), "rutted_mud", (math.cos(a) * r, math.sin(a) * r, 4), tint=tuple(c * k for c in PEAT), sharp=None, rng=rng)
    for dy in (-22, 22):
        river.pole(p, (20, dy, -30), (52, dy, 92), 4, tint=forest.OLD_WOOD, rng=rng)
    for k in range(3):
        river.pole(p, (28 + k * 9, -26, 10 + 32 * k), (28 + k * 9, 26, 10 + 32 * k), 3.4, tint=forest.OLD_WOOD, rng=rng)
    growth.solid(p, shapes.ball(8, 6, 2.4, 9, 5), "wood_planks", (-112, 34, 42), tint=(0.9, 0.74, 0.6), sharp=None, rng=rng)
    river.pole(p, (-112, 34, 42), (-98, 68, 46), 2.0, tint=(0.9, 0.74, 0.6), rng=rng)
    return p


def dry_at_last():
    """He got out, sat down against a stone, and turned his face to where the sun comes up."""
    p, rng = Part("DryAtLast"), random.Random(2820)
    growth.boulder(p, rng, (52, 6, 34), (62, 84, 66), 0.35, crack=False)
    forest.corpse_into(p, (-8, 0, 4), rng, 0, seat=True, kind=0, cloth=TANNED)
    forest.merge(p, boots(1), (-64, -58, 0), 20)
    forest.sheet(p, [(20, 64, 76), (20, 118, 70), (-34, 124, 6), (-34, 68, 4)], rng, 4, 4, 5, 0.1, (0.7, 0.6, 0.5), 5)
    return p


@functools.lru_cache(maxsize=None)
def cotton_grass(seed):
    """White tufts on thin stalks. They nod over the wet places."""
    p, rng = Part(f"CottonGrass{seed}"), random.Random(seed + 2830)
    for _ in range(9):
        a, r, h = rng.uniform(0, math.tau), 34 * math.sqrt(rng.random()), rng.uniform(26, 48)
        x, y = math.cos(a) * r, math.sin(a) * r
        tip, k = (x + rng.uniform(-5, 2), y + rng.uniform(3, 10), h), rng.uniform(0.85, 1.0)
        p.add(shapes.tube([(x, y, 0), tip], [0.9, 0.6], 3), "wood_planks", tint=(0.5, 0.56, 0.36))
        p.add(shapes.ball(4.4, 5.4, 5, 6, 4), "bone", tip, tint=(k, k, k), smooth=True)
    return p


# The ridge

def bent_tree(seed, height=430):
    """A pine that has never known a day without wind. It grows to +Y."""
    p, rng = Part(f"BentTree{seed}"), random.Random(seed + 2840)
    wood, far = (0.62, 0.54, 0.52), height * rng.uniform(0.62, 0.82)
    line = growth.path([(0, 0, -16), (4, height * 0.03, height * 0.3), (-6, far * 0.34, height * 0.66), (0, far * 0.8, height * 0.86), (6, far * 1.25, height * 0.9)], 5)
    feet = [math.tau * (i + rng.uniform(-0.25, 0.25)) / 5 for i in range(5)]
    growth.bole(p, line, [height * 0.052, height * 0.04, height * 0.032, height * 0.02, 2], 12, 0.15, rng, tint=wood, flare=(height * 0.1, 0.8, feet))
    for a in feet:
        growth.root(p, (math.cos(a) * 14, math.sin(a) * 14, 0), a, height * rng.uniform(0.16, 0.28), height * 0.02, rng, wood, 10, 6, 3, False)
    for k in range(7, len(line)):
        # Only the side away from the wind has needles
        for side in (-1, 1):
            q, a = line[k], math.pi / 2 + side * rng.uniform(0.25, 1.0)
            growth.bough(p, (q[0], q[1], q[2] + 4), a, height * rng.uniform(0.3, 0.46), height * 0.26, height * 0.07, rng.uniform(0.7, 1.0), rng, 4, 0.25, 0.14)
    for k in (5, 8, 11):
        growth.stub(p, line[k], (rng.uniform(-0.5, 0.5), -1, 0.35), rng.uniform(24, 60), 6, rng, wood, 6)
    return p


def rib(seed):
    """The bare rock of the ridge comes through the ground, in low slabs that all lean the same way."""
    p, rng = Part(f"RockRib{seed}"), random.Random(seed + 2850)
    for i in range(4):
        growth.small_stone(p, (-90 + i * 58 + rng.uniform(-14, 14), rng.uniform(-60, 60), 2), (rng.uniform(44, 74), rng.uniform(90, 160), rng.uniform(16, 34)), rng, yaw=rng.uniform(-12, 12), tilt=(rng.uniform(-13, -5), rng.uniform(-4, 4)),
                           sides=14, rings=8, moss=0.12 if i == 1 else 0, tint=(0.92, 0.93, 1.0))
    return p


def stone_man(seed):
    """Flat stones piled up to somebody who waits. Travellers left them, to have company."""
    p, rng, z = Part(f"StoneMan{seed}"), random.Random(seed + 2860), 0
    for k, (wide, high) in enumerate(((40, 34), (34, 30), (36, 24), (30, 26), (56 if seed % 2 else 30, 15), (20, 12), (18, 28))):
        growth.small_stone(p, (rng.uniform(-4, 4), rng.uniform(-4, 4) + 5 * (seed % 3 - 1) * (k > 3), z + high * 0.42), (wide * 0.8, wide, high * 0.62), rng, yaw=rng.uniform(-15, 15), sides=12, rings=8, tint=(0.95, 0.94, 1.0))
        z += high * 0.94
    return p


def kite(kind):
    """A kite that lifts a man. 0 is made of a banner, 1 of shirts, 2 of what was left. The man is tied to its upper side, so that he can look
    over the land. About 460 wide (Y). Its origin is where the rope is tied."""
    p, rng = Part(f"ManKite{kind}"), random.Random(kind + 2870)
    outline = [(150, -60), (150, 60), (40, 230), (-90, 205), (-160, 0), (-90, -205), (40, -230)]  # Up the screen, and to the right
    bulge = lambda u, v: 26 * (1 - (v / 235) ** 2) - 0.0006 * u * u
    spot = lambda u, v, up=0.0: (u, v, bulge(u, v) + up)
    n, rows = len(outline), 5
    for i in range(n):
        a, b = outline[i], outline[(i + 1) % n]
        if kind == 1 and i == 3:
            continue  # A shirt that came off
        for k in range(rows):
            r0, r1 = k / rows, (k + 1) / rows
            flat = [(a[0] * r0, a[1] * r0), (b[0] * r0, b[1] * r0), (b[0] * r1, b[1] * r1), (a[0] * r1, a[1] * r1)][0 if k else 1:]
            light = rng.uniform(0.86, 1.0)
            if kind == 0:
                lie, name, tint = [(0.53 + 0.44 * (q[1] + 235) / 470, 0.34 + 0.6 * (q[0] + 165) / 330) for q in flat], "banner_cloth", (light,) * 3
            elif kind == 1:
                patch = ((0.95, 0.9, 0.84), (0.62, 0.66, 0.84), (0.9, 0.66, 0.5), (0.7, 0.74, 0.62))[(i * 2 + k) % 4]
                lie, name, tint = [(q[1] / 210 + i * 0.3, q[0] / 210) for q in flat], "tent_cloth", tuple(c * light for c in patch)
            else:
                lie, name, tint = [(q[1] / 200, q[0] / 200) for q in flat], "skin", tuple(c * light * (1.0 - 0.16 * (k % 2)) for c in (1.0, 0.8, 0.7))
            for side in (1, -1):
                quad = [spot(*q, 0 if side > 0 else -1.5) for q in flat]
                holy.facing(p, quad, lie, name, (0, 0, side), [tuple(c * (1 if side > 0 else 0.5) for c in tint)] * len(quad))
    spar = lambda a, b, r=5: river.pole(p, spot(*a, 5), spot(*b, 5), r, tint=forest.OLD_WOOD, rng=rng)
    spar((-170, 0), (160, 0), 6)
    for u, v in ((40, 230), (-90, 205)):
        for side in (-1, 1):
            spar((u, 0), (u, side * v))
    for a, b in zip(outline, outline[1:] + outline[:1]):
        river.rope(p, spot(*a, 2), spot(*b, 2), 3, 1.8)
    if kind == 2:
        # Stitches, and a face that nobody cut out
        for a in outline:
            for k in range(1, 9):
                q = (a[0] * k / 9, a[1] * k / 9)
                river.pole(p, spot(q[0] - 9, q[1] + 5, 3), spot(q[0] + 9, q[1] - 5, 3), 1.3, tint=(0.2, 0.12, 0.1), rng=rng)
        for at, wide in (((62, 101), 8), ((62, 135), 8), ((24, 118), 17)):
            growth.solid(p, shapes.ball(11 if wide < 10 else 7, wide, 2, 9, 5), "iron", spot(*at, 1), tint=(0.03, 0.02, 0.02), sharp=None, rng=rng)
    else:
        # Spread out on the cross of the spars, with the head up the screen
        z = bulge(0, 0) + 14
        joints = {"head": (84, 6, z + 12), "neck": (64, 0, z + 2), "hip": (4, 0, z), "elbowL": (58, -38, z), "elbowR": (58, 38, z), "handL": (44, -78, z - 2), "handR": (44, 78, z - 2),
                  "kneeL": (-40, -14, z + 5), "kneeR": (-40, 15, z), "footL": (-80, -12, z), "footR": (-78, 14, z)}
        forest.body(p, joints, rng, (0.72, 0.3, 0.26) if kind == 0 else forest.RAGS[1], kind=(1, 2)[kind], droop=70)
        for u, v in ((44, -78), (44, 78), (-76, -12), (-74, 14), (20, 0)):
            growth.lashing(p, (u, v, z), 11, rng, (90, 0, 0), 3, 1.8)
    # The tail, with bows
    line = growth.path([spot(-160, 0), (-235, 50, -30), (-250, 150, -58), (-320, 250, -84), (-330, 350, -120)], 5)
    growth.solid(p, shapes.tube(line, [2] * len(line), 5), "tent_cloth", tint=HEMP, sharp=None, rng=rng)
    for k in range(3, len(line), 3):
        x, y, z = line[k]
        for side in (-1, 1):
            for face in (1, -1):
                holy.facing(p, [(x, y, z), (x + 16, y + side * 30, z + 10), (x - 16, y + side * 32, z - 8)], [(0, 0), (0.2, 0), (0, 0.2)], "tent_cloth", (0, 0, face), [(0.9, 0.24, 0.2)] * 3)
    # Three cords come together where the long rope begins
    for u, v in ((110, 0), (-20, 150), (-20, -150)):
        river.rope(p, spot(u, v, -2), (-40, -60, -92), 4, 1.5)
    p.verts = [shapes.rotate((q[0] + 40, q[1] + 60, q[2] + 92), (-9, -24, 0)) for q in p.verts]
    return p


def tether(s, a, b, sag=60):
    """The rope of a kite, from a to b, in the numbers of the stage."""
    points = [tuple(u + (v - u) * t - (sag * math.sin(math.pi * t) if k == 2 else 0) for k, (u, v) in enumerate(zip(a, b))) for t in (i / 14 for i in range(15))]
    growth.solid(part(s, "Tethers"), shapes.tube(points, [2.6] * 15, 6), "tent_cloth", tint=HEMP, sharp=None)


def winch(seed):
    """A drum of rope between two frames, and who turned it. The rope leaves it at the top, 120 high, to +Y."""
    p, rng = Part(f"KiteWinch{seed}"), random.Random(seed + 2880)
    wood = (0.62, 0.52, 0.48)
    for x in (-62, 62):
        for y in (-74, 74):
            growth.timber(p, (x, y, -12), (x, y * 0.1, 128), 15, rng, wood)
        growth.timber(p, (x, -96, 6), (x, 96, 6), 17, rng, wood)
    for x, r in ((92, 8), (46, 24)):
        growth.solid(p, shapes.tube([(-x, 0, 104), (x, 0, 104)], [r, r], 14), "wood_planks", tint=wood, rng=rng)
    for k in range(13):
        ring = [(-40 + k * 6.6, math.cos(t) * 28, 104 + math.sin(t) * 28) for t in (math.tau * i / 14 for i in range(15))]
        growth.solid(p, shapes.tube(ring, [3.5] * 15, 5), "tent_cloth", tint=HEMP, sharp=None, rng=rng)
    for x in (-54, 54):
        growth.solid(p, shapes.tube([(x - 3, 0, 104), (x + 3, 0, 104)], [42, 42], 16), "wood_planks", tint=(0.5, 0.42, 0.4), rng=rng)
    river.pole(p, (-90, 0, 104), (-92, -34, 74), 5, tint=wood, rng=rng)
    river.pole(p, (-92, -34, 74), (-122, -36, 74), 4, tint=wood, rng=rng)
    for y in (88, -88):
        siege.foot_stones(p, rng, (0, y), 5, 34)
    if seed == 1:
        # Still waiting to be told
        sit(p, (-150, 74, -10), rng, 30, 1, "lap", 14, WATCH)
        forest.merge(p, kit.crate(), (-146, 76, -34), 20)
    else:
        forest.corpse_into(p, (-132, -40, 66), rng, 180, drape=True, kind=3)
    return p


def peg(seed):
    """An iron pin with a rope that goes up into the dark. Nobody knows what is at the other end, but it pulls. 2 was let down a little."""
    p, rng = Part(f"KitePeg{seed}"), random.Random(seed + 2890)
    growth.solid(p, shapes.lathe([(0, -10), (7, -10), (6, 30), (11, 34), (11, 42), (0, 44)], 9), "rusted_iron", rng=rng, sharp=None)
    growth.cut(p, (4, 30, 17), "rusted_iron", (-9, 0, 20), (0, -12, 0), (0.8, 0.7, 0.6))
    end = (rng.uniform(180, 300), rng.uniform(640, 760), rng.uniform(600, 680))
    growth.solid(p, shapes.tube([(0, 2, 34), tuple(c * 0.5 - (14 if k == 2 else 0) for k, c in enumerate(end)), end], [3.2] * 3, 5), "tent_cloth", tint=HEMP, sharp=None, rng=rng)
    growth.lashing(p, (0, 0, 30), 7, rng, (0, 0, 0), 3, 2.0)
    siege.foot_stones(p, rng, (0, 0), 5, 20)
    for k in range(1, 6):
        # Rags on it, so that nobody runs into it
        x, y, z = (c * k * 0.11 + 30 * (1 - k * 0.11) * (i == 2) for i, c in enumerate(end))
        for face in (1, -1):
            holy.facing(p, [(x, y - 12, z + 1), (x, y + 12, z + 1), (x - 8, y + 34, z - 34)], [(0, 0), (0.2, 0), (0.1, 0.2)], "tent_cloth", (-face, 0, 0.3 * face), [(0.95, 0.26, 0.2) if k % 2 else (0.95, 0.9, 0.8)] * 3)
    if seed == 2:
        # A pair of boots, with somebody in them, at the edge of what can be seen
        x, y, z = (c * 0.62 for c in end)
        for side in (-9, 9):
            growth.solid(p, shapes.tube([(x, y + side, z + 6), (x - 3, y + side, z - 46)], [8, 6], 8), "tent_cloth", tint=(0.5, 0.42, 0.44), sharp=None, rng=rng)
            growth.solid(p, shapes.ball(14, 7, 7, 9, 6), "tent_cloth", (x - 9, y + side, z - 50), (0, 30, 0), (0.24, 0.2, 0.2), sharp=None, rng=rng)
    return p


def pyre():
    """The signal fire. Dry, built with care, and never lit. About 330 high."""
    p, rng = Part("SignalPyre"), random.Random(2900)
    for ring, (count, foot, top, thick) in enumerate(((15, 190, 310, 20), (11, 130, 325, 17))):
        for i in range(count):
            a = math.tau * (i + 0.5 * ring + rng.uniform(-0.15, 0.15)) / count
            r, b, k = foot * rng.uniform(0.92, 1.08), a + 2.9 + rng.uniform(-0.2, 0.2), rng.uniform(0.7, 1.05)
            growth.timber(p, (math.cos(a) * r, math.sin(a) * r, -6), (math.cos(b) * 26, math.sin(b) * 26, top * rng.uniform(0.9, 1.08)), thick * rng.uniform(0.8, 1.15), rng, (0.74 * k, 0.6 * k, 0.54 * k), split_end=0.4)
    growth.solid(p, shapes.cone(118, 250, 10), "thatch", tint=(0.5, 0.42, 0.36), sharp=None, rng=rng)
    for i in range(12):
        a = math.tau * i / 12
        growth.small_stone(p, (math.cos(a) * 232, math.sin(a) * 232, 5), (26, 30, 18), rng)
    return p


def last_watch():
    """Four on one bench, who look down over the land. The first still holds the torch. Along Y, 560 long, faces -X."""
    p, rng = Part("LastWatch"), random.Random(2910)
    growth.timber(p, (14, -270, 44), (14, 270, 44), 30, rng, (0.6, 0.5, 0.46))
    for y in (-215, 0, 215):
        growth.ashlar(p, (44, 40, 40), (14, y, 14), (0, 0, rng.uniform(-6, 6)), rng, tint=(0.84, 0.82, 0.88))
    for y, yaw, kind, hands, lean in ((-190, 0, 1, "toast", 0), (-62, -6, 3, "scope", 2), (62, 12, 2, "lap", 26), (150, 24, 1, "lap", 4)):
        sit(p, (8, y, 0), rng, yaw, kind, hands, lean, WATCH)
    growth.solid(p, shapes.tube([(-34, -64, 124), (-62, -65, 118), (-64, -65, 118), (-104, -67, 108)], [4, 4.6, 6, 7], 10), "rusted_iron", tint=(1.0, 0.76, 0.4), sharp=None, rng=rng)
    river.pole(p, (-36, -162, 112), (-44, -158, 196), 4.4, tint=forest.OLD_WOOD, rng=rng)
    growth.solid(p, shapes.ball(8, 8, 12, 9, 6), "ember", (-44, -158, 198), sharp=None, rng=rng)
    # One blanket for the two at the end, and bottles
    forest.sheet(p, [(20, 40, 112), (20, 178, 110), (-60, 186, 40), (-60, 34, 42)], rng, 5, 7, 8, 0.05, (0.62, 0.34, 0.3), 8)
    for x, y, lie in ((-70, -120, 0), (-84, 0, 86), (-62, 16, 0), (-92, 210, 84)):
        growth.solid(p, shapes.lathe([(0, 0), (7, 0), (7.4, 16), (3, 23), (2.6, 32), (0, 32)], 9), "iron", (x, y, 7 if lie else 1), (lie, 0, x), (0.16, 0.3, 0.22), sharp=None, rng=rng)
    return p


def thirsty(i):
    """One of those who wait for their turn at the spring. 0 drinks, and has done so for some time."""
    p, rng = Part(f"Thirsty{i}"), random.Random(i + 2920)
    cloth = (TANNED, WATCH, forest.RAGS[0], (0.6, 0.3, 0.26), WATCH)[i]
    if i == 0:
        kneel(p, (0, 0, 0), rng, 0, 1, True, cloth)
    elif i in (1, 2):
        kneel(p, (0, 0, 0), rng, 0, 3 - i, False, cloth)
        cup(p, (-50, 0, 62), rng, 8)
    elif i == 3:
        stand_up(p, (0, 0, 0), rng, 0, 3, cloth)
    else:
        # The last one gave up, and holds out the cup
        forest.corpse_into(p, (0, 0, 0), rng, 180, kind=2, prone=True, cloth=cloth)
        cup(p, (-104, -56, 2), rng, 84)
    return p


def sewing():
    """The bench of whoever made the kites: knives, thread, and what the last one was cut from."""
    p, rng = Part("SewingBench"), random.Random(2940)
    for x in (-24, 4, 32):
        growth.timber(p, (x, -130, 78), (x, 130, 78), 26, rng, (0.58, 0.46, 0.42))
    for x in (-26, 34):
        for y in (-112, 112):
            river.pole(p, (x, y, -6), (x, y, 72), 7, tint=forest.OLD_WOOD, rng=rng)
    skin = (1.0, 0.78, 0.66)
    holy.facing(p, [(-44, -100, 94), (40, -92, 93), (38, 10, 93), (-44, 4, 94)], [(0, 0), (0.4, 0), (0.4, 0.5), (0, 0.5)], "skin", (0, 0, 1), [skin] * 4)
    holy.facing(p, [(-44, -100, 94), (-44, 4, 94), (-50, -12, 34), (-50, -84, 22)], [(0, 0), (0.5, 0), (0.5, 0.3), (0, 0.3)], "skin", (-1, 0, 0), [tuple(c * 0.85 for c in skin)] * 4)
    for y, turn in ((40, 20), (62, -14), (84, 5)):
        growth.cut(p, (34, 5, 1.6), "iron", (-8, y, 93), (0, 0, turn), (0.8, 0.82, 0.9))
        river.pole(p, (12, y - 2, 94), (28, y - 4, 94), 2.6, tint=forest.OLD_WOOD, rng=rng)
    for y in (104, 120):
        growth.solid(p, shapes.lathe([(0, 0), (9, 0), (9, 3), (6, 4), (6, 17), (9, 18), (9, 21), (0, 21)], 11), "cloth", (14, y, 92), sharp=None, rng=rng)
    sit(p, (92, -40, 0), rng, 0, 1, "table", 18, (0.6, 0.56, 0.5))
    growth.solid(p, shapes.lathe([(0, 0), (22, 0), (24, 46), (0, 46)], 12), "wood_planks", (94, -40, 0), tint=forest.OLD_WOOD, rng=rng)
    return p


def messenger():
    """He was to bring the order. He only wanted to sit down for a moment."""
    p, rng = Part("Messenger"), random.Random(2950)
    growth.boulder(p, rng, (54, 0, 40), (58, 92, 74), 0.3, crack=False)
    forest.corpse_into(p, (-4, 0, 4), rng, 0, seat=True, kind=3, cloth=(0.72, 0.26, 0.22))
    for side in (1, -1):
        holy.facing(p, [(-34, 18, 42), (-34, 64, 40), (-62, 62, 8), (-62, 20, 10)], [(0, 0), (1, 0), (1, 1), (0, 1)], "wax", (-0.6 * side, 0, 0.8 * side), [(1.0, 0.94, 0.78)] * 4)
    growth.solid(p, shapes.lathe([(0, 0), (8, 0), (7, 3), (0, 3.5)], 11), "cloth", (-58, 48, 13), (0, -40, 0), (1.0, 0.3, 0.3), sharp=None, rng=rng)
    for k in range(4):
        river.pole(p, (-40 - k * 5, 26, 36 - 6.4 * k), (-40 - k * 5, 56 - 6 * (k % 2), 35.4 - 6.4 * k), 0.9, tint=(0.14, 0.1, 0.1), rng=rng)
    growth.cut(p, (18, 40, 30), "tent_cloth", (-28, -62, 15), (0, 8, 14), (0.5, 0.34, 0.24))
    growth.lantern(p, (-70, -74, 22), rng, 1.0)
    return p


def scarecrow():
    """It wears the coat of the watch, and the helmet. It was good company."""
    p, rng = Part("Scarecrow"), random.Random(2960)
    river.pole(p, (0, 0, -12), (0, 0, 172), 5, tint=forest.OLD_WOOD, rng=rng)
    river.pole(p, (0, -78, 138), (0, 78, 132), 4, tint=forest.OLD_WOOD, rng=rng)
    growth.solid(p, shapes.ball(16, 15, 19, 11, 8), "thatch", (-2, 0, 180), tint=(1.0, 0.9, 0.7), sharp=None, rng=rng)
    siege.helmet(p, (-2, 0, 192), rng)
    coat = (0.72, 0.24, 0.22)
    for side in (-6, 6):
        growth.solid(p, shapes.ball(2, 3, 3, 7, 5), "iron", (-17, side, 183), tint=(0.02, 0.02, 0.02), sharp=None, rng=rng)
    forest.sheet(p, [(-6, 4, 148), (-6, 74, 139), (-10, 70, 106), (-12, 14, 84)], rng, 4, 4, 5, 0.1, coat, 8)
    forest.sheet(p, [(-6, -74, 139), (-6, -4, 148), (-12, -14, 84), (-10, -70, 106)], rng, 4, 4, 5, 0.1, coat, 8)
    forest.sheet(p, [(-8, -24, 148), (-8, 24, 148), (-16, 30, 50), (-16, -30, 46)], rng, 6, 4, 7, 0.1, coat, 12)
    return p


def old_age():
    """The only one in this land who died of being old. A chair, a blanket, a bowl for the cat, and the back turned to the castle."""
    p, rng = Part("OldAge"), random.Random(2970)
    for x, top in ((-12, 50), (30, 118)):
        for y in (-25, 25):
            river.pole(p, (x, y, -4), (x + 6 * (x > 0), y, top), 3.6, tint=forest.OLD_WOOD, rng=rng)
    growth.cut(p, (52, 58, 6), "wood_planks", (9, 0, 46), tint=forest.OLD_WOOD)
    for z in (74, 92, 110):
        growth.cut(p, (4, 54, 11), "wood_planks", (34, 0, z), (0, 6, 0), tint=forest.OLD_WOOD)
    sit(p, (8, 0, 0), rng, 0, 1, "lap", 5, (0.72, 0.26, 0.22))
    forest.sheet(p, [(4, -24, 64), (4, 24, 64), (-52, 27, 14), (-52, -27, 14)], rng, 5, 4, 5, 0.02, (0.5, 0.56, 0.72), 6)
    # A white beard down to the blanket
    for k in range(9):
        y = -9 + k * 2.3
        growth.solid(p, shapes.tube([(-19, y * 0.8, 116), (-24, y, 98), (-27, y * 0.7, 76 + abs(y))], [3, 2.6, 0.6], 5), "bone", sharp=None, rng=rng)
    growth.solid(p, shapes.lathe([(0, 2), (9, 2), (14, 9), (15, 9), (11, 0), (0, 0)], 11), "roof_tiles", (-64, 60, 0), sharp=None, rng=rng)
    return p
