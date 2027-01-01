"""Performances of the Red Courtyard's characters. Used by animations.sample, which keeps the clip names, lengths and events.

A clip is a list of key poses. A key pose says where the hips, hands, feet and the weapon are; limbs follow by inverse
kinematics, so that feet stay planted and two hands stay on one shaft. Capes, plumes and straps are chains of bones that a
small simulation swings afterwards. Every clip starts and ends on the first pose of Idle, because the game cuts between them,
and the blow of Attack and Cast lands at 0.6.

Channels of a key pose, in the units of the figure, +X forward, +Y left:
    hips, hips_r    offset and rotation (degrees around X, Y, Z; +Y leans forward)
    body, head, jaw rotations
    hand_r, hand_l  position of the hand while the body is at rest; it follows the chest
    aim, edge       direction of the weapon and of its edge, also relative to the chest
    grip            0: the left hand is free. 1: it holds the weapon at `hold` from the right hand
    foot_l, foot_r  offset of the planted foot, and its pitch in degrees
    limp            1: the feet hang from the hips instead of standing
No bpy.
"""

import math

import numpy as np

TAU = math.tau


# Mathematics

def matrix(degrees):
    x, y, z = (math.radians(a) for a in degrees)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))


def degrees(m):
    """Inverse of matrix()."""
    y = math.asin(max(-1.0, min(1.0, -m[2, 0])))
    if abs(m[2, 0]) < 0.99999:
        x, z = math.atan2(m[2, 1], m[2, 2]), math.atan2(m[1, 0], m[0, 0])
    else:
        x, z = 0.0, math.atan2(-m[0, 1], m[1, 1])
    return tuple(math.degrees(a) for a in (x, y, z))


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def frame(forward, up):
    """Axes with X along forward and Z as close to up as possible, as columns."""
    x = unit(forward)
    y = np.cross(up, x)
    if np.linalg.norm(y) < 1e-4:
        y = np.cross((0.0, 1.0, 0.0), x)
    y = unit(y)
    return np.stack([x, y, np.cross(x, y)], axis=1)


def align(a, b):
    """Shortest rotation from direction a to b."""
    a, b = unit(a), unit(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -0.9999:
        side = unit(np.cross(a, (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0)))
        return 2 * np.outer(side, side) - np.eye(3)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def ease(t):
    return t * t * (3 - 2 * t)


def swing(t, cycles=1, phase=0.0):
    return math.sin(TAU * (t * cycles + phase))


def bump(t, start, peak, end):
    """0 outside, 1 at peak, with soft sides."""
    if t <= start or t >= end:
        return 0.0
    return ease((t - start) / (peak - start)) if t < peak else ease((end - t) / (end - peak))


# Key poses

DEFAULTS = {
    "hips": (0, 0, 0), "hips_r": (0, 0, 0), "body": (0, 0, 0), "head": (0, 0, 0), "jaw": (0, 0, 0),
    "hand_r": (0, 0, 0), "hand_l": (0, 0, 0), "aim": (1, 0, 0), "edge": (0, 0, 1), "grip": (0,), "hold": (0,),
    "foot_l": (0, 0, 0, 0), "foot_r": (0, 0, 0, 0), "foot_fl": (0, 0, 0, 0), "foot_fr": (0, 0, 0, 0), "foot_bl": (0, 0, 0, 0), "foot_br": (0, 0, 0, 0), "limp": (0,), "shield": (0, 0, 0), "draw": (0,), "arrow": (0,),
    "tail": (0, 0, 0),
}


def blend(keys, stance, t):
    """Pose at t from keys of (time, channels, easing). Channels that a key leaves out are those of the stance.

    easing shapes the way to the key: "soft", "fast" (accelerates, for blows), "out" (brakes, for follow-through).
    """
    for index, key in enumerate(keys):
        if t <= key[0]:
            break
    else:
        index = len(keys) - 1
    if index == 0 or t >= keys[index][0]:
        return {**stance, **keys[index][1]}
    (t0, before, *_), (t1, after, *kind) = keys[index - 1], keys[index]
    s = (t - t0) / (t1 - t0)
    kind = kind[0] if kind else "soft"
    s = s * s if kind == "fast" else 1 - (1 - s) ** 2 if kind == "out" else ease(s)
    a, b = {**stance, **before}, {**stance, **after}
    return {name: tuple(p + (q - p) * s for p, q in zip(a[name], b[name])) for name in a}


def plus(pose, **channels):
    """Adds to a pose."""
    result = dict(pose)
    for name, value in channels.items():
        result[name] = tuple(a + b for a, b in zip(result[name], value))
    return result


class Stage:
    """Turns channels into rotations and offsets per bone."""

    def __init__(self, model):
        self.model = model
        self.rest = {name: np.array(head) for name, head, _ in model.bones}
        self.parent = {name: parent for name, _, parent in model.bones}
        self.order = [name for name, _, _ in model.bones]
        self.swinging = {bone for chain in model.chains for bone in chain["bones"]}

    def limb(self, world, upper, lower, end, target, pole):
        """Two bones reaching for target. pole is where the joint points."""
        rest = self.rest
        start = self.place(world, upper)
        a, b = rest[lower] - rest[upper], rest[end] - rest[lower]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        way = target - start
        far = min(max(np.linalg.norm(way), abs(la - lb) + 0.05 * la), (la + lb) * 0.997)
        way = unit(way)
        x = (la * la - lb * lb + far * far) / (2 * far)
        bend = math.sqrt(max(0.0, la * la - x * x))
        side = pole - way * (pole @ way)
        side = unit(side) if np.linalg.norm(side) > 1e-3 else unit(np.cross(way, (0.0, 1.0, 0.0)))
        joint = start + way * x + side * bend
        reach = start + way * far
        before, after = np.cross(a, b), np.cross(joint - start, reach - joint)
        if np.linalg.norm(before) < 1e-6 or np.linalg.norm(after) < 1e-6:
            before = after = np.array([0.0, 1.0, 0.0])
        def turned(rest_way, new_way):
            return frame(new_way, unit(after)) @ frame(rest_way, unit(before)).T
        world[upper] = (turned(a, joint - start), start)
        world[lower] = (turned(b, reach - joint), joint)
        return reach

    def leg(self, world, pose, side, pole):
        """One leg, standing on its foot or hanging from the hips."""
        hip, knee, foot = f"leg_{side}", f"shin_{side}", f"foot_{side}"
        step, limp = pose[foot], pose["limp"][0]
        shift = np.array(step[:3], float) * self.model.unit
        planted = self.rest[foot] + shift
        turn, at = world["hips"]
        hanging = at + turn @ (self.rest[foot] - self.rest["hips"] + shift)
        reach = self.limb(world, hip, knee, foot, planted * (1 - limp) + hanging * limp, turn @ pole)
        world[foot] = (matrix((0, step[3], 0)) if limp < 0.5 else world[knee][0], reach)

    def place(self, world, bone, offset=(0, 0, 0)):
        """World position of the head of a bone whose parent is done."""
        turn, at = world[self.parent[bone]]
        return at + turn @ (self.rest[bone] - self.rest[self.parent[bone]] + np.array(offset))

    def solve(self, pose):
        """World rotation and position per bone. Swinging chains are left out."""
        size = self.model.unit
        rest, world = self.rest, {"root": (np.eye(3), self.rest["root"])}
        cm = lambda p: np.array(p[:3], float) * size
        world["hips"] = (matrix(pose["hips_r"]), rest["hips"] + cm(pose["hips"]))
        world["body"] = (world["hips"][0] @ matrix(pose["body"]), self.place(world, "body"))
        world["head"] = (world["body"][0] @ matrix(pose["head"]), self.place(world, "head"))
        chest, middle = world["body"]
        in_chest = lambda p: middle + chest @ (cm(p) - rest["body"])

        for side, sign in (("fl", 1), ("fr", -1), ("bl", 1), ("br", -1)):
            if f"foot_{side}" not in rest:
                break
            front = side[0] == "f"
            self.leg(world, pose, side, np.array([-1.0 if front else 1.0, sign * 0.15, 0.0]))
        for side, sign in (("l", 1), ("r", -1)):
            if f"foot_{side}" in rest:
                self.leg(world, pose, side, np.array([1.0, sign * 0.22, 0.0]))

        if "fore_r" in rest:
            end = "weapon" if "weapon" in rest else "palm_r"
            hand = in_chest(pose["hand_r"])
            aim, edge = chest @ np.array(pose["aim"], float), chest @ np.array(pose["edge"], float)
            back, out, down = getattr(self.model, "elbows", (-0.55, 0.75, -0.45))
            pole = chest @ np.array([back, -out, down])
            reach = self.limb(world, "arm_r", "fore_r", end, hand, pole)
            world[end] = (frame(aim, edge) if end == "weapon" else world["fore_r"][0], reach)
            left = in_chest(pose["hand_l"])
            if pose["grip"][0] > 0 and end == "weapon":
                shaft = reach + unit(aim) * pose["hold"][0] * size
                left = left * (1 - pose["grip"][0]) + shaft * pose["grip"][0]
            pole = chest @ np.array([back, out, down])
            reach = self.limb(world, "arm_l", "fore_l", "palm_l", left, pole)
            world["palm_l"] = (chest @ matrix(pose["shield"]) if pose["grip"][0] < 0.5 else world["fore_l"][0], reach)

        extra = getattr(self.model, "extra", None)
        if extra:
            extra(self, world, pose)
        for bone in self.order:
            if bone not in world and bone not in self.swinging:
                world[bone] = (world[self.parent[bone]][0] @ matrix(pose[bone] if bone in ("jaw", "tail") else (0, 0, 0)), self.place(world, bone))
        return world

    def local(self, world, height):
        """What animations.py calls a pose: bone to (rotation, offset as a fraction of height, scale)."""
        result = {}
        for bone in self.order:
            parent = self.parent[bone]
            turn, at = world[bone]
            if parent is None:
                continue
            base, origin = world[parent]
            offset = base.T @ (at - origin) - (self.rest[bone] - self.rest[parent])
            offset[np.abs(offset) < 1e-6] = 0
            result[bone] = (degrees(base.T @ turn), tuple(offset / height), (1, 1, 1))
        return result


def swing_chains(stage, worlds, loops, seconds, wind):
    """Adds the chains to every frame. wind is the speed of the air along X in cm per second, per frame."""
    model, rest = stage.model, stage.rest
    steps = 5
    dt = seconds / (len(worlds) - 1) / steps
    for chain in model.chains:
        bones = chain["bones"]
        holder = stage.parent[bones[0]]
        points = [rest[b] for b in bones] + [np.array(chain["tip"])]
        lengths = [np.linalg.norm(b - a) for a, b in zip(points, points[1:])]
        size = model.unit
        now = None
        def held(world, index):
            turn, at = world[holder]
            return at + turn @ (points[index] - rest[holder])
        frames = len(worlds)
        if loops:
            schedule = [(i % (frames - 1), False) for i in range((frames - 1) * 4)] + [(i, True) for i in range(frames)]
        else:
            schedule = [(0, False)] * 40 + [(i, True) for i in range(frames)]
        previous, kept = worlds[schedule[0][0]], []
        for index, record in schedule:
            world = worlds[index]
            if now is None:
                now = [held(world, i) for i in range(len(points))]
                old = [p.copy() for p in now]
            for step in range(1, steps + 1):
                s = step / steps
                goal = [held(previous, i) * (1 - s) + held(world, i) * s for i in range(len(points))]
                now[0], old[0] = goal[0], goal[0]
                turn, at = world[holder]
                for i in range(1, len(points)):
                    velocity = (now[i] - old[i]) / dt
                    air = np.array([wind[index], 0.0, 0.0])
                    push = (air - velocity) * 5.0 * chain["drag"] + np.array([0.0, 0.0, -1500.0 * size])
                    old[i] = now[i].copy()
                    now[i] = now[i] + velocity * dt * 0.98 + push * dt * dt
                    now[i] += (goal[i] - now[i]) * min(1.0, chain["stiff"] * 60 * dt * 0.33)
                for i in range(1, len(points)):
                    if chain["behind"] is not None:
                        # Capes stay outside the back and the shoulders.
                        inside = turn.T @ (now[i] - at) + rest[holder]
                        limit = points[i][0] + chain["behind"] * size
                        if inside[0] > limit:
                            inside[0] = limit
                            now[i] = at + turn @ (inside - rest[holder])
                    now[i][2] = max(now[i][2], 2.0 * size)
                    now[i] = now[i - 1] + unit(now[i] - now[i - 1]) * lengths[i - 1]
            previous = world
            if record:
                kept.append([p.copy() for p in now])
        if not loops:
            # Back to where the clip began, because Idle takes over there.
            for index in range(frames):
                s = ease(min(1.0, max(0.0, (index / (frames - 1) - 0.72) / 0.28)))
                if not getattr(stage, "ends_open", False):
                    kept[index] = [a * (1 - s) + b * s for a, b in zip(kept[index], kept[0])]
        for world, spots in zip(worlds, kept):
            turn = world[holder][0]
            for i, bone in enumerate(bones):
                rest_way = turn @ (points[i + 1] - points[i])
                world[bone] = (align(rest_way, spots[i + 1] - spots[i]) @ turn, spots[i])


# Performances

def walk_feet(t, stride, lift, base_l=(0, 0), base_r=(0, 0), roll=26):
    """Feet slide back while they carry and swing forward in an arc. Contact of the left foot at t = 0."""
    result = {}
    for foot, phase, (bx, by) in (("foot_l", 0.0, base_l), ("foot_r", 0.5, base_r)):
        s = (t + phase) % 1.0
        if s < 0.56:
            k = s / 0.56
            result[foot] = (bx + stride * (1 - 2 * k), by, 0.0 if k < 0.8 else lift * 0.25 * (k - 0.8) / 0.2, -roll * 0.5 * max(0, 1 - k * 6) + roll * max(0, (k - 0.7) / 0.3))
        else:
            k = (s - 0.56) / 0.44
            result[foot] = (bx - stride + 2 * stride * ease(k), by, lift * (0.25 * (1 - k) + math.sin(math.pi * k)), roll * (1 - k) ** 2 - roll * 0.5 * k * k)
    return result


class Actor:
    """Stance and clips of one character. Subclasses fill in the keys."""

    stance = {}
    # How long the game usually takes for a clip, for the weight of cloth.
    seconds = {"Idle": 2.0, "Walk": 0.67, "Attack": 1.15, "Cast": 1.1, "Hit": 0.35, "Death": 0.6}
    speed = 290.0
    breath = 1.0
    # Clips besides Death in which the whole body is kept above the floor
    grounded = ()

    def pose(self, action, t):
        stance = {**DEFAULTS, **self.stance}
        if action == "Idle":
            return self.idle(stance, t)
        if action == "Walk":
            return self.walk(stance, t)
        return blend(getattr(self, action.lower()), stance, t)

    def idle(self, stance, t):
        b, k = swing(t), self.breath
        look = bump(t, 0.52, 0.62, 0.86)
        return plus(stance, hips=(0, 0.8 * swing(t), -0.9 * (1 - math.cos(TAU * t)) * k), body=(0, 2.4 * b * k, 1.5 * swing(t)), head=(2 * look, -2 * b * k + 3 * look, 13 * look),
                    hand_r=(0, 0, 1.2 * swing(t, 1, 0) * k), hand_l=(0, 0, 1.4 * b * k))

    def walk(self, stance, t):
        return stance


class Hollow(Actor):
    """Oathbroken: a dead soldier who drags his sword along and throws his whole body into one blow."""

    stance = dict(hips=(0, 0, -3), hips_r=(0, 5, -12), body=(0, 9, -6), head=(4, -13, 16), hand_r=(17, -34, 50), aim=(0.74, -0.46, -0.42), edge=(0.5, 0.8, 0.1),
                  hand_l=(22, 27, 62), foot_l=(9, 2, 0, 0), foot_r=(-8, -2, 0, 0), shield=(0, -24, 14))
    attack = [
        (0.0, {}),
        (0.20, dict(hips=(-4, 0, -5), hips_r=(0, 0, -30), body=(0, -2, -20), head=(0, -4, 40), hand_r=(-6, -38, 84), aim=(-0.2, -0.45, 0.85), edge=(0.9, 0, 0.2), hand_l=(30, 20, 66))),
        (0.42, dict(hips=(-9, 0, -7), hips_r=(0, -8, -42), body=(-6, -12, -28), head=(0, 4, 58), hand_r=(-12, -26, 112), aim=(-0.72, 0.1, 0.62), edge=(0.6, 0, 0.8), hand_l=(32, 18, 72), foot_r=(-13, -3, 0, 0))),
        (0.52, dict(hips=(-10, 0, -7), hips_r=(0, -9, -45), body=(-7, -14, -30), head=(0, 5, 61), hand_r=(-13, -25, 114), aim=(-0.8, 0.12, 0.55), edge=(0.6, 0, 0.8), hand_l=(32, 18, 73), foot_l=(12, 2, 5, -16), foot_r=(-13, -3, 0, 0))),
        (0.60, dict(hips=(13, 0, -9), hips_r=(0, 18, 24), body=(6, 27, 26), head=(0, -24, -34), hand_r=(44, -14, 56), aim=(0.94, 0.18, -0.35), edge=(0.35, 0, 0.94), hand_l=(-2, 36, 56), foot_l=(28, 3, 0, 0), foot_r=(-13, -3, 2, 24)), "fast"),
        (0.72, dict(hips=(15, 0, -13), hips_r=(0, 22, 34), body=(9, 34, 34), head=(0, -30, -44), hand_r=(34, 16, 40), aim=(0.6, 0.72, -0.5), edge=(0.3, 0.2, 0.9), hand_l=(-6, 37, 52), foot_l=(28, 3, 0, 0), foot_r=(-13, -3, 3, 30)), "out"),
        (0.82, dict(hips=(13, 0, -11), hips_r=(0, 18, 26), body=(7, 28, 26), head=(0, -24, -32), hand_r=(30, 8, 42), aim=(0.7, 0.55, -0.5), edge=(0.3, 0.2, 0.9), hand_l=(2, 34, 54), foot_l=(28, 3, 0, 0), foot_r=(-13, -3, 2, 22))),
        (1.0, {}),
    ]
    cast = attack
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-9, 0, -4), hips_r=(0, -14, 16), body=(10, -24, 20), head=(-16, -24, 20), hand_r=(4, -44, 66), aim=(0.4, -0.8, 0.3), hand_l=(14, 42, 78), foot_r=(-17, -3, 0, 0)), "out"),
        (0.5, dict(hips=(-7, 0, -6), hips_r=(0, -6, 10), body=(6, -8, 12), head=(-8, 4, 14), hand_r=(8, -40, 58), aim=(0.5, -0.7, 0.0), hand_l=(16, 36, 68), foot_r=(-17, -3, 0, 0))),
        (1.0, {}),
    ]
    death = [
        (0.0, {}),
        (0.14, dict(hips=(-7, 0, 5), hips_r=(0, -24, 10), body=(10, -34, 12), head=(-10, -38, 10), hand_r=(0, -52, 92), aim=(-0.2, -0.8, 0.6), hand_l=(6, 50, 94), limp=(0.6,)), "out"),
        (0.45, dict(hips=(-34, 0, -34), hips_r=(12, -88, 26), body=(0, 8, 0), head=(0, -18, 20), hand_r=(2, -54, 96), aim=(0.1, -0.9, 0.5), hand_l=(0, 54, 90), foot_l=(18, 6, 12, 0), foot_r=(4, -6, 4, 0), limp=(1,))),
        (0.58, dict(hips=(-38, 0, -30), hips_r=(10, -76, 30), body=(0, -10, 0), head=(0, 14, 24), hand_r=(0, -54, 84), aim=(0, -1, 0.1), hand_l=(-2, 54, 80), foot_l=(6, 6, 2, 0), foot_r=(4, -8, 2, 0), limp=(1,))),
        (0.75, dict(hips=(-40, 0, -36), hips_r=(8, -88, 32), body=(0, 0, 6), head=(0, -4, 38), hand_r=(-2, -52, 72), aim=(0, -1, 0), hand_l=(-4, 52, 70), foot_l=(2, 8, 0, 0), foot_r=(6, -8, 0, 0), limp=(1,))),
        (1.0, dict(hips=(-40, 0, -36), hips_r=(8, -88, 32), body=(0, 0, 6), head=(0, -4, 40), hand_r=(-2, -52, 70), aim=(0, -1, 0), hand_l=(-4, 52, 68), foot_l=(2, 8, 0, 0), foot_r=(6, -8, 0, 0), limp=(1,))),
    ]

    def walk(self, stance, t):
        """A limp: the bare bone leg stays short, the body falls after it and the sword arm hangs."""
        step = swing(t, 1, 0.25)
        feet = walk_feet(t, 26, 15)
        bounce = abs(swing(t, 1, 0.25))
        return {**plus(stance, hips=(2, -2.5 * swing(t), 5.0 * (1 - bounce) - 3 * max(0, swing(t)) - 1), hips_r=(7 * swing(t), 8, 12 + 13 * step), body=(-4 * swing(t), 8, -4 - 19 * step), head=(-3 * swing(t), -9 + 4 * bounce, -8 + 9 * step),
                       hand_r=(-3 - 11 * -step, 0, -4 * bounce), aim=(-0.1, -0.1, -0.12 * step), hand_l=(-4 - 9 * step, 3, 3 * bounce)), **feet}


class Veteran(Actor):
    """Plods behind his shield. The axe goes round the back and comes down over it."""

    speed = 270.0
    stance = dict(hips=(0, 0, -4), hips_r=(0, 6, -20), body=(0, 13, -8), head=(0, -10, 24), hand_r=(12, -44, 58), aim=(0.3, -0.42, 0.88), edge=(0.55, -0.8, 0),
                  hand_l=(27, 20, 60), foot_l=(12, 3, 0, 0), foot_r=(-11, -3, 0, 0), shield=(0, -22, 24))
    attack = [
        (0.0, {}),
        (0.2, dict(hips=(3, 0, -7), hips_r=(0, 8, -8), body=(0, 16, 4), head=(0, -12, 6), hand_r=(0, -48, 62), aim=(-0.1, -0.6, 0.8), edge=(0.8, -0.4, 0), hand_l=(38, 12, 66), shield=(0, -4, 6))),
        (0.44, dict(hips=(-9, 0, -4), hips_r=(0, -9, -38), body=(-5, -14, -28), head=(0, 6, 54), hand_r=(-8, -24, 122), aim=(-0.8, 0.22, 0.4), edge=(0.5, 0, 0.9), hand_l=(37, 22, 82), foot_r=(-16, -4, 0, 0), shield=(0, -22, 20))),
        (0.52, dict(hips=(-11, 0, -4), hips_r=(0, -11, -41), body=(-6, -17, -31), head=(0, 8, 57), hand_r=(-10, -22, 125), aim=(-0.9, 0.25, 0.25), edge=(0.4, 0, 0.95), hand_l=(37, 22, 85), foot_l=(14, 3, 7, -18), foot_r=(-16, -4, 0, 0), shield=(0, -26, 20))),
        (0.60, dict(hips=(12, 0, -14), hips_r=(0, 22, 18), body=(6, 34, 20), head=(0, -30, -26), hand_r=(44, -14, 46), aim=(0.82, 0.12, -0.6), edge=(-0.5, 0, -0.85), hand_l=(8, 42, 62), foot_l=(28, 5, 0, 0), foot_r=(-16, -4, 3, 26), shield=(0, 0, 58)), "fast"),
        (0.70, dict(hips=(13, 0, -19), hips_r=(0, 26, 20), body=(6, 40, 22), head=(0, -36, -28), hand_r=(38, -10, 34), aim=(0.75, 0.15, -0.72), edge=(-0.6, 0, -0.8), hand_l=(4, 44, 60), foot_l=(28, 5, 0, 0), foot_r=(-16, -4, 4, 32), shield=(0, 0, 64)), "out"),
        (0.84, dict(hips=(11, 0, -15), hips_r=(0, 20, 12), body=(4, 32, 14), head=(0, -28, -18), hand_r=(34, -16, 40), aim=(0.8, 0.05, -0.6), edge=(-0.5, 0, -0.8), hand_l=(12, 38, 60), foot_l=(28, 5, 0, 0), foot_r=(-16, -4, 2, 20), shield=(0, 0, 48))),
        (1.0, {}),
    ]
    cast = attack
    hit = [
        (0.0, {}),
        (0.22, dict(hips=(-6, 0, -5), hips_r=(0, -6, -8), body=(6, -12, 4), head=(-10, -20, 28), hand_r=(-6, -48, 62), aim=(0.3, -0.7, 0.7), edge=(0.8, 0, -0.4), hand_l=(22, 24, 74), foot_r=(-15, -3, 0, 0), shield=(10, -16, 20)), "out"),
        (0.55, dict(hips=(-4, 0, -8), hips_r=(0, 4, -14), body=(4, 8, -4), head=(-4, -4, 26), hand_r=(0, -45, 56), aim=(0.4, -0.6, 0.7), edge=(0.8, 0, -0.5), hand_l=(26, 20, 66), foot_r=(-15, -3, 0, 0), shield=(4, -4, 22))),
        (1.0, {}),
    ]
    death = [
        (0.0, {}),
        # Drops to his knees behind the shield, then falls on his face.
        (0.3, dict(hips=(2, 0, -27), hips_r=(0, -4, 0), body=(0, -12, 0), head=(0, -30, 10), hand_r=(6, -46, 48), aim=(0.6, -0.7, -0.2), hand_l=(24, 40, 50), foot_l=(-14, 4, 0, 70), foot_r=(-20, -4, 0, 70)), "fast"),
        (0.5, dict(hips=(6, 0, -30), hips_r=(0, 8, 6), body=(0, 14, 4), head=(0, 24, 10), hand_r=(10, -46, 40), aim=(0.7, -0.7, -0.2), hand_l=(20, 44, 44), foot_l=(-14, 4, 0, 70), foot_r=(-20, -4, 0, 70))),
        (0.72, dict(hips=(20, 0, -40), hips_r=(6, 78, 10), body=(0, 14, 6), head=(0, -14, 30), hand_r=(16, -50, 96), aim=(0.2, -0.9, 0.4), hand_l=(10, 52, 96), foot_l=(-22, 6, 2, 80), foot_r=(-26, -6, 2, 80), limp=(0.5,)), "fast"),
        (0.82, dict(hips=(21, 0, -38), hips_r=(6, 72, 10), body=(0, 8, 6), head=(0, -4, 34), hand_r=(16, -50, 92), aim=(0.1, -0.9, 0.3), hand_l=(10, 52, 92), foot_l=(-4, 6, 0, 80), foot_r=(-4, -6, 0, 80), limp=(1,))),
        (1.0, dict(hips=(21, 0, -40), hips_r=(6, 82, 10), body=(0, 8, 6), head=(0, -4, 38), hand_r=(16, -50, 90), aim=(0.1, -0.9, 0.3), hand_l=(10, 52, 90), foot_l=(-4, 6, 0, 80), foot_r=(-4, -6, 0, 80), limp=(1,))),
    ]

    def walk(self, stance, t):
        step, fall = swing(t, 1, 0.25), abs(swing(t, 1, 0.25))
        feet = walk_feet(t, 23, 12, (2, 2), (2, -2))
        return {**plus(stance, hips=(1, 3.4 * swing(t), 5.5 * (1 - fall) - 2.5), hips_r=(8 * swing(t), 5, 14 + 8 * step), body=(-6 * swing(t), 4, -4 - 10 * step), head=(-3 * swing(t), -4, -8 + 4 * step),
                       hand_r=(6 * step, 0, -2 * fall), hand_l=(-3 * step, 0, 2.5 * (1 - fall)), shield=(3 * swing(t), 0, 0)), **feet}


class Captain(Actor):
    """Upright and slow: every step lands, the halberd's butt strikes the stones. Two hands on the shaft."""

    speed = 310.0
    seconds = {**Actor.seconds, "Attack": 1.25}
    stance = dict(hips=(0, 0, -2), hips_r=(0, 2, -16), body=(0, 6, -8), head=(0, -4, 22), hand_r=(19, -40, 64), aim=(0.14, -0.32, 0.94), edge=(0.6, -0.8, 0),
                  hand_l=(4, 33, 56), foot_l=(10, 3, 0, 0), foot_r=(-9, -4, 0, 0))
    attack = [
        (0.0, {}),
        (0.18, dict(hips=(-2, 0, -5), hips_r=(0, 0, -30), body=(0, 2, -18), head=(0, -4, 44), hand_r=(16, -34, 74), aim=(0.1, -0.5, 0.86), edge=(1, 0, 0), hand_l=(28, 2, 52), grip=(1,), hold=(-26,))),
        (0.42, dict(hips=(-11, 0, -8), hips_r=(0, -6, -44), body=(-6, -12, -28), head=(0, 4, 58), hand_r=(4, -30, 108), aim=(-0.72, -0.42, 0.55), edge=(0.3, 0.2, 0.9), grip=(1,), hold=(-28,), foot_l=(14, 3, 0, 0), foot_r=(-18, -5, 0, 0))),
        (0.52, dict(hips=(-13, 0, -9), hips_r=(0, -7, -47), body=(-7, -15, -31), head=(0, 6, 62), hand_r=(2, -29, 111), aim=(-0.8, -0.42, 0.42), edge=(0.3, 0.2, 0.9), grip=(1,), hold=(-28,), foot_l=(18, 3, 9, -20), foot_r=(-18, -5, 0, 0))),
        (0.60, dict(hips=(14, 0, -15), hips_r=(0, 16, 26), body=(6, 26, 24), head=(0, -24, -34), hand_r=(42, -12, 58), aim=(0.92, 0.1, -0.38), edge=(-0.4, 0, -0.9), grip=(1,), hold=(-30,), foot_l=(32, 5, 0, 0), foot_r=(-18, -5, 3, 26)), "fast"),
        (0.72, dict(hips=(16, 0, -21), hips_r=(0, 20, 40), body=(8, 32, 36), head=(0, -30, -54), hand_r=(36, 6, 44), aim=(0.7, 0.62, -0.36), edge=(-0.3, 0, -0.9), grip=(1,), hold=(-30,), foot_l=(32, 5, 0, 0), foot_r=(-18, -5, 4, 32)), "out"),
        (0.85, dict(hips=(12, 0, -14), hips_r=(0, 14, 22), body=(5, 22, 18), head=(0, -20, -26), hand_r=(32, -10, 54), aim=(0.7, 0.25, 0.3), edge=(-0.2, 0, -0.9), grip=(1,), hold=(-28,), foot_l=(32, 5, 0, 0), foot_r=(-18, -5, 2, 20))),
        (0.93, dict(hips=(5, 0, -5), hips_r=(0, 7, 0), body=(2, 12, 2), head=(0, -10, 4), hand_r=(24, -26, 62), aim=(0.4, -0.06, 0.8), edge=(1, 0, 0), hand_l=(20, 18, 54), grip=(0.4,), hold=(-20,), foot_l=(20, 4, 5, 0), foot_r=(-13, -5, 0, 8))),
        (1.0, {}),
    ]
    cast = attack
    hit = [
        (0.0, {}),
        (0.22, dict(hips=(-6, 0, -3), hips_r=(0, -5, -6), body=(5, -13, 6), head=(-8, -18, 26), hand_r=(15, -38, 70), aim=(-0.12, -0.3, 0.94), edge=(1, 0, 0), hand_l=(0, 46, 72), foot_r=(-14, -4, 0, 0)), "out"),
        (0.55, dict(hips=(-4, 0, -6), hips_r=(0, 3, -12), body=(3, 8, -2), head=(-4, 0, 22), hand_r=(20, -36, 62), aim=(0.1, -0.2, 0.96), edge=(1, 0, 0), hand_l=(6, 40, 60), foot_r=(-14, -4, 0, 0))),
        (1.0, {}),
    ]
    death = [
        (0.0, {}),
        # Leans on the halberd, sinks along its shaft and tips over to the side.
        (0.3, dict(hips=(-2, 0, -30), hips_r=(0, 6, -10), body=(0, 18, -4), head=(0, 26, 10), hand_r=(24, -26, 84), aim=(0.05, -0.05, 1), hand_l=(28, -10, 74), foot_l=(-4, 4, 0, 10), foot_r=(-26, -4, 0, 72)), "fast"),
        (0.5, dict(hips=(-2, -2, -32), hips_r=(-10, 6, -10), body=(-8, 20, -4), head=(-14, 28, 10), hand_r=(24, -30, 80), aim=(0.05, -0.3, 1), hand_l=(28, -8, 70), foot_l=(-4, 4, 0, 10), foot_r=(-26, -4, 0, 72))),
        (0.72, dict(hips=(-6, 24, -44), hips_r=(-88, 10, -24), body=(-6, 10, 0), head=(10, 10, 16), hand_r=(26, -44, 80), aim=(0.3, -0.3, 0.9), hand_l=(30, 34, 74), foot_l=(-4, 6, 4, 0), foot_r=(-16, -10, 4, 0), limp=(1,)), "fast"),
        (0.83, dict(hips=(-6, 26, -40), hips_r=(-80, 10, -24), body=(4, 10, 0), head=(-10, 10, 16), hand_r=(26, -42, 76), aim=(0.3, -0.2, 0.9), hand_l=(30, 32, 70), foot_l=(-4, 6, 2, 0), foot_r=(-16, -12, 2, 0), limp=(1,))),
        (1.0, dict(hips=(-6, 26, -44), hips_r=(-90, 10, -24), body=(0, 10, 0), head=(4, 10, 16), hand_r=(26, -40, 74), aim=(0.3, -0.1, 0.9), hand_l=(30, 30, 66), foot_l=(-4, 6, 0, 0), foot_r=(-16, -12, 0, 0), limp=(1,))),
    ]

    def walk(self, stance, t):
        """A march: straight back, a knee lifted high, a hard landing that shakes the crest."""
        step = swing(t, 1, 0.25)
        thump = max(0.0, 1 - ((t * 2) % 1.0) * 4)
        rise = abs(swing(t))
        feet = walk_feet(t, 27, 22, (1, 2), (1, -2), 34)
        plant = max(0.0, swing(t, 1, 0.5))
        return {**plus(stance, hips=(0, 3 * swing(t), 6.0 * rise - 5.0 * thump - 2.5), hips_r=(5 * swing(t), 2, 12 + 11 * step), body=(-4 * swing(t), -3 + 5 * thump, -2 - 14 * step), head=(0, 1 + 5 * thump, -10 + 6 * step),
                       hand_r=(4 + 7 * step, 0, 5 * plant), aim=(0.06 - 0.12 * step, 0, 0), hand_l=(-2 - 15 * step, 0, 3 * rise)), **feet}


class Ruler(Actor):
    """Malgrave. Slow and certain: two hands lift the sword over the crown, and it comes down on everything."""

    speed = 340.0
    seconds = {**Actor.seconds, "Attack": 1.7, "Cast": 1.35, "Hit": 0.7}
    breath = 1.4
    stance = dict(hips=(0, 0, -3), hips_r=(0, 3, -18), body=(0, 8, -8), head=(0, -8, 24), hand_r=(16, -50, 74), aim=(0.72, -0.5, -0.46), edge=(0.5, 0.85, 0.1),
                  hand_l=(24, 45, 86), foot_l=(12, 4, 0, 0), foot_r=(-12, -5, 0, 0), shield=(0, -20, 0))
    # Over the head and straight down: the circle around him is the danger, so the wind-up is a tall, still tower.
    attack = [
        (0.0, {}),
        (0.16, dict(hips=(2, 0, -9), hips_r=(0, 10, -10), body=(0, 16, -4), head=(0, -14, 12), jaw=(0, 6, 0), hand_r=(32, -22, 72), aim=(0.75, 0.1, -0.6), edge=(0.6, 0.3, 0.7), grip=(1,), hold=(-22,))),
        (0.40, dict(hips=(-8, 0, 3), hips_r=(0, -10, -4), body=(0, -20, -2), head=(0, 4, 4), jaw=(0, 24, 0), hand_r=(4, -13, 164), aim=(-0.62, 0.06, 0.78), edge=(0.8, 0, 0.6), grip=(1,), hold=(-22,), foot_l=(16, 5, 0, 0), foot_r=(-16, -6, 0, 10))),
        (0.53, dict(hips=(-10, 0, 4), hips_r=(0, -12, -4), body=(0, -24, -2), head=(0, 6, 4), jaw=(0, 30, 0), hand_r=(0, -12, 167), aim=(-0.74, 0.06, 0.66), edge=(0.7, 0, 0.7), grip=(1,), hold=(-22,), foot_l=(19, 5, 10, -18), foot_r=(-16, -6, 0, 14))),
        (0.60, dict(hips=(18, 0, -20), hips_r=(0, 24, 0), body=(0, 38, 0), head=(0, -40, 0), jaw=(0, 34, 0), hand_r=(52, -10, 68), aim=(0.96, 0, -0.3), edge=(0.3, 0, 0.95), grip=(1,), hold=(-22,), foot_l=(36, 6, 0, 0), foot_r=(-16, -6, 4, 34)), "fast"),
        (0.66, dict(hips=(19, 0, -25), hips_r=(0, 26, 0), body=(0, 43, 0), head=(0, -44, 0), jaw=(0, 22, 0), hand_r=(48, -10, 56), aim=(0.93, 0, -0.38), edge=(0.38, 0, 0.92), grip=(1,), hold=(-22,), foot_l=(36, 6, 0, 0), foot_r=(-16, -6, 5, 38)), "out"),
        (0.80, dict(hips=(17, 0, -22), hips_r=(0, 22, -2), body=(0, 38, -2), head=(0, -36, 4), jaw=(0, 8, 0), hand_r=(46, -12, 58), aim=(0.9, -0.05, -0.42), edge=(0.4, 0.1, 0.9), grip=(1,), hold=(-22,), foot_l=(36, 6, 0, 0), foot_r=(-16, -6, 4, 30))),
        (0.92, dict(hips=(6, 0, -9), hips_r=(0, 10, -12), body=(0, 18, -6), head=(0, -16, 16), hand_r=(26, -36, 74), aim=(0.82, -0.3, -0.4), edge=(0.5, 0.6, 0.6), hand_l=(28, 34, 78), foot_l=(22, 5, 6, 0), foot_r=(-14, -5, 0, 12))),
        (1.0, {}),
    ]
    # Plants the sword and tears something out of the ground with the free hand. For everything that comes from afar.
    cast = [
        (0.0, {}),
        (0.22, dict(hips=(0, 0, -4), hips_r=(0, 4, 4), body=(0, 14, 6), head=(0, 4, -4), hand_r=(28, -42, 104), aim=(0.12, -0.1, -1), edge=(0.2, 0.95, 0), hand_l=(28, 34, 62), shield=(0, 0, 0))),
        (0.40, dict(hips=(-6, 0, 2), hips_r=(0, -8, 18), body=(0, -12, 12), head=(0, -8, -14), jaw=(0, 22, 0), hand_r=(30, -40, 118), aim=(0.1, -0.1, -1), edge=(0.2, 0.95, 0), hand_l=(10, 48, 158), foot_r=(-15, -5, 0, 8))),
        (0.52, dict(hips=(-8, 0, 3), hips_r=(0, -10, 20), body=(0, -16, 13), head=(0, -10, -15), jaw=(0, 30, 0), hand_r=(30, -40, 121), aim=(0.1, -0.1, -1), edge=(0.2, 0.95, 0), hand_l=(6, 50, 166), foot_r=(-15, -5, 0, 10))),
        (0.60, dict(hips=(9, 0, -12), hips_r=(0, 14, -16), body=(0, 22, -14), head=(0, -24, 18), jaw=(0, 36, 0), hand_r=(38, -36, 90), aim=(0.1, -0.05, -1), edge=(0.2, 0.95, 0), hand_l=(60, 18, 98), foot_l=(22, 5, 0, 0), foot_r=(-15, -5, 2, 24)), "fast"),
        (0.80, dict(hips=(8, 0, -10), hips_r=(0, 12, -14), body=(0, 18, -12), head=(0, -20, 16), jaw=(0, 24, 0), hand_r=(38, -36, 92), aim=(0.1, -0.05, -1), edge=(0.2, 0.95, 0), hand_l=(58, 20, 104), foot_l=(22, 5, 0, 0), foot_r=(-15, -5, 1, 20))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.22, dict(hips=(-8, 0, -4), hips_r=(0, -8, 4), body=(6, -18, 8), head=(-10, -26, 26), jaw=(0, 30, 0), hand_r=(4, -58, 88), aim=(0.4, -0.85, -0.1), edge=(0.5, 0.8, 0), hand_l=(12, 60, 112), foot_r=(-20, -6, 0, 0)), "out"),
        (0.6, dict(hips=(-4, 0, -12), hips_r=(0, 6, -8), body=(4, 20, 0), head=(-4, 12, 14), jaw=(0, 12, 0), hand_r=(12, -54, 76), aim=(0.6, -0.7, -0.4), edge=(0.5, 0.8, 0), hand_l=(26, 40, 80), foot_r=(-20, -6, 0, 0))),
        (1.0, {}),
    ]
    death = [
        (0.0, {}),
        # On his knees, both hands on the sword, the crown sinks last.
        (0.3, dict(hips=(0, 0, -34), hips_r=(0, 0, 0), body=(0, -14, 0), head=(0, -34, 0), jaw=(0, 34, 0), hand_r=(38, -10, 108), aim=(0.1, 0, -1), edge=(0, 1, 0), hand_l=(36, 8, 112), foot_l=(-18, 4, 0, 72), foot_r=(-22, -4, 0, 72)), "fast"),
        (0.55, dict(hips=(2, 0, -37), hips_r=(0, 8, 0), body=(0, 22, 4), head=(0, 10, 4), jaw=(0, 20, 0), hand_r=(38, -10, 98), aim=(0.1, 0, -1), edge=(0, 1, 0), hand_l=(36, 8, 102), foot_l=(-18, 4, 0, 72), foot_r=(-22, -4, 0, 72))),
        (0.78, dict(hips=(3, 0, -38), hips_r=(0, 12, 0), body=(0, 34, 6), head=(6, 32, 6), jaw=(0, 26, 0), hand_r=(40, -10, 92), aim=(0.1, 0, -1), edge=(0, 1, 0), hand_l=(34, 26, 74), foot_l=(-18, 4, 0, 72), foot_r=(-22, -4, 0, 72))),
        (1.0, dict(hips=(3, 0, -38), hips_r=(0, 12, 0), body=(0, 35, 6), head=(8, 36, 8), jaw=(0, 24, 0), hand_r=(40, -10, 91), aim=(0.1, 0, -1), edge=(0, 1, 0), hand_l=(30, 36, 62), foot_l=(-18, 4, 0, 72), foot_r=(-22, -4, 0, 72))),
    ]

    def idle(self, stance, t):
        pose = super().idle(stance, t)
        # The free hand opens and closes, the jaw hangs.
        return plus(pose, jaw=(0, 5 + 5 * swing(t, 1, -0.25), 0), hand_l=(2 * swing(t, 2), 0, 2.5 * swing(t)), aim=(0, 0.03 * swing(t), 0.03 * swing(t)))

    def walk(self, stance, t):
        step, rise = swing(t, 1, 0.25), abs(swing(t))
        thump = max(0.0, 1 - ((t * 2) % 1.0) * 3.5)
        feet = walk_feet(t, 30, 19, (1, 3), (1, -3), 28)
        return {**plus(stance, hips=(1, 4 * swing(t), 4.4 * rise - 4.8 * thump), hips_r=(5 * swing(t), 4, 14 + 9 * step), body=(-6 * swing(t), 4 + 4 * thump, -2 - 15 * step), head=(-2 * swing(t), -6 + 4 * thump, -12 + 7 * step),
                       jaw=(0, 6 * thump, 0), hand_r=(-4 + 10 * step, -2, -3 * thump), aim=(-0.25, -0.1, 0.02), hand_l=(-4 - 14 * step, 2, 3 * rise)), **feet}


class Witch(Actor):
    """The mage. Light on his feet, always a little ahead of his hat. The staff's crystal ends where the spells begin."""

    speed = 430.0
    seconds = {**Actor.seconds, "Cast": 0.45, "Attack": 0.6, "Death": 0.8}
    stance = dict(hips=(0, 0, -1), hips_r=(0, 2, -8), body=(0, 5, -4), head=(0, -9, 9), hand_r=(14, -27, 43), aim=(0.12, -0.10, 0.98), edge=(1, 0, 0),
                  hand_l=(17, 19, 42), foot_l=(4, 1, 0, 0), foot_r=(-4, -1, 0, 0), shield=(0, -10, 0))
    # Instant spells squeeze this into a fifth of a second and leave at once, so the thrust comes early and is held.
    cast = [
        (0.0, {}),
        (0.18, dict(hips=(-3, 0, -2), hips_r=(0, -4, -26), body=(0, -8, -12), head=(0, 4, 32), hand_r=(0, -28, 58), aim=(-0.45, -0.2, 0.88), hand_l=(24, 14, 46))),
        (0.46, dict(hips=(8, 0, -4), hips_r=(0, 12, 16), body=(0, 14, 14), head=(0, -20, -22), hand_r=(27, -17, 54), aim=(0.72, -0.44, 0.52), hand_l=(-6, 27, 50), foot_l=(12, 2, 0, 0), foot_r=(-9, -2, 1, 18)), "fast"),
        (0.60, dict(hips=(9, 0, -4), hips_r=(0, 14, 18), body=(0, 16, 16), head=(0, -23, -26), hand_r=(29, -17, 55), aim=(0.72, -0.48, 0.48), hand_l=(-8, 28, 52), foot_l=(12, 2, 0, 0), foot_r=(-9, -2, 1, 20)), "out"),
        (0.76, dict(hips=(7, 0, -4), hips_r=(0, 11, 12), body=(0, 12, 10), head=(0, -17, -16), hand_r=(27, -18, 52), aim=(0.72, -0.34, 0.6), hand_l=(0, 25, 48), foot_l=(12, 2, 0, 0), foot_r=(-9, -2, 0, 12))),
        (1.0, {}),
    ]
    attack = cast
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-6, 0, -2), hips_r=(0, -12, 8), body=(6, -16, 8), head=(-8, -10, 8), hand_r=(4, -34, 52), aim=(-0.2, -0.5, 0.85), hand_l=(20, 26, 56), foot_r=(-10, -2, 0, 0)), "out"),
        (1.0, {}),
    ]
    death = [
        (0.0, {}),
        (0.16, dict(hips=(-4, 0, 3), hips_r=(0, -20, 10), body=(6, -26, 10), head=(-6, -20, 10), hand_r=(4, -38, 64), aim=(-0.3, -0.5, 0.8), hand_l=(8, 34, 66)), "out"),
        # To his knees, then down on the side he held the staff.
        (0.42, dict(hips=(0, 0, -14), hips_r=(0, 2, 6), body=(0, 14, 0), head=(0, 18, 4), hand_r=(20, -26, 46), aim=(0.1, -0.2, 0.97), hand_l=(18, 16, 40), foot_l=(-10, 1, 0, 70), foot_r=(-12, -1, 0, 70))),
        (0.68, dict(hips=(6, -12, -21), hips_r=(74, 14, 10), body=(6, 10, 0), head=(-10, 6, 0), hand_r=(26, -26, 54), aim=(0.75, -0.5, 0.4), hand_l=(22, 14, 40), foot_l=(-4, 2, 2, 0), foot_r=(-10, -4, 2, 0), limp=(1,)), "fast"),
        (0.8, dict(hips=(6, -13, -19), hips_r=(68, 14, 10), body=(2, 10, 0), head=(-4, 6, 0), hand_r=(27, -24, 52), aim=(0.8, -0.45, 0.3), hand_l=(22, 14, 40), foot_l=(-4, 2, 2, 0), foot_r=(-10, -4, 2, 0), limp=(1,))),
        (1.0, dict(hips=(6, -13, -21), hips_r=(78, 14, 10), body=(2, 10, 0), head=(-6, 8, 0), hand_r=(27, -23, 50), aim=(0.85, -0.4, 0.2), hand_l=(22, 14, 40), foot_l=(-4, 2, 0, 0), foot_r=(-10, -4, 0, 0), limp=(1,))),
    ]

    def walk(self, stance, t):
        step, rise = swing(t, 1, 0.25), abs(swing(t))
        feet = walk_feet(t, 15, 8, (0, 0), (0, 0), 34)
        return {**plus(stance, hips=(2, 1.2 * swing(t), 3.6 * rise - 1.6), hips_r=(3 * swing(t), 9, 8 + 9 * step), body=(-3 * swing(t), 8, 2 - 15 * step), head=(-1 * swing(t), -10 + 4 * rise, -8 + 8 * step),
                       hand_r=(-3 + 4 * step, -2, 1.5 * rise), aim=(-0.30 - 0.10 * step, -0.08, 0), hand_l=(-6 - 11 * step, 4, 2 + 3 * rise)), **feet}


class Archer(Actor):
    """A bow drawn to the cheek for as long as the lane is lit, and a snap when the arrow leaves."""

    speed = 300.0
    seconds = {**Actor.seconds, "Cast": 1.15}
    stance = dict(hips=(0, 0, -3), hips_r=(0, 5, -22), body=(0, 14, -10), head=(0, -12, 30), hand_r=(12, -22, 58), hand_l=(22, 24, 62), shield=(-24, 14, 26), foot_l=(9, 1, 0, 0), foot_r=(-9, -2, 0, 0))
    cast = [
        (0.0, {}),
        # Over the shoulder for an arrow
        (0.16, dict(hips=(0, 0, -4), hips_r=(0, 2, -34), body=(0, 4, -20), head=(0, -4, 52), hand_r=(-14, -18, 104), hand_l=(26, 24, 66), shield=(-20, 4, 44))),
        (0.17, dict(hips=(0, 0, -4), hips_r=(0, 2, -34), body=(0, 4, -20), head=(0, -4, 52), hand_r=(-14, -18, 104), hand_l=(26, 24, 66), shield=(-20, 4, 44), arrow=(1,), draw=(1,))),
        (0.30, dict(hips=(0, 0, -4), hips_r=(0, 0, -46), body=(0, 2, -24), head=(0, 0, 70), hand_r=(22, 10, 84), hand_l=(28, 36, 84), shield=(24, 0, 68), arrow=(1,), draw=(1,), foot_l=(14, 2, 0, 0), foot_r=(-13, -3, 0, 0))),
        (0.47, dict(hips=(-4, 0, -6), hips_r=(0, -4, -54), body=(0, -4, -28), head=(0, 2, 81), hand_r=(8, -14, 96), hand_l=(14, 46, 90), shield=(38, 0, 82), arrow=(1,), draw=(1,), foot_l=(17, 2, 0, 0), foot_r=(-15, -3, 0, 0))),
        (0.585, dict(hips=(-5, 0, -7), hips_r=(0, -5, -55), body=(0, -6, -29), head=(0, 3, 83), hand_r=(6, -17, 97), hand_l=(13, 47, 91), shield=(38, 0, 84), arrow=(1,), draw=(1,), foot_l=(17, 2, 0, 0), foot_r=(-15, -3, 0, 0))),
        (0.60, dict(hips=(-4, 0, -6), hips_r=(0, -4, -55), body=(0, -4, -30), head=(0, 2, 83), hand_r=(0, -26, 97), hand_l=(14, 47, 91), shield=(38, 0, 84), foot_l=(17, 2, 0, 0), foot_r=(-15, -3, 0, 0))),
        (0.68, dict(hips=(-8, 0, -4), hips_r=(0, -8, -58), body=(0, -10, -34), head=(0, 4, 88), hand_r=(-16, -38, 90), hand_l=(16, 46, 82), shield=(30, 14, 84), foot_l=(17, 2, 0, 0), foot_r=(-15, -3, 0, 0)), "out"),
        (0.82, dict(hips=(-4, 0, -5), hips_r=(0, 0, -44), body=(0, 4, -24), head=(0, -4, 62), hand_r=(-4, -30, 72), hand_l=(20, 36, 72), shield=(6, 14, 56), foot_l=(14, 2, 0, 0), foot_r=(-13, -3, 0, 0))),
        (1.0, {}),
    ]
    attack = cast
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-9, 0, -3), hips_r=(0, -16, 10), body=(8, -24, 14), head=(-14, -24, 16), hand_r=(0, -40, 78), hand_l=(12, 38, 84), shield=(-40, -10, 20), foot_r=(-17, -3, 0, 0)), "out"),
        (0.5, dict(hips=(-7, 0, -7), hips_r=(0, 0, -6), body=(4, 10, 0), head=(-8, 6, 20), hand_r=(8, -32, 64), hand_l=(18, 32, 72), shield=(-30, 6, 24), foot_r=(-17, -3, 0, 0))),
        (1.0, {}),
    ]
    death = [
        (0.0, {}),
        # Falls to pieces where it stands: folds in the middle and spins down.
        (0.18, dict(hips=(-4, 0, 6), hips_r=(0, -14, 40), body=(10, -30, 30), head=(-20, -40, 20), hand_r=(-6, -44, 96), hand_l=(0, 44, 98), shield=(-60, 0, 0), limp=(0.7,)), "out"),
        (0.45, dict(hips=(-16, 4, -40), hips_r=(20, -62, 120), body=(0, 30, 10), head=(10, 30, 0), hand_r=(10, -40, 70), hand_l=(10, 40, 66), shield=(-80, 0, 20), foot_l=(16, 6, 6, 0), foot_r=(2, -8, 4, 0), limp=(1,)), "fast"),
        (0.62, dict(hips=(-18, 5, -38), hips_r=(16, -76, 140), body=(0, 10, 14), head=(6, -10, 20), hand_r=(4, -44, 76), hand_l=(6, 44, 70), shield=(-84, 0, 20), foot_l=(8, 8, 2, 0), foot_r=(6, -10, 2, 0), limp=(1,))),
        (1.0, dict(hips=(-18, 5, -42), hips_r=(14, -86, 144), body=(0, 4, 16), head=(6, -6, 34), hand_r=(0, -46, 74), hand_l=(2, 46, 68), shield=(-86, 0, 20), foot_l=(4, 9, 0, 0), foot_r=(8, -11, 0, 0), limp=(1,))),
    ]

    def walk(self, stance, t):
        """Stalks: bent knees, long quiet steps, the skull held level."""
        step, rise = swing(t, 1, 0.25), abs(swing(t))
        feet = walk_feet(t, 23, 13, (0, 0), (0, 0), 30)
        return {**plus(stance, hips=(2, 1.5 * swing(t), 2.6 * rise - 5.5), hips_r=(3 * swing(t), 8, 14 + 10 * step), body=(-3 * swing(t), 10, 2 - 14 * step), head=(0, -16, -14 + 4 * step),
                       hand_r=(-2 + 13 * step, -2, 2 * rise), hand_l=(-3 - 8 * step, 2, 2 * rise), shield=(-10, 24, 0)), **feet}


class Hound(Actor):
    """Four legs. Coils until the lane has burned down, then flies."""

    speed = 420.0
    seconds = {**Actor.seconds, "Attack": 1.25, "Walk": 0.5}
    stance = dict(hips=(0, 0, -4), hips_r=(0, 3, 0), head=(0, 14, 0), jaw=(0, 8, 0), tail=(0, -8, 0),
                  foot_fl=(5, 1, 0, 0), foot_fr=(-3, -1, 0, 0), foot_bl=(-4, 1, 0, 0), foot_br=(4, -1, 0, 0))
    attack = [
        (0.0, {}),
        (0.20, dict(hips=(-5, 0, -9), hips_r=(0, 9, 0), head=(0, 2, 0), jaw=(0, 16, 0), tail=(0, 14, 0), foot_fl=(10, 2, 0, 0), foot_fr=(6, -2, 0, 0))),
        (0.46, dict(hips=(-17, 0, -15), hips_r=(0, 15, 0), body=(0, 3, 0), head=(0, -14, 0), jaw=(0, 32, 0), tail=(0, 34, 0), foot_fl=(12, 5, 0, 0), foot_fr=(9, -5, 0, 0), foot_bl=(-6, 4, 0, 0), foot_br=(-2, -4, 0, 0))),
        (0.55, dict(hips=(-20, 0, -16), hips_r=(0, 16, 0), body=(0, 4, 0), head=(0, -16, 0), jaw=(0, 36, 0), tail=(0, 38, 0), foot_fl=(12, 5, 0, 0), foot_fr=(9, -5, 0, 0), foot_bl=(-6, 4, 0, 0), foot_br=(-2, -4, 0, 0))),
        (0.62, dict(hips=(12, 0, 10), hips_r=(0, -16, 0), body=(0, -4, 0), head=(0, -6, 0), jaw=(0, 44, 0), tail=(0, -14, 0), foot_fl=(40, 3, 26, -20), foot_fr=(34, -3, 20, -20), foot_bl=(-24, 2, 0, 50), foot_br=(-20, -2, 0, 50)), "fast"),
        (0.74, dict(hips=(16, 0, 9), hips_r=(0, 2, 0), body=(0, 2, 0), head=(0, 6, 0), jaw=(0, 34, 0), tail=(0, 10, 0), foot_fl=(34, 3, 4, 0), foot_fr=(28, -3, 7, 0), foot_bl=(-26, 2, 22, 70), foot_br=(-22, -2, 18, 70)), "out"),
        (0.86, dict(hips=(8, 0, -5), hips_r=(0, 10, 0), body=(0, 4, 0), head=(12, 12, 10), jaw=(0, 4, 0), tail=(0, 4, 0), foot_fl=(10, 2, 0, 10), foot_fr=(6, -2, 0, 10), foot_bl=(16, 2, 5, 10), foot_br=(20, -2, 4, 10))),
        (1.0, {}),
    ]
    cast = attack
    hit = [
        (0.0, {}),
        (0.22, dict(hips=(-10, -3, -5), hips_r=(10, -6, 14), body=(6, -4, 8), head=(24, -24, 34), jaw=(0, 34, 0), tail=(0, 30, 0), foot_fl=(-2, 2, 6, 0)), "out"),
        (0.6, dict(hips=(-6, -2, -9), hips_r=(5, 6, 8), body=(2, 0, 4), head=(8, 16, 14), jaw=(0, 14, 0), tail=(0, 10, 0))),
        (1.0, {}),
    ]
    death = [
        (0.0, {}),
        (0.18, dict(hips=(-6, 0, 16), hips_r=(40, -14, 14), body=(10, -8, 10), head=(20, -40, 20), jaw=(0, 40, 0), tail=(0, 40, 0), limp=(1,)), "out"),
        (0.42, dict(hips=(-14, 0, -26), hips_r=(98, 0, 26), body=(0, 6, 0), head=(0, 20, 0), jaw=(0, 30, 0), tail=(0, -20, 0), foot_fl=(16, 0, 6, 0), foot_fr=(10, 0, 0, 0), foot_bl=(-16, 0, 6, 0), foot_br=(-8, 0, 0, 0), limp=(1,)), "fast"),
        (0.56, dict(hips=(-15, 0, -20), hips_r=(80, 0, 30), body=(0, -4, 0), head=(0, -10, 0), jaw=(0, 16, 0), tail=(0, 10, 0), foot_fl=(26, 0, 10, 0), foot_fr=(2, 0, 4, 0), foot_bl=(-26, 0, 8, 0), foot_br=(0, 0, 0, 0), limp=(1,))),
        (0.72, dict(hips=(-16, 0, -26), hips_r=(92, 0, 32), body=(0, 2, 0), head=(0, 12, 0), jaw=(0, 26, 0), tail=(0, -8, 0), foot_fl=(4, 0, 2, 0), foot_fr=(14, 0, 0, 0), foot_bl=(-6, 0, 2, 0), foot_br=(-14, 0, 0, 0), limp=(1,))),
        (1.0, dict(hips=(-16, 0, -26), hips_r=(92, 0, 32), body=(0, 2, 0), head=(0, 14, 0), jaw=(0, 28, 0), tail=(0, -10, 0), foot_fl=(6, 0, 2, 0), foot_fr=(14, 0, 0, 0), foot_bl=(-8, 0, 2, 0), foot_br=(-14, 0, 0, 0), limp=(1,))),
    ]

    def idle(self, stance, t):
        pant = swing(t, 3)
        look = bump(t, 0.4, 0.55, 0.85)
        return plus(stance, hips=(0, 0.6 * swing(t), -0.8 + 0.8 * math.cos(TAU * t)), body=(0, 0.8 * pant, 0), head=(8 * look, -1.5 * pant - 6 * look, 24 * look), jaw=(0, 5 * pant, 0), tail=(0, 4 * swing(t), 12 * swing(t, 2)))

    def walk(self, stance, t):
        """A bounding gallop: gathered at 0.25, stretched at 0.75."""
        reach = swing(t, 1, -0.5)
        pose = plus(stance, hips=(0, 0, 5.5 * max(0, swing(t, 2, -0.12))), hips_r=(0, 9 * swing(t, 1, 0.3), 0), body=(0, -6 * reach, 0), head=(0, -8 - 8 * swing(t, 1, 0.3), 0), jaw=(0, 8 + 6 * swing(t, 1, 0.1), 0), tail=(0, 14 * swing(t, 1, 0.05), 0))
        for foot, phase, side in (("foot_fl", 0.42, 1), ("foot_fr", 0.56, -1), ("foot_bl", 0.92, 1), ("foot_br", 0.04, -1)):
            s = (t + phase) % 1.0
            stride, lift = 24, 15
            if s < 0.42:
                pose[foot] = (stride * (1 - 2 * s / 0.42), side, 0, 85 * max(0, s / 0.42 - 0.6))
            else:
                k = (s - 0.42) / 0.58
                pose[foot] = (-stride + 2 * stride * ease(k), side, lift * math.sin(math.pi * k), 34 * (1 - k))
        return pose


ACTORS = {"hollow": Hollow, "veteran": Veteran, "captain": Captain, "ruler": Ruler, "mage": Witch, "archer": Archer, "hound": Hound}
_clips = {}


def clip(model, rig, action, frames, loops):
    """Every frame of an action, as poses for animations.py."""
    key = (id(model), action)
    if key not in _clips:
        actor, stage = ACTORS[rig](), Stage(model)
        stage.ends_open = action == "Death"
        worlds = [stage.solve(actor.pose(action, i / frames)) for i in range(frames + 1)]
        if action == "Death" or action in actor.grounded:
            _rest_on_ground(stage, worlds, action != "Death")
        seconds = actor.seconds[action]
        wind = [-actor.speed * 0.62 if action == "Walk" else 14 * swing(i / frames, 1) if action == "Idle" else 0.0 for i in range(frames + 1)]
        swing_chains(stage, worlds, loops, seconds, wind)
        height = model.bounds()[1][2]
        # The model is kept too, or its id could be given to another one.
        _clips[key] = model, [stage.local(world, height) for world in worlds]
    return _clips[key][1]


def _rest_on_ground(stage, worlds, limbs=False):
    """Lifts a falling body out of the floor. Hands, weapons and cloth may sink in a little. limbs: arms and legs may not, as in a roll."""
    points, weights = stage.model.coarse[0], stage.model.coarse[3]
    solid = {"hips", "body", "head"}
    groups = {}
    for p, w in zip(points, weights):
        bone = w if isinstance(w, str) else max(w, key=lambda pair: pair[1])[0]
        if bone in solid or limbs and bone not in stage.swinging and bone not in ("weapon", "palm_l"):
            groups.setdefault(bone, []).append(p)
    lifts = []
    for world in worlds:
        low = min((((np.array(ps) - stage.rest[bone]) @ world[bone][0].T)[:, 2] + world[bone][1][2]).min() for bone, ps in groups.items()) if groups else 0.0
        lifts.append(max(0.0, -4 * stage.model.unit - low))
    if limbs:
        # Without the jerk of every elbow that touches down
        lifts = [max(lifts[i], (lifts[max(0, i - 1)] + lifts[i] + lifts[min(len(lifts) - 1, i + 1)]) / 3 if 0 < i < len(lifts) - 1 else 0) for i in range(len(lifts))]
    for world, lift in zip(worlds, lifts):
        if lift:
            for bone, (turn, at) in list(world.items()):
                if bone != "root":
                    world[bone] = (turn, at + np.array([0.0, 0.0, lift]))


def sample(model, rig, action, t, frames, loops):
    poses = clip(model, rig, action, frames, loops)
    return poses[min(frames, max(0, round(t * frames)))]
